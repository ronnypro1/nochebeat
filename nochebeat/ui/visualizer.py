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
        self.samples = np.zeros(0)
        self.heights = np.zeros(BARS)
        self.process = None

    def load(self, path):
        """Decodifica la canción en segundo plano con ffmpeg."""
        self.stop()
        self.samples = np.zeros(0)
        self.decoded.emit(self.samples)
        process = QProcess(self)
        process.finished.connect(lambda *_: self.loaded(process))
        self.process = process
        process.start("ffmpeg", ["-v", "quiet", "-nostdin", "-i", path, "-vn",
                                 "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])

    def loaded(self, process):
        if process is not self.process:
            return
        data = bytes(process.readAllStandardOutput())
        self.samples = np.frombuffer(data[:len(data) // 2 * 2], np.int16) / 32768
        self.process = None
        process.deleteLater()
        self.decoded.emit(self.samples)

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
