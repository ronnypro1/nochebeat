"""Ecualizador de tres bandas aplicado con los filtros de mpv."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSlider

BANDS = ["Graves", "Medios", "Agudos"]
PRESETS = {"Plano": [0, 0, 0], "Más graves": [7, 0, 1], "Voces": [-2, 5, 2]}


def mpv_filter(gains):
    """Cadena para la opción `af` de mpv; vacía si no hay nada que cambiar."""
    low, mid, high = gains
    if not any(gains):
        return ""
    # El limitador del final evita que el audio se sature al subir bandas.
    return (f"lavfi=[bass=g={low}:f=100,equalizer=f=1000:t=q:w=0.8:g={mid},"
            f"treble=g={high}:f=6000,alimiter=limit=0.95:level=false]")


class Equalizer(QDialog):
    changed = Signal(list)

    def __init__(self, gains, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Popup)  # se cierra al hacer clic fuera
        self.setAttribute(Qt.WA_NoMouseReplay)
        self.setWindowTitle("Ecualizador")
        self.setMinimumWidth(360)
        grid = QGridLayout(self)
        self.sliders, self.values = [], []
        for row, (name, gain) in enumerate(zip(BANDS, gains)):
            slider = QSlider(Qt.Horizontal)
            slider.setRange(-12, 12)
            slider.setValue(gain)
            slider.setAccessibleName(name)
            value = QLabel()
            value.setMinimumWidth(56)
            slider.valueChanged.connect(self.update_gains)
            grid.addWidget(QLabel(name), row, 0)
            grid.addWidget(slider, row, 1)
            grid.addWidget(value, row, 2)
            self.sliders.append(slider)
            self.values.append(value)
        presets = QHBoxLayout()
        for name, preset in PRESETS.items():
            button = QPushButton(name)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, p=preset: self.apply(p))
            presets.addWidget(button)
        grid.addLayout(presets, len(BANDS), 0, 1, 3)
        close = QPushButton("✕ Cerrar")
        close.setAutoDefault(False)
        close.clicked.connect(lambda _=False: self.close())
        grid.addWidget(close, len(BANDS) + 1, 0, 1, 3)
        self.show_values()

    def gains(self):
        return [slider.value() for slider in self.sliders]

    def show_values(self):
        for slider, label in zip(self.sliders, self.values):
            label.setText(f"{slider.value():+d} dB")

    def update_gains(self):
        self.show_values()
        self.changed.emit(self.gains())

    def apply(self, preset):
        for slider, gain in zip(self.sliders, preset):
            slider.blockSignals(True)
            slider.setValue(gain)
            slider.blockSignals(False)
        self.update_gains()
