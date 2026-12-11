"""Arma NocheBeat para Windows: carpeta con el .exe, zip portable e instalador.

Necesita en --deps una carpeta con `libmpv-2.dll` y `ffmpeg.exe`, y PyInstaller
instalado. Si Inno Setup (ISCC) no está, se omite el instalador.

    python packaging/windows/build.py --deps build/windows/deps
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = ROOT / "build" / "windows"
DIST = ROOT / "dist"


def version():
    text = (ROOT / "nochebeat" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__\s*=\s*"([^"]+)"', text).group(1)


def find_iscc():
    found = shutil.which("iscc")
    if found:
        return found
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
                 os.environ.get("LOCALAPPDATA")):
        if base:
            for candidate in (Path(base) / "Inno Setup 6" / "ISCC.exe",
                              Path(base) / "Programs" / "Inno Setup 6" / "ISCC.exe"):
                if candidate.exists():
                    return str(candidate)
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deps", required=True, help="carpeta con libmpv-2.dll y ffmpeg.exe")
    parser.add_argument("--skip-installer", action="store_true")
    args = parser.parse_args()
    deps = Path(args.deps).resolve()
    for name in ("libmpv-2.dll", "ffmpeg.exe"):
        if not (deps / name).is_file():
            sys.exit(f"Falta {name} en {deps}")

    shutil.rmtree(BUILD / "dist", ignore_errors=True)
    shutil.rmtree(BUILD / "work", ignore_errors=True)
    DIST.mkdir(exist_ok=True)
    sep = os.pathsep  # PyInstaller separa origen y destino con ; en Windows
    print("==> PyInstaller")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
        "--name", "NocheBeat", "--icon", str(HERE / "nochebeat.ico"),
        "--paths", str(ROOT),
        "--distpath", str(BUILD / "dist"), "--workpath", str(BUILD / "work"),
        "--specpath", str(BUILD),
        "--add-data", f"{ROOT / 'nochebeat' / 'assets'}{sep}nochebeat/assets",
        "--add-binary", f"{deps / 'libmpv-2.dll'}{sep}.",
        "--add-binary", f"{deps / 'ffmpeg.exe'}{sep}.",
        "--hidden-import", "PySide6.QtSvg",
        "--exclude-module", "tkinter",
        str(ROOT / "run.py"),
    ], check=True)

    app = BUILD / "dist" / "NocheBeat"
    # Qt trae cosas que NocheBeat no usa; quitarlas ahorra unos MB al instalador
    for pattern in ("translations", "Qt6Pdf*", "Qt6Qml*", "Qt6Quick*", "Qt6VirtualKeyboard*"):
        for leftover in app.glob(f"_internal/PySide6/**/{pattern}"):
            shutil.rmtree(leftover) if leftover.is_dir() else leftover.unlink()
    shutil.copy(HERE / "THIRD-PARTY.txt", app / "THIRD-PARTY.txt")
    shutil.copy(ROOT / "LICENSE", app / "LICENSE.txt")

    print("==> Zip portable")
    zip_base = DIST / "NocheBeat-Windows-portable"
    shutil.make_archive(str(zip_base), "zip", root_dir=BUILD / "dist", base_dir="NocheBeat")

    if args.skip_installer:
        return
    iscc = find_iscc()
    if not iscc:
        sys.exit("No encuentro Inno Setup (ISCC.exe). Instálalo o usa --skip-installer.")
    print("==> Instalador")
    subprocess.run([iscc, f"/DAppVersion={version()}", str(HERE / "nochebeat.iss")], check=True)
    print("Listo:", *sorted(p.name for p in DIST.glob("NocheBeat-*")))


if __name__ == "__main__":
    main()
