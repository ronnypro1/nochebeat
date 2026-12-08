"""Página de ajustes y sus valores guardados."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QGridLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)

from nochebeat.config import ACCENT
from nochebeat.ui.popups import RoundCombo
from nochebeat.ui.theme import P

SWATCHES = {
    "Magenta": ACCENT, "Rosa": "#ff3d8b", "Rojo": "#ff4d5e", "Naranja": "#ff8a3d",
    "Ámbar": "#ffc86b", "Amarillo": "#ffe94d", "Lima": "#b8ff3d",
    "Verde": "#7ee2ac", "Turquesa": "#2ef2d0", "Cian": "#4cc9e8", "Azul": "#5b8cff",
    "Índigo": "#8174ff", "Violeta": "#b06bff", "Hielo": "#dbe9ff",
}
COLUMNS = 7  # círculos por fila
SWITCHES = {
    "cover_color": ("Color según la carátula", True),
    "background": ("Fondo con la carátula", True),
    "visualizer": ("Mostrar visualizador", True),
    "artist": ("Mostrar columna Artista", True),
    "time": ("Mostrar columna Tiempo", True),
    "compact": ("Lista compacta", False),
    "online_lyrics": ("Buscar letras en internet", False),
    "check_updates": ("Avisar de versiones nuevas", True),
}
SHAPES = [("Barras finas", "bars"), ("Bloques", "blocks"), ("Espejo", "mirror")]
VISUAL_COLORS = [("Degradado", "gradient"), ("Mi color", "solid"), ("Arcoíris", "rainbow"),
                 ("Por altura", "height")]
BACKGROUNDS = [("Neón (oscuro)", "neon"), ("Negro", "black"), ("Claro", "light")]
CHOICES = {  # clave guardada -> (título, opciones)
    "visual_shape": ("Forma del visualizador", SHAPES),
    "visual_color": ("Color del visualizador", VISUAL_COLORS),
    "background_mode": ("Tema", BACKGROUNDS),
}
SLEEP_CHOICES = [("Apagado", 0), ("15 minutos", 15), ("30 minutos", 30), ("45 minutos", 45),
                 ("1 hora", 60), ("1 hora y media", 90), ("2 horas", 120)]


class Preferences(QWidget):
    changed = Signal()
    sleep = Signal(int)  # minutos hasta pausar; 0 es apagado
    check_now = Signal()  # botón «Buscar actualizaciones»

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        layout = QVBoxLayout(self)
        heading = QLabel("Ajustes")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        self.boxes = {}
        for key, (text, default) in SWITCHES.items():
            box = QCheckBox(text)
            box.setChecked(settings.value(key, default, type=bool))
            box.toggled.connect(lambda on, k=key: self.save(k, on))
            layout.addWidget(box)
            self.boxes[key] = box
            if key == "online_lyrics":
                note = QLabel("Para las canciones sin letra. Envía el título y el artista a lrclib.net.")
                note.setObjectName("muted")
                note.setWordWrap(True)
                layout.addWidget(note)
        self.combos = {}
        for key, (text, options) in CHOICES.items():
            layout.addWidget(QLabel(text))
            combo = RoundCombo()
            for name, value in options:
                combo.addItem(name, value)
            saved = str(settings.value(key, options[0][1]))
            combo.setCurrentIndex(max(combo.findData(saved), 0))
            combo.currentIndexChanged.connect(
                lambda _=0, k=key, c=combo: self.save(k, c.currentData()))
            layout.addWidget(combo, 0, Qt.AlignLeft)
            self.combos[key] = combo
        layout.addWidget(QLabel("Color fijo"))
        grid = QGridLayout()
        grid.setSpacing(8)
        self.dots = {}
        for i, (name, color) in enumerate(SWATCHES.items()):
            self.dots[name] = self.dot(name, color)
            grid.addWidget(self.dots[name], i // COLUMNS, i % COLUMNS)
        grid.setColumnStretch(COLUMNS, 1)  # los círculos quedan juntos
        layout.addLayout(grid)
        other = QPushButton("Otro color…")
        other.setAutoDefault(False)
        other.clicked.connect(lambda _=False: self.custom())
        layout.addWidget(other, 0, Qt.AlignLeft)
        self.mark_color()
        self.check_button = QPushButton("Buscar actualizaciones")
        self.check_button.setAutoDefault(False)
        self.check_button.clicked.connect(lambda _=False: self.check_now.emit())
        layout.addWidget(self.check_button, 0, Qt.AlignLeft)
        self.update_note = QLabel("")
        self.update_note.setObjectName("muted")
        self.update_note.setWordWrap(True)
        layout.addWidget(self.update_note)
        layout.addWidget(QLabel("Temporizador para dormir"))
        self.sleep_box = RoundCombo()
        for text, minutes in SLEEP_CHOICES:
            self.sleep_box.addItem(text, minutes)
        self.sleep_box.currentIndexChanged.connect(
            lambda _=0: self.sleep.emit(self.sleep_box.currentData()))
        layout.addWidget(self.sleep_box, 0, Qt.AlignLeft)
        self.sleep_note = QLabel("")
        self.sleep_note.setObjectName("muted")
        layout.addWidget(self.sleep_note)
        hint = QLabel("Atajos: Espacio pausa, ← → cambian de canción, Ctrl+F busca, "
                      "Ctrl+D marca favorita.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addStretch()

    def dot(self, name, color):
        button = QPushButton()
        button.setFixedSize(32, 32)
        button.setCursor(Qt.PointingHandCursor)
        button.setToolTip(name)
        button.setAccessibleName(f"Color {name}")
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

    def custom(self):
        color = QColorDialog.getColor(QColor(self.color()), self, "Color de acento")
        if color.isValid():
            self.pick(color.name())
