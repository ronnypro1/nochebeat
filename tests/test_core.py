import tempfile
import unittest
from pathlib import Path
from unittest import mock

from nochebeat.core.audio_filter import mpv_filter
from nochebeat.core import library, lyrics
from nochebeat.core.library import sort_songs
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


class LyricsTest(unittest.TestCase):
    def test_parses_timed_lines_in_order(self):
        text = "[ar:Alguien]\n[00:12.50]Segunda\n[00:01.00]Primera\n[01:02.5]Tercera"
        found = lyrics.parse(text)
        self.assertTrue(found.synced)
        self.assertEqual([line for _, line in found.lines], ["Primera", "Segunda", "Tercera"])
        self.assertEqual([ms for ms, _ in found.lines], [1000, 12500, 62500])

    def test_repeated_stamps_and_word_times(self):
        found = lyrics.parse("[00:05.00][00:20.00]<00:05.00>Estribillo <00:06.00>aquí")
        self.assertEqual(found.lines, [(5000, "Estribillo aquí"), (20000, "Estribillo aquí")])

    def test_offset_moves_the_lines(self):
        found = lyrics.parse("[offset:500]\n[00:02.00]Hola")
        self.assertEqual(found.lines, [(1500, "Hola")])

    def test_plain_text_has_no_times(self):
        found = lyrics.parse("Una\n\nDos")
        self.assertFalse(found.synced)
        self.assertEqual(found.lines, [(None, "Una"), (None, "Dos")])
        self.assertEqual(found.index_at(5000), -1)

    def test_empty_text_is_falsy(self):
        self.assertFalse(lyrics.parse(""))
        self.assertFalse(lyrics.parse("[ar:Nadie]"))

    def test_current_line(self):
        found = lyrics.parse("[00:01.00]a\n[00:03.00]b")
        self.assertEqual(found.index_at(500), -1)
        self.assertEqual(found.index_at(1000), 0)
        self.assertEqual(found.index_at(2999), 0)
        self.assertEqual(found.index_at(3000), 1)

    def test_sidecar_lrc_file(self):
        with tempfile.TemporaryDirectory() as folder:
            song = Path(folder) / "tema.mp3"
            song.write_bytes(b"")
            (Path(folder) / "tema.lrc").write_text("[00:01.00]Hola", encoding="utf-8")
            self.assertEqual(lyrics.from_sidecar(song).lines, [(1000, "Hola")])
            self.assertFalse(lyrics.from_sidecar(Path(folder) / "otro.mp3"))

    def test_choose_prefers_synced_and_close_duration(self):
        results = [
            {"plainLyrics": "x", "duration": 200},
            {"syncedLyrics": "[00:01.00]y", "duration": 230},
            {"syncedLyrics": "[00:01.00]z", "duration": 201},
        ]
        self.assertEqual(lyrics.choose(results, 200)["syncedLyrics"], "[00:01.00]z")
        self.assertIsNone(lyrics.choose([{"plainLyrics": "x", "duration": 300}], 200))


class SortTest(unittest.TestCase):
    def test_sorting_modes(self):
        songs = [
            {"title": "beta", "artist": "Zeta", "added": 1},
            {"title": "Alfa", "artist": "Beto", "added": 3},
            {"title": "gamma", "artist": "beto", "added": 2},
        ]
        self.assertEqual([s["title"] for s in sort_songs(songs, "title")], ["Alfa", "beta", "gamma"])
        self.assertEqual([s["title"] for s in sort_songs(songs, "artist")], ["Alfa", "gamma", "beta"])
        self.assertEqual([s["title"] for s in sort_songs(songs, "recent")], ["Alfa", "gamma", "beta"])


