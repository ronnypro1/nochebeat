"""Menús y listas desplegables con esquinas redondeadas."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainterPath, QRegion
from PySide6.QtWidgets import QComboBox, QMenu

POPUP = Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
RADIUS = 14


def round_window(widget):
    """Quita el marco cuadrado para que se vean las esquinas del estilo."""
    widget.setWindowFlags(widget.windowFlags() | POPUP)
    widget.setAttribute(Qt.WA_TranslucentBackground)


def round_mask(widget):
    """Recorta las esquinas. Sirve aunque el escritorio no dé transparencia a la ventana."""
    path = QPainterPath()
    path.addRoundedRect(widget.rect(), RADIUS, RADIUS)
    widget.setMask(QRegion(path.toFillPolygon().toPolygon()))


class RoundMenu(QMenu):
    def __init__(self, parent=None):
        super().__init__(parent)
        round_window(self)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        round_mask(self)

    def addMenu(self, menu):
        """También los submenús creados con solo un título salen redondeados."""
        if isinstance(menu, str):
            sub = RoundMenu(self)
            sub.setTitle(menu)
            super().addMenu(sub)
            return sub
        return super().addMenu(menu)


class RoundCombo(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        round_window(self.view().parentWidget())
        self.view().setFocusPolicy(Qt.NoFocus)  # sin recuadro de foco en la lista

    def showPopup(self):
        super().showPopup()
        round_mask(self.view().parentWidget())
