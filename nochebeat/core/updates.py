"""Buscar e instalar versiones nuevas desde GitHub, según cómo se instaló la app."""
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import nochebeat
from nochebeat import __version__
from nochebeat.core.runtime import frozen
from nochebeat.i18n import tr

REPO = "ronnypro1/nochebeat"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
USER_AGENT = f"NocheBeat/{__version__} (https://github.com/{REPO})"
PAGE = f"https://github.com/{REPO}/releases/latest"


def parse_version(text):
    """'v0.10.2' -> (0, 10, 2). Así 0.10.0 es más nueva que 0.9.0."""
    return tuple(int(n) for n in re.findall(r"\d+", str(text).split("-")[0]))


def is_newer(new, current=__version__):
    a, b = parse_version(new), parse_version(current)
    size = max(len(a), len(b))
    return a + (0,) * (size - len(a)) > b + (0,) * (size - len(b))


def release_from(data):
    """Lo que interesa de la respuesta de GitHub: versión, página y los instaladores."""
    assets = [a for a in data.get("assets", []) if str(a.get("name", "")).endswith(".deb")]
    named = [a for a in assets if a["name"] == "nochebeat_all.deb"]
    pick = (named or assets or [None])[0]
    images = [a for a in data.get("assets", [])
              if str(a.get("name", "")).endswith(".AppImage")]
    image = images[0] if images else None
    setups = [a for a in data.get("assets", [])
              if str(a.get("name", "")).endswith("-Setup.exe")]
    setup = setups[0] if setups else None
    return {
        "version": str(data.get("tag_name", "")).lstrip("v"),
        "page": data.get("html_url") or PAGE,
        "deb": pick["browser_download_url"] if pick else None,
        "appimage": image["browser_download_url"] if image else None,
        "windows": setup["browser_download_url"] if setup else None,
    }


def latest_release():
    request = urllib.request.Request(API, headers={"User-Agent": USER_AGENT,
                                                   "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return release_from(json.loads(response.read().decode("utf-8")))


def check():
    """La versión nueva si la hay, o None. Falla con una excepción si no hay internet."""
    release = latest_release()
    return release if release["version"] and is_newer(release["version"]) else None


def project_folder():
    return Path(nochebeat.__file__).resolve().parent.parent


def appimage_path():
    """Ruta del archivo .AppImage que se está ejecutando, o None."""
    path = os.environ.get("APPIMAGE", "")
    return path if path and Path(path).is_file() else None


def in_flatpak():
    return Path("/.flatpak-info").exists()


def install_kind():
    """'appimage', 'flatpak', 'windows' (instalador), 'portable' (zip de Windows), 'git'
    (carpeta clonada), 'deb', 'pipx' u 'other' (Arch, pip...)."""
    if appimage_path():
        return "appimage"
    if in_flatpak():
        return "flatpak"
    if frozen() and sys.platform == "win32":
        # el instalador deja unins000.exe junto al programa; el zip portable no
        return "windows" if (Path(sys.executable).parent / "unins000.exe").exists() else "portable"
    folder = project_folder()
    if (folder / ".git").exists():
        return "git"
    if str(folder).startswith("/usr/lib/python3"):
        return "deb"
    if "pipx" in sys.prefix:
        return "pipx"
    return "other"


KIND_NAMES = {"appimage": "AppImage", "flatpak": "Flatpak", "windows": "Windows", "portable": "Portable",
              "deb": ".deb", "pipx": "pipx", "git": "git"}


def version_label():
    """«0.8.0 · Flatpak»: la versión y cómo está instalada (sin sufijo si no se sabe)."""
    name = KIND_NAMES.get(install_kind())
    return f"{__version__} · {name}" if name else __version__


def _run(command, timeout=900):
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return False, tr("No se encontró «{command}».", command=command[0])
    except subprocess.TimeoutExpired:
        return False, tr("Tardó demasiado.")
    text = (done.stdout + done.stderr).strip()
    return done.returncode == 0, text.splitlines()[-1] if text else ""


def git_pull(folder):
    """Trae lo nuevo a la carpeta clonada, sin tocar cambios propios."""
    ok, message = _run(["git", "-C", str(folder), "pull", "--ff-only"], timeout=180)
    if not ok and not message:
        message = tr("No se pudo actualizar con git.")
    return ok, message


def download(url, destination, progress):
    """Baja un archivo avisando el avance (0 a 100)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(request, timeout=20) as response, open(destination, "wb") as out:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        while chunk := response.read(64 * 1024):
            out.write(chunk)
            done += len(chunk)
            if total:
                progress(min(99, done * 100 // total))
    return destination


def install_deb(path):
    """Instala el .deb con permiso de administrador (Android pide lo mismo con su ventana)."""
    return _run(["pkexec", "apt-get", "install", "-y", str(path)])


def update_appimage(release, progress):
    """Baja el AppImage nuevo y reemplaza el archivo que se está usando."""
    target = appimage_path()
    if not target:
        return False, tr("Esta instalación no se puede actualizar desde aquí.")
    if not release.get("appimage"):
        return False, tr("Esta versión no trae el AppImage.")
    target = Path(target)
    partial = target.with_name(target.name + ".nuevo")
    try:
        download(release["appimage"], partial, progress)
        partial.chmod(0o755)
        os.replace(partial, target)  # el programa en marcha sigue usando el archivo viejo
    except Exception as error:  # sin internet, sin permiso de escritura...
        partial.unlink(missing_ok=True)
        return False, tr("No se pudo descargar: {error}", error=error)
    return True, ""


SETUP_FLAGS = ["/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"]
_installer = None


def pending_installer():
    """El instalador de Windows ya descargado, listo para abrirse al reiniciar."""
    return _installer


def download_installer(release, cache_dir, progress):
    """Baja NocheBeat-Setup.exe; se ejecuta después, al cerrar la app (Windows no deja
    reemplazar un programa que está abierto)."""
    global _installer
    if not release.get("windows"):
        return False, tr("Esta versión no trae el instalador de Windows.")
    try:
        _installer = str(download(release["windows"], Path(cache_dir) / "NocheBeat-Setup.exe", progress))
    except Exception as error:  # sin internet, disco lleno...
        return False, tr("No se pudo descargar: {error}", error=error)
    return True, ""


def apply(release, cache_dir, progress):
    """Actualiza según cómo se instaló. Devuelve (ok, mensaje)."""
    kind = install_kind()
    progress(-1)
    if kind == "git":
        return git_pull(project_folder())
    if kind == "deb":
        if not release.get("deb"):
            return False, tr("Esta versión no trae el paquete .deb.")
        try:
            path = download(release["deb"], Path(cache_dir) / "nochebeat_all.deb", progress)
        except Exception as error:  # sin internet, disco lleno...
            return False, tr("No se pudo descargar: {error}", error=error)
        progress(-1)
        return install_deb(path)
    if kind == "appimage":
        return update_appimage(release, progress)
    if kind == "windows":
        return download_installer(release, cache_dir, progress)
    if kind == "pipx":
        return _run(["pipx", "install", "--force", f"git+https://github.com/{REPO}.git"])
    return False, tr("Esta instalación no se puede actualizar desde aquí.")
