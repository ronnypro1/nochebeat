"""Prueba rápida de un paquete (AppImage, Flatpak o .exe de Windows).

Abre la ventana sin pantalla en español y en inglés, y revisa mpv y ffmpeg.
Devuelve 0 si todo está bien. Si se da un archivo, también escribe ahí lo que
pasa (el .exe de Windows no tiene consola donde imprimir).
"""
import os
import subprocess
import sys
import tempfile
import traceback


def run(log_path=None):
    def say(text):
        print(text)
        if log_path:
            with open(log_path, "a", encoding="utf-8") as handle:
                handle.write(text + "\n")

    home = tempfile.mkdtemp()
    os.environ.update(HOME=home, XDG_CONFIG_HOME=home + "/c", XDG_DATA_HOME=home + "/d",
                      XDG_CACHE_HOME=home + "/k", QT_QPA_PLATFORM="offscreen")
    try:
        from PySide6.QtWidgets import QApplication
        app = QApplication([])
        import PySide6.QtSvg  # noqa: F401  (los iconos son SVG)
        import mutagen  # noqa: F401
        import numpy  # noqa: F401

        from nochebeat import __version__, i18n
        from nochebeat.core.player import AudioPlayer
        from nochebeat.core.runtime import ffmpeg_program

        say(f"NocheBeat {__version__}")
        player = AudioPlayer()
        say("libmpv: " + os.environ.get("NOCHEBEAT_LIBMPV", "del sistema o del paquete"))
        player.close()

        done = subprocess.run([ffmpeg_program(), "-version"], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL)
        if done.returncode != 0:
            raise RuntimeError("ffmpeg no responde")
        say(done.stdout.splitlines()[0])

        import nochebeat.ui.window as window

        for language in ("es", "en"):
            i18n.set_language(language)
            win = window.Window()
            win.show()
            for page in ("songs", "settings", "equalizer", "lyrics"):
                win.show_page(page)
                app.processEvents()
            win.close()
        say("Listo: la ventana abre en es y en en.")
        return 0
    except Exception:  # cualquier fallo debe quedar escrito
        say("FALLÓ:\n" + traceback.format_exc())
        return 1