class UpdatesTest(unittest.TestCase):
    def test_versions_compare_as_numbers(self):
        from nochebeat.core import updates
        self.assertTrue(updates.is_newer("0.10.0", "0.9.0"))
        self.assertTrue(updates.is_newer("v1.0", "0.9.9"))
        self.assertFalse(updates.is_newer("0.3.0", "0.3.0"))
        self.assertFalse(updates.is_newer("0.3", "0.3.0"))

    def test_release_picks_the_fixed_name_deb(self):
        from nochebeat.core import updates
        data = {"tag_name": "v0.4.0", "html_url": "https://example.com/r", "assets": [
            {"name": "nochebeat_0.4.0_all.deb", "browser_download_url": "https://example.com/a"},
            {"name": "nochebeat_all.deb", "browser_download_url": "https://example.com/b"}]}
        found = updates.release_from(data)
        self.assertEqual(found, {"version": "0.4.0", "page": "https://example.com/r",
                                 "deb": "https://example.com/b", "appimage": None, "windows": None})
        self.assertIsNone(updates.release_from({"tag_name": "v1"})["deb"])

    def test_git_pull_brings_new_commits(self):
        import shutil
        import subprocess
        from nochebeat.core import updates
        if not shutil.which("git"):
            self.skipTest("sin git")
        with tempfile.TemporaryDirectory() as folder:
            origin, clone = Path(folder) / "origin", Path(folder) / "clone"
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
            subprocess.run([*git, "init", "-q", str(origin)], check=True)
            (origin / "a.txt").write_text("1")
            subprocess.run([*git, "-C", str(origin), "add", "."], check=True)
            subprocess.run([*git, "-C", str(origin), "commit", "-qm", "uno"], check=True)
            subprocess.run([*git, "clone", "-q", str(origin), str(clone)], check=True)
            (origin / "b.txt").write_text("2")
            subprocess.run([*git, "-C", str(origin), "add", "."], check=True)
            subprocess.run([*git, "-C", str(origin), "commit", "-qm", "dos"], check=True)
            ok, _ = updates.git_pull(clone)
            self.assertTrue(ok)
            self.assertTrue((clone / "b.txt").is_file())
            self.assertFalse(updates.git_pull(Path(folder) / "no-existe")[0])


class GroupTest(unittest.TestCase):
    SONGS = [
        {"path": "/m/a/1.mp3", "title": "B", "artist": "X", "album": "Uno", "track": 2},
        {"path": "/m/a/2.mp3", "title": "A", "artist": "X", "album": "Uno", "track": 1},
        {"path": "/m/b/3.mp3", "title": "C", "artist": "Y", "album": "", "track": 0},
        {"path": "/m/b/4.mp3", "title": "D", "artist": "Z", "album": "Dos", "track": 0},
    ]

    def test_albums(self):
        from nochebeat.core.library import albums_of
        groups = albums_of(self.SONGS)
        self.assertEqual([g["name"] for g in groups], ["Dos", "Uno", "Sin álbum"])
        uno = groups[1]
        self.assertEqual([s["title"] for s in uno["songs"]], ["A", "B"])  # por pista
        self.assertEqual(uno["subtitle"], "X")

    def test_folders(self):
        from nochebeat.core.library import folders_of
        groups = folders_of(self.SONGS)
        self.assertEqual([(g["name"], len(g["songs"])) for g in groups], [("a", 2), ("b", 2)])

    def test_forget(self):
        import tempfile
        from pathlib import Path
        from nochebeat.core.lists import Lists
        with tempfile.TemporaryDirectory() as folder:
            lists = Lists(Path(folder) / "l.json")
            lists.toggle_favorite("/x.mp3")
            lists.create("Mi lista")
            lists.add("Mi lista", "/x.mp3")
            lists.add("Mi lista", "/y.mp3")
            lists.forget("/x.mp3")
            self.assertEqual(lists.favorites, [])
            self.assertEqual(lists.playlists["Mi lista"], ["/y.mp3"])
            self.assertEqual(Lists(Path(folder) / "l.json").playlists["Mi lista"], ["/y.mp3"])


