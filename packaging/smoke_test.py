"""Prueba rápida de un AppImage o Flatpak: abre la ventana sin pantalla y revisa mpv y ffmpeg.

Uso (AppImage):  NocheBeat-x86_64.AppImage --appimage-extract-and-run --python packaging/smoke_test.py
Uso (Flatpak):   flatpak run --command=python3 io.github.ronnypro1.NocheBeat packaging/smoke_test.py
"""
import os
import subprocess
import sys
import tempfile

home = tempfile.mkdtemp()
os.environ.update(HOME=home, XDG_CONFIG_HOME=home + "/c", XDG_DATA_HOME=home + "/d",
                  XDG_CACHE_HOME=home + "/k", QT_QPA_PLATFORM="offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])
import PySide6.QtSvg  # noqa: E402,F401  (los iconos son SVG)
import mutagen  # noqa: E402,F401
import numpy  # noqa: E402,F401

from nochebeat import i18n  # noqa: E402
from nochebeat.core.player import AudioPlayer  # noqa: E402

player = AudioPlayer()
print("libmpv:", os.environ.get("NOCHEBEAT_LIBMPV", "del sistema"))
player.close()

done = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
assert done.returncode == 0, "ffmpeg no responde"
print(done.stdout.splitlines()[0])

import nochebeat.ui.window as window  # noqa: E402

for language in ("es", "en"):
    i18n.set_language(language)
    win = window.Window()
    win.show()
    for page in ("songs", "settings", "equalizer", "lyrics"):
        win.show_page(page)
        app.processEvents()
    win.close()
print("Listo: la ventana abre en es y en en.")
sys.exit(0)
