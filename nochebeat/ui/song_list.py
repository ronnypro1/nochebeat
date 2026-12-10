"""Tabla de canciones con miniaturas, usada por la lista y por la cola."""
from PySide6.QtCore import QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QHeaderView, QTreeWidget, QTreeWidgetItem

from nochebeat.core.library import read_cover
from nochebeat.core.text import clock
from nochebeat.i18n import tr

_thumbnails = {}  # ruta -> miniatura ya preparada


def thumbnail(path, side=80):
    key = (path, side)
    if key not in _thumbnails:
        picture = QPixmap()
        data = read_cover(path)
        if data:
            picture.loadFromData(data)
        if picture.isNull():
            picture = QPixmap(40, 40)
            picture.fill(Qt.darkMagenta)
        _thumbnails[key] = QIcon(picture.scaled(side, side, Qt.KeepAspectRatioByExpanding,
                                                Qt.SmoothTransformation))
    return _thumbnails[key]


class SongList(QTreeWidget):
    chosen = Signal(int)   # doble clic o Enter
    menu_requested = Signal(int, QPoint)   # clic derecho: fila y lugar

    def __init__(self):
        super().__init__()
        self.songs, self.pending, self.filter_text = [], 0, ""
        self.narrow, self.show_artist = False, True
        self.setHeaderLabels([tr("Título"), tr("Artista"), tr("Tiempo")])
        self.setRootIsDecorated(False)
        self.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.header().setStretchLastSection(False)
        self.setColumnWidth(2, 66)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QTreeWidget.ScrollPerPixel)
        self.set_compact(False)
        self.loader = QTimer(self)
        self.loader.timeout.connect(self.load_thumbnails)
        self.itemActivated.connect(
            lambda item: self.chosen.emit(self.indexOfTopLevelItem(item)))
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.ask_menu)

    def set_compact(self, compact):
        side = 24 if compact else 40
        self.setIconSize(QSize(side, side))

    def show_songs(self, songs):
        self.clear()
        self.songs, self.pending = list(songs), 0
        self.addTopLevelItems([
            QTreeWidgetItem(["", s["artist"], clock(s["length"])]) for s in songs])
        self.arrange()
        self.filter(self.filter_text)
        self.loader.start(0)

    def set_layout(self, narrow, show_artist):
        self.narrow, self.show_artist = narrow, show_artist
        self.arrange()

    def arrange(self):
        """En ventanas angostas el artista pasa debajo del título."""
        stacked = self.narrow and self.show_artist
        self.setColumnHidden(1, self.narrow or not self.show_artist)
        for i, song in enumerate(self.songs):
            below = "\n" + song["artist"] if stacked and song["artist"] else ""
            self.topLevelItem(i).setText(0, song["title"] + below)

    def load_thumbnails(self):
        """Poco a poco, para no congelar la ventana con carpetas grandes."""
        end = min(self.pending + 8, len(self.songs))
        for i in range(self.pending, end):
            self.topLevelItem(i).setIcon(0, thumbnail(self.songs[i]["path"]))
        self.pending = end
        if end >= len(self.songs):
            self.loader.stop()

    def filter(self, text):
        """Oculta lo que no coincide; los índices no cambian."""
        self.filter_text = text
        wanted = text.strip().casefold()
        for i, song in enumerate(self.songs):
            found = wanted in f'{song["title"]} {song["artist"]}'.casefold()
            self.topLevelItem(i).setHidden(not found)

    def visible_indexes(self):
        return [i for i in range(len(self.songs)) if not self.topLevelItem(i).isHidden()]

    def select(self, index):
        self.setCurrentItem(self.topLevelItem(index))

    def selected(self):
        return max(self.indexOfTopLevelItem(self.currentItem()), 0)

    def mark(self, path):
        """Selecciona la canción que suena, si está en esta tabla."""
        for i, song in enumerate(self.songs):
            if song["path"] == path:
                self.select(i)
                return

    def ask_menu(self, point):
        item = self.itemAt(point)
        if item:
            self.menu_requested.emit(self.indexOfTopLevelItem(item),
                                     self.viewport().mapToGlobal(point))
