"""Panel lateral con la carátula, el título y el artista."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from nochebeat.core.text import wrappable
from nochebeat.i18n import tr
from nochebeat.ui.icons import icon, icon_button
from nochebeat.ui.theme import glow


class NowPlaying(QWidget):
    favorite = Signal()   # botón del corazón
    add = Signal()        # botón "añadir a lista"

    def __init__(self):
        super().__init__()
        self.artwork = QPixmap()  # carátula original
        self.cover = QLabel(tr("Sin carátula"))
        self.cover.setAlignment(Qt.AlignCenter)
        self.title = QLabel("NocheBeat")
        self.title.setObjectName("song")
        self.artist = QLabel(tr("Abre una carpeta para empezar"))
        self.artist.setObjectName("muted")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 0)
        layout.addWidget(self.cover)
        for label in (self.title, self.artist):
            label.setAlignment(Qt.AlignCenter)
            label.setWordWrap(True)
            label.setTextFormat(Qt.PlainText)
            layout.addWidget(label)
        self.heart = icon_button("heart", tr("Añadir a favoritos (Ctrl+D)"),
                                 self.favorite.emit, size=40, kind="flat")
        self.add_button = icon_button("plus", tr("Añadir a una lista"), self.add.emit,
                                      size=40, kind="flat")
        buttons = QHBoxLayout()
        buttons.addStretch()
        for button in (self.heart, self.add_button):
            button.setEnabled(False)
            buttons.addWidget(button)
        buttons.addStretch()
        layout.addLayout(buttons)
        layout.addStretch()
        self.set_side(260)

    def set_side(self, side):
        """Tamaño de la carátula; el panel usa ese mismo ancho."""
        self.setFixedWidth(side + 32)  # margen para el resplandor
        self.cover.setFixedSize(side, side)
        self.show_cover()

    def set_color(self, color):
        glow(self.cover, color, 40)

    def show_favorite(self, on, accent):
        text = (tr("Quitar de favoritos (Ctrl+D)") if on
                else tr("Añadir a favoritos (Ctrl+D)"))
        self.heart.setIcon(icon("heart_on", accent) if on else icon("heart"))
        self.heart.setToolTip(text)
        self.heart.setAccessibleName(text)

    def show_song(self, song, cover_data):
        self.heart.setEnabled(True)
        self.add_button.setEnabled(True)
        self.title.setText(wrappable(song["title"]))
        self.artist.setText(wrappable(song["artist"] or tr("Artista desconocido")))
        self.artwork = QPixmap()
        if cover_data:
            self.artwork.loadFromData(cover_data)
        self.show_cover()

    def show_cover(self):
        if self.artwork.isNull():
            self.cover.setText(tr("Sin carátula"))
        else:
            self.cover.setPixmap(self.artwork.scaled(
                self.cover.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