class RadioTest(unittest.TestCase):
    SAMPLE = ('[{"stationuuid":"a1","name":"Radio Uno","url_resolved":"http://x.com/s",'
              '"favicon":"http://x.com/i.png","homepage":"http://x.com","country":"Ecuador",'
              '"tags":"pop,rock,jazz"},'
              '{"stationuuid":"a2","name":"radio uno","url_resolved":"http://y.com/s"},'
              '{"stationuuid":"a3","name":"Sin enlace","url_resolved":""},'
              '{"stationuuid":"a4","name":"Dos","url":"https://z.com/s","favicon":"nada"}]')

    def test_parse_skips_broken_and_repeated(self):
        from nochebeat.core import radio
        stations = radio.parse(self.SAMPLE)
        self.assertEqual([s["name"] for s in stations], ["Radio Uno", "Dos"])
        self.assertEqual(stations[0]["tags"], "pop, rock")
        self.assertEqual(stations[1]["icon"], "")

    def test_search_path(self):
        from nochebeat.core import radio
        path = radio.search_path("a b", "EC", "hip hop")
        self.assertIn("name=a+b", path)
        self.assertIn("countrycode=EC", path)
        self.assertIn("tagExact=true&tag=hip+hop", path)
        self.assertNotIn("countrycode", radio.search_path())

    def test_find_without_connection(self):
        from nochebeat.core import radio
        self.assertIsNone(radio.find(fetch=lambda path: None))
        self.assertIsNone(radio.find(fetch=lambda path: "no es json"))
        self.assertEqual(len(radio.find(fetch=lambda path: self.SAMPLE)), 2)

    def test_logo_candidates(self):
        from nochebeat.core import radio
        station = radio.parse(self.SAMPLE)[0]
        self.assertEqual(radio.logo_candidates(station), ["http://x.com/i.png"])
        both = radio.logo_candidates(station, allow_google=True)
        self.assertEqual(len(both), 2)
        self.assertIn("x.com", both[1])

    def test_cache_freshness(self):
        from nochebeat.core import radio
        with tempfile.TemporaryDirectory() as folder:
            clock_now = [1000.0]
            cache = radio.ListCache(folder, now=lambda: clock_now[0])
            self.assertIsNone(cache.read("EC|"))
            cache.write("EC|", radio.parse(self.SAMPLE))
            stations, fresh = cache.read("EC|")
            self.assertEqual(len(stations), 2)
            self.assertTrue(fresh)
            clock_now[0] += radio.FRESH_SECONDS + 1
            self.assertFalse(cache.read("EC|")[1])

    def test_book_favorites_order_and_last(self):
        from nochebeat.core import radio
        a = radio.parse(self.SAMPLE)[0]
        b = radio.parse(self.SAMPLE)[1]
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "radio.json"
            book = radio.RadioBook(file)
            self.assertIsNone(book.country)
            self.assertTrue(book.toggle(a))
            book.toggle(b)
            book.move(0, 1)
            book.remember(a)
            book.set_country("")
            again = radio.RadioBook(file)
            self.assertEqual([s["name"] for s in again.favorites], ["Dos", "Radio Uno"])
            self.assertEqual(again.last["id"], "a1")
            self.assertEqual(again.country, "")
            self.assertFalse(again.toggle(a))
            self.assertFalse(again.is_favorite("a1"))

    def test_book_ignores_damaged_file(self):
        from nochebeat.core import radio
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "radio.json"
            file.write_text("{roto", encoding="utf-8")
            self.assertEqual(radio.RadioBook(file).favorites, [])


class RadioExtrasTest(unittest.TestCase):
    def test_recording_name_is_clean(self):
        from datetime import datetime
        from nochebeat.core import radio
        name = radio.recording_name({"name": "Radio: La/Otra 91.3 FM?"}, datetime(2026, 12, 13, 9, 5))
        self.assertEqual(name, "Radio La Otra 91 3 FM 2026-12-13 09-05.mp3")
        self.assertTrue(radio.recording_name({"name": "???"}, datetime(2026, 1, 1)).startswith("Radio "))

    def test_check_stream(self):
        from nochebeat.core import radio

        class Answer:
            def __init__(self, status, data):
                self.status, self.data = status, data
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, n):
                return self.data[:n]

        self.assertTrue(radio.check_stream("http://x", lambda r, timeout: Answer(200, b"abc")))
        self.assertFalse(radio.check_stream("http://x", lambda r, timeout: Answer(200, b"")))
        self.assertFalse(radio.check_stream("http://x", lambda r, timeout: Answer(404, b"abc")))

        def broken(request, timeout):
            raise OSError("sin red")
        self.assertFalse(radio.check_stream("http://x", broken))

    def test_book_remembers_view(self):
        from nochebeat.core import radio
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "radio.json"
            book = radio.RadioBook(file)
            self.assertEqual(book.view["mode"], "top")
            book.set_view("mode", "fav")
            book.set_view("genre", "jazz")
            book.set_view("sort", "az")
            again = radio.RadioBook(file)
            self.assertEqual(again.view, {"mode": "fav", "genre": "jazz", "sort": "az"})


