#!/usr/bin/env python3
"""NocheBeat: reproductor de música local para Linux."""
import locale
import sys
from pathlib import Path

import mpv
import mutagen
from PySide6.QtCore import QByteArray, QSettings, QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QHeaderView,
                               QLabel, QMenu, QPushButton, QSlider, QTabWidget,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from colors import accent_from
from equalizer import Equalizer, mpv_filter
from preferences import Preferences
from visualizer import Visualizer

try:  # sin python-gobject la app funciona igual, pero sin control desde la barra
    from gi.repository import GLib
    from mpris import Mpris
except ImportError:
    Mpris = None

ACCENT = "#ff4fd8"
FORMATS = {".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav"}
MODES = ["off", "list", "queue", "one"]
MODE_NAMES = {"off": "No repetir", "list": "Repetir lista",
              "queue": "Repetir cola", "one": "Repetir canción"}
LOOP = ('<path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 014-4h14M7 22l-4-4 4-4"/>'
        '<path d="M21 13v1a4 4 0 01-4 4H3"/>')
ICONS = {
    "prev": '<path d="M19 5L9 12l10 7zM5 5v14"/>',
    "next": '<path d="M5 5l10 7-10 7zM19 5v14"/>',
    "play": '<path d="M7 4l13 8-13 8z"/>',
    "pause": '<path d="M8 5v14M16 5v14"/>',
    "eq": ('<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/>'
           '<circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>'),
    "settings": ('<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/>'
                 '<path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>'),
    "folder": '<path d="M3 6h6l2 3h10v10H3z"/>',
    "off": LOOP + '<path d="M4 3l16 18"/>',
    "list": LOOP,
    "queue": LOOP + '<path d="M9 10h6M9 14h6"/>',
    "one": LOOP + '<path d="M11 10h1v5"/>',
}
def style(accent):
    return f"""
QWidget {{ background: #17121f; color: #eef2f4; font-size: 14px; }}
QTreeWidget {{ background: #201a2b; border: 0; border-radius: 10px; }}
QTreeWidget::item:selected {{ background: #3d2b4f; color: {accent}; }}
QHeaderView::section {{ background: #30263f; border: 0; padding: 6px; }}
QPushButton {{ background: #30263f; border: 0; border-radius: 22px; padding: 10px; }}
QPushButton:hover {{ background: #43365a; }}
QPushButton#play {{ background: {accent}; }}
QTabWidget::pane {{ border: 0; }}
QTabBar::tab {{ padding: 8px 18px; background: #201a2b; }}
QTabBar::tab:selected {{ background: #3d2b4f; color: {accent}; }}
QSlider::groove:horizontal {{ height: 6px; background: #43365a; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -4px 0; background: #ffffff; border-radius: 7px; }}
"""


STYLE = style(ACCENT)


def icon(name, color="#eef2f4"):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="2" stroke-linecap="round" '
           f'stroke-linejoin="round">{ICONS[name]}</svg>')
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return QIcon(pixmap)


def wrappable(text):
    """Permite partir palabras muy largas bajo la carátula."""
    return " ".join("\u200b".join(word[i:i + 8] for i in range(0, len(word), 8))
                    if len(word) > 12 else word for word in text.split(" "))


def clock(seconds):
    seconds = int(seconds or 0)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def read_song(path):
    song = {"path": str(path), "title": path.stem, "artist": "", "length": 0}
    try:
        audio = mutagen.File(path, easy=True)
        if audio is not None:
            song["length"] = audio.info.length
            for key in ("title", "artist"):
                values = (audio.tags or {}).get(key)
                if values:
                    song[key] = values[0]
    except Exception as error:  # un archivo dañado no debe cerrar la app
        print(f"No se pudieron leer las etiquetas de {path}: {error}", file=sys.stderr)
    return song


