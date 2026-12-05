import tempfile
import unittest
from pathlib import Path

from nochebeat.core.audio_filter import mpv_filter
from nochebeat.core.lists import Lists
from nochebeat.core.playlist import Playlist
from nochebeat.core.text import clock, wrappable


def songs(*names):
    return [{"path": name, "title": name} for name in names]


class PlaylistTest(unittest.TestCase):
    def setUp(self):
        self.playlist = Playlist("off")
        self.playlist.set_songs(songs("a", "b", "c"))

    def title(self, song):
        return song and song["title"]

    def test_off_stops_at_the_end(self):
        self.playlist.play_at(2)
        self.assertIsNone(self.playlist.next())

    def test_list_wraps_around(self):
        self.playlist.mode = "list"
        self.playlist.play_at(2)
        self.assertEqual(self.title(self.playlist.next()), "a")

    def test_one_repeats_only_on_natural_end(self):
        self.playlist.mode = "one"
        current = self.playlist.play_at(0)
        self.assertIs(self.playlist.after_end(current), current)
        self.assertEqual(self.title(self.playlist.next()), "b")

    def test_queue_has_priority_and_repeats(self):
        self.playlist.mode = "queue"
        self.playlist.enqueue(2)
        self.playlist.enqueue(0)
        played = [self.title(self.playlist.next()) for _ in range(3)]
        self.assertEqual(played, ["c", "a", "c"])

    def test_reload_keeps_the_current_position(self):
        current = self.playlist.play_at(1)
        self.playlist.set_songs(songs("0", "a", "b"), current)
        self.assertEqual(self.playlist.position, 2)

    def test_empty_list(self):
        empty = Playlist("list")
        self.assertIsNone(empty.next())
        self.assertIsNone(empty.previous())

    def test_unknown_mode_falls_back_to_list(self):
        self.assertEqual(Playlist("???").mode, "list")


class ShuffleTest(unittest.TestCase):
    def setUp(self):
        self.playlist = Playlist("off", shuffle=True)
        self.playlist.set_songs(songs("a", "b", "c", "d"))

    def test_every_song_once_then_stop(self):
        played = [self.playlist.next()["title"] for _ in range(4)]
        self.assertEqual(sorted(played), ["a", "b", "c", "d"])
        self.assertIsNone(self.playlist.next())

    def test_repeat_list_starts_a_new_round(self):
        self.playlist.mode = "list"
        last = [self.playlist.next() for _ in range(4)][-1]
        self.assertIsNot(self.playlist.next(), last)

    def test_previous_goes_back(self):
        first = self.playlist.next()
        self.playlist.next()
        self.assertIs(self.playlist.previous(), first)

    def test_empty_list(self):
        self.assertIsNone(Playlist("list", shuffle=True).next())


class ListsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "datos" / "listas.json"
        self.lists = Lists(self.file)

    def test_favorites_are_saved(self):
        self.assertTrue(self.lists.toggle_favorite("a.mp3"))
        self.assertTrue(Lists(self.file).is_favorite("a.mp3"))
        self.assertFalse(self.lists.toggle_favorite("a.mp3"))
        self.assertFalse(Lists(self.file).is_favorite("a.mp3"))

    def test_create_add_rename_delete(self):
        self.assertTrue(self.lists.create(" Gym "))
        self.assertFalse(self.lists.create("Gym"))
        self.assertFalse(self.lists.create("   "))
        self.assertTrue(self.lists.add("Gym", "a.mp3"))
        self.assertFalse(self.lists.add("Gym", "a.mp3"))
        self.lists.create("Noche")
        self.assertFalse(self.lists.rename("Gym", "Noche"))
        self.assertTrue(self.lists.rename("Gym", "Pesas"))
        self.assertEqual(Lists(self.file).names(), ["Pesas", "Noche"])
        self.assertEqual(Lists(self.file).playlists["Pesas"], ["a.mp3"])
        self.lists.remove("Pesas", "a.mp3")
        self.lists.delete("Noche")
        self.assertEqual(Lists(self.file).playlists, {"Pesas": []})

    def test_damaged_file_is_kept_aside(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_text("{roto", encoding="utf-8")
        self.assertEqual(Lists(self.file).favorites, [])
        self.assertEqual(self.file.with_suffix(".json.bak").read_text(encoding="utf-8"), "{roto")

    def test_removing_the_playing_song_continues_from_its_place(self):
        playlist = Playlist("off")
        playlist.set_songs(songs("a", "b", "c"))
        current = playlist.play_at(1)
        playlist.replace_songs(songs("a", "c"), current)
        self.assertEqual(playlist.next()["title"], "c")


class FormatTest(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(clock(None), "00:00")
        self.assertEqual(clock(113.7), "01:53")

    def test_long_words_can_wrap(self):
        self.assertIn("​", wrappable("S0N6F0RMYD34TH"))
        self.assertEqual(wrappable("corto"), "corto")

    def test_flat_equalizer_has_no_filter(self):
        self.assertEqual(mpv_filter([0, 0, 0]), "")
        self.assertIn("bass=g=7", mpv_filter([7, 0, 1]))


if __name__ == "__main__":
    unittest.main()
