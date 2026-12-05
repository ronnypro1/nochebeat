"""Hojas de estilo. Todo lo que cambia con el color de acento vive aquí."""

ON_ACCENT = "#17121f"  # color de los iconos sobre el acento
MUTED = "#c3b8d4"


def style(accent, compact=False):
    row_height = 24 if compact else 34
    return f"""
QWidget {{ background: #17121f; color: #eef2f4; font-size: 14px; }}
QDialog {{ border: 1px solid {accent}; }}
QTreeWidget {{ background: #201a2b; border: 0; border-radius: 10px; }}
QTreeWidget::item {{ height: {row_height}px; }}
QTreeWidget::item:selected {{ background: #3d2b4f; color: {accent}; }}
QHeaderView::section {{ background: #30263f; border: 0; padding: 6px; }}
QPushButton {{ background: #30263f; border: 0; border-radius: 22px; padding: 10px; }}
QPushButton:hover {{ background: #43365a; }}
QPushButton#play {{ background: {accent}; }}
QTabWidget::pane {{ border: 0; }}
QTabBar::tab {{ padding: 8px 18px; background: #201a2b; }}
QTabBar::tab:selected {{ background: #3d2b4f; color: {accent}; }}
QSlider::groove:horizontal {{ height: 6px; background: #43365a; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -4px 0; background: #ffffff; border-radius: 7px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {MUTED}; }}
QCheckBox::indicator:checked {{ background: {accent}; }}
"""
