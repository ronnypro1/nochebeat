"""Página de ajustes y sus valores guardados."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QGridLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from nochebeat.config import ACCENT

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
            border = "white" if color.lower() == chosen else "transparent"
            button.setStyleSheet(
                f"QPushButton {{ background: {color}; border: 3px solid {border};"
                f" border-radius: 16px; padding: 0; }}"
                f"QPushButton:hover {{ border-color: white; }}")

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
        self.mark_color()
        if self.enabled("cover_color"):
            self.boxes["cover_color"].setChecked(False)  # ya emite `changed`
        else:
            self.changed.emit()

    def custom(self):
        color = QColorDialog.getColor(QColor(self.color()), self, "Color de acento")
        if color.isValid():
            self.pick(color.name())
