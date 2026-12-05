"""Ventana de ajustes y sus valores guardados."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QDialog, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout)

from nochebeat.config import ACCENT

SWATCHES = {"Magenta": ACCENT, "Cian": "#4cc9e8", "Verde": "#7ee2ac", "Ámbar": "#ffc86b"}
SWITCHES = {
    "cover_color": ("Color según la carátula", True),
    "visualizer": ("Mostrar visualizador", True),
    "artist": ("Mostrar columna Artista", True),
    "time": ("Mostrar columna Tiempo", True),
    "compact": ("Lista compacta", False),
}


class Preferences(QDialog):
    changed = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Popup)  # se cierra al hacer clic fuera
        self.setAttribute(Qt.WA_NoMouseReplay)
        self.settings = settings
        self.setWindowTitle("Ajustes")
        layout = QVBoxLayout(self)
        self.boxes = {}
        for key, (text, default) in SWITCHES.items():
            box = QCheckBox(text)
            box.setChecked(settings.value(key, default, type=bool))
            box.toggled.connect(lambda on, k=key: self.save(k, on))
            layout.addWidget(box)
            self.boxes[key] = box
        layout.addWidget(QLabel("Color fijo"))
        row = QHBoxLayout()
        for name, color in SWATCHES.items():
            row.addWidget(self.swatch(name, lambda c=color: self.pick(c)))
        row.addWidget(self.swatch("Otro…", self.custom))
        layout.addLayout(row)
        close = self.swatch("✕ Cerrar", self.close)
        layout.addWidget(close)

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
        self.close()
        color = QColorDialog.getColor(QColor(self.color()), self.parentWidget(),
                                      "Color de acento")
        if color.isValid():
            self.pick(color.name())