class HistoryTest(unittest.TestCase):
    def test_counts_orders_and_persists(self):
        from nochebeat.core.history import History
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "historial.json"
            clock_now = [100.0]
            history = History(file, now=lambda: clock_now[0])
            for path in ("a", "b", "b", "c"):
                clock_now[0] += 1
                history.record(path)
            self.assertEqual(history.recent(), ["c", "b", "a"])
            self.assertEqual(history.top()[0], "b")
            self.assertEqual(history.top(2), ["b", "c"])  # empate a-c: gana la más reciente
            again = History(file)
            self.assertEqual(again.plays["b"]["count"], 2)
            again.forget("b")
            self.assertNotIn("b", again.recent())
            again.clear()
            self.assertEqual(History(file).recent(), [])

    def test_damaged_file_is_ignored(self):
        from nochebeat.core.history import History
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "historial.json"
            file.write_text("{roto", encoding="utf-8")
            self.assertEqual(History(file).recent(), [])


class QueueMoveTest(unittest.TestCase):
    def test_move_and_remove(self):
        from nochebeat.core.playlist import Playlist
        playlist = Playlist()
        playlist.queue = [{"path": p} for p in "abcd"]
        self.assertTrue(playlist.move_queued(0, 2))
        self.assertEqual([s["path"] for s in playlist.queue], list("bcad"))
        self.assertFalse(playlist.move_queued(0, 9))
        self.assertTrue(playlist.remove_queued(1))
        self.assertEqual([s["path"] for s in playlist.queue], list("bad"))
        self.assertFalse(playlist.remove_queued(7))


class SearchTextTest(unittest.TestCase):
    def test_finds_by_album_and_folder(self):
        from nochebeat.core.text import search_text
        song = {"path": "/musica/Rock Clásico/uno.mp3", "title": "Uno", "artist": "Banda",
                "album": "Mi Álbum"}
        text = search_text(song)
        for wanted in ("uno", "banda", "mi álbum", "rock clásico"):
            self.assertIn(wanted, text)
        self.assertNotIn("musica", text)  # solo el nombre de la carpeta, no toda la ruta


class LibraryCacheTest(unittest.TestCase):
    """La caché solo vuelve a leer lo nuevo o cambiado."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.music = self.root / "musica"
        (self.music / "sub").mkdir(parents=True)
        (self.music / "a.mp3").write_bytes(b"uno")
        (self.music / "sub" / "b.ogg").write_bytes(b"dos")
        (self.music / "notas.txt").write_bytes(b"no es musica")
        self.cache = library.LibraryCache(self.root / "cache" / "biblioteca.json")
        self.read = []
        patcher = mock.patch.object(library, "read_song", self.fake_read)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake_read(self, path):
        self.read.append(path.name)
        return {"path": str(path), "title": path.stem, "artist": "", "album": "", "track": 0,
                "length": 3.5, "added": path.stat().st_mtime}

    def scan(self):
        self.read.clear()
        return [song["title"] for song in self.cache.scan(self.music)]

    def test_second_time_reads_nothing(self):
        self.assertEqual(self.scan(), ["a", "b"])
        self.assertEqual(self.read, ["a.mp3", "b.ogg"])
        self.assertEqual(self.scan(), ["a", "b"])
        self.assertEqual(self.read, [])
        self.assertEqual([s["title"] for s in self.cache.load(self.music)], ["a", "b"])

    def test_reads_only_new_and_changed_and_forgets_deleted(self):
        self.scan()
        (self.music / "a.mp3").write_bytes(b"uno cambiado")
        (self.music / "c.flac").write_bytes(b"tres")
        (self.music / "sub" / "b.ogg").unlink()
        self.assertEqual(self.scan(), ["a", "c"])
        self.assertEqual(self.read, ["a.mp3", "c.flac"])
        self.assertEqual([s["title"] for s in self.cache.load(self.music)], ["a", "c"])

    def test_other_folder_or_damaged_file_starts_over(self):
        self.scan()
        self.assertEqual(self.cache.load(self.root), [])
        for damaged in ("{esto no es json", "[1]", '{"version": 1}'):
            self.cache.file.write_text(damaged, encoding="utf-8")
            self.assertEqual(self.cache.load(self.music), [])
        self.assertEqual(self.scan(), ["a", "b"])
        self.assertEqual(len(self.read), 2)

    def test_unreadable_song_is_tried_again(self):
        def unreadable(path):
            return dict(self.fake_read(path), length=0)
        with mock.patch.object(library, "read_song", unreadable):
            self.scan()
            self.scan()
        self.assertEqual(len(self.read), 2)
