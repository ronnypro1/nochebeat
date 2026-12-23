"""Lectura de la carpeta de música, etiquetas y carátulas."""
import json
import os
import sys
import threading
from pathlib import Path

import mutagen

from nochebeat.i18n import tr

FORMATS = {".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav"}
COVER_FILES = ("cover.jpg", "cover.png", "folder.jpg")


def list_files(folder):
    """Las canciones de la carpeta y sus subcarpetas: (ruta, fecha, tamaño), ordenadas."""
    found = []
    for root, _, names in os.walk(str(folder)):
        for name in names:
            path = Path(root, name)
            if path.suffix.lower() not in FORMATS:
                continue
            try:
                info = path.stat()
            except OSError:
                continue  # acceso directo roto
            if path.is_file():
                found.append((path, info.st_mtime, info.st_size))
    return sorted(found)


def scan_folder(folder, known=None, sizes=None):
    """Todas las canciones de la carpeta.

    `known` es {ruta: (fecha, tamaño, canción)}: lo que no cambió no se vuelve a leer.
    """
    known = known or {}
    songs = []
    for path, added, size in list_files(folder):
        if sizes is not None:
            sizes[str(path)] = size
        entry = known.get(str(path))
        if entry and entry[0] == added and entry[1] == size:
            songs.append(dict(entry[2]))
        else:
            songs.append(read_song(path))
    return songs


class LibraryCache:
    """Guarda lo leído de cada canción para que la app abra sin releer toda la música."""

    VERSION = 1

    def __init__(self, file):
        self.file = Path(file)
        self.lock = threading.Lock()

    def _entries(self, folder):
        """{ruta: (fecha, tamaño, canción)} de lo guardado para esa carpeta."""
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            if data["version"] != self.VERSION or data["folder"] != str(folder):
                return {}
            entries = {}
            for size, song in data["songs"]:
                if not {"path", "title", "artist", "album", "track", "length", "added"} <= set(song):
                    return {}
                entries[song["path"]] = (song["added"], size, song)
            return entries
        except (OSError, ValueError, KeyError, TypeError):
            return {}  # no existe o está dañado: se vuelve a leer todo

    def load(self, folder):
        """Lo guardado, al instante y sin tocar los archivos de música."""
        return [dict(entry[2]) for entry in self._entries(folder).values()]

    def scan(self, folder):
        """Revisa la carpeta, lee solo lo nuevo o cambiado y guarda el resultado."""
        with self.lock:
            known = self._entries(folder)
            sizes = {}
            songs = scan_folder(folder, known, sizes)
            entries = []
            for song in songs:
                if not song["length"]:
                    continue  # no se pudo leer: se intentará otra vez
                entries.append([sizes[song["path"]], song])
            self._save(folder, entries)
        return songs

    def _save(self, folder, entries):
        temporary = self.file.with_name(self.file.name + ".tmp")
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps(
                {"version": self.VERSION, "folder": str(folder), "songs": entries}),
                encoding="utf-8")
            os.replace(temporary, self.file)
        except OSError as error:
            print(f"No se pudo guardar la biblioteca: {error}", file=sys.stderr)


def sort_songs(songs, mode):
    """Ordena por título, artista o las más recientes primero."""
    if mode == "recent":
        return sorted(songs, key=lambda s: -s.get("added", 0))
    if mode == "artist":
        return sorted(songs, key=lambda s: (s["artist"].casefold(), s["title"].casefold()))
    return sorted(songs, key=lambda s: s["title"].casefold())


def read_song(path):
    path = Path(path)
    try:
        added = path.stat().st_mtime
    except OSError:
        added = 0
    song = {"path": str(path), "title": path.stem, "artist": "", "album": "", "track": 0,
            "length": 0, "added": added}
    try:
        audio = mutagen.File(path, easy=True)
        if audio is not None:
            song["length"] = audio.info.length
            # `tags or {}` obligaría a mutagen a listar todas las etiquetas: es lento.
            tags = audio.tags if audio.tags is not None else {}
            for key in ("title", "artist", "album"):
                values = tags.get(key)
                if values:
                    song[key] = values[0]
            number = (tags.get("tracknumber") or ["0"])[0]
            song["track"] = int(str(number).split("/")[0] or 0)
    except Exception as error:  # un archivo dañado no debe cerrar la app
        print(f"No se pudieron leer las etiquetas de {path}: {error}", file=sys.stderr)
    return song


def read_cover(path):
    """Devuelve los bytes de la carátula incrustada o de la carpeta."""
    try:
        audio = mutagen.File(path)
        if getattr(audio, "pictures", None):
            return audio.pictures[0].data
        for key, value in (audio.tags or {}).items():
            if key.startswith("APIC"):
                return value.data
            if key == "covr":
                return bytes(value[0])
    except Exception as error:
        print(f"Sin carátula para {path}: {error}", file=sys.stderr)
    for name in COVER_FILES:
        file = Path(path).with_name(name)
        if file.is_file():
            return file.read_bytes()
    return None


def _group(songs, key_of, name_of):
    groups = {}
    for song in songs:
        key = key_of(song)
        groups.setdefault(key, {"key": key, "name": name_of(key), "songs": []})["songs"].append(song)
    return list(groups.values())


def _artist_of(songs):
    artists = {s["artist"] for s in songs if s["artist"]}
    if not artists:
        return ""
    return artists.pop() if len(artists) == 1 else tr("Varios artistas")


def albums_of(songs):
    """Canciones agrupadas por álbum; las que no tienen álbum van al final."""
    groups = _group(songs, lambda s: s.get("album", ""), lambda k: k or tr("Sin álbum"))
    for group in groups:
        group["songs"].sort(key=lambda s: (s.get("track", 0) or 9999, s["title"].casefold()))
        group["subtitle"] = _artist_of(group["songs"])
    return sorted(groups, key=lambda g: (g["key"] == "", g["name"].casefold()))


def folders_of(songs):
    """Canciones agrupadas por la carpeta donde están guardadas."""
    groups = _group(songs, lambda s: str(Path(s["path"]).parent),
                    lambda k: Path(k).name or k)
    for group in groups:
        group["subtitle"] = ""
    return sorted(groups, key=lambda g: g["name"].casefold())
