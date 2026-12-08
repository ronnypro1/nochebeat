"""Tema neón. Todo lo que cambia con el color de acento vive aquí."""
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect

BASE = "#0c0714"
TEXT = "#f6f1fb"
ON_ACCENT = "#14081f"  # color de los iconos sobre el acento
MUTED = "#c9bcdc"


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
    return f"""
QWidget {{ background: transparent; color: {TEXT}; font-size: 14px; }}
QDialog, QMenu, QToolTip, QColorDialog QWidget {{ background: #1a1028; }}
QMenu {{ border: 1px solid {accent}; padding: 4px; }}
QMenu::item:selected {{ background: {soft}; }}
QFrame#sidebar {{ background: rgba(18, 10, 30, 190); border-radius: 16px; }}
QFrame#footer {{ background: rgba(18, 10, 30, 215); border-top: 1px solid {accent}; }}
QLabel#logo {{ color: {accent}; font-size: 19px; font-weight: bold; }}
QLabel#heading {{ font-size: 21px; font-weight: bold; }}
QLabel#song {{ font-size: 19px; font-weight: bold; }}
QLabel#muted {{ color: {MUTED}; }}
QPushButton {{ background: rgba(255, 255, 255, 20); border: 1px solid transparent;
    border-radius: 14px; padding: 9px 14px; }}
QPushButton:hover {{ background: rgba(255, 255, 255, 45); border-color: {accent}; }}
QPushButton:pressed {{ background: {soft}; }}
QPushButton#nav {{ background: transparent; text-align: left; padding: 11px 12px; }}
QPushButton#nav:hover {{ background: rgba(255, 255, 255, 25); }}
QPushButton#nav:checked {{ background: {soft}; border-color: {accent}; }}
QPushButton#round {{ border-radius: 26px; padding: 0; }}
QPushButton#flat {{ background: transparent; border-radius: 24px; padding: 0; }}
QPushButton#play {{ background: {accent}; border-radius: 34px; padding: 0; }}
QPushButton#play:hover {{ border: 2px solid white; }}
QLineEdit {{ background: rgba(255, 255, 255, 20); border: 1px solid transparent;
    border-radius: 18px; padding: 8px 16px; }}
QLineEdit:focus {{ border-color: {accent}; }}
QPushButton:disabled {{ color: {MUTED}; background: rgba(255, 255, 255, 8); }}
QPushButton#flat:disabled {{ background: transparent; }}
QMenu::item {{ padding: 7px 22px; }}
QMenu::item:disabled {{ color: rgba(255, 255, 255, 80); }}
QFrame#banner {{ background: {soft}; border: 1px solid {accent}; border-radius: 14px; }}
QFrame#card {{ background: #1a1028; border: 1px solid {accent}; border-radius: 20px; }}
QPushButton#danger {{ background: #ff5c6c; color: {ON_ACCENT}; font-weight: bold; }}
QPushButton#danger:hover {{ background: #ff7b88; border-color: white; }}
QPushButton#accent {{ background: {accent}; color: {ON_ACCENT}; font-weight: bold; }}
QProgressBar {{ background: rgba(255, 255, 255, 30); border: 0; border-radius: 4px; max-height: 8px; }}
QProgressBar::chunk {{ background: {accent}; border-radius: 4px; }}
QListWidget {{ background: transparent; border: 0; outline: 0; }}
QListWidget::item {{ padding: 6px 4px; background: transparent; }}
QComboBox {{ background: rgba(255, 255, 255, 20); border: 1px solid transparent;
    border-radius: 18px; padding: 8px 14px; }}
QComboBox:hover, QComboBox:focus {{ border-color: {accent}; }}
QComboBox::drop-down {{ border: 0; width: 22px; }}
QComboBox QAbstractItemView {{ background: #1a1028; border: 1px solid {accent};
    selection-background-color: {soft}; outline: 0; }}
QTreeWidget {{ background: transparent; border: 0; outline: 0; }}
QTreeWidget::item {{ height: {row_height}px; background: rgba(255, 255, 255, 8); }}
QTreeWidget::item:hover {{ background: rgba(255, 255, 255, 28); }}
QTreeWidget::item:selected {{ background: {soft}; color: {accent}; }}
QHeaderView, QHeaderView::section {{ background: transparent; color: {MUTED}; border: 0; }}
QHeaderView::section {{ padding: 6px; border-bottom: 1px solid rgba(255, 255, 255, 30); }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {soft}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {accent}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QSlider::groove:horizontal {{ height: 6px; background: rgba(255, 255, 255, 45); border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -4px 0; background: white; border-radius: 7px; }}
QCheckBox {{ spacing: 10px; padding: 4px 0; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {MUTED}; }}
QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; }}
"""
