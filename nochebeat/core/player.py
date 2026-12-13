"""Motor de audio basado en mpv."""
import ctypes.util
import os
import sys

from nochebeat.core.runtime import bundle_dir

# El AppImage trae su propia libmpv y avisa dónde está con esta variable.
_BUNDLED = os.environ.get("NOCHEBEAT_LIBMPV")
if _BUNDLED:
    _find_library = ctypes.util.find_library
    ctypes.util.find_library = lambda name: _BUNDLED if name == "mpv" else _find_library(name)

if sys.platform == "win32" and bundle_dir():
    # El .exe trae libmpv-2.dll en su propia carpeta; python-mpv la busca en el PATH.
    os.environ["PATH"] = bundle_dir() + os.pathsep + os.environ.get("PATH", "")

import mpv  # noqa: E402


class AudioPlayer:
    def __init__(self):
        try:
            self._mpv = mpv.MPV(video=False, ytdl=False, keep_open=True)
        except AttributeError:
            # libmpv compilada sin Lua (como la del Flatpak): la opción ytdl no existe
            # y tampoco hay nada de youtube-dl que apagar.
            self._mpv = mpv.MPV(video=False, keep_open=True)
        self._armed = False  # evita avisar dos veces del mismo final

    def play(self, path, paused=False):
        self._armed = False
        self._mpv.play(path)
        self._mpv.pause = paused

    def seek(self, seconds, reference="absolute"):
        self._mpv.seek(seconds, reference)

    def just_finished(self):
        """True una sola vez cuando la canción actual llega al final."""
        ended = self._mpv.eof_reached
        if ended is False:
            self._armed = True
        elif ended and self._armed:
            self._armed = False
            return True
        return False

    def close(self):
        self._mpv.terminate()

    @property
    def pause(self):
        return self._mpv.pause

    @pause.setter
    def pause(self, value):
        self._mpv.pause = value

    @property
    def volume(self):
        return self._mpv.volume

    @volume.setter
    def volume(self, value):
        self._mpv.volume = value

    @property
    def af(self):
        return self._mpv.af

    @af.setter
    def af(self, value):
        self._mpv.af = value

    @property
    def time_pos(self):
        return self._mpv.time_pos

    @property
    def duration(self):
        return self._mpv.duration

    @property
    def eof_reached(self):
        return self._mpv.eof_reached

    @property
    def idle(self):
        """True si mpv no tiene nada cargado (por ejemplo, una emisora que no conectó)."""
        try:
            return bool(self._mpv.idle_active)
        except Exception:
            return False

    @property
    def stream_title(self):
        """Título que la emisora envía mientras suena (ICY), o ''."""
        try:
            data = self._mpv.metadata or {}
            for key, value in data.items():
                if str(key).lower() == "icy-title":
                    return str(value).strip()
        except Exception:
            pass
        return ""
