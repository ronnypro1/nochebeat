"""Tabla de canciones, usada por la lista y por la cola."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHeaderView, QMenu, QTreeWidget, QTreeWidgetItem

from nochebeat.core.text import clock


class SongList(QTreeWidget):
    chosen = Signal(int)   # doble clic o Enter
    queued = Signal(int)   # "Añadir a la cola"

    def __init__(self, can_queue=False):
        super().__init__()
        self.setHeaderLabels(["Título", "Artista", "Tiempo"])
        self.setRootIsDecorated(False)
        self.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.header().setStretchLastSection(False)
        self.setColumnWidth(2, 70)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.itemActivated.connect(
            lambda item: self.chosen.emit(self.indexOfTopLevelItem(item)))
        if can_queue:
            self.setContextMenuPolicy(Qt.CustomContextMenu)
            self.customContextMenuRequested.connect(self.menu)

    def show_songs(self, songs):
        self.clear()
        self.addTopLevelItems([
            QTreeWidgetItem([s["title"], s["artist"], clock(s["length"])]) for s in songs])

    def select(self, index):
        self.setCurrentItem(self.topLevelItem(index))

    def selected(self):
        return max(self.indexOfTopLevelItem(self.currentItem()), 0)

    def menu(self, point):
        item = self.itemAt(point)
        if item:
            menu = QMenu(self)
            add = menu.addAction("Añadir a la cola")
            if menu.exec(self.viewport().mapToGlobal(point)) == add:
                self.queued.emit(self.indexOfTopLevelItem(item))
