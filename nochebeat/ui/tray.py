"""Icono en la bandeja del sistema: controla la música sin abrir la ventana."""
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from nochebeat.i18n import tr


class Tray(QSystemTrayIcon):
    def __init__(self, icon, window):
        super().__init__(icon, window)
        self.window = window
        self.menu = QMenu()
        self.song = QAction("NocheBeat")
        self.song.setEnabled(False)
        self.menu.addAction(self.song)
        self.menu.addSeparator()
        self.toggle = self.menu.addAction(tr("Reproducir"))
        self.toggle.triggered.connect(lambda _=False: window.toggle())
        self.menu.addAction(tr("Anterior")).triggered.connect(lambda _=False: window.previous())
        self.menu.addAction(tr("Siguiente")).triggered.connect(lambda _=False: window.next())
        self.menu.addSeparator()
        self.menu.addAction(tr("Mostrar NocheBeat")).triggered.connect(
            lambda _=False: window.bring_up())
        self.menu.addAction(tr("Salir")).triggered.connect(lambda _=False: window.quit_app())
        self.setContextMenu(self.menu)
        self.activated.connect(self.clicked)
        self.shown = None

    def clicked(self, reason):
        if reason == QSystemTrayIcon.Trigger:  # clic normal: muestra u oculta la ventana
            if self.window.isVisible() and not self.window.isMinimized():
                self.window.hide()
            else:
                self.window.bring_up()

    def show_state(self, title, playing):
        """Pone el título de lo que suena y el texto del botón de pausa."""
        state = (title, playing)
        if state == self.shown:
            return
        self.shown = state
        text = title or "NocheBeat"
        self.song.setText(text if len(text) < 60 else text[:57] + "…")
        self.setToolTip(text)
        self.toggle.setText(tr("Pausar") if playing else tr("Reproducir"))
