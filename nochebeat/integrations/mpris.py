"""MPRIS: permite controlar NocheBeat desde la barra y las teclas multimedia."""
import sys
from pathlib import Path

from gi.repository import Gio, GLib

PATH = "/org/mpris/MediaPlayer2"
ROOT = "org.mpris.MediaPlayer2"
PLAYER = ROOT + ".Player"
LOOP = {"off": "None", "one": "Track", "list": "Playlist", "queue": "Playlist"}

XML = f"""
<node>
 <interface name="{ROOT}">
  <method name="Raise"/><method name="Quit"/>
  <property name="CanQuit" type="b" access="read"/>
  <property name="CanRaise" type="b" access="read"/>
  <property name="HasTrackList" type="b" access="read"/>
  <property name="Identity" type="s" access="read"/>
  <property name="DesktopEntry" type="s" access="read"/>
  <property name="SupportedUriSchemes" type="as" access="read"/>
  <property name="SupportedMimeTypes" type="as" access="read"/>
 </interface>
 <interface name="{PLAYER}">
  <method name="Next"/><method name="Previous"/><method name="Pause"/>
  <method name="PlayPause"/><method name="Stop"/><method name="Play"/>
  <method name="Seek"><arg name="Offset" type="x" direction="in"/></method>
  <method name="SetPosition">
   <arg name="TrackId" type="o" direction="in"/><arg name="Position" type="x" direction="in"/>
  </method>
  <method name="OpenUri"><arg name="Uri" type="s" direction="in"/></method>
  <signal name="Seeked"><arg name="Position" type="x"/></signal>
  <property name="PlaybackStatus" type="s" access="read"/>
  <property name="LoopStatus" type="s" access="readwrite"/>
  <property name="Rate" type="d" access="read"/>
  <property name="Shuffle" type="b" access="readwrite"/>
  <property name="Metadata" type="a{{sv}}" access="read"/>
  <property name="Volume" type="d" access="readwrite"/>
  <property name="Position" type="x" access="read"/>
  <property name="MinimumRate" type="d" access="read"/>
  <property name="MaximumRate" type="d" access="read"/>
  <property name="CanGoNext" type="b" access="read"/>
  <property name="CanGoPrevious" type="b" access="read"/>
  <property name="CanPlay" type="b" access="read"/>
  <property name="CanPause" type="b" access="read"/>
  <property name="CanSeek" type="b" access="read"/>
  <property name="CanControl" type="b" access="read"/>
 </interface>
</node>"""


class Mpris:
    def __init__(self, window, cover_dir):
        self.window = window
        self.cover_dir = Path(cover_dir)
        self.last = {}
        self.track = 0
        self.song = None
        self.art = None
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        for interface in Gio.DBusNodeInfo.new_for_xml(XML).interfaces:
            self.bus.register_object(PATH, interface, self.call, self.get, self.set)
        self.owner = Gio.bus_own_name_on_connection(
            self.bus, ROOT + ".nochebeat", Gio.BusNameOwnerFlags.NONE, None, None)

    def close(self):
        Gio.bus_unown_name(self.owner)

    # Lo que pide la barra
    def call(self, bus, sender, path, interface, method, parameters, invocation):
        w, args = self.window, parameters.unpack()
        if method == "PlayPause":
            w.toggle()
        elif method == "Play" and not self.playing():
            w.toggle()
        elif method == "Pause" and self.playing():
            w.toggle()
        elif method == "Stop" and w.current:
            w.stop()
        elif method == "Next":
            w.next()
        elif method == "Previous":
            w.previous()
        elif method == "Seek" and w.current:
            self.seek_to((w.player.time_pos or 0) + args[0] / 1e6)
        elif method == "SetPosition" and w.current and args[0] == self.track_id():
            self.seek_to(args[1] / 1e6)
        elif method == "Raise":
            w.showNormal()
            w.activateWindow()
        invocation.return_value(None)
        if method == "Quit":
            w.close()
        else:
            self.update()

    def seek_to(self, seconds):
        w = self.window
        if w.player.duration and 0 <= seconds <= w.player.duration:
            w.player.seek(seconds, "absolute")
            self.bus.emit_signal(None, PATH, PLAYER, "Seeked",
                                 GLib.Variant("(x)", (int(seconds * 1e6),)))

    def playing(self):
        w = self.window
        return bool(w.current and not w.player.pause and not w.player.eof_reached)

    def track_id(self):
        return f"/org/nochebeat/track/{self.track}"

    def metadata(self):
        song = self.window.current
        if not song:
            return {}
        data = {
            "mpris:trackid": GLib.Variant("o", self.track_id()),
            "mpris:length": GLib.Variant("x", int(song["length"] * 1e6)),
            "xesam:title": GLib.Variant("s", song["title"]),
            "xesam:artist": GLib.Variant("as", [song["artist"]] if song["artist"] else []),
        }
        if self.art:
            data["mpris:artUrl"] = GLib.Variant("s", self.art)
        return data

    def new_song(self, song, cover):
        """Guarda la carátula en un archivo para que la barra pueda mostrarla."""
        self.track += 1
        self.art = None
        if cover:
            try:
                self.cover_dir.mkdir(parents=True, exist_ok=True)
                for old in self.cover_dir.glob("cover-*"):
                    old.unlink()
                file = self.cover_dir / f"cover-{self.track}"
                file.write_bytes(cover)
                self.art = file.as_uri()
            except OSError as error:
                print(f"No se pudo guardar la carátula: {error}", file=sys.stderr)
        self.update()

    def value(self, name):
        w = self.window
        if name == "PlaybackStatus":
            if self.playing():
                return GLib.Variant("s", "Playing")
            return GLib.Variant("s", "Paused" if w.current else "Stopped")
        if name == "Metadata":
            return GLib.Variant("a{sv}", self.metadata())
        if name == "LoopStatus":
            return GLib.Variant("s", LOOP[w.mode])
        if name == "Shuffle":
            return GLib.Variant("b", w.playlist.shuffle)
        if name == "Volume":
            return GLib.Variant("d", w.volume.value() / 100)
        if name == "Position":
            return GLib.Variant("x", int((w.player.time_pos or 0) * 1e6) if w.current else 0)
        if name in ("Rate", "MinimumRate", "MaximumRate"):
            return GLib.Variant("d", 1.0)
        if name == "Identity":
            return GLib.Variant("s", "NocheBeat")
        if name == "DesktopEntry":
            return GLib.Variant("s", "nochebeat")
        if name.startswith("Supported"):
            return GLib.Variant("as", [])
        return GLib.Variant("b", name != "HasTrackList")

    def get(self, bus, sender, path, interface, name):
        return self.value(name)

    def set(self, bus, sender, path, interface, name, value):
        w = self.window
        if name == "Volume":
            w.volume.setValue(round(max(0, min(value.unpack(), 1)) * 100))
        elif name == "Shuffle":
            w.set_shuffle(bool(value.unpack()))
        elif name == "LoopStatus":
            modes = {"None": "off", "Track": "one", "Playlist": "list"}
            if value.unpack() in modes:
                w.set_mode(modes[value.unpack()])
        self.update()
        return True

    def update(self):
        """Avisa a la barra solo de lo que haya cambiado."""
        changed = {}
        for name in ("PlaybackStatus", "Metadata", "LoopStatus", "Shuffle", "Volume"):
            value = self.value(name)
            if self.last.get(name) != value.print_(True):
                self.last[name] = value.print_(True)
                changed[name] = value
        if changed:
            self.bus.emit_signal(
                None, PATH, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                GLib.Variant("(sa{sv}as)", (PLAYER, changed, [])))
