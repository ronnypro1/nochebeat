import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from nochebeat.core import updates


class AppImageTest(unittest.TestCase):
    def test_release_has_appimage(self):
        data = {"tag_name": "v1.0.0", "assets": [
            {"name": "nochebeat_all.deb", "browser_download_url": "https://x/deb"},
            {"name": "NocheBeat-x86_64.AppImage", "browser_download_url": "https://x/ai"},
        ]}
        found = updates.release_from(data)
        self.assertEqual(found["appimage"], "https://x/ai")
        self.assertEqual(found["deb"], "https://x/deb")
        self.assertIsNone(updates.release_from({"tag_name": "v1"})["appimage"])

    def test_install_kind(self):
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / "NocheBeat.AppImage"
            image.write_bytes(b"x")
            with mock.patch.dict(os.environ, {"APPIMAGE": str(image)}):
                self.assertEqual(updates.install_kind(), "appimage")
            with mock.patch.dict(os.environ, {"APPIMAGE": str(image) + ".no"}):
                self.assertNotEqual(updates.install_kind(), "appimage")
        env = {k: v for k, v in os.environ.items() if k != "APPIMAGE"}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(updates, "in_flatpak", return_value=True):
            self.assertEqual(updates.install_kind(), "flatpak")

    def test_update_replaces_file(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = folder / "new.AppImage"
            source.write_bytes(b"version nueva")
            target = folder / "NocheBeat.AppImage"
            target.write_bytes(b"version vieja")
            steps = []
            with mock.patch.dict(os.environ, {"APPIMAGE": str(target)}):
                ok, _ = updates.update_appimage({"appimage": source.as_uri()}, steps.append)
            self.assertTrue(ok)
            self.assertEqual(target.read_bytes(), b"version nueva")
            self.assertTrue(os.access(target, os.X_OK))
            self.assertEqual([p.name for p in folder.iterdir() if p.name.endswith(".nuevo")], [])

    def test_update_failure_keeps_old_file(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "NocheBeat.AppImage"
            target.write_bytes(b"version vieja")
            with mock.patch.dict(os.environ, {"APPIMAGE": str(target)}):
                ok, _ = updates.update_appimage(
                    {"appimage": (Path(folder) / "no-existe").as_uri()}, lambda v: None)
                self.assertFalse(ok)
                ok, _ = updates.update_appimage({"appimage": None}, lambda v: None)
                self.assertFalse(ok)
            self.assertEqual(target.read_bytes(), b"version vieja")
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()),
                             ["NocheBeat.AppImage"])


class FilesTest(unittest.TestCase):
    ROOT = Path(__file__).resolve().parent.parent / "packaging"

    def test_metainfo_lists_current_version(self):
        from nochebeat import __version__
        text = (self.ROOT / "linux" / "io.github.ronnypro1.NocheBeat.metainfo.xml").read_text()
        first = re.search(r'<release version="([^"]+)"', text).group(1)
        self.assertEqual(first, __version__)

    def test_shared_files_use_the_app_id(self):
        for name in ("desktop", "metainfo.xml"):
            self.assertTrue((self.ROOT / "linux" / f"io.github.ronnypro1.NocheBeat.{name}").exists())
        manifest = (self.ROOT / "flatpak" / "io.github.ronnypro1.NocheBeat.yml").read_text()
        self.assertIn("app-id: io.github.ronnypro1.NocheBeat", manifest)


if __name__ == "__main__":
    unittest.main()


class VersionLabelTests(unittest.TestCase):
    def test_version_label(self):
        from nochebeat import __version__
        for kind, expected in (("flatpak", f"{__version__} · Flatpak"),
                               ("appimage", f"{__version__} · AppImage"),
                               ("other", __version__)):
            with mock.patch.object(updates, "install_kind", return_value=kind):
                self.assertEqual(updates.version_label(), expected)


