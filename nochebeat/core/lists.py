"""Favoritos y listas de reproducción, guardados en un archivo JSON.

Las canciones se guardan por su ruta.
"""
import json
import os
import sys
from pathlib import Path


class Lists:
    def __init__(self, file):
        self.file = Path(file)
        self.favorites, self.playlists = [], {}
        self.load()

    def load(self):
        if not self.file.is_file():
            return
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            self.favorites = [str(p) for p in data.get("favorites", [])]
            self.playlists = {str(name): [str(p) for p in paths]
                              for name, paths in data.get("playlists", {}).items()}
        except (OSError, ValueError, TypeError, AttributeError) as error:
            # No se pisa un archivo dañado: se aparta para poder recuperarlo.
            print(f"No se pudieron leer las listas: {error}", file=sys.stderr)
            self.favorites, self.playlists = [], {}
            self.file.replace(self.file.with_suffix(".json.bak"))

    def save(self):
        """Escribe aparte y reemplaza, para no dejar el archivo a medias."""
        data = {"favorites": self.favorites, "playlists": self.playlists}
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            partial = self.file.with_suffix(".tmp")
            partial.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(partial, self.file)
        except OSError as error:
            print(f"No se pudieron guardar las listas: {error}", file=sys.stderr)

    # Favoritos

    def is_favorite(self, path):
        return path in self.favorites

    def toggle_favorite(self, path):
        """Devuelve True si la canción quedó como favorita."""
        if path in self.favorites:
            self.favorites.remove(path)
        else:
            self.favorites.append(path)
        self.save()
        return path in self.favorites

    # Listas

    def names(self):
        return list(self.playlists)

    def create(self, name):
        """Devuelve False si el nombre está vacío o ya existe."""
        name = name.strip()
        if not name or name in self.playlists:
            return False
        self.playlists[name] = []
        self.save()
        return True

    def rename(self, old, new):
        new = new.strip()
        if old not in self.playlists or not new or new in self.playlists:
            return False
        # Se reconstruye para que la lista conserve su lugar.
        self.playlists = {new if name == old else name: paths
                          for name, paths in self.playlists.items()}
        self.save()
        return True

    def delete(self, name):
        if self.playlists.pop(name, None) is not None:
            self.save()

    def add(self, name, path):
        """No repite canciones dentro de una lista."""
        paths = self.playlists.get(name)
        if paths is None or path in paths:
            return False
        paths.append(path)
        self.save()
        return True

    def remove(self, name, path):
        paths = self.playlists.get(name, [])
        if path in paths:
            paths.remove(path)
            self.save()

    def forget(self, path):
        """Quita una canción de favoritos y de todas las listas (por ejemplo, al borrarla)."""
        changed = path in self.favorites
        self.favorites = [p for p in self.favorites if p != path]
        for name, paths in self.playlists.items():
            if path in paths:
                self.playlists[name] = [p for p in paths if p != path]
                changed = True
        if changed:
            self.save()
