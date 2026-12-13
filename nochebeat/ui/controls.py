"""Pie de la ventana: forma de onda, botones de reproducción y volumen."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QSlider, QVBoxLayout

from nochebeat.core.text import clock
from nochebeat.i18n import N_, tr
from nochebeat.ui.icons import icon, icon_button
from nochebeat.ui.theme import ON_ACCENT, P, glow
from nochebeat.ui.waveform import Waveform

MODE_NAMES = {"off": N_("No repetir"), "list": N_("Repetir lista"),
              "queue": N_("Repetir cola"), "one": N_("Repetir canción")}


class Controls(QFrame):
    previous = Signal()
    toggle = Signal()
    next = Signal()
    repeat = Signal()
    shuffle = Signal()
    seek = Signal(float)
    volume_changed = Signal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName("footer")
        self.shuffle_button = icon_button("shuffle", "", self.shuffle.emit, kind="flat")
        self.repeat_button = icon_button("list", "", self.repeat.emit, kind="flat")
        self.play_button = icon_button("play", tr("Reproducir o pausar (Espacio)"),
                                       self.toggle.emit, size=68, kind="play", icon_size=32)
        self.set_playing(False)

        self.waveform = Waveform()
        self.waveform.seek.connect(self.seek.emit)
        self.elapsed, self.total = QLabel("00:00"), QLabel("00:00")

        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setMaximumWidth(110)
        self.volume.setToolTip(tr("Volumen"))
        self.volume.setAccessibleName(tr("Volumen"))
        self.volume.valueChanged.connect(self.volume_changed.emit)

        seek_bar = QHBoxLayout()
        seek_bar.addWidget(self.elapsed)
        seek_bar.addWidget(self.waveform, 1)
        seek_bar.addWidget(self.total)

        buttons = QHBoxLayout()
        buttons.setSpacing(14)
        buttons.addWidget(self.shuffle_button)
        buttons.addWidget(icon_button("prev", tr("Anterior (←)"), self.previous.emit, size=52))
        buttons.addWidget(self.play_button)
        buttons.addWidget(icon_button("next", tr("Siguiente (→)"), self.next.emit, size=52))
        buttons.addWidget(self.repeat_button)

        # Tres columnas iguales a los lados: los botones quedan centrados.
        row = QGridLayout()
        row.addLayout(buttons, 0, 1, Qt.AlignCenter)
        row.addWidget(self.volume, 0, 2, Qt.AlignRight)
        row.setColumnStretch(0, 1)
        row.setColumnStretch(2, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 10, 20, 12)
        layout.addLayout(seek_bar)
        layout.addLayout(row)

    def set_playing(self, playing):
        self.playing = playing
        self.play_button.setIcon(icon("pause" if playing else "play", ON_ACCENT))

    def set_color(self, color):
        self.waveform.set_color(color)
        self.set_playing(getattr(self, "playing", False))
        glow(self.play_button, color, 36)

    def show_mode(self, mode, accent):
        self.repeat_button.setIcon(icon(mode, P.muted if mode == "off" else accent))
        self.repeat_button.setToolTip(tr(MODE_NAMES[mode]))
        self.repeat_button.setAccessibleName(tr(MODE_NAMES[mode]))

    def show_shuffle(self, on, accent):
        text = tr("Aleatorio activado") if on else tr("Aleatorio desactivado")
        self.shuffle_button.setIcon(icon("shuffle", accent if on else P.muted))
        self.shuffle_button.setToolTip(text)
        self.shuffle_button.setAccessibleName(text)

    def show_live(self, on):
        """Con una emisora no hay duración: se muestra «EN VIVO» y no se puede mover."""
        self.waveform.setEnabled(not on)
        if on:
            self.elapsed.setText(tr("EN VIVO"))
            self.total.setText("")
            self.waveform.set_samples([])
            self.waveform.set_fraction(1)

    def show_progress(self, at, total):
        self.elapsed.setText(clock(at))
        self.total.setText(clock(total))
        if at is not None and total:
            self.waveform.set_fraction(at / total)
