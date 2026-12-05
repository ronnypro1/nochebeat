"""Panel lateral con la carátula, el título y el artista."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from nochebeat.core.text import wrappable
from nochebeat.ui.theme import glow


class NowPlaying(QWidget):
    def __init__(self):
        super().__init__()
        self.artwork = QPixmap()  # carátula original
        self.cover = QLabel("Sin carátula")
        self.cover.setAlignment(Qt.AlignCenter)
        self.title = QLabel("NocheBeat")
        self.title.setObjectName("song")
        self.artist = QLabel("Abre una carpeta para empezar")
        self.artist.setObjectName("muted")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 0)
        layout.addWidget(self.cover)
        for label in (self.title, self.artist):
            label.setAlignment(Qt.AlignCenter)
            label.setWordWrap(True)
            label.setTextFormat(Qt.PlainText)
            layout.addWidget(label)
        layout.addStretch()
        self.set_side(260)

    def set_side(self, side):
        """Tamaño de la carátula; el panel usa ese mismo ancho."""
        self.setFixedWidth(side + 32)  # margen para el resplandor
        self.cover.setFixedSize(side, side)
        self.show_cover()

    def set_color(self, color):
        glow(self.cover, color, 40)

    def show_song(self, song, cover_data):
        self.title.setText(wrappable(song["title"]))
        self.artist.setText(wrappable(song["artist"] or "Artista desconocido"))
        self.artwork = QPixmap()
        if cover_data:
            self.artwork.loadFromData(cover_data)
        self.show_cover()

    def show_cover(self):
        if self.artwork.isNull():
            self.cover.setText("Sin carátula")
        else:
            self.cover.setPixmap(self.artwork.scaled(
                self.cover.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
