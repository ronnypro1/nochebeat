"""Página de la letra: resalta la línea que suena y se desplaza sola."""
import threading

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QLabel, QListWidget, QListWidgetItem,
                               QVBoxLayout, QWidget)

from nochebeat.core import lyrics as lyrics_core
from nochebeat.i18n import tr
from nochebeat.ui.theme import P


class OnlineLyrics(QObject):
    """Busca la letra en internet sin congelar la ventana."""
    ready = Signal(str, object)  # ruta de la canción y su letra

    def fetch(self, song, cache_dir):
        def work():
            found = lyrics_core.fetch_online(song["title"], song["artist"], song["length"],
                                             cache_dir, song["path"])
            self.ready.emit(song["path"], found)
        threading.Thread(target=work, daemon=True).start()


class LyricsPage(QWidget):
    seek_to = Signal(float)  # clic en una línea con tiempo: segundos

    def __init__(self):
        super().__init__()
        self.lyrics = lyrics_core.Lyrics([])
        self.current = -1
        self.color = "#ff4fd8"
        heading = QLabel(tr("Letra"))
        heading.setObjectName("heading")
        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.NoSelection)
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.setWordWrap(True)
        self.list.setSpacing(4)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.itemClicked.connect(self.clicked)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(heading)
        layout.addWidget(self.status)
        layout.addWidget(self.list, 1)
        self.message(tr("Reproduce una canción para ver su letra."))

    def message(self, text):
        self.lyrics = lyrics_core.Lyrics([])
        self.current = -1
        self.list.clear()
        self.status.setText(text)

    def loading(self):
        self.message(tr("Buscando la letra…"))

    def show_lyrics(self, found):
        self.lyrics = found
        self.current = -1
        self.list.clear()
        for _, text in found.lines:
            item = QListWidgetItem(text or "♪")
            item.setTextAlignment(Qt.AlignCenter)
            self.list.addItem(item)
        self.status.setText("" if found.synced
                            else tr("Esta letra no trae tiempos: no se mueve sola."))
        self.paint()

    def paint(self):
        """La línea actual en el color de acento y más grande; las demás, más tenues."""
        size = self.font().pointSizeF()
        base = size * 1.25 if size > 0 else 16
        for i in range(self.list.count()):
            item = self.list.item(i)
            font = item.font()
            font.setPointSizeF(base * (1.25 if i == self.current else 1.0))
            font.setBold(i == self.current)
            item.setFont(font)
            if i == self.current:
                item.setForeground(QColor(P.readable(self.color)))
            elif self.current < 0 or not self.lyrics.synced:
                item.setForeground(QColor(P.text))
            else:
                item.setForeground(QColor(P.muted))
        # Las líneas cambian de tamaño: se vuelven a medir.
        self.list.doItemsLayout()

    def set_position(self, seconds):
        if not self.lyrics.synced or seconds is None:
            return
        index = self.lyrics.index_at(int(seconds * 1000))
        if index != self.current:
            self.current = index
            self.paint()
            if index >= 0:
                self.list.scrollToItem(self.list.item(index), QAbstractItemView.PositionAtCenter)

    def set_color(self, color):
        self.color = color
        self.paint()

    def clicked(self, item):
        index = self.list.row(item)
        if self.lyrics.synced and 0 <= index < len(self.lyrics.lines):
            self.seek_to.emit(self.lyrics.lines[index][0] / 1000)
