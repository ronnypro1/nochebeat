"""Página de ajustes y sus valores guardados."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QDialog, QGridLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)

from nochebeat.config import ACCENT
from nochebeat.core import updates
from nochebeat.i18n import N_, language, resolve, tr
from nochebeat.ui.confirm import ConfirmDialog
from nochebeat.ui.popups import RoundCombo
from nochebeat.ui.theme import P
from nochebeat.ui.updater import can_restart, restart

SWATCHES = {
    N_("Magenta"): ACCENT, N_("Rosa"): "#ff3d8b", N_("Rojo"): "#ff4d5e", N_("Naranja"): "#ff8a3d",
    N_("Ámbar"): "#ffc86b", N_("Amarillo"): "#ffe94d", N_("Lima"): "#b8ff3d",
    N_("Verde"): "#7ee2ac", N_("Turquesa"): "#2ef2d0", N_("Cian"): "#4cc9e8", N_("Azul"): "#5b8cff",
    N_("Índigo"): "#8174ff", N_("Violeta"): "#b06bff", N_("Hielo"): "#dbe9ff",
}
COLUMNS = 7  # círculos por fila
SWITCHES = {
    "cover_color": (N_("Color según la carátula"), True),
    "background": (N_("Fondo con la carátula"), True),
    "visualizer": (N_("Mostrar visualizador"), True),
    "artist": (N_("Mostrar columna Artista"), True),
    "time": (N_("Mostrar columna Tiempo"), True),
    "compact": (N_("Lista compacta"), False),
    "online_lyrics": (N_("Buscar letras en internet"), False),
    "radio_google_logos": (N_("Buscar logos de radio en Google"), True),
    "check_updates": (N_("Avisar de versiones nuevas"), True),
    "tray_icon": (N_("Icono en la bandeja del sistema"), False),
    "close_to_tray": (N_("Al cerrar la ventana, seguir sonando en la bandeja"), False),
}
NOTES = {
    "online_lyrics": N_("Para las canciones sin letra. Envía el título y el artista a lrclib.net."),
    "tray_icon": N_("Para pausar o cambiar de canción sin abrir la ventana. "
                    "Algunos escritorios (como GNOME) necesitan una extensión para mostrarlo."),
    "close_to_tray": N_("Necesita el icono de la bandeja. Para cerrar del todo, usa Salir en su menú."),
    "radio_google_logos": N_("Para las emisoras sin logo. Pide a Google el ícono del sitio web "
                             "de la emisora; Google ve la dirección de ese sitio."),
}
SHAPES = [(N_("Barras finas"), "bars"), (N_("Bloques"), "blocks"), (N_("Espejo"), "mirror")]
VISUAL_COLORS = [(N_("Degradado"), "gradient"), (N_("Mi color"), "solid"), (N_("Arcoíris"), "rainbow"),
                 (N_("Por altura"), "height")]
BACKGROUNDS = [(N_("Neón (oscuro)"), "neon"), (N_("Negro"), "black"), (N_("Claro"), "light")]
CHOICES = {  # clave guardada -> (título, opciones)
    "visual_shape": (N_("Forma del visualizador"), SHAPES),
    "visual_color": (N_("Color del visualizador"), VISUAL_COLORS),
    "background_mode": (N_("Tema"), BACKGROUNDS),
}
SLEEP_CHOICES = [(N_("Apagado"), 0), (N_("15 minutos"), 15), (N_("30 minutos"), 30), (N_("45 minutos"), 45),
                 (N_("1 hora"), 60), (N_("1 hora y media"), 90), (N_("2 horas"), 120)]


class Preferences(QWidget):
    changed = Signal()
    sleep = Signal(int)  # minutos hasta pausar; 0 es apagado
    check_now = Signal()  # botón «Buscar actualizaciones»

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        layout = QVBoxLayout(self)
        heading = QLabel(tr("Ajustes"))
        heading.setObjectName("heading")
        layout.addWidget(heading)
        layout.addWidget(QLabel(tr("Idioma / Language")))
        self.language_box = RoundCombo()
        for name, value in ((tr("Automático"), "auto"), (tr("Español"), "es"),
                            (tr("English"), "en")):
            self.language_box.addItem(name, value)
        saved_language = str(settings.value("language", "auto"))
        self.language_box.setCurrentIndex(max(self.language_box.findData(saved_language), 0))
        self.language_box.currentIndexChanged.connect(lambda _=0: self.change_language())
        layout.addWidget(self.language_box, 0, Qt.AlignLeft)
        self.boxes = {}
        for key, (text, default) in SWITCHES.items():
            box = QCheckBox(tr(text))
            box.setChecked(settings.value(key, default, type=bool))
            box.toggled.connect(lambda on, k=key: self.save(k, on))
            layout.addWidget(box)
            self.boxes[key] = box
            if key in NOTES:
                note = QLabel(tr(NOTES[key]))
                note.setObjectName("muted")
                note.setWordWrap(True)
                layout.addWidget(note)
        self.combos = {}
        for key, (text, options) in CHOICES.items():
            layout.addWidget(QLabel(tr(text)))
            combo = RoundCombo()
            for name, value in options:
                combo.addItem(tr(name), value)
            saved = str(settings.value(key, options[0][1]))
            combo.setCurrentIndex(max(combo.findData(saved), 0))
            combo.currentIndexChanged.connect(
                lambda _=0, k=key, c=combo: self.save(k, c.currentData()))
            layout.addWidget(combo, 0, Qt.AlignLeft)
            self.combos[key] = combo
        layout.addWidget(QLabel(tr("Color fijo")))
        grid = QGridLayout()
        grid.setSpacing(8)
        self.dots = {}
        for i, (name, color) in enumerate(SWATCHES.items()):
            self.dots[name] = self.dot(name, color)
            grid.addWidget(self.dots[name], i // COLUMNS, i % COLUMNS)
        grid.setColumnStretch(COLUMNS, 1)  # los círculos quedan juntos
        layout.addLayout(grid)
        other = QPushButton(tr("Otro color…"))
        other.setAutoDefault(False)
        other.clicked.connect(lambda _=False: self.custom())
        layout.addWidget(other, 0, Qt.AlignLeft)
        self.mark_color()
        self.check_button = QPushButton(tr("Buscar actualizaciones"))
        self.check_button.setAutoDefault(False)
        self.check_button.clicked.connect(lambda _=False: self.check_now.emit())
        layout.addWidget(self.check_button, 0, Qt.AlignLeft)
        self.update_note = QLabel("")
        self.update_note.setObjectName("muted")
        self.update_note.setWordWrap(True)
        layout.addWidget(self.update_note)
        layout.addWidget(QLabel(tr("Temporizador para dormir")))
        self.sleep_box = RoundCombo()
        for text, minutes in SLEEP_CHOICES:
            self.sleep_box.addItem(tr(text), minutes)
        self.sleep_box.currentIndexChanged.connect(
            lambda _=0: self.sleep.emit(self.sleep_box.currentData()))
        layout.addWidget(self.sleep_box, 0, Qt.AlignLeft)
        self.sleep_note = QLabel("")
        self.sleep_note.setObjectName("muted")
        layout.addWidget(self.sleep_note)
        hint = QLabel(tr("Atajos: Espacio pausa, ← → cambian de canción, Ctrl+F busca, "
                         "Ctrl+D marca favorita."))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        about = QLabel(f"NocheBeat {updates.version_label()}")
        about.setObjectName("muted")
        layout.addWidget(about)
        layout.addStretch()

    def dot(self, name, color):
        button = QPushButton()
        button.setFixedSize(32, 32)
        button.setCursor(Qt.PointingHandCursor)
        button.setToolTip(tr(name))
        button.setAccessibleName(tr("Color {name}", name=tr(name)))
        button.clicked.connect(lambda _=False, c=color: self.pick(c))
        return button

    def mark_color(self):
        """El color fijo elegido se ve con un borde blanco."""
        chosen = self.color().lower()
        for name, button in self.dots.items():
            color = SWATCHES[name]
            border = P.text if color.lower() == chosen else "transparent"
            button.setStyleSheet(
                f"QPushButton {{ background: {color}; border: 3px solid {border};"
                f" border-radius: 16px; padding: 0; }}"
                f"QPushButton:hover {{ border-color: {P.text}; }}")

    def show_update_status(self, text):
        self.update_note.setText(text)

    def clear_sleep(self):
        """El temporizador terminó: vuelve a «Apagado» sin avisar de nuevo."""
        self.sleep_box.blockSignals(True)
        self.sleep_box.setCurrentIndex(0)
        self.sleep_box.blockSignals(False)
        self.sleep_note.setText("")

    def show_sleep(self, text):
        if self.sleep_note.text() != text:
            self.sleep_note.setText(text)

    def enabled(self, key):
        return self.boxes[key].isChecked()

    def choice(self, key):
        return self.combos[key].currentData()

    def color(self):
        saved = str(self.settings.value("color", ACCENT))
        return saved if QColor(saved).isValid() else ACCENT

    def save(self, key, value):
        self.settings.setValue(key, value)
        self.changed.emit()

    def pick(self, color):
        """Elegir un color fijo desactiva el color según la carátula."""
        self.settings.setValue("color", color)
        self.mark_color()
        if self.enabled("cover_color"):
            self.boxes["cover_color"].setChecked(False)  # ya emite `changed`
        else:
            self.changed.emit()

    def change_language(self):
        """Guarda el idioma y ofrece reiniciar para usarlo."""
        choice = self.language_box.currentData()
        self.settings.setValue("language", choice)
        if resolve(choice) == language():
            return  # ya se está usando ese idioma
        if not can_restart():  # Flatpak: hay que abrirla a mano
            ConfirmDialog(
                self.window(), tr("Idioma guardado"), "",
                tr("Cierra NocheBeat y ábrela de nuevo para usar el idioma elegido."),
                cancel=False).exec()
            return
        box = ConfirmDialog(
            self.window(), tr("Reiniciar para cambiar el idioma"), "",
            tr("NocheBeat se cerrará y se abrirá de nuevo para usar el idioma elegido."),
            ok=tr("Reiniciar"), cancel_text=tr("Más tarde"))
        if box.exec() == QDialog.Accepted:
            restart()

    def custom(self):
        color = QColorDialog.getColor(QColor(self.color()), self, tr("Color de acento"))
        if color.isValid():
            self.pick(color.name())
