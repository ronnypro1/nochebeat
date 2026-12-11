"""Aviso de versión nueva y actualización sin salir del programa."""
import sys
import threading

from PySide6.QtCore import QObject, QProcess, QStandardPaths, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QProgressBar,
                               QPushButton)

from nochebeat.config import APP_ID
from nochebeat.core import updates
from nochebeat.i18n import tr


class Updater(QObject):
    checked = Signal(object, str, bool)   # versión nueva o None, error, ¿lo pidió la persona?
    progress = Signal(int)                # 0 a 100; -1 si no se puede medir
    finished = Signal(bool, str)

    def check(self, manual=False):
        def work():
            try:
                self.checked.emit(updates.check(), "", manual)
            except Exception as error:  # sin internet o GitHub no responde
                self.checked.emit(None, str(error) or error.__class__.__name__, manual)
        threading.Thread(target=work, daemon=True).start()

    def apply(self, release):
        cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)

        def work():
            ok, message = updates.apply(release, f"{cache}/{APP_ID}", self.progress.emit)
            self.finished.emit(ok, message)
        threading.Thread(target=work, daemon=True).start()


def can_restart():
    """Dentro de Flatpak no se puede abrir la app de nuevo desde ella misma."""
    return updates.install_kind() != "flatpak"


def restart():
    """Cierra esta ventana y abre la app otra vez, ya actualizada."""
    folder = ""
    kind = updates.install_kind()
    if kind == "appimage":
        program, args = updates.appimage_path(), []
    elif kind == "windows" and updates.pending_installer():
        # el instalador cierra y vuelve a abrir NocheBeat cuando termina
        program, args = updates.pending_installer(), list(updates.SETUP_FLAGS)
    elif kind == "deb":
        program, args = "nochebeat", []
    else:
        program, args = sys.executable, ["-m", "nochebeat"]
        folder = str(updates.project_folder())
    QApplication.instance().aboutToQuit.connect(
        lambda: QProcess.startDetached(program, args, folder))
    QApplication.quit()


class UpdateBanner(QFrame):
    """Barra arriba de la ventana: avisa, actualiza y ofrece reiniciar."""
    dismissed = Signal(str)  # versión que se dejó para luego

    def __init__(self, updater):
        super().__init__()
        self.setObjectName("banner")
        self.updater = updater
        self.release = None
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.bar = QProgressBar()
        self.bar.setFixedWidth(160)
        self.bar.setTextVisible(False)
        self.main = QPushButton()
        self.main.setAutoDefault(False)
        self.later = QPushButton(tr("Luego"))
        self.later.setAutoDefault(False)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 10, 8)
        layout.addWidget(self.text, 1)
        layout.addWidget(self.bar)
        layout.addWidget(self.main)
        layout.addWidget(self.later)
        self.later.clicked.connect(self.close_banner)
        updater.progress.connect(self.show_progress)
        updater.finished.connect(self.show_result)
        self.hide()

    def action(self, handler):
        """Un solo botón principal cuyo efecto cambia con cada paso."""
        try:
            self.main.clicked.disconnect()
        except RuntimeError:
            pass
        self.main.clicked.connect(lambda _=False: handler())

    def show_found(self, release):
        self.release = release
        self.bar.hide()
        self.later.show()
        self.later.setEnabled(True)
        self.main.setEnabled(True)
        self.text.setText(tr("Hay una versión nueva: {version} (tienes {current})",
                             version=release["version"], current=updates.version_label()))
        if updates.install_kind() in ("other", "flatpak", "portable"):
            self.main.setText(tr("Cómo actualizar"))
            self.action(lambda: QDesktopServices.openUrl(QUrl(release["page"])))
        else:
            self.main.setText(tr("Actualizar"))
            self.action(self.start)
        self.show()

    def start(self):
        self.main.setEnabled(False)
        self.later.setEnabled(False)
        self.text.setText(tr("Actualizando… no cierres la ventana."))
        self.bar.show()
        self.bar.setRange(0, 0)
        self.updater.apply(self.release)

    def show_progress(self, value):
        if value < 0:
            self.bar.setRange(0, 0)
        else:
            self.bar.setRange(0, 100)
            self.bar.setValue(value)

    def show_result(self, ok, message):
        self.bar.hide()
        self.main.setEnabled(True)
        self.later.setEnabled(True)
        if ok:
            self.text.setText(tr("Listo: versión {version}. Reinicia para usarla.",
                                 version=self.release["version"]))
            self.main.setText(tr("Reiniciar"))
            self.action(restart)
            self.later.setText(tr("Más tarde"))
        else:
            self.text.setText(tr("No se pudo actualizar. {message}", message=message).strip())
            self.main.setText(tr("Ver en GitHub"))
            self.action(lambda: QDesktopServices.openUrl(QUrl(self.release["page"])))
            self.later.setText(tr("Cerrar"))

    def close_banner(self):
        if self.release:
            self.dismissed.emit(self.release["version"])
        self.hide()
        self.later.setText(tr("Luego"))
