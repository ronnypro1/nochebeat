"""Ventana principal: une la lógica, la interfaz y las integraciones."""
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths, QTimer
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QTabWidget, QVBoxLayout, QWidget

from nochebeat.config import ACCENT, APP_ID
from nochebeat.core.audio_filter import mpv_filter
from nochebeat.core.library import read_cover, scan_folder
from nochebeat.core.player import AudioPlayer
from nochebeat.core.playlist import MODES, Playlist
from nochebeat.integrations import create_mpris
from nochebeat.ui.colors import accent_from
from nochebeat.ui.controls import Controls
from nochebeat.ui.equalizer import Equalizer
from nochebeat.ui.icons import icon_button
from nochebeat.ui.now_playing import NowPlaying
from nochebeat.ui.preferences import Preferences
from nochebeat.ui.song_list import SongList
from nochebeat.ui.theme import style
from nochebeat.ui.visualizer import Visualizer


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NocheBeat")
        self.resize(1000, 620)
        self.settings = QSettings(APP_ID, APP_ID)
        self.player = AudioPlayer()
        self.playlist = Playlist(self.settings.value("mode", "list"))
        self.current = None  # canción que suena
        self.accent = ACCENT
        self.mpris = None
        self.build()
        self.restore()
        cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)
        self.mpris = create_mpris(self, Path(cache) / APP_ID)
        folder = self.settings.value("folder", "") or QStandardPaths.writableLocation(
            QStandardPaths.MusicLocation)
        if folder and Path(folder).is_dir():
            self.load_folder(folder)
        self.timer = self.every(200, self.tick)
        self.frames = self.every(33, self.animate)

    def every(self, milliseconds, action):
        timer = QTimer(self)
        timer.timeout.connect(action)
        timer.start(milliseconds)
        return timer

    # Construcción

    def build(self):
        self.list_view, self.queue_view = SongList(can_queue=True), SongList()
        self.list_view.chosen.connect(self.play_at)
        self.list_view.queued.connect(self.enqueue)
        self.queue_view.chosen.connect(self.play_queued)

        tabs = QTabWidget()
        tabs.addTab(self.list_view, "Canciones")
        tabs.addTab(self.queue_view, "Cola")
        tabs.setCornerWidget(icon_button("folder", "Abrir carpeta", self.choose_folder))

        self.visualizer = Visualizer(ACCENT)
        self.now_playing = NowPlaying()

        self.controls = Controls()
        self.controls.previous.connect(self.previous)
        self.controls.toggle.connect(self.toggle)
        self.controls.next.connect(self.next)
        self.controls.repeat.connect(self.cycle_mode)
        self.controls.equalizer.connect(lambda: self.toggle_panel(self.equalizer))
        self.controls.settings.connect(lambda: self.toggle_panel(self.preferences))
        self.controls.seek.connect(self.seek)
        self.controls.volume_changed.connect(self.set_volume)

        center = QVBoxLayout()
        center.addWidget(self.visualizer)
        center.addWidget(tabs, 1)
        top = QHBoxLayout()
        top.addLayout(center, 1)
        top.addWidget(self.now_playing)
        layout = QVBoxLayout(self)
        layout.addLayout(top, 1)
        layout.addWidget(self.controls)

    def restore(self):
        """Aplica lo que el usuario dejó guardado."""
        try:
            self.gains = [int(self.settings.value(f"eq{i}", 0)) for i in range(3)]
        except (TypeError, ValueError):
            self.gains = [0, 0, 0]
        self.equalizer = Equalizer(self.gains, self)
        self.equalizer.changed.connect(self.set_gains)
        self.player.af = mpv_filter(self.gains)
        self.preferences = Preferences(self.settings, self)
        self.preferences.changed.connect(self.apply_preferences)
        self.volume.setValue(int(self.settings.value("volume", 70)))
        self.set_volume(self.volume.value())
        self.apply_preferences()

    # Biblioteca y cola

    @property
    def volume(self):
        return self.controls.volume

    @property
    def mode(self):
        return self.playlist.mode

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Carpeta de música")
        if folder:
            self.load_folder(folder)

    def load_folder(self, folder):
        self.playlist.set_songs(scan_folder(folder), self.current)
        self.list_view.show_songs(self.playlist.songs)
        if not self.current:
            self.now_playing.artist.setText(
                "Doble clic en una canción" if self.playlist.songs
                else "Abre una carpeta para empezar")
        self.settings.setValue("folder", folder)

    def enqueue(self, index):
        self.playlist.enqueue(index)
        self.queue_view.show_songs(self.playlist.queue)

    # Reproducción

    def start(self, song):
        """Reproduce `song`; no hace nada si es None."""
        if song is None:
            return
        self.current = song
        self.queue_view.show_songs(self.playlist.queue)
        self.player.play(song["path"])
        self.visualizer.load(song["path"])
        self.controls.set_playing(True)
        cover = read_cover(song["path"])
        self.now_playing.show_song(song, cover)
        if self.mpris:
            self.mpris.new_song(song, cover)
        self.update_accent()

    def play_at(self, index):
        song = self.playlist.play_at(index)
        if song:
            self.list_view.select(index)
            self.start(song)

    def play_queued(self, index):
        self.start(self.playlist.play_queued(index))

    def follow(self, song):
        """Reproduce `song` y la marca en la lista si es la posición actual."""
        position = self.playlist.position
        if 0 <= position < len(self.playlist.songs) and self.playlist.songs[position] is song:
            self.list_view.select(position)
        self.start(song)

    def next(self):
        self.follow(self.playlist.next())

    def previous(self):
        self.follow(self.playlist.previous())

    def toggle(self):
        if not self.current:
            if self.playlist.queue:
                self.play_queued(0)
            else:
                self.play_at(self.list_view.selected())
        elif self.player.eof_reached:
            self.start(self.current)
        else:
            self.player.pause = not self.player.pause
            self.controls.set_playing(not self.player.pause)

    def stop(self):
        self.player.pause = True
        self.player.seek(0)
        self.controls.set_playing(False)

    def seek(self, fraction):
        if self.current and self.player.duration:
            self.player.seek(fraction * self.player.duration)

    def set_volume(self, value):
        self.player.volume = value
        self.settings.setValue("volume", value)

    def cycle_mode(self):
        self.set_mode(MODES[(MODES.index(self.mode) + 1) % len(MODES)])

    def set_mode(self, mode):
        self.playlist.mode = mode
        self.settings.setValue("mode", mode)
        self.controls.show_mode(mode, self.accent)

    # Apariencia y paneles

    def apply_preferences(self):
        wanted = self.preferences.enabled
        self.visualizer.setVisible(wanted("visualizer"))
        for tree in (self.list_view, self.queue_view):
            tree.setColumnHidden(1, not wanted("artist"))
            tree.setColumnHidden(2, not wanted("time"))
        self.update_accent()

    def update_accent(self):
        fixed = self.preferences.color()
        if self.preferences.enabled("cover_color"):
            self.set_accent(accent_from(self.now_playing.artwork, fixed))
        else:
            self.set_accent(fixed)

    def set_accent(self, color):
        self.accent = color
        self.setStyleSheet(style(color, self.preferences.enabled("compact")))
        self.visualizer.set_color(color)
        self.controls.show_mode(self.mode, color)

    def toggle_panel(self, panel):
        """El mismo icono abre y cierra; solo hay un panel abierto a la vez."""
        opening = not panel.isVisible()
        self.equalizer.close()
        self.preferences.close()
        if opening:
            # Encima de los controles, pegado al borde derecho.
            panel.adjustSize()
            corner = self.mapToGlobal(self.rect().bottomRight())
            panel.move(corner.x() - panel.width() - 12, corner.y() - panel.height() - 70)
            panel.show()

    def set_gains(self, gains):
        self.gains = gains
        self.player.af = mpv_filter(gains)
        for i, gain in enumerate(gains):
            self.settings.setValue(f"eq{i}", gain)

    # Eventos

    def resizeEvent(self, event):
        """En ventanas angostas la carátula cede espacio a la lista."""
        super().resizeEvent(event)
        side = 260 if self.width() >= 850 else 160
        if side != self.now_playing.width():
            self.now_playing.set_side(side)

    def animate(self):
        playing = self.current and not self.player.pause and not self.player.eof_reached
        self.visualizer.advance(self.player.time_pos if playing else None)

    def tick(self):
        if self.mpris:
            self.mpris.update()
        if not self.current:
            return
        self.controls.show_progress(self.player.time_pos, self.player.duration)
        if self.player.just_finished():
            self.controls.set_playing(False)
            self.follow(self.playlist.after_end(self.current))

    def closeEvent(self, event):
        self.timer.stop()
        self.frames.stop()
        self.visualizer.stop()
        if self.mpris:
            self.mpris.close()
            self.mpris = None
        self.player.close()
        super().closeEvent(event)
