"""Barra de progreso en forma de onda; se puede pulsar y arrastrar."""
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QSizePolicy, QWidget

import numpy as np

from nochebeat.core.spectrum import peaks
from nochebeat.i18n import tr
from nochebeat.ui.theme import P

BARS = 140


def peaks_from(values):
    return np.array(values, dtype=float)


class Waveform(QWidget):
    seek = Signal(float)  # fracción de 0 a 1

    def __init__(self):
        super().__init__()
        self.setFixedHeight(34)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(tr("Progreso de la canción"))
        self.color = QColor("#ff4fd8")
        self.heights = peaks([], BARS)
        self.fraction = 0.0
        self.dragging = False

    def set_samples(self, samples):
        self.heights = peaks(samples, BARS)
        self.update()

    def set_live_levels(self, values):
        """Emisora: la onda va corriendo de derecha a izquierda con el volumen reciente."""
        top = max(max(values, default=0.0), 0.05)
        shown = [min(v / top, 1.0) for v in values]
        shown = [0.0] * (BARS - len(shown)) + shown
        self.heights = peaks_from(shown)
        self.fraction = 1.0
        self.update()

    def set_color(self, color):
        self.color = QColor(color)
        self.update()

    def set_fraction(self, fraction):
        if not self.dragging:
            self.fraction = min(max(fraction, 0.0), 1.0)
            self.update()

    def pointer(self, event):
        self.fraction = min(max(event.position().x() / max(self.width(), 1), 0.0), 1.0)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.pointer(event)

    def mouseMoveEvent(self, event):
        if self.dragging:
            self.pointer(event)

    def mouseReleaseEvent(self, event):
        if self.dragging:
            self.dragging = False
            self.pointer(event)
            self.seek.emit(self.fraction)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        step = self.width() / BARS
        for i, level in enumerate(self.heights):
            height = 4 + level * (self.height() - 4)
            played = (i + 0.5) / BARS <= self.fraction
            painter.setBrush(self.color if played else QColor(*P.ink_rgb, 55))
            painter.drawRoundedRect(QRectF(i * step, (self.height() - height) / 2,
                                           max(step * 0.65, 1), height), 1.5, 1.5)
