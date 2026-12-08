"""Menús y listas desplegables con esquinas redondeadas."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QMenu

POPUP = Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint


def round_window(widget):
    """Quita el marco cuadrado para que se vean las esquinas del estilo."""
    widget.setWindowFlags(widget.windowFlags() | POPUP)
    widget.setAttribute(Qt.WA_TranslucentBackground)


class RoundMenu(QMenu):
    def __init__(self, parent=None):
        super().__init__(parent)
        round_window(self)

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
