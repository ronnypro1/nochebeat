"""Lo que la ventana hace con favoritos, listas y el menú de cada canción.

Se mezcla con `Window`. La "fuente" dice de dónde salen las canciones que se
están reproduciendo: ("songs",), ("favorites",) o ("playlists", nombre).
"""
from pathlib import Path

from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QMenu

from nochebeat.core.library import read_song


class ListActions:
    def songs_for(self, paths):
        """Canciones de esas rutas. Las que ya no existen no se muestran."""
        known = {song["path"]: song for song in self.library}
        songs = []
        for path in paths:
            if path not in known and Path(path).is_file():
                known[path] = read_song(Path(path))  # está fuera de la carpeta abierta
            if path in known:
                songs.append(known[path])
        return songs

    def source_songs(self, source):
        if source[0] == "favorites":
            return self.songs_for(self.lists.favorites)
        if source[0] == "playlists":
            return self.songs_for(self.lists.playlists.get(source[1], []))
        return list(self.library)

    def view_source(self, view):
        if view is self.favorites_page.view:
            return ("favorites",)
        if view is self.playlists_page.view:
            return ("playlists", self.playlists_page.current)
        return ("songs",)

    def source_view(self):
        """La tabla que muestra lo que se está reproduciendo, o None."""
        for view in (self.list_view, self.favorites_page.view, self.playlists_page.view):
            if self.view_source(view) == self.source:
                return view
        return None

    def mark_current(self):
        view = self.source_view()
        if view and self.current:
            view.mark(self.current["path"])

    def play_from(self, view, index):
        """Reproduce una fila; la tabla pasa a ser lo que se está reproduciendo."""
        source = self.view_source(view)
        songs = list(view.songs)
        if source != self.source or songs != self.playlist.songs:
            self.source = source
            self.playlist.set_songs(songs, self.current)
        song = self.playlist.play_at(index)
        if song:
            view.select(index)
            self.start(song)

    def refresh_lists(self):
        """Vuelve a mostrar favoritos y listas, y actualiza lo que se reproduce."""
        self.favorites_page.show_songs(self.songs_for(self.lists.favorites))
        page = self.playlists_page
        page.show_songs(self.source_songs(("playlists", page.current)))
        if self.source[0] == "playlists" and self.source[1] not in self.lists.playlists:
            self.source = ("songs",)  # borraron o renombraron la lista que sonaba
        songs = self.source_songs(self.source)
        if songs != self.playlist.songs:
            self.playlist.replace_songs(songs, self.current)
        self.arrange_lists()
        self.mark_current()
        self.show_favorite()

    def show_favorite(self):
        on = bool(self.current) and self.lists.is_favorite(self.current["path"])
        self.now_playing.show_favorite(on, self.accent)

    def toggle_favorite(self, song=None):
        song = song or self.current
        if song:
            self.lists.toggle_favorite(song["path"])
            self.refresh_lists()

    def add_to_list(self, name, path):
        if self.lists.add(name, path):
            self.refresh_lists()

    def remove_from_list(self, name, path):
        self.lists.remove(name, path)
        self.refresh_lists()

    def new_list_with(self, path):
        self.show_page("playlists")
        self.playlists_page.ask_new(path)

    def fill_list_menu(self, menu, song):
        """Opciones para añadir `song` a una lista."""
        path = song["path"]
        for name in self.lists.names():
            action = menu.addAction(name.replace("&", "&&"))
            action.setEnabled(path not in self.lists.playlists[name])
            action.triggered.connect(lambda _=False, n=name: self.add_to_list(n, path))
        if self.lists.names():
            menu.addSeparator()
        menu.addAction("Nueva lista…").triggered.connect(
            lambda _=False: self.new_list_with(path))

    def song_menu(self, view, index):
        song = view.songs[index]
        menu = QMenu(self)
        if view is not self.queue_view:
            menu.addAction("Añadir a la cola").triggered.connect(
                lambda _=False: self.enqueue(song))
        favorite = ("Quitar de favoritos" if self.lists.is_favorite(song["path"])
                    else "Añadir a favoritos")
        menu.addAction(favorite).triggered.connect(lambda _=False: self.toggle_favorite(song))
        self.fill_list_menu(menu.addMenu("Añadir a lista"), song)
        if view is self.playlists_page.view:
            name = self.playlists_page.current
            menu.addAction("Quitar de esta lista").triggered.connect(
                lambda _=False: self.remove_from_list(name, song["path"]))
        return menu

    def show_song_menu(self, view, index, point):
        self.song_menu(view, index).exec(point)

    def show_add_menu(self):
        """Botón + junto a la carátula."""
        if self.current:
            menu = QMenu(self)
            self.fill_list_menu(menu, self.current)
            menu.exec(QCursor.pos())
