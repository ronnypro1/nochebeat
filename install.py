#!/usr/bin/env python3
"""Añade NocheBeat al menú de aplicaciones del usuario (no necesita sudo).

Uso:  python install.py            instala
      python install.py --remove   quita el acceso directo
"""
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
ENTRY = DATA / "applications/nochebeat.desktop"
ICON = DATA / "icons/hicolor/scalable/apps/nochebeat.svg"


def quoted(path):
    """Comillas según la especificación de archivos .desktop."""
    text = str(path)
    for char in ('\\', '"', '`', '$'):
        text = text.replace(char, '\\' + char)
    return '"' + text.replace('\\', '\\\\').replace('%', '%%') + '"'


def main():
    if "--remove" in sys.argv:
        ENTRY.unlink(missing_ok=True)
        ICON.unlink(missing_ok=True)
        print("Acceso directo eliminado.")
        return
    ENTRY.parent.mkdir(parents=True, exist_ok=True)
    ICON.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "nochebeat/assets/nochebeat.svg", ICON)
    ENTRY.write_text(f"""[Desktop Entry]
Type=Application
Name=NocheBeat
Comment=Reproductor de música local
Comment[en]=Local music player
Exec={quoted(sys.executable)} {quoted(HERE / "run.py")}
Icon=nochebeat
Terminal=false
Categories=AudioVideo;Audio;Player;
StartupWMClass=nochebeat
""", encoding="utf-8")
    print(f"Listo: busca NocheBeat en tu menú de aplicaciones.\n{ENTRY}")


if __name__ == "__main__":
    main()
