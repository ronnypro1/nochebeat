"""Mandar un archivo a la papelera.

Fuera de Flatpak se usa la papelera de Qt. Dentro de Flatpak la app no ve la
papelera real del usuario (tendría una escondida), así que se pide al portal del
sistema, que sí la conoce.
"""
import os

from PySide6.QtCore import QFile

from nochebeat.core.updates import in_flatpak


def _portal_trash(path):
    from PySide6.QtDBus import (QDBusConnection, QDBusInterface, QDBusMessage,
                                QDBusUnixFileDescriptor)
    fd = os.open(path, os.O_RDWR)  # el portal pide poder abrirlo para escribir
    try:
        bus = QDBusConnection.sessionBus()
        portal = QDBusInterface("org.freedesktop.portal.Desktop",
                                "/org/freedesktop/portal/desktop",
                                "org.freedesktop.portal.Trash", bus)
        if not portal.isValid():
            return False
        reply = portal.call("TrashFile", QDBusUnixFileDescriptor(fd))
        values = reply.arguments()
        return reply.type() == QDBusMessage.ReplyMessage and bool(values) and values[0] == 1
    finally:
        os.close(fd)


def move_to_trash(path):
    """True si el archivo quedó en la papelera."""
    if in_flatpak():
        try:
            return _portal_trash(path)
        except Exception:  # sin portal, sin permiso...
            return False
    return QFile.moveToTrash(path)
