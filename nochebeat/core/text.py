"""Formato de textos."""
from pathlib import Path


def clock(seconds):
    seconds = int(seconds or 0)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def wrappable(text):
    """Permite partir palabras muy largas bajo la carátula."""
    return " ".join("​".join(word[i:i + 8] for i in range(0, len(word), 8))
                    if len(word) > 12 else word for word in text.split(" "))


def search_text(song):
    """Lo que busca el buscador: título, artista, álbum y nombre de la carpeta."""
    folder = Path(song["path"]).parent.name
    return f'{song["title"]} {song["artist"]} {song.get("album", "")} {folder}'.casefold()
