"""Dónde viven las piezas externas (libmpv, ffmpeg) cuando la app va empaquetada."""
import os
import sys


def frozen():
    """True dentro del .exe de Windows (PyInstaller)."""
    return bool(getattr(sys, "frozen", False))


def bundle_dir():
    """Carpeta con los archivos que trae el .exe; '' si no va empaquetada."""
    return getattr(sys, "_MEIPASS", "") if frozen() else ""


def ffmpeg_program():
    """El ffmpeg que se debe ejecutar: el de NOCHEBEAT_FFMPEG, el que trae el .exe o el del sistema."""
    chosen = os.environ.get("NOCHEBEAT_FFMPEG")
    if chosen:
        return chosen
    folder = bundle_dir()
    if folder and sys.platform == "win32":
        bundled = os.path.join(folder, "ffmpeg.exe")
        if os.path.isfile(bundled):
            return bundled
    return "ffmpeg"
