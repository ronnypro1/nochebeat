"""Página del ecualizador."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QSlider, QWidget

from nochebeat.core.audio_filter import BANDS, PRESETS
from nochebeat.i18n import tr


class Equalizer(QWidget):
    changed = Signal(list)

    def __init__(self, gains, parent=None):
        super().__init__(parent)
        grid = QGridLayout(self)
        self.sliders, self.values = [], []
        for row, (name, gain) in enumerate(zip(BANDS, gains), start=1):
            slider = QSlider(Qt.Horizontal)
            slider.setRange(-12, 12)
            slider.setValue(gain)
            slider.setAccessibleName(tr(name))
            value = QLabel()
            value.setMinimumWidth(56)
            slider.valueChanged.connect(self.update_gains)
            grid.addWidget(QLabel(tr(name)), row, 0)
            grid.addWidget(slider, row, 1)
            grid.addWidget(value, row, 2)
            self.sliders.append(slider)
            self.values.append(value)
        presets = QHBoxLayout()
        for name, preset in PRESETS.items():
            button = QPushButton(tr(name))
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, p=preset: self.apply(p))
            presets.addWidget(button)
        grid.addLayout(presets, len(BANDS) + 1, 0, 1, 3)
        heading = QLabel(tr("Ecualizador"))
        heading.setObjectName("heading")
        grid.addWidget(heading, 0, 0, 1, 3)
        grid.setRowStretch(len(BANDS) + 2, 1)
        grid.setVerticalSpacing(18)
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
