"""Ventana principal: une la lógica, la interfaz y las integraciones."""
import os
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QProcess, QSettings, QStandardPaths, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QScrollArea, QStackedWidget, QSystemTrayIcon,
                               QVBoxLayout, QWidget)

from nochebeat.config import ACCENT, APP_ID
from nochebeat.core.audio_filter import mpv_filter
from nochebeat.core import updates
from nochebeat.core import lyrics, radio
from nochebeat.core.library import LibraryCache, read_cover, sort_songs
from nochebeat.core.history import History
from nochebeat.core.lists import Lists
from nochebeat.core.player import AudioPlayer
from nochebeat.core.playlist import MODES, Playlist
from nochebeat.core.runtime import ffmpeg_program
from nochebeat.core.text import wrappable
from nochebeat.i18n import N_, tr
from nochebeat.integrations import create_mpris
from nochebeat.ui import background
from nochebeat.ui.browse_pages import GroupPage
from nochebeat.ui.colors import accent_from
from nochebeat.ui.controls import Controls
from nochebeat.ui.equalizer import Equalizer
from nochebeat.ui.icons import icon, icon_button
from nochebeat.ui.library_pages import FavoritesPage, PlaylistsPage
from nochebeat.ui.tray import Tray
from nochebeat.ui.list_actions import ListActions
from nochebeat.ui.lyrics_page import LyricsPage, OnlineLyrics
from nochebeat.ui.now_playing import NowPlaying
from nochebeat.ui.popups import RoundCombo
from nochebeat.ui.radio_page import RadioPage
from nochebeat.ui.preferences import Preferences
from nochebeat.ui.sidebar import Sidebar
from nochebeat.ui.updater import UpdateBanner, Updater
from nochebeat.ui.song_list import SongList
from nochebeat.ui.theme import set_mode, style
from nochebeat.ui.visualizer import Visualizer


UPDATE_CHECK_MS = 6 * 60 * 60 * 1000  # cada seis horas mientras la app esté abierta

SORTS = [("title", N_("Título")), ("artist", N_("Artista")), ("recent", N_("Recientes"))]


