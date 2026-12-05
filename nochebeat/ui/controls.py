"""Barra de progreso, botones de reproducción y volumen."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget

from nochebeat.core.text import clock
from nochebeat.ui.icons import icon, icon_button
from nochebeat.ui.theme import MUTED, ON_ACCENT

MODE_NAMES = {"off": "No repetir", "list": "Repetir lista",
              "queue": "Repetir cola", "one": "Repetir canción"}


class Controls(QWidget):
    previous = Signal()
    toggle = Signal()
    next = Signal()
    repeat = Signal()
    equalizer = Signal()
    settings = Signal()
    seek = Signal(float)         # fracción de 0 a 1
    volume_changed = Signal(int)

    def __init__(self):
        super().__init__()
        self.play_button = icon_button("play", "Reproducir o pausar", self.toggle.emit)
        self.play_button.setObjectName("play")
        self.set_playing(False)
        self.repeat_button = icon_button("list", "", self.repeat.emit)

        self.progress = QSlider(Qt.Horizontal)
        self.progress.setRange(0, 1000)
        self.progress.sliderReleased.connect(
            lambda: self.seek.emit(self.progress.value() / 1000))
        self.time = QLabel("00:00")

        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setFixedWidth(100)
        self.volume.setToolTip("Volumen")
        self.volume.valueChanged.connect(self.volume_changed.emit)

        seek_bar = QHBoxLayout()
        seek_bar.addWidget(self.progress, 1)
        seek_bar.addWidget(self.time)

        bar = QHBoxLayout()
        bar.addWidget(icon_button("prev", "Anterior", self.previous.emit))
        bar.addWidget(self.play_button)
        bar.addWidget(icon_button("next", "Siguiente", self.next.emit))
        bar.addStretch()
        bar.addWidget(self.repeat_button)
        bar.addWidget(icon_button("eq", "Ecualizador", self.equalizer.emit))
        bar.addWidget(icon_button("settings", "Ajustes", self.settings.emit))
        bar.addWidget(self.volume)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(seek_bar)
        layout.addLayout(bar)

    def set_playing(self, playing):
        self.play_button.setIcon(icon("pause" if playing else "play", ON_ACCENT))

    def show_mode(self, mode, accent):
        self.repeat_button.setIcon(icon(mode, MUTED if mode == "off" else accent))
        self.repeat_button.setToolTip(MODE_NAMES[mode])
        self.repeat_button.setAccessibleName(MODE_NAMES[mode])

    def show_progress(self, at, total):
        self.time.setText(clock(at))
        if at is not None and total and not self.progress.isSliderDown():
            self.progress.setValue(int(at / total * 1000))
