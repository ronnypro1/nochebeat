"""Álbumes y Carpetas: una cuadrícula de grupos y, al abrir uno, sus canciones."""
from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListView, QListWidget, QListWidgetItem,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from nochebeat.i18n import tr
from nochebeat.ui.library_pages import label
from nochebeat.ui.song_list import SongList, thumbnail

TILE = 128


class GroupPage(QWidget):
    changed = Signal()  # se abrió o se cerró un grupo

    def __init__(self, title, empty_text):
        super().__init__()
        self.groups, self.current, self.loaded = [], None, 0
        self.empty_text = empty_text

        self.hint = label("", "muted", wrap=True)
        self.grid = QListWidget()
        self.grid.setViewMode(QListView.IconMode)
        self.grid.setIconSize(QSize(TILE, TILE))
        self.grid.setGridSize(QSize(TILE + 28, TILE + 62))
        self.grid.setResizeMode(QListView.Adjust)
        self.grid.setMovement(QListView.Static)
        self.grid.setWordWrap(True)
        self.grid.setUniformItemSizes(True)
        self.grid.setSpacing(4)
        self.grid.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.grid.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.grid.itemActivated.connect(self.open_item)
        self.grid.itemClicked.connect(self.open_item)
        first = QWidget()
        layout = QVBoxLayout(first)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label(title, "heading"))
        layout.addWidget(self.hint)
        layout.addWidget(self.grid, 1)

        self.back = QPushButton(tr("←  Volver"))
        self.back.setCursor(Qt.PointingHandCursor)
        self.back.clicked.connect(lambda _=False: self.close_group())
        self.name = label("", "heading")
        self.sub = label("", "muted")
        self.view = SongList()
        second = QWidget()
        bar = QHBoxLayout()
        bar.addWidget(self.back)
        bar.addWidget(self.name, 1)
        column = QVBoxLayout(second)
        column.setContentsMargins(0, 0, 0, 0)
        column.addLayout(bar)
        column.addWidget(self.sub)
        column.addWidget(self.view, 1)

        self.stack = QStackedWidget()
        self.stack.addWidget(first)
        self.stack.addWidget(second)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.stack)

        self.loader = QTimer(self)  # carátulas poco a poco
        self.loader.timeout.connect(self.load_covers)

    def show_groups(self, groups):
        self.groups = groups
        self.grid.clear()
        for group in groups:
            count = len(group["songs"])
            sub = group.get("subtitle") or ""
            text = f'{group["name"]}\n{sub + " · " if sub else ""}{count} ' \
                   f'{tr("canción") if count == 1 else tr("canciones")}'
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, group["key"])
            item.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            item.setSizeHint(self.grid.gridSize())
            item.setToolTip(group["name"])
            self.grid.addItem(item)
        self.loaded = 0
        self.loader.start(0)
        self.hint.setText("" if groups else self.empty_text)
        self.hint.setVisible(not groups)
        group = self.find(self.current)
        if group is None:
            self.current = None
            self.stack.setCurrentIndex(0)
        else:
            self.fill(group)

    def load_covers(self):
        end = min(self.loaded + 6, len(self.groups))
        for i in range(self.loaded, end):
            self.grid.item(i).setIcon(thumbnail(self.groups[i]["songs"][0]["path"], TILE * 2))
        self.loaded = end
        if end >= len(self.groups):
            self.loader.stop()

    def find(self, key):
        return next((g for g in self.groups if g["key"] == key), None) if key is not None else None

    def fill(self, group):
        self.name.setText(group["name"])
        self.sub.setText(group.get("subtitle") or "")
        self.sub.setVisible(bool(group.get("subtitle")))
        self.view.show_songs(group["songs"])
        self.stack.setCurrentIndex(1)

    def open_item(self, item):
        self.open_key(item.data(Qt.UserRole))

    def open_key(self, key):
        group = self.find(key)
        if group:
            self.current = key
            self.fill(group)
            self.view.setFocus()
            self.changed.emit()

    def close_group(self):
        """Vuelve a la cuadrícula. Devuelve True si había un grupo abierto."""
        was_open = self.current is not None
        self.current = None
        self.stack.setCurrentIndex(0)
        if was_open:
            self.changed.emit()
        return was_open

    def songs_of(self, key):
        group = self.find(key)
        return list(group["songs"]) if group else []
