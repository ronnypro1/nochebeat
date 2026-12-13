"""Página de Radio: buscar emisoras de internet, elegir país y género, favoritas."""
import hashlib
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import QLocale, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QPushButton, QVBoxLayout, QWidget)

from nochebeat.core import radio
from nochebeat.i18n import language, tr
from nochebeat.ui.icons import icon, icon_button
from nochebeat.ui.popups import RoundCombo, RoundMenu

LOGO_SIDE = 44
MAX_LOGO_BYTES = 600_000


def country_name(code):
    """Nombre del país en el idioma de la app."""
    try:
        territory = QLocale.codeToTerritory(code)
        return QLocale(language()).territoryToString(territory) or code
    except Exception:
        return code


def system_country():
    """País del sistema (por ejemplo «EC»), si el directorio lo conoce."""
    parts = QLocale.system().name().split("_")
    code = parts[1].upper() if len(parts) > 1 else ""
    return code if code in radio.COUNTRY_CODES else ""


def download_logo(url):
    """Bytes de una imagen válida, o None."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 NocheBeat"})
        with urllib.request.urlopen(request, timeout=6) as response:
            data = response.read(MAX_LOGO_BYTES + 1)
        if len(data) > MAX_LOGO_BYTES:
            return None
        image = QImage()
        return data if image.loadFromData(data) and not image.isNull() else None
    except Exception:
        return None


class RadioPage(QWidget):
    play = Signal(dict)            # doble clic o Enter sobre una emisora
    favorites_changed = Signal()   # para actualizar el corazón del panel
    loaded = Signal(int, object)   # interno: pedido, lista (None si no hubo conexión)
    logo_ready = Signal(str, bytes)
    copy_title = Signal()          # copiar lo que suena
    record = Signal()              # empezar o parar la grabación
    checked = Signal(str, bool)    # interno: emisora, ¿responde?

    def __init__(self, book, cache_dir, allow_google):
        super().__init__()
        self.book = book
        self.cache = radio.ListCache(Path(cache_dir) / "radio")
        self.logo_dir = Path(cache_dir) / "logos"
        self.allow_google = allow_google  # función: ¿se permite buscar logos en Google?
        self.mode = "top"            # «top» (populares) o «fav» (favoritas)
        self.token = 0
        self.stations = []
        self.logos, self.failed, self.asked = {}, set(), set()
        self.dead = set()  # favoritas que no respondieron (solo esta sesión)
        self.pending_checks = 0
        self.icons = {}  # logo ya escalado de cada emisora, listo para la lista
        self.started = False
        self.pool = ThreadPoolExecutor(max_workers=4)
        self.loaded.connect(self.received)
        self.logo_ready.connect(self.logo_arrived)
        self.checked.connect(self.check_done)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        heading = QLabel(tr("Radio"))
        heading.setObjectName("heading")
        layout.addWidget(heading)

        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Buscar emisora por nombre"))
        self.search.setAccessibleName(tr("Buscar emisora"))
        self.search.setClearButtonEnabled(True)
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.setInterval(450)
        self.delay.timeout.connect(self.request)
        self.search.textChanged.connect(lambda _="": self.delay.start())
        self.search.returnPressed.connect(self.request)
        layout.addWidget(self.search)

        filters = QHBoxLayout()
        self.top_button = self.tab(tr("Populares"), "top")
        self.fav_button = self.tab(tr("Favoritas"), "fav")
        filters.addWidget(self.top_button)
        filters.addWidget(self.fav_button)
        self.country_box = RoundCombo()
        self.country_box.setToolTip(tr("País"))
        self.country_box.setAccessibleName(tr("País"))
        self.fill_countries()
        self.country_box.currentIndexChanged.connect(self.country_changed)
        self.genre_box = RoundCombo()
        self.genre_box.setToolTip(tr("Género"))
        self.genre_box.setAccessibleName(tr("Género"))
        self.genre_box.addItem(tr("Todos"), "")
        for tag, name in radio.GENRES:
            self.genre_box.addItem(tr(name), tag)
        self.genre_box.currentIndexChanged.connect(lambda _=0: self.request())
        filters.addWidget(self.country_box, 1)
        filters.addWidget(self.genre_box, 1)
        self.sort_box = RoundCombo()
        self.sort_box.setToolTip(tr("Ordenar por"))
        self.sort_box.setAccessibleName(tr("Ordenar por"))
        self.sort_box.addItem(tr("Orden original"), "")
        self.sort_box.addItem(tr("A-Z"), "az")
        self.sort_box.currentIndexChanged.connect(lambda _=0: self.refresh())
        filters.addWidget(self.sort_box)
        self.refresh_button = QPushButton(tr("Actualizar"))
        self.refresh_button.setAutoDefault(False)
        self.refresh_button.clicked.connect(lambda _=False: self.request(force=True))
        filters.addWidget(self.refresh_button)
        self.check_button = QPushButton(tr("Revisar favoritas"))
        self.check_button.setAutoDefault(False)
        self.check_button.setToolTip(tr("Prueba cada favorita y marca las que no responden"))
        self.check_button.clicked.connect(lambda _=False: self.check_favorites())
        filters.addWidget(self.check_button)
        layout.addLayout(filters)

        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.list = QListWidget()
        self.list.setIconSize(QSize(LOGO_SIDE, LOGO_SIDE))
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self.show_menu)
        self.list.itemActivated.connect(lambda item: self.play.emit(item.data(Qt.UserRole)))
        self.list.currentRowChanged.connect(lambda _=0: self.update_buttons())
        layout.addWidget(self.list, 1)

        bottom = QHBoxLayout()
        self.heart = icon_button("heart", tr("Añadir a favoritas"), self.toggle_selected,
                                 size=40, kind="flat")
        self.up = icon_button("up", tr("Subir"), lambda: self.move_selected(-1),
                              size=40, kind="flat")
        self.down = icon_button("down", tr("Bajar"), lambda: self.move_selected(1),
                                size=40, kind="flat")
        hint = QLabel(tr("Doble clic para escuchar. Clic derecho para más opciones."))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        self.copy_button = icon_button("copy", tr("Copiar lo que suena"),
                                       self.copy_title.emit, size=40, kind="flat")
        self.record_button = icon_button("record", tr("Grabar lo que suena"),
                                         self.record.emit, size=40, kind="flat")
        self.record_button.setEnabled(False)
        for button in (self.heart, self.up, self.down, self.copy_button, self.record_button):
            bottom.addWidget(button)
        bottom.addWidget(hint, 1)
        layout.addLayout(bottom)
        self.restore_view()

    # Controles

    def restore_view(self):
        """Pone lo último que se eligió: pestaña, género y orden."""
        view = self.book.view
        for box, key in ((self.genre_box, "genre"), (self.sort_box, "sort")):
            box.blockSignals(True)
            box.setCurrentIndex(max(box.findData(view[key]), 0))
            box.blockSignals(False)
        self.genre_box.currentIndexChanged.connect(
            lambda _=0: self.book.set_view("genre", self.genre_box.currentData() or ""))
        self.sort_box.currentIndexChanged.connect(
            lambda _=0: self.book.set_view("sort", self.sort_box.currentData() or ""))
        self.set_mode(view["mode"] if view["mode"] in ("top", "fav") else "top", load=False)

    def tab(self, text, mode):
        button = QPushButton(text)
        button.setCheckable(True)
        button.setAutoDefault(False)
        button.clicked.connect(lambda _=False: self.set_mode(mode))
        return button

    def fill_countries(self):
        chosen = self.book.country if self.book.country is not None else system_country()
        self.country_box.blockSignals(True)
        self.country_box.clear()
        self.country_box.addItem(tr("Todo el mundo"), "")
        for code, name in sorted(((c, country_name(c)) for c in radio.COUNTRY_CODES),
                                 key=lambda pair: pair[1].lower()):
            self.country_box.addItem(name, code)
        self.country_box.setCurrentIndex(max(self.country_box.findData(chosen), 0))
        self.country_box.blockSignals(False)

    def country_changed(self):
        self.book.set_country(self.country_box.currentData())
        self.request()

    def set_mode(self, mode, load=True):
        self.mode = mode
        self.book.set_view("mode", mode)
        self.check_button.setVisible(mode == "fav")
        self.top_button.setChecked(mode == "top")
        self.fav_button.setChecked(mode == "fav")
        for widget in (self.country_box, self.genre_box, self.refresh_button):
            widget.setVisible(mode == "top")
        self.search.setPlaceholderText(
            tr("Buscar emisora por nombre") if mode == "top" else tr("Buscar en mis favoritas"))
        if load:
            self.request()

    def activate(self):
        """Se llama al abrir la página: la primera vez carga la lista."""
        if not self.started:
            self.started = True
            self.request()

    # Pedir y mostrar emisoras

    def request(self, force=False):
        self.delay.stop()
        self.token += 1
        name = self.search.text().strip()
        if self.mode == "fav":
            wanted = [s for s in self.book.favorites if name.lower() in s["name"].lower()]
            self.show_stations(wanted)
            self.status.setText("" if self.book.favorites else
                                tr("Aún no tienes favoritas. Marca una con el corazón."))
            return
        country, tag = self.country_box.currentData() or "", self.genre_box.currentData() or ""
        key = f"{country}|{tag}" if not name else None
        cached = self.cache.read(key) if key and not force else None
        if cached:
            self.show_stations(cached[0])
            self.status.setText("")
            if cached[1]:
                return  # reciente: no se gasta internet
        else:
            self.show_stations([])
            self.status.setText(tr("Cargando…"))
        token = self.token

        def work():
            found = radio.find(name, country, tag)
            if found is not None and key:
                self.cache.write(key, found)
            self.loaded.emit(token, found)
        threading.Thread(target=work, daemon=True).start()

    def received(self, token, found):
        if token != self.token or self.mode != "top":
            return
        if found is None:
            if not self.stations:
                self.status.setText(tr("No hay conexión con el directorio de emisoras."))
            else:
                self.status.setText(tr("Sin conexión: se muestra lo guardado."))
        else:
            self.show_stations(found)
            self.status.setText("" if found else tr("No se encontró ninguna emisora."))

    def show_stations(self, stations):
        selected = self.selected_station()
        self.stations = stations
        if self.sort_box.currentData() == "az":
            stations = sorted(stations, key=lambda s: s["name"].casefold())
        self.list.clear()
        placeholder = icon("radio")
        for station in stations:
            logo = self.logo_icon(station["id"])
            details = " · ".join(x for x in (station["country"], station["tags"]) if x)
            if self.book.is_favorite(station["id"]):
                details = ("♥ " + details).strip()
            if station["id"] in self.dead:
                details = (details + " · " + tr("no responde")).strip(" ·")
            item = QListWidgetItem(logo or placeholder, f"{station['name']}\n{details}")
            item.setData(Qt.UserRole, station)
            item.setSizeHint(QSize(0, LOGO_SIDE + 14))
            self.list.addItem(item)
            self.ensure_logo(station)
            if selected and selected["id"] == station["id"]:
                self.list.setCurrentItem(item)
        self.update_buttons()

    def logo_icon(self, ident):
        """El logo de la emisora como ícono, si ya lo tenemos; None si no."""
        if ident not in self.icons:
            data = self.logos.get(ident)
            picture = QPixmap()
            if not data or not picture.loadFromData(data):
                return None
            self.icons[ident] = QIcon(picture.scaled(
                LOGO_SIDE, LOGO_SIDE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        return self.icons[ident]

    # Revisar favoritas

    def check_favorites(self):
        if self.pending_checks:
            return
        stations = list(self.book.favorites)
        self.dead.clear()
        self.pending_checks = len(stations)
        if not stations:
            return
        self.status.setText(tr("Revisando {count} favoritas…", count=len(stations)))
        for station in stations:
            self.pool.submit(lambda s=station: self.checked.emit(s["id"], radio.check_stream(s["url"])))

    def check_done(self, ident, ok):
        if not ok:
            self.dead.add(ident)
        self.pending_checks = max(self.pending_checks - 1, 0)
        if not self.pending_checks:
            self.refresh()
            self.status.setText(
                tr("{count} favoritas no responden.", count=len(self.dead)) if self.dead
                else tr("Todas las favoritas responden."))

    def mark_dead(self, ident):
        """Una emisora que no logró conectar tras varios intentos."""
        self.dead.add(ident)
        self.refresh()

    def set_recording(self, path):
        """Muestra si se está grabando (path) o no (None)."""
        on = path is not None
        self.record_button.setIcon(icon("record", "#ff5c6c" if on else None))
        text = tr("Parar la grabación") if on else tr("Grabar lo que suena")
        self.record_button.setToolTip(text)
        self.record_button.setAccessibleName(text)
        if on:
            self.status.setText(tr("Grabando en {path}", path=path))

    def refresh(self):
        """Vuelve a dibujar la lista (por ejemplo, tras cambiar una favorita)."""
        if self.mode == "fav":
            self.request()
        else:
            self.show_stations(self.stations)

    def selected_station(self):
        item = self.list.currentItem()
        return item.data(Qt.UserRole) if item else None

    # Favoritas

    def toggle_selected(self, station=None):
        station = station if isinstance(station, dict) else self.selected_station()
        if station:
            self.book.toggle(station)
            row = self.list.currentRow()
            self.refresh()
            self.list.setCurrentRow(min(row, self.list.count() - 1))
            self.favorites_changed.emit()

    def move_selected(self, step):
        row = self.list.currentRow()
        if (self.mode == "fav" and not self.search.text().strip() and row >= 0
                and not self.sort_box.currentData()):
            self.book.move(row, step)
            self.refresh()
            self.list.setCurrentRow(row + step if 0 <= row + step < self.list.count() else row)

    def update_buttons(self):
        station = self.selected_station()
        on = bool(station) and self.book.is_favorite(station["id"])
        text = tr("Quitar de favoritas") if on else tr("Añadir a favoritas")
        self.heart.setIcon(icon("heart_on" if on else "heart", None))
        self.heart.setToolTip(text)
        self.heart.setAccessibleName(text)
        self.heart.setEnabled(bool(station))
        can_move = (self.mode == "fav" and not self.search.text().strip()
                    and not self.sort_box.currentData())
        self.up.setVisible(can_move)
        self.down.setVisible(can_move)

    def show_menu(self, point):
        item = self.list.itemAt(point)
        if not item:
            return
        station = item.data(Qt.UserRole)
        self.list.setCurrentItem(item)
        menu = RoundMenu(self)
        menu.addAction(tr("Escuchar"), lambda: self.play.emit(station))
        on = self.book.is_favorite(station["id"])
        menu.addAction(tr("Quitar de favoritas") if on else tr("Añadir a favoritas"),
                       lambda: self.toggle_selected(station))
        menu.exec(QCursor.pos())

    # Logos

    def logo_file(self, station):
        return self.logo_dir / hashlib.sha1(station["id"].encode()).hexdigest()[:16]

    def logo_bytes(self, station):
        """El logo ya guardado de una emisora, o None."""
        if station["id"] in self.logos:
            return self.logos[station["id"]]
        try:
            data = self.logo_file(station).read_bytes()
            self.logos[station["id"]] = data
            return data
        except OSError:
            return None

    def ensure_logo(self, station):
        ident = station["id"]
        if ident in self.logos or ident in self.failed or ident in self.asked:
            return
        self.asked.add(ident)
        google = bool(self.allow_google())
        self.pool.submit(self.load_logo, station, google)

    def load_logo(self, station, google):
        file = self.logo_file(station)
        data = None
        try:
            data = file.read_bytes()
        except OSError:
            for url in radio.logo_candidates(station, google):
                data = download_logo(url)
                if data:
                    try:
                        file.parent.mkdir(parents=True, exist_ok=True)
                        file.write_bytes(data)
                    except OSError:
                        pass
                    break
        self.logo_ready.emit(station["id"], data or b"")

    def logo_arrived(self, ident, data):
        self.asked.discard(ident)
        if not data:
            self.failed.add(ident)
            return
        self.logos[ident] = data
        self.icons.pop(ident, None)
        logo = self.logo_icon(ident)
        if not logo:
            return
        for row in range(self.list.count()):
            item = self.list.item(row)
            if item.data(Qt.UserRole)["id"] == ident:
                item.setIcon(logo)
