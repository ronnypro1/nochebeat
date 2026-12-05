"""Conexiones con el sistema. Son opcionales: la app funciona sin ellas."""
import sys


def create_mpris(window, cover_dir):
    """Control desde la barra del sistema; None si no está disponible."""
    try:
        from gi.repository import GLib

        from nochebeat.integrations.mpris import Mpris
    except ImportError:
        return None
    try:
        return Mpris(window, cover_dir)
    except GLib.Error as error:
        print(f"Sin MPRIS: {error}", file=sys.stderr)
        return None