class Window(ListActions, QWidget):
    scanned = Signal(int, object)  # la carpeta terminó de leerse (en otro hilo)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NocheBeat")
        self.resize(1100, 700)
        self.setMinimumSize(600, 600)  # permite media pantalla
        self.setFocusPolicy(Qt.ClickFocus)  # un clic en el fondo cierra el campo de nombre
        self.settings = QSettings(APP_ID, APP_ID)
        self.player = AudioPlayer()
        self.playlist = Playlist(self.settings.value("mode", "list"),
                                 self.settings.value("shuffle", False, type=bool))
        self.current = None  # canción que suena
        self.library = []  # canciones de la carpeta abierta
        self.scan_ticket, self.scanning, self.resume_pending = 0, False, False
        self.source = ("songs",)  # de dónde sale lo que se reproduce
        data = QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation)
        self.lists = Lists(Path(data) / APP_ID / "listas.json")
        self.history = History(Path(data) / APP_ID / "historial.json")
        self.listened = 0.0   # segundos que lleva sonando la canción actual
        self.counted = False  # ya se contó en el historial
        self.tray_icon, self.quitting = None, False
        self.accent = ACCENT
        self.backdrop = None  # carátula desenfocada
        self.mpris = None
        self.pending_seek = None  # segundo donde seguir al abrir la app
        self.sleep_at = None  # momento en que el temporizador pausa la música
        self.radio_book = radio.RadioBook(Path(data) / APP_ID / "radio.json")
        self.recorder, self.recording_path = None, None  # grabación de la emisora que suena
        self.idle_station = None  # última emisora, lista para oírse con Reproducir
        self.radio_tries, self.radio_started, self.radio_waiting = 0, 0.0, False
        self.stream_title = ""
        self.saved_at = 0.0
        self.build()
        self.shortcuts()
        self.restore()
        cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)
        self.mpris = create_mpris(self, Path(cache) / APP_ID)
        self.library_cache = LibraryCache(Path(cache) / APP_ID / "biblioteca.json")
        self.scanned.connect(self.on_scanned)
        folder = self.settings.value("folder", "") or QStandardPaths.writableLocation(
            QStandardPaths.MusicLocation)
        if folder and Path(folder).is_dir():
            self.load_folder(folder)
            self.resume_last()
            # La primera vez no hay nada guardado: se retoma al terminar de leer.
            self.resume_pending = self.current is None
        else:
            self.refresh_lists()
        if self.settings.value("last_was_radio", False, type=bool):
            self.resume_radio()
        if self.preferences.enabled("check_updates"):
            self.updater.check()
        self.update_timer = self.every(UPDATE_CHECK_MS, self.check_updates_quietly)
        self.tray = None  # solo existe unos segundos, para mostrar un aviso
        self.timer = self.every(200, self.tick)
        self.frames = self.every(33, self.animate)

    def every(self, milliseconds, action):
        timer = QTimer(self)
        timer.timeout.connect(action)
        timer.start(milliseconds)
        return timer

    # Construcción

    def build(self):
        self.list_view, self.queue_view = SongList(), SongList()
        self.favorites_page = FavoritesPage()
        self.playlists_page = PlaylistsPage(self.lists)
        self.playlists_page.selected.connect(self.refresh_lists)
        self.albums_page = GroupPage(tr("Álbumes"), tr("No hay canciones con álbum en esta carpeta."))
        self.folders_page = GroupPage(tr("Carpetas"), tr("Abre una carpeta con música para verla aquí."))
        for page in (self.albums_page, self.folders_page):
            page.changed.connect(self.refresh_lists)
        self.views = (self.list_view, self.favorites_page.view, self.playlists_page.view,
                      self.albums_page.view, self.folders_page.view, self.queue_view)
        for view in self.views:
            view.menu_requested.connect(
                lambda index, point, v=view: self.show_song_menu(v, index, point))
            if view is not self.queue_view:
                view.chosen.connect(lambda index, v=view: self.play_from(v, index))
        self.queue_view.chosen.connect(self.play_queued)
        self.queue_view.allow_reorder()
        self.queue_view.moved.connect(self.move_in_queue)
        self.favorites_page.changed.connect(self.refresh_history)
        self.favorites_page.clear_history.connect(self.ask_clear_history)

        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Buscar canción, artista, álbum o carpeta  (Ctrl+F)"))
        self.search.setAccessibleName(tr("Buscar"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.list_view.filter)
        self.search.returnPressed.connect(self.play_first_found)

        self.sort_box = RoundCombo()
        for _, text in SORTS:
            self.sort_box.addItem(tr(text))
        saved_sort = self.settings.value("sort", "title")
        self.sort_box.setCurrentIndex(next((i for i, (key, _) in enumerate(SORTS)
                                            if key == saved_sort), 0))
        self.sort_box.setToolTip(tr("Ordenar por"))
        self.sort_box.setAccessibleName(tr("Ordenar por"))
        self.sort_box.currentIndexChanged.connect(self.change_sort)

        search_bar = QHBoxLayout()
        search_bar.addWidget(self.search, 1)
        search_bar.addWidget(self.sort_box)
        search_bar.addWidget(icon_button("folder", tr("Abrir carpeta"), self.choose_folder, size=40))
        songs_page = self.page(search_bar, self.list_view)
        queue_title = QLabel(tr("Cola de reproducción"))
        queue_title.setObjectName("heading")
        hint = QLabel(tr("Clic derecho en una canción para añadirla."))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        queue_page = self.page(queue_title, hint, self.queue_view)

        self.lyrics_page = LyricsPage()
        self.lyrics_page.seek_to.connect(self.seek_seconds)
        self.online = OnlineLyrics()
        self.online.ready.connect(self.lyrics_ready)
        self.preferences = Preferences(self.settings)
        self.preferences.sleep.connect(self.set_sleep)
        self.updater = Updater()
        self.updater.checked.connect(self.update_checked)
        self.banner = UpdateBanner(self.updater)
        self.banner.dismissed.connect(lambda v: self.settings.setValue("dismissed_update", v))
        self.preferences.check_now.connect(self.check_updates_now)
        self.online_lyrics = self.preferences.enabled("online_lyrics")
        try:
            self.gains = [int(self.settings.value(f"eq{i}", 0)) for i in range(3)]
        except (TypeError, ValueError):
            self.gains = [0, 0, 0]
        self.equalizer = Equalizer(self.gains)

        cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)
        self.radio_page = RadioPage(self.radio_book, Path(cache) / APP_ID,
                                    lambda: self.preferences.enabled("radio_google_logos"))
        self.radio_page.play.connect(self.play_station)
        self.radio_page.favorites_changed.connect(self.show_favorite)
        self.radio_page.copy_title.connect(self.copy_radio_title)
        self.radio_page.record.connect(self.toggle_recording)
        self.radio_page.logo_ready.connect(self.radio_logo)
        self.pages = {"songs": songs_page, "albums": self.albums_page,
                      "folders": self.folders_page, "favorites": self.favorites_page,
                      "playlists": self.playlists_page, "radio": self.radio_page,
                      "queue": queue_page,
                      "lyrics": self.lyrics_page,
                      "equalizer": self.equalizer, "settings": self.scrollable(self.preferences)}
        self.stack = QStackedWidget()
        for widget in self.pages.values():
            self.stack.addWidget(widget)

        self.sidebar = Sidebar()
        self.sidebar.chosen.connect(self.show_page)
        self.visualizer = Visualizer(ACCENT)
        self.now_playing = NowPlaying()
        self.now_playing.favorite.connect(self.toggle_favorite)
        self.now_playing.add.connect(self.show_add_menu)

        self.controls = Controls()
        self.visualizer.envelope.connect(self.controls.waveform.set_live_levels)
        self.controls.previous.connect(self.previous)
        self.controls.toggle.connect(self.toggle)
        self.controls.next.connect(self.next)
        self.controls.repeat.connect(self.cycle_mode)
        self.controls.shuffle.connect(lambda: self.set_shuffle(not self.playlist.shuffle))
        self.controls.seek.connect(self.seek)
        self.controls.volume_changed.connect(self.set_volume)
        self.visualizer.decoded.connect(self.controls.waveform.set_samples)

        center = QVBoxLayout()
        center.setContentsMargins(6, 0, 0, 0)
        center.addWidget(self.banner)
        center.addWidget(self.visualizer)
        center.addWidget(self.stack, 1)
        top = QHBoxLayout()
        top.setContentsMargins(10, 10, 0, 10)
        top.addWidget(self.sidebar)
        top.addLayout(center, 1)
        top.addWidget(self.now_playing)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(top, 1)
        layout.addWidget(self.controls)

    def page(self, *parts):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        for part in parts:
            if isinstance(part, QHBoxLayout):
                layout.addLayout(part)
            else:
                layout.addWidget(part)
        return page

    def scrollable(self, content):
        """Si la ventana es baja, la página se desplaza en vez de encimarse."""
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setWidget(content)
        content.setAutoFillBackground(False)  # deja ver el fondo
        return area

    def shortcuts(self):
        # El buscador conserva Espacio y las flechas mientras se escribe en él.
        for keys, action in (("Space", self.toggle), ("Left", self.previous),
                             ("Right", self.next), ("Ctrl+F", self.focus_search),
                             ("Escape", self.escape), ("Ctrl+D", self.toggle_favorite)):
            QShortcut(QKeySequence(keys), self, activated=action)

    def restore(self):
        """Aplica lo que el usuario dejó guardado."""
        self.equalizer.changed.connect(self.set_gains)
        self.player.af = mpv_filter(self.gains)
        self.preferences.changed.connect(self.apply_preferences)
        self.volume.setValue(int(self.settings.value("volume", 70)))
        self.set_volume(self.volume.value())
        self.apply_preferences()

    # Secciones y búsqueda

    def show_page(self, name):
        self.playlists_page.cancel_name()
        self.stack.setCurrentWidget(self.pages[name])
        self.sidebar.select(name)
        if name == "radio":
            self.radio_page.activate()
        elif name == "favorites":
            self.refresh_history()

    def focus_search(self):
        self.show_page("songs")
        self.search.setFocus()
        self.search.selectAll()

    def escape(self):
        if self.playlists_page.cancel_name():
            return
        page = self.stack.currentWidget()
        if page in (self.albums_page, self.folders_page) and page.close_group():
            return
        self.search.clear()
        self.list_view.setFocus()

    def play_first_found(self):
        found = self.list_view.visible_indexes()
        if found:
            self.play_from(self.list_view, found[0])
            self.list_view.setFocus()

    # Biblioteca y cola

    @property
    def volume(self):
        return self.controls.volume

    @property
    def mode(self):
        return self.playlist.mode

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr("Carpeta de música"))
        if folder:
            self.load_folder(folder)

    def load_folder(self, folder):
        """Muestra al instante lo ya conocido y revisa la carpeta sin congelar la ventana."""
        self.settings.setValue("folder", folder)
        self.scan_ticket += 1
        self.scanning = True
        self.source = ("songs",)
        self.show_library(self.library_cache.load(folder))
        self.playlist.set_songs(list(self.library), self.current)
        threading.Thread(target=self.scan, args=(folder, self.scan_ticket), daemon=True).start()

    def scan(self, folder, ticket):
        """Corre en otro hilo: aquí no se toca la interfaz."""
        try:
            songs = self.library_cache.scan(folder)
        except Exception as error:  # la app sigue con lo que ya tenía
            print(f"No se pudo leer la carpeta: {error}", file=sys.stderr)
            songs = None
        try:
            self.scanned.emit(ticket, songs)
        except RuntimeError:
            pass  # la ventana ya se cerró

    def on_scanned(self, ticket, songs):
        if ticket != self.scan_ticket:
            return  # mientras tanto se abrió otra carpeta
        self.scanning = False
        if songs is not None:
            # Lo que se haya borrado mientras se leía no vuelve a aparecer.
            songs = sort_songs([s for s in songs if os.path.exists(s["path"])], self.sort_mode())
            if songs != self.library:
                self.show_library(songs)
        if not self.current and not self.idle_station:
            self.show_library_hint()
        if self.resume_pending:
            self.resume_pending = False
            if not self.current:
                self.resume_last()

    def show_library(self, songs):
        self.library = sort_songs(songs, self.sort_mode())
        self.list_view.show_songs(self.library)
        self.list_view.filter(self.search.text())
        self.refresh_groups()
        self.refresh_lists()
        if not self.current and not self.idle_station:
            self.show_library_hint()

    def show_library_hint(self):
        if self.library:
            text = tr("Doble clic en una canción")
        elif self.scanning:
            text = tr("Leyendo tu música…")
        else:
            text = tr("Abre una carpeta para empezar")
        self.now_playing.artist.setText(text)

    def enqueue(self, song):
        self.playlist.enqueue_song(song)
        self.queue_view.show_songs(self.playlist.queue)
        self.arrange_lists()

    # Reproducción

    def start(self, song, resume=None):
        """Reproduce `song`; no hace nada si es None.

        Con `resume` (segundos) la deja en pausa en ese punto.
        """
        if song is None:
            return
        self.current = song
        self.listened, self.counted = 0.0, False
        self.idle_station = None
        self.radio_waiting = False
        self.stop_recording()
        self.radio_page.record_button.setEnabled(False)
        self.settings.setValue("last_was_radio", False)
        self.controls.show_live(False)
        self.queue_view.show_songs(self.playlist.queue)
        self.arrange_lists()
        self.player.play(song["path"], paused=resume is not None)
        self.pending_seek = resume if resume else None
        self.visualizer.load(song["path"])
        self.controls.set_playing(resume is None)
        self.load_lyrics(song)
        cover = read_cover(song["path"])
        self.now_playing.show_song(song, cover)
        if self.mpris:
            self.mpris.new_song(song, cover)
        self.update_accent()
        self.show_favorite()

    def resume_last(self):
        """Deja lista la última canción, en pausa y donde se quedó."""
        if self.settings.value("last_was_radio", False, type=bool):
            return  # la última vez sonaba una emisora; la prepara resume_radio
        path = self.settings.value("last_path", "")
        index = next((i for i, song in enumerate(self.library) if song["path"] == path), -1)
        if index < 0 or not os.path.isfile(path):
            return
        try:
            position = float(self.settings.value("last_pos", 0))
        except (TypeError, ValueError):
            position = 0.0
        song = self.playlist.play_at(index)
        self.list_view.select(index)
        self.start(song, resume=position)

    # Radio

    def radio_playing(self):
        return bool(self.current and self.current.get("radio"))

    def play_station(self, station):
        """Pone una emisora de internet; no hay duración, letra ni forma de onda."""
        self.stop_recording()
        song = radio.song_for(station)
        self.current, self.idle_station = song, None
        self.radio_tries, self.radio_waiting = 0, False
        self.radio_started = time.monotonic()
        self.stream_title = ""
        self.pending_seek = None
        self.player.play(station["url"])
        self.visualizer.load_live(station["url"])
        self.controls.show_live(True)
        self.controls.set_playing(True)
        self.lyrics_page.message(tr("La radio en vivo no trae letra."))
        logo = self.radio_page.logo_bytes(station)
        self.now_playing.show_song(song, logo)
        self.now_playing.add_button.setEnabled(False)
        self.show_radio_text()
        self.radio_book.remember(station)
        self.settings.setValue("last_was_radio", True)
        if self.mpris:
            self.mpris.new_song(song, logo)
        self.update_accent()
        self.show_favorite()
        self.radio_page.record_button.setEnabled(True)
        threading.Thread(target=radio.register_click, args=(station["id"],),
                         daemon=True).start()

    def show_radio_text(self, status=""):
        """Título grande: lo que suena (si la emisora lo dice) o su nombre."""
        song = self.current
        station = song["station"]
        info = " · ".join(x for x in (station["country"], station["tags"]) if x)
        if self.stream_title:
            song["title"], song["artist"] = self.stream_title, station["name"]
        else:
            song["title"], song["artist"] = station["name"], info
        self.now_playing.title.setText(wrappable(song["title"]))
        self.now_playing.artist.setText(wrappable(status or song["artist"]))

    def radio_logo(self, ident, data):
        """Llegó un logo: si es el de la emisora que suena, va a la carátula."""
        if self.radio_playing() and self.current["station"]["id"] == ident:
            self.now_playing.artwork.loadFromData(data)
            self.now_playing.show_cover()
            self.update_accent()
            if self.mpris:
                self.mpris.new_song(self.current, data)

    def resume_radio(self):
        """Muestra la última emisora; suena al pulsar Reproducir."""
        station = self.radio_book.last
        if not station or self.current:
            return
        self.idle_station = station
        self.now_playing.show_song(radio.song_for(station), self.radio_page.logo_bytes(station))
        for button in (self.now_playing.heart, self.now_playing.add_button):
            button.setEnabled(False)
        self.update_accent()

    def copy_radio_title(self):
        """Copia al portapapeles lo que suena (o el nombre de la emisora)."""
        if not self.radio_playing():
            return
        station = self.current["station"]
        text = (f"{self.stream_title} ({station['name']})" if self.stream_title
                else station["name"])
        QGuiApplication.clipboard().setText(text)
        self.radio_page.status.setText(tr("Copiado: {title}", title=text))

    def toggle_recording(self):
        if self.recorder:
            self.stop_recording(announce=True)
        elif self.radio_playing():
            self.start_recording()

    def start_recording(self):
        """Guarda lo que suena en un .mp3 (para escucharlo después; uso personal)."""
        station = self.current["station"]
        music = QStandardPaths.writableLocation(QStandardPaths.MusicLocation)
        folder = Path(music) / "NocheBeat" / tr("Grabaciones")
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            self.radio_page.status.setText(tr("No se pudo crear la carpeta: {error}", error=error))
            return
        path = folder / radio.recording_name(station, datetime.now())
        process = QProcess(self)
        process.start(ffmpeg_program(), [
            "-v", "quiet", "-y", *radio.ffmpeg_input(station["url"]), "-vn",
            "-c:a", "libmp3lame", "-b:a", "160k", str(path)])
        self.recorder, self.recording_path = process, path
        self.radio_page.set_recording(str(path))

    def stop_recording(self, announce=False):
        process, path = self.recorder, self.recording_path
        if not process:
            return
        self.recorder = self.recording_path = None
        process.write(b"q")  # ffmpeg cierra bien el archivo al recibir «q»
        if not process.waitForFinished(2000):
            process.terminate()
            process.waitForFinished(1000)
        process.deleteLater()
        self.radio_page.set_recording(None)
        if announce:
            self.radio_page.status.setText(tr("Grabación guardada en {path}", path=path))

    def step_station(self, step):
        """Con una emisora sonando, Anterior y Siguiente recorren las favoritas."""
        favorites = self.radio_book.favorites
        ids = [s["id"] for s in favorites]
        now = self.current["station"]["id"]
        if len(favorites) > 1 and now in ids:
            self.play_station(favorites[(ids.index(now) + step) % len(favorites)])

    def count_play(self):
        """Una canción cuenta como escuchada tras 30 s sonando (o la mitad si es corta)."""
        if self.counted or self.player.pause:
            return
        self.listened += 0.2
        length = self.current.get("length") or 0
        if self.listened >= min(30, max(length / 2, 5)):
            self.counted = True
            self.history.record(self.current["path"])

    # Bandeja del sistema

    def set_tray(self, on):
        if on and not self.tray_icon and QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = Tray(self.windowIcon(), self)
            self.tray_icon.show()
        elif not on and self.tray_icon:
            self.tray_icon.hide()
            self.tray_icon.deleteLater()
            self.tray_icon = None

    def refresh_tray(self):
        if self.tray_icon:
            if self.current:
                title = self.current["title"]
                if self.current.get("artist"):
                    title += " · " + self.current["artist"]
            else:
                title = ""
            self.tray_icon.show_state(title, bool(self.current) and not self.player.pause)

    def bring_up(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_app(self):
        self.quitting = True
        self.close()

    def radio_tick(self):
        """Lo que se revisa cada 0,2 s mientras suena una emisora."""
        self.check_sleep()
        title = self.player.stream_title
        if not title.strip(" -–—"):
            title = ""  # algunas emisoras mandan solo un guion
        if title != self.stream_title and not self.radio_waiting:
            self.stream_title = title
            self.show_radio_text()
        if self.player.time_pos and self.player.time_pos > 10:
            self.radio_tries = 0
        lost = self.player.just_finished() or (
            self.player.idle and time.monotonic() - self.radio_started > 4)
        if lost and not self.radio_waiting and not self.player.pause:
            if self.radio_tries >= 5:
                self.controls.set_playing(False)
                self.show_radio_text(tr("No se pudo conectar con la emisora."))
                self.radio_page.mark_dead(self.current["station"]["id"])
                self.radio_waiting = True
                return
            self.radio_waiting = True
            self.show_radio_text(tr("Reconectando…"))
            ident = self.current["station"]["id"]
            QTimer.singleShot(3000, lambda: self.reconnect(ident))

    def reconnect(self, ident):
        if self.radio_playing() and self.current["station"]["id"] == ident and self.radio_waiting:
            self.radio_tries += 1
            self.radio_waiting = False
            self.radio_started = time.monotonic()
            self.player.play(self.current["station"]["url"])
            self.visualizer.load_live(self.current["station"]["url"])
            self.show_radio_text()

    def save_position(self):
        if self.current and self.current.get("radio"):
            return  # la emisora se recuerda al ponerla; no tiene posición
        if self.current:
            self.settings.setValue("last_path", self.current["path"])
            self.settings.setValue("last_pos", float(self.player.time_pos or 0))

    def sort_mode(self):
        return SORTS[self.sort_box.currentIndex()][0]

    def change_sort(self):
        self.settings.setValue("sort", self.sort_mode())
        self.library = sort_songs(self.library, self.sort_mode())
        self.list_view.show_songs(self.library)
        self.list_view.filter(self.search.text())
        if self.source == ("songs",):
            self.playlist.replace_songs(list(self.library), self.current)
        self.mark_current()

    # Actualizaciones

    def check_updates_now(self):
        self.preferences.show_update_status(tr("Buscando…"))
        self.updater.check(manual=True)

    def check_updates_quietly(self):
        if self.preferences.enabled("check_updates"):
            self.updater.check()

    def notify_update(self, release):
        """Aviso del sistema, una sola vez por versión y solo si la ventana no está a la vista."""
        version = release["version"]
        if self.isActiveWindow() or version == self.settings.value("notified_update", ""):
            return
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.settings.setValue("notified_update", version)
        if self.tray_icon:
            self.tray = self.tray_icon  # el icono fijo ya está en la bandeja
        else:
            self.tray = QSystemTrayIcon(self.windowIcon() or QIcon(), self)
            self.tray.show()
        self.tray.messageClicked.connect(self.open_settings_from_notice)
        self.tray.showMessage(tr("NocheBeat: versión nueva"),
                              tr("Ya está la versión {version}. Ábrela para actualizar.",
                                 version=version),
                              QSystemTrayIcon.Information, 10000)
        QTimer.singleShot(12000, self.hide_notice)

    def hide_notice(self):
        if self.tray and self.tray is not self.tray_icon:
            self.tray.hide()
            self.tray.deleteLater()
        self.tray = None

    def open_settings_from_notice(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.show_page("settings")

    def update_checked(self, release, error, manual):
        if manual:
            if error:
                self.preferences.show_update_status(tr("No se pudo comprobar. ¿Hay internet?"))
            elif release:
                self.preferences.show_update_status(
                    tr("Hay una versión nueva: {version}", version=release["version"]))
            else:
                self.preferences.show_update_status(
                    tr("Ya tienes la última versión ({version})", version=updates.version_label()))
        if release and (manual or release["version"] != self.settings.value("dismissed_update", "")):
            self.banner.show_found(release)
        if release and not manual:
            self.notify_update(release)

    # Letras y temporizador

    def load_lyrics(self, song):
        found = lyrics.from_file(song["path"])
        if found:
            self.lyrics_page.show_lyrics(found)
        elif self.preferences.enabled("online_lyrics"):
            self.lyrics_page.loading()
            cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)
            self.online.fetch(song, Path(cache) / APP_ID / "lyrics")
        else:
            self.lyrics_page.message(
                tr("Esta canción no trae letra. Activa «Buscar letras en internet» en Ajustes."))

    def lyrics_ready(self, path, found):
        if self.current and self.current["path"] == path:
            if found:
                self.lyrics_page.show_lyrics(found)
            else:
                self.lyrics_page.message(tr("No se encontró la letra de esta canción."))

    def seek_seconds(self, seconds):
        if self.current and not self.radio_playing():
            self.player.seek(seconds)

    def set_sleep(self, minutes):
        self.sleep_at = time.monotonic() + minutes * 60 if minutes else None
        if not minutes:
            self.preferences.show_sleep("")

    def check_sleep(self):
        if self.sleep_at is None:
            return
        left = self.sleep_at - time.monotonic()
        if left <= 0:
            self.sleep_at = None
            self.player.pause = True
            self.controls.set_playing(False)
            self.preferences.clear_sleep()
        else:
            self.preferences.show_sleep(
                tr("Se pausará en {minutes} min", minutes=int(left // 60) + 1))

    def play_at(self, index):
        """Reproduce la canción número `index` de la lista general."""
        self.play_from(self.list_view, index)

    def play_queued(self, index):
        self.start(self.playlist.play_queued(index))

    def follow(self, song):
        """Reproduce `song` y la marca en la lista si es la posición actual."""
        self.start(song)
        self.mark_current()

    def next(self):
        if self.radio_playing():
            self.step_station(1)
        else:
            self.follow(self.playlist.next())

    def previous(self):
        if self.radio_playing():
            self.step_station(-1)
        else:
            self.follow(self.playlist.previous())

    def toggle(self):
        if self.radio_playing() and (self.player.eof_reached or self.radio_waiting):
            self.play_station(self.current["station"])
        elif not self.current and self.idle_station:
            self.play_station(self.idle_station)
        elif not self.current:
            if self.playlist.queue:
                self.play_queued(0)
            else:
                page = self.stack.currentWidget()
                view = getattr(page, "view", self.list_view)
                if not view.songs:
                    view = self.list_view
                self.play_from(view, view.selected())
        elif self.player.eof_reached:
            self.start(self.current)
        else:
            self.player.pause = not self.player.pause
            self.controls.set_playing(not self.player.pause)

    def stop(self):
        self.player.pause = True
        if not self.radio_playing():
            self.player.seek(0)
        self.controls.set_playing(False)

    def seek(self, fraction):
        if self.current and not self.radio_playing() and self.player.duration:
            self.player.seek(fraction * self.player.duration)

    def set_volume(self, value):
        self.player.volume = value
        self.settings.setValue("volume", value)

    def set_shuffle(self, on):
        self.playlist.set_shuffle(on)
        self.settings.setValue("shuffle", on)
        self.controls.show_shuffle(on, self.accent)

    def cycle_mode(self):
        self.set_mode(MODES[(MODES.index(self.mode) + 1) % len(MODES)])

    def set_mode(self, mode):
        self.playlist.mode = mode
        self.settings.setValue("mode", mode)
        self.controls.show_mode(mode, self.accent)

    # Apariencia y paneles

    def apply_preferences(self):
        wanted = self.preferences.enabled
        if set_mode(self.preferences.choice("background_mode") == "light"):
            self.refresh_icons()
        self.visualizer.setVisible(wanted("visualizer"))
        self.visualizer.set_style(self.preferences.choice("visual_shape"),
                                  self.preferences.choice("visual_color"))
        for tree in self.views:
            tree.setColumnHidden(2, not wanted("time"))
            tree.set_compact(wanted("compact"))
        self.arrange_lists()
        self.update_accent()
        self.radio_page.failed.clear()  # por si se activó la búsqueda en Google
        self.set_tray(wanted("tray_icon"))
        online = wanted("online_lyrics")
        if online != self.online_lyrics:
            self.online_lyrics = online
            if online and self.current and not self.lyrics_page.lyrics:
                self.load_lyrics(self.current)

    def refresh_icons(self):
        """Vuelve a dibujar los iconos con los colores del tema actual."""
        for button in self.findChildren(QPushButton):
            name = button.property("icon_name")
            if name:
                button.setIcon(icon(name))
        self.preferences.mark_color()

    def arrange_lists(self):
        compact = self.preferences.enabled("compact")
        for tree in self.views:
            # La lista compacta usa una sola línea por canción.
            tree.set_layout(self.width() < 950 and not compact,
                            self.preferences.enabled("artist"))

    def update_accent(self):
        fixed = self.preferences.color()
        if self.preferences.enabled("cover_color"):
            self.set_accent(accent_from(self.now_playing.artwork, fixed))
        else:
            self.set_accent(fixed)

    def set_accent(self, color):
        self.accent = color
        self.setStyleSheet(style(color, self.preferences.enabled("compact")))
        black = self.preferences.choice("background_mode") == "black"
        self.backdrop = (background.blurred(self.now_playing.artwork)
                         if self.preferences.enabled("background") and not black else None)
        self.lyrics_page.set_color(color)
        for part in (self.visualizer, self.controls, self.now_playing, self.sidebar):
            part.set_color(color)
        self.controls.show_mode(self.mode, color)
        self.controls.show_shuffle(self.playlist.shuffle, color)
        self.show_favorite()
        self.update()

    def set_gains(self, gains):
        self.gains = gains
        self.player.af = mpv_filter(gains)
        for i, gain in enumerate(gains):
            self.settings.setValue(f"eq{i}", gain)

    # Eventos

    def paintEvent(self, event):
        background.paint(self, self.backdrop, self.accent,
                         self.preferences.choice("background_mode"))

    def resizeEvent(self, event):
        """En ventanas angostas el menú y la carátula ceden espacio a la lista."""
        super().resizeEvent(event)
        narrow = self.width() < 950
        self.sidebar.set_narrow(narrow)
        side = 150 if narrow else 250
        if side != self.now_playing.cover.width():
            self.now_playing.set_side(side)
        self.arrange_lists()

    def animate(self):
        playing = self.current and not self.player.pause and not self.player.eof_reached
        at = 0.0 if self.radio_playing() else self.player.time_pos
        self.visualizer.advance(at if playing else None)

    def tick(self):
        if self.mpris:
            self.mpris.update()
        self.refresh_tray()
        if not self.current:
            return
        if self.radio_playing():
            self.radio_tick()
            return
        self.count_play()
        position = self.player.time_pos
        self.controls.show_progress(position, self.player.duration)
        self.lyrics_page.set_position(position)
        if self.pending_seek is not None and self.player.duration:
            self.player.seek(self.pending_seek)
            self.pending_seek = None
        self.check_sleep()
        if time.monotonic() - self.saved_at > 2:
            self.saved_at = time.monotonic()
            if self.pending_seek is None:
                self.save_position()
        if self.player.just_finished():
            self.controls.set_playing(False)
            self.follow(self.playlist.after_end(self.current))

    def closeEvent(self, event):
        if (self.tray_icon and self.preferences.enabled("close_to_tray")
                and not self.quitting):
            event.ignore()  # sigue sonando desde la bandeja
            self.hide()
            return
        self.set_tray(False)
        if self.pending_seek is None:
            self.save_position()
        self.timer.stop()
        self.update_timer.stop()
        self.stop_recording()
        self.hide_notice()
        self.frames.stop()
        self.visualizer.stop()
        if self.mpris:
            self.mpris.close()
            self.mpris = None
        self.player.close()
        super().closeEvent(event)