class TrashTests(unittest.TestCase):
    def test_trash_to_folder_writes_file_and_info(self):
        from nochebeat.integrations.trash import trash_to_folder
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "música").mkdir()
            song = tmp / "música" / "canción uno.mp3"
            song.write_text("datos")
            trash = tmp / "Trash"
            trash_to_folder(song, trash)
            self.assertFalse(song.exists())
            self.assertEqual((trash / "files" / "canción uno.mp3").read_text(), "datos")
            info = (trash / "info" / "canción uno.mp3.trashinfo").read_text()
            self.assertIn("[Trash Info]", info)
            from urllib.parse import quote
            self.assertIn("Path=" + quote(str(song)), info)
            self.assertIn("DeletionDate=", info)

    def test_trash_to_folder_does_not_overwrite_same_name(self):
        from nochebeat.integrations.trash import trash_to_folder
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            trash = tmp / "Trash"
            for text in ("uno", "dos"):
                song = tmp / "a.mp3"
                song.write_text(text)
                trash_to_folder(song, trash)
            self.assertEqual((trash / "files" / "a.mp3").read_text(), "uno")
            self.assertEqual((trash / "files" / "a.1.mp3").read_text(), "dos")
            self.assertTrue((trash / "info" / "a.1.mp3.trashinfo").exists())


class WindowsTest(unittest.TestCase):
    ROOT = Path(__file__).resolve().parent.parent / "packaging" / "windows"

    def test_release_has_windows_installer(self):
        data = {"tag_name": "v1.0.0", "assets": [
            {"name": "NocheBeat-Windows-portable.zip", "browser_download_url": "https://x/zip"},
            {"name": "NocheBeat-Setup.exe", "browser_download_url": "https://x/setup"},
        ]}
        self.assertEqual(updates.release_from(data)["windows"], "https://x/setup")
        self.assertIsNone(updates.release_from({"tag_name": "v1"})["windows"])

    def test_install_kind_in_windows(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "NocheBeat.exe"
            exe.write_bytes(b"x")
            env = {k: v for k, v in os.environ.items() if k != "APPIMAGE"}
            with mock.patch.dict(os.environ, env, clear=True), \
                    mock.patch.object(updates, "frozen", return_value=True), \
                    mock.patch.object(updates.sys, "platform", "win32"), \
                    mock.patch.object(updates.sys, "executable", str(exe)):
                self.assertEqual(updates.install_kind(), "portable")
                (Path(folder) / "unins000.exe").write_bytes(b"x")
                self.assertEqual(updates.install_kind(), "windows")

    def test_download_installer_remembers_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "origen.exe"
            source.write_bytes(b"instalador")
            cache = Path(folder) / "cache"
            ok, _ = updates.download_installer({"windows": source.as_uri()}, cache, lambda v: None)
            self.assertTrue(ok)
            self.assertEqual(Path(updates.pending_installer()).read_bytes(), b"instalador")
            ok, message = updates.download_installer({"windows": None}, cache, lambda v: None)
            self.assertFalse(ok)
            self.assertTrue(message)

    def test_ffmpeg_program(self):
        from nochebeat.core import runtime
        with mock.patch.dict(os.environ, {"NOCHEBEAT_FFMPEG": "/x/ffmpeg"}):
            self.assertEqual(runtime.ffmpeg_program(), "/x/ffmpeg")
        env = {k: v for k, v in os.environ.items() if k != "NOCHEBEAT_FFMPEG"}
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(runtime.sys, "frozen", True, create=True), \
                mock.patch.object(runtime.sys, "_MEIPASS", folder, create=True), \
                mock.patch.object(runtime.sys, "platform", "win32"):
            self.assertEqual(runtime.ffmpeg_program(), "ffmpeg")  # aún no hay ffmpeg.exe
            (Path(folder) / "ffmpeg.exe").write_bytes(b"x")
            self.assertEqual(runtime.ffmpeg_program(), str(Path(folder) / "ffmpeg.exe"))

    def test_windows_files_exist(self):
        for name in ("nochebeat.iss", "nochebeat.ico", "build.py", "requirements.txt", "THIRD-PARTY.txt"):
            self.assertTrue((self.ROOT / name).exists(), name)
        script = (self.ROOT / "nochebeat.iss").read_text()
        self.assertIn("B6D575E0-FBB5-4A8B-9649-26B007A73517", script)
        self.assertIn("OutputBaseFilename=NocheBeat-Setup", script)  # el actualizador busca *-Setup.exe
