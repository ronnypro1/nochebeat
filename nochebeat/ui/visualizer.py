"""Barras que siguen el audio real de la canción."""
import time

import numpy as np
from PySide6.QtCore import QProcess, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QWidget

from nochebeat.core import radio
from nochebeat.core.runtime import ffmpeg_program
from nochebeat.core.spectrum import BARS, RATE, WINDOW, levels
from nochebeat.ui.theme import P

LIVE_KEEP = 6      # segundos de audio de emisora que se guardan
LIVE_DELAY = 0.7   # el dibujo va este tiempo detrás de lo recibido
ENVELOPE = 140     # barras de la onda en vivo (las mismas que la onda de una canción)


def mix(a, b, amount):
    """Color entre `a` y `b`; `amount` va de 0 (a) a 1 (b)."""
    amount = min(max(amount, 0.0), 1.0)
    return QColor(*(round(x + (y - x) * amount) for x, y in
                    zip(a.getRgb()[:3], b.getRgb()[:3])))


class Visualizer(QWidget):
    decoded = Signal(object)  # muestras de la canción, para la forma de onda
    envelope = Signal(object)  # emisora: volumen reciente, para la forma de onda en vivo

    def __init__(self, color, parent=None):
        super().__init__(parent)
        self.color = QColor(color)
        self.setFixedHeight(90)
        self.heights = np.zeros(BARS)
        self.tops = np.zeros(BARS)  # puntas que caen despacio
        self.shape, self.color_mode = "bars", "gradient"
        self.process = None
        self.live = False  # emisora en directo: solo se guarda lo último que llegó
        self.dropped, self.clock0, self.last_level = 0, None, 0.0
        self.levels_seen, self.last_push = [], 0.0
        self.clear()

    def load_live(self, url):
        """Emisora de internet: baja el audio aparte (gasta más internet) para dibujar las barras."""
        self.stop()
        self.clear()
        self.live = True
        self.dropped, self.clock0, self.last_level = 0, None, 0.0
        self.levels_seen = []
        process = QProcess(self)
        process.readyReadStandardOutput.connect(lambda: self.receive(process))
        process.finished.connect(lambda *_: self.live_ended(process))
        self.process = process
        process.start(ffmpeg_program(), [
            "-v", "quiet", "-nostdin", *radio.ffmpeg_input(url), "-vn",
            "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])

    def live_ended(self, process):
        if process is self.process:
            self.process = None
            try:
                process.deleteLater()
            except RuntimeError:  # ya se borró junto con la ventana
                pass

    def clear(self):
        self.live = False
        self._buffer = np.zeros(RATE * 240, np.float32)  # crece si hace falta
        self._count = 0
        self._odd = b""  # byte suelto de una muestra partida
        self.samples = self._buffer[:0]

    def load(self, path):
        """Decodifica en segundo plano; las barras usan lo que va llegando."""
        self.stop()
        self.clear()
        self.decoded.emit(self.samples)
        process = QProcess(self)
        process.readyReadStandardOutput.connect(lambda: self.receive(process))
        process.finished.connect(lambda *_: self.loaded(process))
        self.process = process
        process.start(ffmpeg_program(), ["-v", "quiet", "-nostdin", "-i", path, "-vn",
                                 "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])

    def receive(self, process):
        if process is not self.process:
            return
        data = self._odd + bytes(process.readAllStandardOutput())
        count = len(data) // 2
        self._odd = data[count * 2:]
        if self.live:
            fresh = np.frombuffer(data[:count * 2], np.int16).astype(np.float32) / 32768
            if self.clock0 is None:
                self.clock0 = time.monotonic()
            joined = np.concatenate([self.samples, fresh])
            keep = RATE * LIVE_KEEP
            if len(joined) > keep:
                self.dropped += len(joined) - keep
                joined = joined[-keep:]
            self.samples = joined
            return
        end = self._count + count
        if end > len(self._buffer):
            bigger = np.zeros(max(end, len(self._buffer) * 2), np.float32)
            bigger[:self._count] = self._buffer[:self._count]
            self._buffer = bigger
        self._buffer[self._count:end] = np.frombuffer(data[:count * 2], np.int16) / 32768
        self._count = end
        self.samples = self._buffer[:end]

    def loaded(self, process):
        if process is not self.process:
            return
        self.receive(process)  # lo que quedara por leer
        self.process = None
        process.deleteLater()
        self.decoded.emit(self.samples)  # la forma de onda necesita todo

    def stop(self):
        if self.process:
            process, self.process = self.process, None
            process.kill()
            process.waitForFinished(500)
            process.deleteLater()

    def live_levels(self):
        """Barras de una emisora. El punto que se dibuja avanza con el reloj (no a saltos
        cuando llega cada trozo de audio), siempre un poco detrás de lo recibido."""
        if self.clock0 is None or len(self.samples) < WINDOW:
            return np.zeros(BARS)
        head = (time.monotonic() - self.clock0 - LIVE_DELAY) * RATE - self.dropped
        start = int(min(max(head, 0), len(self.samples) - WINDOW))
        chunk = self.samples[start:start + WINDOW]
        self.last_level = float(np.sqrt((chunk ** 2).mean()))
        self.add_envelope()
        return levels(self.samples, start / RATE)

    def add_envelope(self):
        """Un valor de volumen unas 10 veces por segundo, para la onda de abajo."""
        now = time.monotonic()
        if now - self.last_push < 0.1:
            return
        self.last_push = now
        self.levels_seen = (self.levels_seen + [self.last_level])[-ENVELOPE:]
        self.envelope.emit(self.levels_seen)

    def advance(self, at):
        """Actualiza las barras; con `at` en None (pausa) caen poco a poco."""
        if at is None:
            target = np.zeros(BARS)
        elif self.live:
            target = self.live_levels()
        else:
            target = levels(self.samples, at)
        self.heights = np.maximum(target, self.heights * 0.82)
        self.tops = np.maximum(self.heights, self.tops - 0.012)
        self.update()

    def set_style(self, shape, color_mode):
        self.shape, self.color_mode = shape, color_mode
        self.update()

    def set_color(self, color):
        self.color = QColor(color)
        self.update()

    def tone(self, x, level, row=0.0):
        """Color de una barra o bloque. `x` es su lugar (0 a 1), `row` su altura relativa."""
        white = QColor(P.peak)
        if self.color_mode == "rainbow":
            return QColor.fromHsvF(min(x, 1.0) * 0.85, 0.65, 1.0)
        if self.color_mode == "height":
            return mix(self.color, white, 0.75 * level ** 2)
        if self.color_mode == "gradient":
            return mix(self.color, white, row * 0.7)
        return self.color

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        step = self.width() / BARS
        width = step * 0.62          # barras finas y casi pegadas
        full = self.height()
        for i, level in enumerate(self.heights):
            x = i * step + (step - width) / 2
            share = i / max(BARS - 1, 1)
            if self.shape == "blocks":
                self.paint_blocks(painter, x, width, level, share, full)
            elif self.shape == "mirror":
                half = max(2.0, level * (full / 2 - 1))
                painter.setBrush(self.tone(share, level, level))
                painter.drawRoundedRect(QRectF(x, full / 2 - half, width, half * 2), width / 2, width / 2)
            else:
                height = 4 + level * (full - 4)
                if self.color_mode == "gradient":
                    painter.setBrush(self.fade())
                else:
                    painter.setBrush(self.tone(share, level))
                painter.drawRoundedRect(QRectF(x, full - height, width, height), 2, 2)
            if self.shape != "mirror" and self.tops[i] > 0.04:
                painter.setBrush(mix(self.tone(share, self.tops[i], 1.0), QColor(P.peak), 0.4))
                top = full - (4 + self.tops[i] * (full - 4)) - 4
                painter.drawRoundedRect(QRectF(x, max(top, 0), width, 2.5), 1.2, 1.2)

    def paint_blocks(self, painter, x, width, level, share, full):
        size, gap = 5.0, 2.0
        count = int(level * (full - 4) / (size + gap)) + 1
        for row in range(count):
            painter.setBrush(self.tone(share, level, row / max(full / (size + gap), 1)))
            painter.drawRoundedRect(QRectF(x, full - (row + 1) * (size + gap) + gap, width, size), 1.5, 1.5)

    def fade(self):
        """Degradado vertical: blanco arriba, el color en medio y se apaga abajo."""
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor(P.peak))
        gradient.setColorAt(0.35, self.color)
        faded = QColor(self.color)
        faded.setAlpha(60)
        gradient.setColorAt(1, faded)
        return gradient
