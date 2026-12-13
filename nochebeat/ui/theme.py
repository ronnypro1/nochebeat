"""Tema neón. Todo lo que cambia con el color de acento vive aquí."""
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect

BASE = "#0c0714"
TEXT = "#f6f1fb"
ON_ACCENT = "#14081f"  # color de los iconos sobre el acento
MUTED = "#c9bcdc"


class _Palette:
    """Colores que cambian entre el tema oscuro y el claro."""

    def __init__(self):
        self.set(False)

    def set(self, light):
        self.light = light
        self.text = "#1b1230" if light else TEXT
        self.muted = "#5f5478" if light else MUTED
        self.base = "#f4effb" if light else BASE
        self.menu = "#ffffff" if light else "#1a1028"
        self.ink_rgb = (30, 15, 60) if light else (255, 255, 255)   # velos sobre el fondo
        self.ink = ", ".join(map(str, self.ink_rgb))
        self.sidebar = "rgba(255, 255, 255, 170)" if light else "rgba(18, 10, 30, 190)"
        self.footer = "rgba(255, 255, 255, 205)" if light else "rgba(18, 10, 30, 215)"
        self.peak = "#2a1450" if light else "#ffffff"              # punta de las barras

    def readable(self, accent):
        """El acento como color de texto: en el tema claro se oscurece para poder leerlo."""
        color = QColor(accent)
        if not self.light:
            return color.name()
        h, s, l, _ = color.getHsl()
        return QColor.fromHsl(max(h, 0), s, min(l, 105)).name()


P = _Palette()


def set_mode(light):
    """Cambia la paleta. Devuelve True si hubo cambio."""
    changed = P.light != light
    P.set(light)
    return changed


def glow(widget, color, radius=28):
    """Resplandor alrededor de un elemento."""
    effect = QGraphicsDropShadowEffect(widget)
    effect.setOffset(0, 0)
    effect.setBlurRadius(radius)
    effect.setColor(QColor(color))
    widget.setGraphicsEffect(effect)


def style(accent, compact=False):
    row_height = 34 if compact else 52
    r, g, b = QColor(accent).getRgb()[:3]
    soft = f"rgba({r}, {g}, {b}, 45)"
    mark = P.readable(accent)
    return f"""
QWidget {{ background: transparent; color: {P.text}; font-size: 14px; }}
QDialog, QMenu, QToolTip, QColorDialog QWidget {{ background: {P.menu}; }}
QMenu {{ background: {P.menu}; border: 1px solid {accent}; border-radius: 14px; padding: 6px; }}
QMenu::item {{ padding: 8px 22px; margin: 1px 2px; border-radius: 9px; }}
QMenu::separator {{ height: 1px; background: rgba({P.ink}, 35); margin: 5px 12px; }}
QToolTip {{ background: {P.menu}; color: {P.text}; border: 1px solid {accent}; padding: 5px 9px; }}
QComboBoxPrivateContainer {{ background: transparent; border: 0; }}
QMenu::item:selected {{ background: {soft}; }}
QFrame#sidebar {{ background: {P.sidebar}; border-radius: 16px; }}
QFrame#footer {{ background: {P.footer}; border-top: 1px solid {accent}; }}
QLabel#logo {{ color: {mark}; font-size: 19px; font-weight: bold; }}
QLabel#heading {{ font-size: 21px; font-weight: bold; }}
QLabel#song {{ font-size: 19px; font-weight: bold; }}
QLabel#muted {{ color: {P.muted}; }}
QPushButton {{ background: rgba({P.ink}, 20); border: 1px solid transparent;
    border-radius: 14px; padding: 9px 14px; }}
QPushButton:hover {{ background: rgba({P.ink}, 45); border-color: {accent}; }}
QPushButton:pressed {{ background: {soft}; }}
QPushButton#nav {{ background: transparent; text-align: left; padding: 11px 12px; }}
QPushButton#nav:hover {{ background: rgba({P.ink}, 25); }}
QPushButton#nav:checked {{ background: {soft}; border-color: {accent}; }}
QPushButton:checked {{ background: {soft}; border-color: {accent}; }}
QPushButton#round {{ border-radius: 26px; padding: 0; }}
QPushButton#flat {{ background: transparent; border-radius: 24px; padding: 0; }}
QPushButton#play {{ background: {accent}; border-radius: 34px; padding: 0; }}
QPushButton#play:hover {{ border: 2px solid white; }}
QLineEdit {{ background: rgba({P.ink}, 20); border: 1px solid transparent;
    border-radius: 18px; padding: 8px 16px; }}
QLineEdit:focus {{ border-color: {accent}; }}
QPushButton:disabled {{ color: {P.muted}; background: rgba({P.ink}, 8); }}
QPushButton#flat:disabled {{ background: transparent; }}
QMenu::item:disabled {{ color: rgba({P.ink}, 80); }}
QFrame#banner {{ background: {soft}; border: 1px solid {accent}; border-radius: 14px; }}
QFrame#card {{ background: {P.menu}; border: 1px solid {accent}; border-radius: 20px; }}
QPushButton#danger {{ background: #ff5c6c; color: {ON_ACCENT}; font-weight: bold; }}
QPushButton#danger:hover {{ background: #ff7b88; border-color: white; }}
QPushButton#accent {{ background: {accent}; color: {ON_ACCENT}; font-weight: bold; }}
QProgressBar {{ background: rgba({P.ink}, 30); border: 0; border-radius: 4px; max-height: 8px; }}
QProgressBar::chunk {{ background: {accent}; border-radius: 4px; }}
QListWidget {{ background: transparent; border: 0; outline: 0; }}
QListWidget::item {{ padding: 6px 4px; background: transparent; }}
QComboBox {{ background: rgba({P.ink}, 20); border: 1px solid transparent;
    border-radius: 18px; padding: 8px 14px; }}
QComboBox:hover, QComboBox:focus {{ border-color: {accent}; }}
QComboBox::drop-down {{ border: 0; width: 22px; }}
QComboBox QAbstractItemView {{ background: {P.menu}; border: 1px solid {accent}; border-radius: 14px;
    padding: 6px; selection-background-color: {soft}; selection-color: {P.text}; outline: 0; }}
QComboBox QAbstractItemView::item {{ padding: 8px 14px; min-height: 22px; border: 0; border-radius: 9px; }}
QComboBox QListView {{ outline: 0; }}
QComboBox QAbstractItemView::item:selected {{ background: {soft}; }}
QTreeWidget {{ background: transparent; border: 0; outline: 0; }}
QTreeWidget::item {{ height: {row_height}px; background: rgba({P.ink}, 8); }}
QTreeWidget::item:hover {{ background: rgba({P.ink}, 28); }}
QTreeWidget::item:selected {{ background: {soft}; color: {mark}; }}
QHeaderView, QHeaderView::section {{ background: transparent; color: {P.muted}; border: 0; }}
QHeaderView::section {{ padding: 6px; border-bottom: 1px solid rgba({P.ink}, 30); }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {soft}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {accent}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QSlider::groove:horizontal {{ height: 6px; background: rgba({P.ink}, 45); border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -4px 0; background: {P.text}; border-radius: 7px; }}
QCheckBox {{ spacing: 10px; padding: 4px 0; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {P.muted}; }}
QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; }}
"""
