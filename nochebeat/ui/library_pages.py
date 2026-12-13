"""Páginas de Favoritos y de Listas de reproducción."""
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from nochebeat.i18n import N_, tr
from nochebeat.ui.icons import icon_button
from nochebeat.ui.popups import RoundMenu
from nochebeat.ui.song_list import SongList


def label(text, name, wrap=False):
    widget = QLabel(text)
    widget.setObjectName(name)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(wrap)
    return widget


class FavoritesPage(QWidget):
    """Favoritos, y también lo último y lo más escuchado (pestañas)."""
    changed = Signal()         # se cambió de pestaña
    clear_history = Signal()   # pidió borrar el historial

    TABS = [("favorites", N_("Favoritos")), ("recent", N_("Recientes")),
            ("top", N_("Más escuchadas"))]
    EMPTY = {"favorites": N_("Pulsa el corazón de una canción para guardarla aquí."),
             "recent": N_("Aquí aparecerán las canciones que vayas escuchando."),
             "top": N_("Aquí aparecerán tus canciones más escuchadas.")}

    def __init__(self):
        super().__init__()
        self.tab = "favorites"
        self.lists = {key: [] for key, _ in self.TABS}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label(tr("Favoritos"), "heading"))
        bar = QHBoxLayout()
        self.buttons = {}
        for key, text in self.TABS:
            button = QPushButton(tr(text))
            button.setCheckable(True)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, k=key: self.set_tab(k))
            self.buttons[key] = button
            bar.addWidget(button)
        bar.addStretch(1)
        self.erase = QPushButton(tr("Borrar historial"))
        self.erase.setAutoDefault(False)
        self.erase.clicked.connect(lambda _=False: self.clear_history.emit())
        bar.addWidget(self.erase)
        layout.addLayout(bar)
        self.hint = label("", "muted", wrap=True)
        layout.addWidget(self.hint)
        self.view = SongList()
        layout.addWidget(self.view, 1)
        self.set_tab("favorites", notify=False)

    def source(self):
        return (self.tab,)

    def set_tab(self, tab, notify=True):
        self.tab = tab
        for key, button in self.buttons.items():
            button.setChecked(key == tab)
        self.erase.setVisible(tab != "favorites")
        self.show_tab()
        if notify:
            self.changed.emit()

    def show_tab(self):
        songs = self.lists[self.tab]
        self.view.show_songs(songs)
        self.hint.setText("" if songs else tr(self.EMPTY[self.tab]))
        self.hint.setVisible(not songs)

    def show_songs(self, songs, tab="favorites"):
        self.lists[tab] = songs
        if tab == self.tab:
            self.show_tab()


class NameInput(QLineEdit):
    """Campo para escribir un nombre. Se cierra al hacer clic fuera."""

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        if event.reason() not in (Qt.ActiveWindowFocusReason, Qt.PopupFocusReason):
            self.hide()


class PlaylistsPage(QWidget):
    selected = Signal()  # cambió la lista que se muestra

    def __init__(self, lists):
        super().__init__()
        self.lists = lists
        self.current = next(iter(lists.names()), None)
        self.renaming = False
        self.waiting = None  # canción para añadir a la lista que se está creando

        self.picker = QPushButton()
        self.picker.setAccessibleName(tr("Elegir lista"))
        self.picker.setCursor(Qt.PointingHandCursor)
        self.picker.clicked.connect(lambda _=False: self.choose())
        self.rename_button = icon_button("pencil", tr("Cambiar nombre"), self.ask_rename, size=40)
        self.delete_button = icon_button("trash", tr("Borrar lista"), self.ask_delete, size=40)
        bar = QHBoxLayout()
        bar.addWidget(self.picker, 1)
        bar.addWidget(icon_button("plus", tr("Nueva lista"), self.ask_new, size=40))
        bar.addWidget(self.rename_button)
        bar.addWidget(self.delete_button)

        self.name = NameInput()
        self.name.setAccessibleName(tr("Nombre de la lista"))
        self.name.setMaxLength(60)
        self.name.returnPressed.connect(self.accept_name)
        self.name.hide()
        self.hint = label("", "muted", wrap=True)
        self.view = SongList()

        self.confirm = QTimer(self)  # tiempo para confirmar el borrado
        self.confirm.setSingleShot(True)
        self.confirm.timeout.connect(self.show_hint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label(tr("Listas de reproducción"), "heading"))
        layout.addLayout(bar)
        layout.addWidget(self.name)
        layout.addWidget(self.hint)
        layout.addWidget(self.view, 1)

    def show_songs(self, songs):
        self.view.show_songs(songs)
        exists = self.current is not None
        title = self.current.replace("&", "&&") if exists else tr("Sin listas")
        self.picker.setText(title + "  ▾")
        self.picker.setEnabled(exists)
        self.rename_button.setEnabled(exists)
        self.delete_button.setEnabled(exists)
        self.show_hint()

    def show_hint(self):
        self.confirm.stop()
        if self.current is None:
            text = tr("Pulsa + para crear tu primera lista.")
        elif not self.view.songs:
            text = tr("Lista vacía. En Canciones, haz clic derecho sobre una y elige «Añadir a lista».")
        else:
            text = ""
        self.hint.setText(text)
        self.hint.setVisible(bool(text))

    def open(self, name):
        self.current = name
        self.selected.emit()

    def choose(self):
        menu = RoundMenu(self)
        for name in self.lists.names():
            action = menu.addAction(name.replace("&", "&&"))
            action.triggered.connect(lambda _=False, n=name: self.open(n))
        menu.exec(self.picker.mapToGlobal(self.picker.rect().bottomLeft()))

    def ask_new(self, song=None):
        self.waiting = song
        self.ask_name(False, "")

    def ask_rename(self):
        self.ask_name(True, self.current)

    def ask_name(self, renaming, text):
        self.renaming = renaming
        self.name.setPlaceholderText(tr("Escribe el nombre y pulsa Enter (Esc cancela)"))
        self.name.setText(text)
        self.name.show()
        self.name.setFocus()
        self.name.selectAll()

    def accept_name(self):
        name = self.name.text().strip()
        if self.renaming and name == self.current:
            self.name.hide()
            return
        done = (self.lists.rename(self.current, name) if self.renaming
                else self.lists.create(name))
        if not done:
            if name:
                self.hint.setText(tr("Ya existe una lista con ese nombre."))
                self.hint.show()
            return
        if not self.renaming and self.waiting:
            self.lists.add(name, self.waiting)
        self.waiting = None
        self.name.hide()
        self.view.setFocus()
        self.open(name)

    def cancel_name(self):
        """Cierra el campo del nombre. Devuelve True si estaba abierto."""
        was_open = not self.name.isHidden()
        self.waiting = None
        self.name.hide()
        return was_open

    def ask_delete(self):
        """Pide un segundo clic para no borrar por accidente."""
        if not self.confirm.isActive():
            self.hint.setText(tr("Pulsa otra vez la papelera para borrar «{name}». "
                                 "Las canciones no se borran del disco.", name=self.current))
            self.hint.show()
            self.confirm.start(4000)
            return
        self.confirm.stop()
        self.lists.delete(self.current)
        self.open(next(iter(self.lists.names()), None))
