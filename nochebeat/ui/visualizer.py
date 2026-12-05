"""Barras que siguen el audio real de la canción."""
import numpy as np
from PySide6.QtCore import QProcess, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QWidget

from nochebeat.core.spectrum import BARS, RATE, levels


class Visualizer(QWidget):
    decoded = Signal(object)  # muestras de la canción, para la forma de onda

    def __init__(self, color, parent=None):
        super().__init__(parent)
        self.color = QColor(color)
        self.setFixedHeight(90)
        self.heights = np.zeros(BARS)
        self.process = None
        self.clear()

    def clear(self):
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
        process.start("ffmpeg", ["-v", "quiet", "-nostdin", "-i", path, "-vn",
                                 "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])

    def receive(self, process):
        if process is not self.process:
            return
        data = self._odd + bytes(process.readAllStandardOutput())
        count = len(data) // 2
        self._odd = data[count * 2:]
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

    def advance(self, at):
        """Actualiza las barras; con `at` en None (pausa) caen poco a poco."""
        target = np.zeros(BARS) if at is None else levels(self.samples, at)
        self.heights = np.maximum(target, self.heights * 0.82)
        self.update()

    def set_color(self, color):
        self.color = QColor(color)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("white"))
        gradient.setColorAt(0.35, self.color)
        faded = QColor(self.color)
        faded.setAlpha(60)
        gradient.setColorAt(1, faded)
        painter.setBrush(gradient)
        step = self.width() / BARS
        for i, level in enumerate(self.heights):
            height = 4 + level * (self.height() - 4)
            painter.drawRoundedRect(QRectF(i * step + step * 0.15, self.height() - height,
                                           step * 0.7, height), 3, 3)
