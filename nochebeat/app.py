"""Arranque de la aplicación."""
import locale
import os
import sys

from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from nochebeat.config import ACCENT, APP_ID, ICON_FILE
from nochebeat.i18n import set_language
from nochebeat.ui.theme import style
from nochebeat.ui.window import Window


def main():
    if sys.platform == "win32":  # para que la barra de tareas agrupe la ventana con su icono
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "io.github.ronnypro1.NocheBeat")
        except (AttributeError, OSError):
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_ID)
    set_language(str(QSettings(APP_ID, APP_ID).value("language", "auto")))
    app.setDesktopFileName(os.environ.get("FLATPAK_ID", APP_ID))  # une la ventana con su acceso directo
    app.setWindowIcon(QIcon(str(ICON_FILE)))
    app.setStyle("Fusion")  # mismo aspecto en cualquier escritorio
    app.setStyleSheet(style(ACCENT))
    locale.setlocale(locale.LC_NUMERIC, "C")  # mpv lo exige después de iniciar Qt
    window = Window()
    window.show()
    sys.exit(app.exec())
