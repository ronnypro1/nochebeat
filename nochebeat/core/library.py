"""Lectura de la carpeta de música, etiquetas y carátulas."""
import sys
from pathlib import Path

import mutagen

FORMATS = {".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav"}
COVER_FILES = ("cover.jpg", "cover.png", "folder.jpg")


def scan_folder(folder):
    """Todas las canciones de la carpeta y sus subcarpetas, ordenadas."""
    files = sorted(p for p in Path(folder).rglob("*")
                   if p.suffix.lower() in FORMATS and p.is_file())
    return [read_song(p) for p in files]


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
    song = {"path": str(path), "title": path.stem, "artist": "", "length": 0, "added": added}
    try:
        audio = mutagen.File(path, easy=True)
        if audio is not None:
            song["length"] = audio.info.length
            for key in ("title", "artist"):
                values = (audio.tags or {}).get(key)
                if values:
                    song[key] = values[0]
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
