import importlib
import sys
import types
import unittest
from unittest import mock


def fake_mpv(accepts_ytdl):
    calls = []

    class MPV:
        def __init__(self, **options):
            calls.append(options)
            if "ytdl" in options and not accepts_ytdl:
                raise AttributeError("mpv option does not exist")

    module = types.ModuleType("mpv")
    module.MPV = MPV
    return module, calls


class PlayerCreationTest(unittest.TestCase):
    def build(self, accepts_ytdl):
        module, calls = fake_mpv(accepts_ytdl)
        with mock.patch.dict(sys.modules, {"mpv": module}):
            player = importlib.import_module("nochebeat.core.player")
            player = importlib.reload(player)
            player.AudioPlayer()
        return calls

    def test_normal_libmpv(self):
        self.assertEqual(self.build(True), [{"video": False, "ytdl": False, "keep_open": True}])

    def test_libmpv_without_lua(self):
        self.assertEqual(self.build(False), [{"video": False, "ytdl": False, "keep_open": True},
                                              {"video": False, "keep_open": True}])

    def tearDown(self):
        sys.modules.pop("nochebeat.core.player", None)


if __name__ == "__main__":
    unittest.main()
