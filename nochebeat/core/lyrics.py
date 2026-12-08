"""Letras: del archivo de la canción, de un .lrc junto a ella o de internet (LRCLIB).

Una letra es una lista de líneas `(milisegundos, texto)`. Si la letra no está
sincronizada, los milisegundos son None.
"""
import bisect
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import mutagen

from nochebeat import __version__

USER_AGENT = f"NocheBeat/{__version__} (https://github.com/ronnypro1/nochebeat)"
API = "https://lrclib.net/api"
MISS_DAYS = 7  # tras no encontrar nada, no se vuelve a preguntar en una semana

_STAMP = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")
_TAG = re.compile(r"^\[[A-Za-z#]+:[^\]]*\]\s*$")
_OFFSET = re.compile(r"^\[offset:\s*([+-]?\d+)\s*\]", re.IGNORECASE | re.MULTILINE)
_WORD = re.compile(r"<\d{1,3}:\d{1,2}(?:[.:]\d{1,3})?>")  # tiempos por palabra (LRC extendido)


class Lyrics:
    def __init__(self, lines):
        self.lines = lines
        self.synced = bool(lines) and all(ms is not None for ms, _ in lines)
        self._times = [ms for ms, _ in lines] if self.synced else []

    def __bool__(self):
        return any(text.strip() for _, text in self.lines)

    def index_at(self, milliseconds):
        """Línea que suena en ese momento; -1 si todavía no empieza o no hay tiempos."""
        if not self.synced:
            return -1
        return bisect.bisect_right(self._times, milliseconds) - 1


def parse(text):
    """Entiende texto LRC (con tiempos) o texto simple (sin tiempos)."""
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip("﻿\n ")
    if not text:
        return Lyrics([])
    offset_match = _OFFSET.search(text)
    offset = int(offset_match.group(1)) if offset_match else 0
    timed, plain = [], []
    for raw in text.split("\n"):
        line = raw.strip()
        stamps = list(_STAMP.finditer(line))
        if not stamps:
            if line and not _TAG.match(line):
                plain.append(line)
            continue
        words = _WORD.sub("", line[stamps[-1].end():]).strip()
        for stamp in stamps:
            minutes, seconds, fraction = stamp.groups()
            millis = int((fraction or "0").ljust(3, "0")[:3])
            total = (int(minutes) * 60 + int(seconds)) * 1000 + millis - offset
            timed.append((max(total, 0), words))
    if timed:
        timed.sort(key=lambda item: item[0])
        return Lyrics(timed)
    return Lyrics([(None, line) for line in plain])


def from_sidecar(path):
    """Un archivo .lrc con el mismo nombre que la canción."""
    file = Path(path).with_suffix(".lrc")
    try:
        if file.is_file():
            return parse(file.read_text(encoding="utf-8", errors="replace"))
    except OSError as error:
        print(f"No se pudo leer {file}: {error}", file=sys.stderr)
    return Lyrics([])


def from_tags(path):
    """La letra guardada dentro del archivo (MP3, FLAC, Ogg/Opus, M4A)."""
    try:
        audio = mutagen.File(path)
        tags = getattr(audio, "tags", None)
        if not tags:
            return Lyrics([])
        if hasattr(tags, "getall"):  # ID3 (MP3)
            for frame in tags.getall("USLT") + tags.getall("SYLT"):
                text = getattr(frame, "text", "")
                if isinstance(text, str) and text.strip():
                    return parse(text)
        for key in ("©lyr", "lyrics", "unsyncedlyrics", "syncedlyrics", "LYRICS"):
            try:
                value = tags[key]
            except (KeyError, ValueError, TypeError):
                continue
            first = value[0] if isinstance(value, (list, tuple)) and value else value
            text = bytes(first).decode("utf-8", "replace") if isinstance(first, bytes) else str(first)
            if text.strip():
                return parse(text)
    except Exception as error:  # un archivo dañado no debe cerrar la app
        print(f"No se pudo leer la letra de {path}: {error}", file=sys.stderr)
    return Lyrics([])


def from_file(path):
    """Primero el .lrc (suele traer tiempos), luego lo que trae el archivo."""
    found = from_sidecar(path)
    return found if found else from_tags(path)


# Internet

def choose(results, duration):
    """Elige el mejor resultado de una búsqueda: con tiempos y duración parecida."""
    best, best_gap = None, None
    for item in results:
        if not isinstance(item, dict):
            continue
        text = item.get("syncedLyrics") or item.get("plainLyrics")
        if not text:
            continue
        gap = abs(float(item.get("duration") or 0) - duration) if duration else 0
        if duration and gap > 5:
            continue
        score = (0 if item.get("syncedLyrics") else 1, gap)
        if best is None or score < best_gap:
            best, best_gap = item, score
    return best


def _get(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


def _text_of(item):
    return item.get("syncedLyrics") or item.get("plainLyrics") or ""


def fetch_online(title, artist, duration, cache_dir, key):
    """Busca la letra en LRCLIB. Guarda el resultado para no repetir la consulta."""
    cache = Path(cache_dir)
    name = hashlib.sha1(key.encode("utf-8")).hexdigest()
    hit, miss = cache / f"{name}.lrc", cache / f"{name}.none"
    try:
        if hit.is_file():
            return parse(hit.read_text(encoding="utf-8"))
        if miss.is_file() and time.time() - miss.stat().st_mtime < MISS_DAYS * 86400:
            return Lyrics([])
    except OSError:
        pass
    text = ""
    try:
        query = {"track_name": title, "artist_name": artist}
        if duration:
            query["duration"] = str(int(round(duration)))
        try:
            text = _text_of(_get(f"{API}/get?{urllib.parse.urlencode(query)}"))
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
        if not text:
            results = _get(f"{API}/search?{urllib.parse.urlencode({'q': f'{artist} {title}'.strip()})}")
            best = choose(results if isinstance(results, list) else [], duration)
            text = _text_of(best) if best else ""
    except Exception as error:  # sin internet o servicio caído: no se guarda nada
        print(f"No se pudo buscar la letra: {error}", file=sys.stderr)
        return Lyrics([])
    try:
        cache.mkdir(parents=True, exist_ok=True)
        if text:
            hit.write_text(text, encoding="utf-8")
        else:
            miss.touch()
    except OSError:
        pass
    return parse(text)
