"""Lo que la ventana hace con favoritos, listas y el menú de cada canción.

Se mezcla con `Window`. La "fuente" dice de dónde salen las canciones que se
están reproduciendo: ("songs",), ("favorites",) o ("playlists", nombre).
"""
from pathlib import Path

from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QDialog

from nochebeat.core.library import albums_of, folders_of, read_song
from nochebeat.i18n import tr
from nochebeat.integrations.trash import move_to_trash
from nochebeat.ui.confirm import ConfirmDialog
from nochebeat.ui.popups import RoundMenu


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
        if source[0] == "recent":
            return self.songs_for(self.history.recent())
        if source[0] == "top":
            return self.songs_for(self.history.top())
        if source[0] == "playlists":
            return self.songs_for(self.lists.playlists.get(source[1], []))
        if source[0] == "albums":
            return self.albums_page.songs_of(source[1])
        if source[0] == "folders":
            return self.folders_page.songs_of(source[1])
        return list(self.library)

    def view_source(self, view):
        if view is self.favorites_page.view:
            return self.favorites_page.source()
        if view is self.playlists_page.view:
            return ("playlists", self.playlists_page.current)
        if view is self.albums_page.view:
            return ("albums", self.albums_page.current)
        if view is self.folders_page.view:
            return ("folders", self.folders_page.current)
        return ("songs",)

    def source_view(self):
        """La tabla que muestra lo que se está reproduciendo, o None."""
        for view in (self.list_view, self.favorites_page.view, self.playlists_page.view,
                     self.albums_page.view, self.folders_page.view):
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
        self.refresh_history()
        page = self.playlists_page
        page.show_songs(self.source_songs(("playlists", page.current)))
        if self.source[0] == "playlists" and self.source[1] not in self.lists.playlists:
            self.source = ("songs",)  # borraron o renombraron la lista que sonaba
        songs = self.source_songs(self.source)
        if self.source[0] in ("albums", "folders") and not songs:
            self.source = ("songs",)  # ya no queda nada en ese álbum o carpeta
            songs = self.source_songs(self.source)
        if songs != self.playlist.songs:
            self.playlist.replace_songs(songs, self.current)
        self.arrange_lists()
        self.mark_current()
        self.show_favorite()

    def refresh_history(self):
        """Recientes y más escuchadas: se vuelven a leer al abrir la pestaña."""
        self.favorites_page.show_songs(self.songs_for(self.history.recent()), "recent")
        self.favorites_page.show_songs(self.songs_for(self.history.top()), "top")

    def ask_clear_history(self):
        box = ConfirmDialog(self, tr("¿Borrar el historial?"), "",
                            tr("Se olvidan las canciones recientes y las más escuchadas. "
                               "Tus archivos y favoritos no se tocan."),
                            ok=tr("Borrar"), danger=True)
        if box.exec() == QDialog.Accepted:
            self.history.clear()
            self.refresh_history()

    def move_in_queue(self, source, target):
        if self.playlist.move_queued(source, target):
            self.queue_view.show_songs(self.playlist.queue)
            self.queue_view.select(target)

    def remove_from_queue(self, index):
        if self.playlist.remove_queued(index):
            self.queue_view.show_songs(self.playlist.queue)

    def refresh_groups(self):
        """Vuelve a agrupar la biblioteca en álbumes y carpetas."""
        self.albums_page.show_groups(albums_of(self.library))
        self.folders_page.show_groups(folders_of(self.library))

    def show_favorite(self):
        if self.current and self.current.get("radio"):
            on = self.radio_book.is_favorite(self.current["station"]["id"])
        else:
            on = bool(self.current) and self.lists.is_favorite(self.current["path"])
        self.now_playing.show_favorite(on, self.accent)

    def toggle_favorite(self, song=None):
        song = song or self.current
        if song and song.get("radio"):
            self.radio_book.toggle(song["station"])
            self.radio_page.refresh()
            self.show_favorite()
        elif song:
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
        menu.addAction(tr("Nueva lista…")).triggered.connect(
            lambda _=False: self.new_list_with(path))

    def song_menu(self, view, index):
        song = view.songs[index]
        menu = RoundMenu(self)
        if view is self.queue_view:
            last = len(self.playlist.queue) - 1
            up = menu.addAction(tr("Subir en la cola"))
            up.setEnabled(index > 0)
            up.triggered.connect(lambda _=False: self.move_in_queue(index, index - 1))
            down = menu.addAction(tr("Bajar en la cola"))
            down.setEnabled(index < last)
            down.triggered.connect(lambda _=False: self.move_in_queue(index, index + 1))
            menu.addAction(tr("Quitar de la cola")).triggered.connect(
                lambda _=False: self.remove_from_queue(index))
            menu.addSeparator()
        else:
            menu.addAction(tr("Añadir a la cola")).triggered.connect(
                lambda _=False: self.enqueue(song))
        favorite = (tr("Quitar de favoritos") if self.lists.is_favorite(song["path"])
                    else tr("Añadir a favoritos"))
        menu.addAction(favorite).triggered.connect(lambda _=False: self.toggle_favorite(song))
        self.fill_list_menu(menu.addMenu(tr("Añadir a lista")), song)
        if view is self.playlists_page.view:
            name = self.playlists_page.current
            menu.addAction(tr("Quitar de esta lista")).triggered.connect(
                lambda _=False: self.remove_from_list(name, song["path"]))
        if view is not self.queue_view:
            menu.addSeparator()
            menu.addAction(tr("Eliminar del disco…")).triggered.connect(
                lambda _=False: self.ask_delete(song))
        return menu

    def ask_delete(self, song):
        """Pide confirmar y manda el archivo a la papelera (se puede recuperar)."""
        box = ConfirmDialog(
            self, tr("¿Eliminar esta canción?"),
            song["title"] + (f' — {song["artist"]}' if song["artist"] else ""),
            tr("El archivo se enviará a la papelera. Podrás recuperarlo desde allí."),
            ok=tr("Eliminar"), danger=True)
        if box.exec() == QDialog.Accepted:
            self.delete_song(song)

    def delete_song(self, song):
        path = song["path"]
        if not move_to_trash(path):
            ConfirmDialog(self, tr("No se pudo eliminar"), "",
                          tr("No hay permiso para borrar el archivo o tu sistema no tiene papelera."),
                          cancel=False).exec()
            return
        playing = bool(self.current) and self.current["path"] == path
        following = self.playlist.next() if playing else None
        if following and following["path"] == path:
            following = None
        self.lists.forget(path)
        self.history.forget(path)
        self.library = [s for s in self.library if s["path"] != path]
        self.playlist.queue = [s for s in self.playlist.queue if s["path"] != path]
        if playing:
            self.current = None
        self.list_view.show_songs(self.library)
        self.list_view.filter(self.search.text())
        self.queue_view.show_songs(self.playlist.queue)
        self.refresh_groups()
        self.refresh_lists()
        if playing:
            if following:
                index = next((i for i, s in enumerate(self.playlist.songs)
                              if s["path"] == following["path"]), -1)
                self.start(self.playlist.play_at(index) if index >= 0 else following)
                self.mark_current()
            else:
                self.player.pause = True
                self.controls.set_playing(False)
                self.now_playing.title.setText("NocheBeat")
                self.now_playing.artist.setText(tr("Canción eliminada"))

    def show_song_menu(self, view, index, point):
        self.song_menu(view, index).exec(point)

    def show_add_menu(self):
        """Botón + junto a la carátula."""
        if self.current:
            menu = RoundMenu(self)
            self.fill_list_menu(menu, self.current)
            menu.exec(QCursor.pos())
