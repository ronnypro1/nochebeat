"""Mandar un archivo a la papelera.

Fuera de Flatpak se usa la papelera de Qt. Dentro de Flatpak se prueba primero el
portal del sistema; si lo rechaza, se escribe en la papelera del usuario siguiendo
el estándar de freedesktop (el Flatpak tiene permiso solo para esa carpeta).
"""
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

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


def host_trash_folder():
    """Papelera del usuario en el sistema real (dentro de Flatpak XDG_DATA_HOME es otro)."""
    data = os.environ.get("HOST_XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(data) / "Trash"


def trash_to_folder(path, trash):
    """Mueve `path` a la papelera `trash` (carpetas files/ e info/) con su .trashinfo."""
    source = Path(path).absolute()
    files, info = Path(trash) / "files", Path(trash) / "info"
    files.mkdir(parents=True, exist_ok=True)
    info.mkdir(parents=True, exist_ok=True)
    number = 0
    while True:
        name = source.name if number == 0 else f"{source.stem}.{number}{source.suffix}"
        try:  # crear el .trashinfo con O_EXCL reserva el nombre sin pisar nada
            fd = os.open(info / f"{name}.trashinfo", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            break
        except FileExistsError:
            number += 1
    when = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(f"[Trash Info]\nPath={quote(str(source))}\nDeletionDate={when}\n")
    try:
        # entre dos puntos de montaje del sandbox rename falla, así que se copia y se borra
        shutil.move(str(source), str(files / name))
    except OSError:
        (info / f"{name}.trashinfo").unlink(missing_ok=True)
        raise


def move_to_trash(path):
    """True si el archivo quedó en la papelera."""
    if in_flatpak():
        try:
            if _portal_trash(path):
                return True
        except Exception as error:  # sin portal, sin permiso...
            print(f"Papelera: el portal falló ({error})", file=sys.stderr)
        try:
            trash_to_folder(path, host_trash_folder())
            return True
        except OSError as error:
            print(f"Papelera: no se pudo mover ({error})", file=sys.stderr)
            return False
    from PySide6.QtCore import QFile  # aquí y no arriba: así las pruebas corren sin Qt
    return QFile.moveToTrash(path)
