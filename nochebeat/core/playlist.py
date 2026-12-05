"""Lista, cola y modos de repetición.

Los métodos que avanzan devuelven la canción que debe sonar, o None.
"""

MODES = ["off", "list", "queue", "one"]


class Playlist:
    def __init__(self, mode="list"):
        self.songs, self.queue = [], []
        self.position = -1  # lugar en la lista general
        self.mode = mode if mode in MODES else "list"

    def set_songs(self, songs, current=None):
        self.songs = songs
        paths = [song["path"] for song in songs]
        playing = current["path"] if current else None
        self.position = paths.index(playing) if playing in paths else -1

    def enqueue(self, index):
        self.queue.append(self.songs[index])

    def play_at(self, index):
        if not 0 <= index < len(self.songs):
            return None
        self.position = index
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
        if self.position + 1 < len(self.songs):
            return self.play_at(self.position + 1)
        if self.mode == "list":
            return self.play_at(0)
        return None

    def previous(self):
        return self.play_at(max(self.position - 1, 0))

    def after_end(self, current):
        """Qué suena cuando una canción termina sola."""
        if self.mode == "one" and current:
            return current
        return self.next()
