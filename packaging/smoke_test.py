"""Prueba rápida de un AppImage o Flatpak: abre la ventana sin pantalla y revisa mpv y ffmpeg.

Uso (AppImage):  NocheBeat-x86_64.AppImage --appimage-extract-and-run --python packaging/smoke_test.py
Uso (Flatpak):   flatpak run --command=python3 io.github.ronnypro1.NocheBeat packaging/smoke_test.py
En Windows se prueba con:  NocheBeat.exe --selftest registro.txt
"""
import sys

from nochebeat.selftest import run

sys.exit(run())
