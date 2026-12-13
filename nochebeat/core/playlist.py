"""Lista, cola, modos de repetición y orden aleatorio.

Los métodos que avanzan devuelven la canción que debe sonar, o None.
"""
import random

MODES = ["off", "list", "queue", "one"]


class Playlist:
    def __init__(self, mode="list", shuffle=False):
        self.songs, self.queue = [], []
        self.position = -1  # lugar en la lista general
        self.mode = mode if mode in MODES else "list"
        self.shuffle = shuffle
        self._played = set()   # lo que ya sonó en esta vuelta aleatoria
        self._history = []     # para que "anterior" vuelva sobre sus pasos

    def set_songs(self, songs, current=None):
        self.songs = songs
        paths = [song["path"] for song in songs]
        playing = current["path"] if current else None
        self.position = paths.index(playing) if playing in paths else -1
        self._history = []
        self._restart_round()

    def set_shuffle(self, on):
        self.shuffle = on
        self._restart_round()

    def _restart_round(self):
        self._played = {self.position} if self.position >= 0 else set()

    def enqueue(self, index):
        self.queue.append(self.songs[index])

    def enqueue_song(self, song):
        self.queue.append(song)

    def move_queued(self, source, target):
        """Cambia de lugar una canción de la cola; `target` es el lugar final."""
        if not (0 <= source < len(self.queue) and 0 <= target < len(self.queue)):
            return False
        self.queue.insert(target, self.queue.pop(source))
        return True

    def remove_queued(self, index):
        if 0 <= index < len(self.queue):
            del self.queue[index]
            return True
        return False

    def replace_songs(self, songs, current=None):
        """Como `set_songs`, pero si quitaron la que suena se sigue desde su lugar."""
        before = self.position
        self.set_songs(songs, current)
        if self.position < 0 and before >= 0:
            self.position = min(before, len(songs)) - 1

    def play_at(self, index):
        if not 0 <= index < len(self.songs):
            return None
        if self.position >= 0 and self.position != index:
            self._history.append(self.position)
        self.position = index
        self._played.add(index)
        return self.songs[index]

    def play_queued(self, index):
        if not 0 <= index < len(self.queue):
            return None
        song = self.queue.pop(index)
        if self.mode == "queue":
            self.queue.append(song)
        return song

    def next(self):
        """La cola tiene prioridad sobre la lista."""
        if self.queue:
            return self.play_queued(0)
        if self.shuffle:
            return self._next_random()
        if self.position + 1 < len(self.songs):
            return self.play_at(self.position + 1)
        if self.mode == "list":
            return self.play_at(0)
        return None

    def _next_random(self):
        """Cada canción suena una vez antes de repetir alguna."""
        pending = [i for i in range(len(self.songs)) if i not in self._played]
        if not pending:
            if self.mode != "list" or not self.songs:
                return None
            self._restart_round()
            pending = [i for i in range(len(self.songs)) if i != self.position] or [0]
        return self.play_at(random.choice(pending))

    def previous(self):
        if self.shuffle and self._history:
            self.position = self._history.pop()
            return self.songs[self.position]
        return self.play_at(max(self.position - 1, 0))

    def after_end(self, current):
        """Qué suena cuando una canción termina sola."""
        if self.mode == "one" and current:
            return current
        return self.next()