def read_cover(path):
    """Devuelve los bytes de la carátula incrustada o de la carpeta."""
    try:
        audio = mutagen.File(path)
        if getattr(audio, "pictures", None):
            return audio.pictures[0].data
        for key, value in (audio.tags or {}).items():
            if key.startswith("APIC"):
                return value.data
            if key == "covr":
                return bytes(value[0])
    except Exception as error:
        print(f"Sin carátula para {path}: {error}", file=sys.stderr)
    for name in ("cover.jpg", "cover.png", "folder.jpg"):
        file = Path(path).with_name(name)
        if file.is_file():
            return file.read_bytes()
    return None


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NocheBeat")
        self.resize(1000, 620)
        self.settings = QSettings("nochebeat", "nochebeat")
        self.player = mpv.MPV(video=False, ytdl=False, keep_open=True)
        self.songs, self.queue = [], []
        self.current = None      # canción que suena
        self.position = -1       # lugar en la lista general
        self.armed = False       # evita saltar dos veces al terminar
        saved = self.settings.value("mode", "list")
        self.mode = saved if saved in MODES else "list"
        self.accent = ACCENT
        self.artwork = QPixmap()  # carátula original
        self.preferences = Preferences(self.settings, self)
        self.mpris = None  # se crea más abajo, con todo lo demás listo
        self.build()
        self.preferences.changed.connect(self.apply_preferences)
        try:
            self.gains = [int(self.settings.value(f"eq{i}", 0)) for i in range(3)]
        except (TypeError, ValueError):
            self.gains = [0, 0, 0]
        self.equalizer = Equalizer(self.gains, self)
        self.equalizer.changed.connect(self.set_gains)
        self.player.af = mpv_filter(self.gains)
        self.apply_preferences()
        if Mpris:
            try:
                cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)
                self.mpris = Mpris(self, Path(cache) / "nochebeat")
            except GLib.Error as error:
                print(f"Sin MPRIS: {error}", file=sys.stderr)
        folder = self.settings.value("folder", "") or QStandardPaths.writableLocation(
            QStandardPaths.MusicLocation)
        if folder and Path(folder).is_dir():
            self.load_folder(folder)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(200)
        self.frames = QTimer(self)
        self.frames.timeout.connect(self.animate)
        self.frames.start(33)

    def button(self, name, tip, action):
        button = QPushButton()
        button.setIcon(icon(name))
        button.setIconSize(QSize(24, 24))
        button.setToolTip(tip)
        button.setAccessibleName(tip)
        button.setFocusPolicy(Qt.TabFocus)
        button.clicked.connect(lambda _=False: action())
        return button

    def table(self):
        tree = QTreeWidget()
        tree.setHeaderLabels(["Título", "Artista", "Tiempo"])
        tree.setRootIsDecorated(False)
        tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        tree.header().setSectionResizeMode(1, QHeaderView.Stretch)
        tree.header().setStretchLastSection(False)
        tree.setColumnWidth(2, 70)
        tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        return tree

    def build(self):
        self.list_view, self.queue_view = self.table(), self.table()
        self.list_view.itemActivated.connect(
            lambda item: self.play_at(self.list_view.indexOfTopLevelItem(item)))
        self.queue_view.itemActivated.connect(
            lambda item: self.play_queued(self.queue_view.indexOfTopLevelItem(item)))
        self.list_view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_view.customContextMenuRequested.connect(self.menu)

        tabs = QTabWidget()
        tabs.addTab(self.list_view, "Canciones")
        tabs.addTab(self.queue_view, "Cola")
        tabs.setCornerWidget(self.button("folder", "Abrir carpeta", self.choose_folder))

        self.cover = QLabel("Sin carátula")
        self.cover.setFixedSize(260, 260)
        self.cover.setAlignment(Qt.AlignCenter)
        self.title = QLabel("NocheBeat")
        self.title.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.artist = QLabel("Abre una carpeta para empezar")
        side = QVBoxLayout()
        side.addWidget(self.cover)
        for label in (self.title, self.artist):
            label.setAlignment(Qt.AlignCenter)
            label.setWordWrap(True)
            label.setTextFormat(Qt.PlainText)
            label.setMaximumWidth(260)
            side.addWidget(label)
        side.addStretch()

        self.visualizer = Visualizer(ACCENT)
        center = QVBoxLayout()
        center.addWidget(self.visualizer)
        center.addWidget(tabs, 1)

        top = QHBoxLayout()
        top.addLayout(center, 1)
        top.addLayout(side)

        self.play_button = self.button("play", "Reproducir o pausar", self.toggle)
        self.play_button.setObjectName("play")
        self.play_button.setIcon(icon("play", "#17121f"))
        self.repeat_button = self.button("list", "", self.cycle_mode)
        self.show_mode()
        self.progress = QSlider(Qt.Horizontal)
        self.progress.setRange(0, 1000)
        self.progress.sliderReleased.connect(self.seek)
        self.time = QLabel("00:00")
        volume = self.volume = QSlider(Qt.Horizontal)
        volume.setRange(0, 100)
        volume.setFixedWidth(100)
        volume.setToolTip("Volumen")
        volume.valueChanged.connect(self.set_volume)
        volume.setValue(int(self.settings.value("volume", 70)))

        bar = QHBoxLayout()
        bar.addWidget(self.button("prev", "Anterior", self.previous))
        bar.addWidget(self.play_button)
        bar.addWidget(self.button("next", "Siguiente", self.next))
        bar.addStretch()
        bar.addWidget(self.repeat_button)
        bar.addWidget(self.button("eq", "Ecualizador", lambda: self.toggle_panel(self.equalizer)))
        bar.addWidget(self.button("settings", "Ajustes", lambda: self.toggle_panel(self.preferences)))
        bar.addWidget(volume)

        layout = QVBoxLayout(self)
        layout.addLayout(top, 1)
        seek_bar = QHBoxLayout()
        seek_bar.addWidget(self.progress, 1)
        seek_bar.addWidget(self.time)
        layout.addLayout(seek_bar)
        layout.addLayout(bar)

    def row(self, song):
        return QTreeWidgetItem([song["title"], song["artist"], clock(song["length"])])

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Carpeta de música")
        if folder:
            self.load_folder(folder)

    def load_folder(self, folder):
        files = sorted(p for p in Path(folder).rglob("*")
                       if p.suffix.lower() in FORMATS and p.is_file())
        self.songs = [read_song(p) for p in files]
        self.position = -1
        if self.current:
            paths = [s["path"] for s in self.songs]
            if self.current["path"] in paths:
                self.position = paths.index(self.current["path"])
        self.list_view.clear()
        self.list_view.addTopLevelItems([self.row(s) for s in self.songs])
        if not self.current:
            self.artist.setText("Doble clic en una canción" if self.songs
                                else "Abre una carpeta para empezar")
        self.settings.setValue("folder", folder)

    def menu(self, point):
        item = self.list_view.itemAt(point)
        if item:
            menu = QMenu(self)
            add = menu.addAction("Añadir a la cola")
            if menu.exec(self.list_view.viewport().mapToGlobal(point)) == add:
                self.enqueue(self.list_view.indexOfTopLevelItem(item))

    def enqueue(self, index):
        self.queue.append(self.songs[index])
        self.show_queue()

    def show_queue(self):
        self.queue_view.clear()
        self.queue_view.addTopLevelItems([self.row(s) for s in self.queue])

    def start(self, song):
        self.current, self.armed = song, False
        self.player.play(song["path"])
        self.player.pause = False
        self.visualizer.load(song["path"])
        self.title.setText(wrappable(song["title"]))
        self.artist.setText(wrappable(song["artist"] or "Artista desconocido"))
        self.play_button.setIcon(icon("pause", "#17121f"))
        pixmap = QPixmap()
        data = read_cover(song["path"])
        if self.mpris:
            self.mpris.new_song(song, data)
        if data:
            pixmap.loadFromData(data)
        self.artwork = pixmap
        self.show_cover()
        self.update_accent()

    def update_accent(self):
        fixed = self.preferences.color()
        use_cover = self.preferences.enabled("cover_color")
        self.set_accent(accent_from(self.artwork, fixed) if use_cover else fixed)

    def apply_preferences(self):
        wanted = self.preferences.enabled
        self.visualizer.setVisible(wanted("visualizer"))
        for tree in (self.list_view, self.queue_view):
            tree.setColumnHidden(1, not wanted("artist"))
            tree.setColumnHidden(2, not wanted("time"))
        self.update_accent()

    def set_accent(self, color):
        """Aplica el color de acento a toda la ventana."""
        self.accent = color
        height = 24 if self.preferences.enabled("compact") else 34
        self.setStyleSheet(style(color) + f"QDialog {{ border: 1px solid {color}; }}"
                           + f"QTreeWidget::item {{ height: {height}px; }}"
                           f"QCheckBox::indicator:checked {{ background: {color}; }}"
                           "QCheckBox::indicator { width: 16px; height: 16px; border-radius: 4px;"
                           " border: 1px solid #c3b8d4; }")
        self.visualizer.color = QColor(color)
        self.visualizer.update()
        self.show_mode()

    def show_cover(self):
        if self.artwork.isNull():
            self.cover.setText("Sin carátula")
        else:
            self.cover.setPixmap(self.artwork.scaled(
                self.cover.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        """En ventanas angostas la carátula cede espacio a la lista."""
        super().resizeEvent(event)
        side = 260 if self.width() >= 850 else 160
        if side != self.cover.width():
            self.cover.setFixedSize(side, side)
            self.title.setMaximumWidth(side)
            self.artist.setMaximumWidth(side)
            self.show_cover()

    def play_at(self, index):
        if 0 <= index < len(self.songs):
            self.position = index
            self.list_view.setCurrentItem(self.list_view.topLevelItem(index))
            self.start(self.songs[index])

    def play_queued(self, index):
        if 0 <= index < len(self.queue):
            song = self.queue.pop(index)
            if self.mode == "queue":
                self.queue.append(song)
            self.show_queue()
            self.start(song)

    def next(self):
        """Pasa a la siguiente. La cola tiene prioridad sobre la lista."""
        if self.queue:
            self.play_queued(0)
        elif self.position + 1 < len(self.songs):
            self.play_at(self.position + 1)
        elif self.mode == "list":
            self.play_at(0)

    def previous(self):
        if self.songs:
            self.play_at(max(self.position - 1, 0))

    def finished(self):
        if self.mode == "one" and self.current:
            self.start(self.current)
        else:
            self.next()

    def toggle(self):
        if not self.current:
            if self.queue:
                self.play_queued(0)
            else:
                self.play_at(max(self.list_view.indexOfTopLevelItem(
                    self.list_view.currentItem()), 0))
            return
        if self.player.eof_reached:
            self.start(self.current)
            return
        self.player.pause = not self.player.pause
        self.play_button.setIcon(icon("play" if self.player.pause else "pause", "#17121f"))

    def stop(self):
        self.player.pause = True
        self.player.seek(0, "absolute")
        self.play_button.setIcon(icon("play", "#17121f"))

    def cycle_mode(self):
        self.set_mode(MODES[(MODES.index(self.mode) + 1) % len(MODES)])

    def set_mode(self, mode):
        self.mode = mode
        self.settings.setValue("mode", self.mode)
        self.show_mode()

    def show_mode(self):
        self.repeat_button.setIcon(icon(self.mode, "#c3b8d4" if self.mode == "off" else self.accent))
        self.repeat_button.setToolTip(MODE_NAMES[self.mode])
        self.repeat_button.setAccessibleName(MODE_NAMES[self.mode])

    def set_volume(self, value):
        self.player.volume = value
        self.settings.setValue("volume", value)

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

    def seek(self):
        if self.current and self.player.duration:
            self.player.seek(self.progress.value() / 1000 * self.player.duration, "absolute")

    def animate(self):
        playing = self.current and not self.player.pause and not self.player.eof_reached
        self.visualizer.advance(self.player.time_pos if playing else None)

    def tick(self):
        if self.mpris:
            GLib.MainContext.default().iteration(False)  # atiende a la barra
            self.mpris.update()
        if not self.current:
            return
        at, total = self.player.time_pos, self.player.duration
        self.time.setText(clock(at))
        if at is not None and total and not self.progress.isSliderDown():
            self.progress.setValue(int(at / total * 1000))
        ended = self.player.eof_reached
        if ended is False:
            self.armed = True
        elif ended and self.armed:
            self.armed = False
            self.play_button.setIcon(icon("play", "#17121f"))
            self.finished()

    def closeEvent(self, event):
        self.timer.stop()
        self.frames.stop()
        self.visualizer.stop()
        if self.mpris:
            self.mpris.close()
            self.mpris = None
        self.player.terminate()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("nochebeat")
    app.setDesktopFileName("nochebeat")  # une la ventana con su acceso directo
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("nochebeat.svg"))))
    app.setStyleSheet(STYLE)
    locale.setlocale(locale.LC_NUMERIC, "C")  # mpv lo exige después de iniciar Qt
    window = Window()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
