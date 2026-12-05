"""Barras que siguen el audio real de la canción."""
import numpy as np
from PySide6.QtCore import QProcess, QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from nochebeat.core.spectrum import BARS, RATE, levels

class Visualizer(QWidget):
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
        painter.setBrush(QColor("#0e0b14"))
        painter.drawRoundedRect(QRectF(self.rect()), 10, 10)
        painter.setBrush(self.color)
        step = (self.width() - 16) / BARS
        for i, level in enumerate(self.heights):
            height = 3 + level * (self.height() - 19)
            painter.drawRoundedRect(QRectF(8 + i * step, self.height() - 8 - height,
                                           step * 0.7, height), 2, 2)
