# NocheBeat

🇪🇸 [Español](README.md) · 🇬🇧 English

A local music player for Linux and Windows, built with Python, PySide6 and mpv.

[![Download Windows](https://img.shields.io/badge/Download-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-Setup.exe)
[![Download .deb](https://img.shields.io/badge/Download-.deb-A81D33?style=for-the-badge&logo=debian&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb)
[![Download AppImage](https://img.shields.io/badge/Download-AppImage-2D7DD2?style=for-the-badge&logo=appimage&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-x86_64.AppImage)
[![Download Flatpak](https://img.shields.io/badge/Download-Flatpak-4A90D9?style=for-the-badge&logo=flatpak&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat.flatpak)

<sub>One click downloads the latest version. What to do with each file is further down, in [Install](#install).</sub>

![NocheBeat in action](docs/demo.gif)

| Songs | Playlists | Settings |
| --- | --- | --- |
| ![Songs](docs/canciones.png) | ![Playlists](docs/listas.png) | ![Settings](docs/ajustes.png) |

<sub>The songs and covers in the images are made up, for demonstration only. The screenshots show the Spanish interface.</sub>

## Install

### Windows 10 and 11 (64-bit)

Download [`NocheBeat-Setup.exe`](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-Setup.exe), open it and follow the steps. It does not ask for
administrator rights and includes everything it needs (Python, Qt, mpv and ffmpeg).

The installer is not digitally signed yet, so Windows may show "Windows protected your PC". That is normal for
new programs: click **More info** and then **Run anyway**.

There is also a **portable** version: download [`NocheBeat-Windows-portable.zip`](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-Windows-portable.zip),
unzip it and open `NocheBeat.exe`, no installation needed. Limits of this version: it does not respond to media
keys yet and does not show controls in the Windows volume panel (MPRIS is Linux only).

### Ubuntu, Debian, Linux Mint, Pop!_OS (.deb)

Needs Ubuntu 24.04 or Debian 13 (or newer). Download the package from the
[latest release](https://github.com/ronnypro1/nochebeat/releases/latest) and install it; `apt` adds whatever is missing:

    curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb
    sudo apt install ./nochebeat_all.deb

Then look for **NocheBeat** in the applications menu.

### Any distro (AppImage)

A single file with everything it needs (Python, Qt, mpv and ffmpeg). Download it from the
[latest release](https://github.com/ronnypro1/nochebeat/releases/latest), make it executable and run it:

    curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-x86_64.AppImage
    chmod +x NocheBeat-x86_64.AppImage
    ./NocheBeat-x86_64.AppImage

It updates from inside the app ("Update" bar). For a menu entry you can use
[Gear Lever](https://flathub.org/apps/it.mijorus.gearlever) or AppImageLauncher. If your system is very new and
fails because of FUSE, run `./NocheBeat-x86_64.AppImage --appimage-extract-and-run`.

### Flatpak

Download `NocheBeat.flatpak` from the [latest release](https://github.com/ronnypro1/nochebeat/releases/latest) and install it
(it needs [Flathub](https://flathub.org/setup) enabled, because KDE Platform comes from there):

    flatpak install --user NocheBeat.flatpak
    flatpak run io.github.ronnypro1.NocheBeat

Limits of this version: it does not have the system bar controls (MPRIS) yet, and after changing the language you
have to close and open the app by hand. To update, install the new `.flatpak` over the old one.

### Arch, CachyOS, Manjaro

    sudo pacman -S --needed pyside6 qt6-svg mpv python-mpv python-mutagen python-numpy ffmpeg python-gobject
    git clone https://github.com/ronnypro1/nochebeat.git && cd nochebeat
    python install.py

Or as a package: `cd packaging/arch && makepkg -si`.

### Fedora and other distributions

Install `mpv` (with its library), `ffmpeg` and Python 3.10 or newer. On Fedora, `ffmpeg` comes from
[RPM Fusion](https://rpmfusion.org). Then:

    sudo dnf install pipx        # or your distro's package manager
    pipx ensurepath
    pipx install "git+https://github.com/ronnypro1/nochebeat.git"
    nochebeat

For control from the system bar (MPRIS), also install `PyGObject` with your distro's package manager
(`python3-gobject` on Fedora).

### From source

    git clone https://github.com/ronnypro1/nochebeat.git && cd nochebeat
    python run.py            # run
    python install.py        # add to the applications menu

## Update

The fastest way depends on how you installed it:

| Installation | Command |
| --- | --- |
| Windows (installer) | From the app ("Update" bar), or download the new `NocheBeat-Setup.exe` and open it |
| Windows (portable) | Download the new zip and replace the folder |
| AppImage | From the app ("Update" bar), or download the new file |
| Flatpak | Install the new `NocheBeat.flatpak` over the old one |
| .deb (Ubuntu, Debian, Mint) | `curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb && sudo apt install ./nochebeat_all.deb` |
| From source (git) | `cd nochebeat && git pull` |
| pipx | `pipx install --force "git+https://github.com/ronnypro1/nochebeat.git"` |
| Arch package | `cd packaging/arch && makepkg -si` (after `git pull`) |

### Update from inside the app (since 0.3.0)

When it opens, NocheBeat checks GitHub. If there is a new version, a bar appears at the top with **Update**:

- Source install (git): runs `git pull` for you.
- .deb: downloads the package and installs it (it asks for your system password).
- pipx: reinstalls the package.
- AppImage: downloads the new file and replaces the current one.
- Windows (installer): downloads the new installer and, when you press **Restart**, it installs by itself and opens the app. The portable version takes you to GitHub.
- Flatpak, Arch package or other: takes you to GitHub with the instructions.

When it finishes, press **Restart** and you are done. You can turn off the automatic notice or check by hand in *Settings → Check for updates*.

Your favorites, playlists and settings are kept when you update. To see which version you have: `python -c "import nochebeat; print(nochebeat.__version__)"`.

## Uninstall

Windows: *Settings → Apps → NocheBeat → Uninstall* (the portable version is deleted with its folder).

    sudo apt remove nochebeat        # .deb
    pipx uninstall nochebeat         # pipx
    python install.py --remove       # removes the menu shortcut (from source)

## Features

- Open a music folder (subfolders included)
- Neon design with the cover as background and a waveform progress bar
- Search, shuffle and shortcuts: Space, ← →, Ctrl+F
- Play, pause, previous, next, progress and volume
- Repeat: off, list, queue or song
- Queue: right-click a song, "Add to queue"
- Favorites: heart under the cover, Ctrl+D or right-click
- Playlists: create, rename, delete and add songs (+ button or right-click)
- Favorites and playlists are saved in `~/.local/share/nochebeat/listas.json`
- Embedded cover or `cover.jpg`
- Synced lyrics: highlights the line that is playing and you can click a line to jump to it. It reads the lyrics from
  the file (MP3, FLAC, Ogg/Opus, M4A) or from a `.lrc` file with the same name; if there are none, it can look
  them up on [LRCLIB](https://lrclib.net) (optional, off by default)
- Remembers the last song and the second where you left off
- Sleep timer (15 minutes to 2 hours)
- 48-bar visualizer with three shapes (bars, blocks, mirror) and four colors (gradient, your color, rainbow, by height), and three themes: neon (dark), black and light. All in Settings
- Albums and Folders: grids with covers; open one to see its songs, which play in that order (Esc or "Back" goes back)
- Delete a song from disk: right-click → "Delete from disk…". It asks for confirmation and moves the file to the trash, so it can be restored
- List order: title, artist or recent
- Visualizer that follows the audio
- Favorites has **Recent** and **Most played** tabs (a song counts after 30 s of playing)
- Search finds by title, artist, album or folder
- The queue can be reordered by dragging (or right-click: move up, move down, remove)
- Optional system tray icon with pause, previous and next; it can keep playing when you close the window (Settings)
- New-version notice as a system notification (once per version, when the window is not in view)
- **Internet radio** (“Radio” section), using the open [radio-browser.info](https://www.radio-browser.info) directory:
  - Search by name, country and genre; sort by popularity or A-Z
  - Favorites with your own order; remembers the last station, tab, genre and sort order
  - Shows each station's logo and the live song title; the visualizer and the waveform move with the radio
  - “Check favorites” marks the ones that no longer respond; copy what is playing
  - **Record** a station to MP3 in `Music/NocheBeat/Recordings` (personal use only: respect copyright law in your country)
  - Lists are cached for 6 hours to save data. Favorites live in `~/.local/share/nochebeat/radio.json`
  - Logo lookup on Google is optional (Settings)
- Bass, mids and treble equalizer
- Interface color from the cover
- Settings: 14 neon colors or your own, visualizer, columns and compact list
- MPRIS: control from the system bar and media keys
- Spanish and English: *Settings → Idioma / Language* (Automatic, Spanish or English). After changing it the app offers to restart

## Structure

    nochebeat/
      app.py          startup
      config.py       shared values
      i18n.py         languages (Spanish base text + English translations)
      core/           logic without interface: library, lists, history, radio, audio
      ui/             window, panels, theme and icons
      integrations/   system connection (MPRIS)
      assets/         icon
    packaging/        .deb, AppImage, Flatpak, Windows installer and Arch PKGBUILD
    docs/             README images
    tests/            logic tests

## Tests

    python -m unittest discover -s tests -t .

## Privacy

NocheBeat collects no personal data and uses no accounts. It goes online only to: check for a new version (GitHub); **Radio** (the radio-browser.info directory and the address of each station you listen to); and, **only if you turn them on**, online lyrics (lrclib.net: title and artist) and radio logos through Google (the station's website). Everything else (library, lists, history and favorites) stays on your computer.

## License

Copyright (C) 2026 ronnypro1. NocheBeat is free software: you can use, study, copy and improve it under the terms of the
[GNU GPL v3](LICENSE). If you publish a modified version, it must keep the same license and its source code must be available.
