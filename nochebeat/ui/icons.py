"""Iconos dibujados con SVG."""
from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QPushButton

LOOP = ('<path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 014-4h14M7 22l-4-4 4-4"/>'
        '<path d="M21 13v1a4 4 0 01-4 4H3"/>')
ICONS = {
    "prev": '<path d="M19 5L9 12l10 7zM5 5v14"/>',
    "next": '<path d="M5 5l10 7-10 7zM19 5v14"/>',
    "play": '<path d="M7 4l13 8-13 8z"/>',
    "pause": '<path d="M8 5v14M16 5v14"/>',
    "eq": ('<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/>'
           '<circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>'),
    "settings": ('<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/>'
                 '<path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>'),
    "folder": '<path d="M3 6h6l2 3h10v10H3z"/>',
    "off": LOOP + '<path d="M4 3l16 18"/>',
    "list": LOOP,
    "queue": LOOP + '<path d="M9 10h6M9 14h6"/>',
    "one": LOOP + '<path d="M11 10h1v5"/>',
}


def icon(name, color="#eef2f4"):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="2" stroke-linecap="round" '
           f'stroke-linejoin="round">{ICONS[name]}</svg>')
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return QIcon(pixmap)


def icon_button(name, tip, action):
    button = QPushButton()
    button.setIcon(icon(name))
    button.setIconSize(QSize(24, 24))
    button.setToolTip(tip)
    button.setAccessibleName(tip)
    button.setFocusPolicy(Qt.TabFocus)
    button.clicked.connect(lambda _=False: action())
    return button
