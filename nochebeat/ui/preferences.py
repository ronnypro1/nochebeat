"""Página de ajustes y sus valores guardados."""
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QGridLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from nochebeat.config import ACCENT

SWATCHES = {"Magenta": ACCENT, "Violeta": "#b06bff", "Cian": "#4cc9e8", "Verde": "#7ee2ac", "Ámbar": "#ffc86b"}
SWITCHES = {
    "cover_color": ("Color según la carátula", True),
    "background": ("Fondo con la carátula", True),
    "visualizer": ("Mostrar visualizador", True),
    "artist": ("Mostrar columna Artista", True),
    "time": ("Mostrar columna Tiempo", True),
    "compact": ("Lista compacta", False),
}


class Preferences(QWidget):
    changed = Signal()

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
        layout.addWidget(QLabel("Color fijo"))
        grid = QGridLayout()
        choices = [(name, lambda c=color: self.pick(c)) for name, color in SWATCHES.items()]
        for i, (name, action) in enumerate(choices + [("Otro…", self.custom)]):
            grid.addWidget(self.swatch(name, action), i // 3, i % 3)
        layout.addLayout(grid)
        hint = QLabel("Atajos: Espacio pausa, ← → cambian de canción, Ctrl+F busca.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addStretch()

    def swatch(self, text, action):
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(lambda _=False: action())
        return button

    def enabled(self, key):
        return self.boxes[key].isChecked()

    def color(self):
        saved = str(self.settings.value("color", ACCENT))
        return saved if QColor(saved).isValid() else ACCENT

    def save(self, key, value):
        self.settings.setValue(key, value)
        self.changed.emit()

    def pick(self, color):
        """Elegir un color fijo desactiva el color según la carátula."""
        self.settings.setValue("color", color)
        if self.enabled("cover_color"):
            self.boxes["cover_color"].setChecked(False)  # ya emite `changed`
        else:
            self.changed.emit()

    def custom(self):
        color = QColorDialog.getColor(QColor(self.color()), self, "Color de acento")
        if color.isValid():
            self.pick(color.name())
