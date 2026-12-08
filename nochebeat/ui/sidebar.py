"""Menú lateral. En ventanas angostas muestra solo los iconos."""
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QLabel, QPushButton, QVBoxLayout

from nochebeat.ui.icons import icon
from nochebeat.ui.theme import glow

SECTIONS = [("songs", "Canciones", "songs"), ("albums", "Álbumes", "album"),
            ("folders", "Carpetas", "folder"), ("favorites", "Favoritos", "heart"),
            ("playlists", "Listas", "playlists"), ("queue", "Cola", "queue_page"), ("lyrics", "Letra", "lyrics"),
            ("equalizer", "Ecualizador", "eq"), ("settings", "Ajustes", "settings")]


class Sidebar(QFrame):
    chosen = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.logo = QLabel()
        self.logo.setObjectName("logo")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 14, 8, 14)
        layout.addWidget(self.logo)
        layout.addSpacing(12)
        self.buttons = {}
        group = QButtonGroup(self)
        for key, text, picture in SECTIONS:
            button = QPushButton()
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setIcon(icon(picture))
            button.setProperty("icon_name", picture)
            button.setIconSize(QSize(22, 22))
            button.setToolTip(text)
            button.setAccessibleName(text)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _=False, k=key: self.chosen.emit(k))
            group.addButton(button)
            layout.addWidget(button)
            self.buttons[key] = (button, text)
        layout.addStretch()
        self.buttons["songs"][0].setChecked(True)
        self.set_narrow(False)

    def set_narrow(self, narrow):
        self.setFixedWidth(60 if narrow else 180)
        self.logo.setText("NB" if narrow else "NocheBeat")
        self.logo.setAlignment(Qt.AlignCenter)
        for button, text in self.buttons.values():
            button.setText("" if narrow else "  " + text)

    def select(self, key):
        self.buttons[key][0].setChecked(True)

    def set_color(self, color):
        glow(self.logo, color, 18)
