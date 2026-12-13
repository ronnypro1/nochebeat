"""Historial: qué canciones se escucharon, cuántas veces y cuándo fue la última."""
import json
import os
import sys
import time
from pathlib import Path


class History:
    def __init__(self, file, now=time.time):
        self.file, self.now = Path(file), now
        self.plays = {}  # ruta -> {"count": veces, "last": momento}
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            for path, entry in data.get("plays", {}).items():
                self.plays[str(path)] = {"count": int(entry["count"]), "last": float(entry["last"])}
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            pass

    def save(self):
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            partial = self.file.with_suffix(".tmp")
            partial.write_text(json.dumps({"plays": self.plays}, ensure_ascii=False),
                               encoding="utf-8")
            os.replace(partial, self.file)
        except OSError as error:
            print(f"No se pudo guardar el historial: {error}", file=sys.stderr)

    def record(self, path):
        entry = self.plays.setdefault(path, {"count": 0, "last": 0.0})
        entry["count"] += 1
        entry["last"] = self.now()
        self.save()

    def recent(self, limit=100):
        """Rutas, de la más reciente a la más antigua."""
        order = sorted(self.plays, key=lambda p: self.plays[p]["last"], reverse=True)
        return order[:limit]

    def top(self, limit=100):
        """Rutas, de la más escuchada a la menos; en empate, la más reciente primero."""
        order = sorted(self.plays, key=lambda p: (self.plays[p]["count"], self.plays[p]["last"]),
                       reverse=True)
        return order[:limit]

    def forget(self, path):
        if self.plays.pop(path, None) is not None:
            self.save()

    def clear(self):
        self.plays = {}
        self.save()
