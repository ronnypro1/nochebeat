"""Iconos dibujados con SVG."""
from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QPushButton

from nochebeat.ui.theme import P

LOOP = ('<path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 014-4h14M7 22l-4-4 4-4"/>'
        '<path d="M21 13v1a4 4 0 01-4 4H3"/>')
HEART = ('<path d="M12 20s-8-4.9-8-10.6C4 6.4 6.2 5 8.2 5c1.700 0 3 1 3.800 2.200'
         'C12.8 6 14.100 5 15.800 5c2 0 4.200 1.400 4.200 4.400C20 15.100 12 20 12 20z"/>')
FILLED = {  # se rellenan además de dibujar el borde
    "prev": '<path d="M5 5h2v14H5zM19 5v14L9 12z"/>',
    "next": '<path d="M17 5h2v14h-2zM5 5l10 7-10 7z"/>',
    "play": '<path d="M8 5l11 7-11 7z"/>',
    "pause": '<path d="M7 5h3v14H7zM14 5h3v14h-3z"/>',
    "heart_on": HEART,
    "record": '<circle cx="12" cy="12" r="6"/>',
}
LINES = {
    "shuffle": '<path d="M16 3h5v5M4 20L21 3M21 16v5h-5M15 15l6 6M4 4l5 5"/>',
    "songs": ('<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/>'
              '<circle cx="18" cy="16" r="3"/>'),
    "queue_page": '<path d="M3 6h13M3 12h13M3 18h8M17 14l5 3-5 3z"/>',
    "eq": ('<path d="M5 21V10M5 6V3M12 21v-6M12 11V3M19 21v-9M19 8V3M3 8h4M10 13h4M17 10h4"/>'),
    "settings": ('<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/>'
                 '<path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>'),
    "heart": HEART,
    "playlists": '<path d="M4 6h16M4 12h10M4 18h10M18 13v8M14 17h8"/>',
    "album": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/>',
    "lyrics": '<path d="M4 5h16M4 10h12M4 15h16M4 20h9"/>',
    "radio": ('<circle cx="12" cy="12" r="2"/><path d="M16.2 7.8a6 6 0 010 8.4M7.8 16.2a6 6 0 010-8.4'
              'M19 5a10 10 0 010 14M5 19a10 10 0 010-14"/>'),
    "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 012-2h9"/>',
    "check": '<path d="M5 12l5 5 9-10"/>',
    "up": '<path d="M6 15l6-6 6 6"/>',
    "down": '<path d="M6 9l6 6 6-6"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "pencil": '<path d="M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5"/>',
    "folder": '<path d="M3 6h6l2 3h10v10H3z"/>',
    "off": LOOP + '<path d="M4 3l16 18"/>',
    "list": LOOP,
    "queue": LOOP + '<path d="M9 10h6M9 14h6"/>',
    "one": LOOP + '<path d="M11 10h1v5"/>',
}


def icon(name, color=None):
    color = color or P.text
    shape = FILLED.get(name) or LINES[name]
    fill = color if name in FILLED else "none"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{fill}" '
           f'stroke="{color}" stroke-width="2" stroke-linecap="round" '
           f'stroke-linejoin="round">{shape}</svg>')
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return QIcon(pixmap)


def icon_button(name, tip, action, size=48, kind="round", icon_size=24):
    button = QPushButton()
    button.setObjectName(kind)
    button.setFixedSize(size, size)
    button.setIcon(icon(name))
    button.setProperty("icon_name", name)  # para repintarlo al cambiar de tema
    button.setIconSize(QSize(icon_size, icon_size))
    button.setToolTip(tip)
    button.setAccessibleName(tip)
    button.setFocusPolicy(Qt.TabFocus)
    button.setCursor(Qt.PointingHandCursor)
    button.clicked.connect(lambda _=False: action())
    return button
