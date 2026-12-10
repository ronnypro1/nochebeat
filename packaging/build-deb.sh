#!/bin/sh
# Construye el paquete .deb (Ubuntu, Debian, Linux Mint, Pop!_OS...).
# Uso:  sh packaging/build-deb.sh        deja los archivos en dist/
set -e
cd "$(dirname "$0")/.."
VERSION=$(python3 -c "import re; print(re.search(r'__version__ = \"(.+?)\"', open('nochebeat/__init__.py').read()).group(1))")
NAME="nochebeat_${VERSION}_all"
ROOT="build/$NAME"
rm -rf "$ROOT"
mkdir -p "$ROOT/DEBIAN" "$ROOT/usr/bin" "$ROOT/usr/lib/python3/dist-packages" \
         "$ROOT/usr/share/applications" "$ROOT/usr/share/icons/hicolor/scalable/apps" \
         "$ROOT/usr/share/doc/nochebeat"

cp -r nochebeat "$ROOT/usr/lib/python3/dist-packages/nochebeat"
find "$ROOT" -name __pycache__ -type d -prune -exec rm -rf {} +
cp nochebeat/assets/nochebeat.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/nochebeat.svg"
cp LICENSE "$ROOT/usr/share/doc/nochebeat/copyright"

cat > "$ROOT/usr/bin/nochebeat" <<'LAUNCHER'
#!/bin/sh
exec python3 -c 'from nochebeat.app import main; main()' "$@"
LAUNCHER
chmod 755 "$ROOT/usr/bin/nochebeat"

cat > "$ROOT/usr/share/applications/nochebeat.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=NocheBeat
Comment=Reproductor de música local
Comment[en]=Local music player
Exec=nochebeat
Icon=nochebeat
Terminal=false
Categories=AudioVideo;Audio;Player;
Keywords=música;reproductor;letras;
Keywords[en]=music;player;lyrics;
StartupWMClass=nochebeat
DESKTOP

SIZE=$(du -sk "$ROOT/usr" | cut -f1)
cat > "$ROOT/DEBIAN/control" <<CONTROL
Package: nochebeat
Version: $VERSION
Architecture: all
Maintainer: ronnypro1 <ronnypro1@users.noreply.github.com>
Section: sound
Priority: optional
Installed-Size: $SIZE
Homepage: https://github.com/ronnypro1/nochebeat
Depends: python3 (>= 3.10), python3-pyside6.qtcore, python3-pyside6.qtgui, python3-pyside6.qtwidgets, python3-pyside6.qtsvg, python3-mpv, python3-mutagen, python3-numpy, ffmpeg
Recommends: python3-gi
Description: Reproductor de música local con diseño neón
 NocheBeat reproduce la música de una carpeta con carátula de fondo,
 visualizador, ecualizador, letras sincronizadas, favoritos, listas de
 reproducción, cola y control desde la barra del sistema (MPRIS).
CONTROL

cat > "$ROOT/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
python3 -m compileall -q /usr/lib/python3/dist-packages/nochebeat || true
exit 0
POSTINST
cat > "$ROOT/DEBIAN/prerm" <<'PRERM'
#!/bin/sh
set -e
find /usr/lib/python3/dist-packages/nochebeat -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
exit 0
PRERM
chmod 755 "$ROOT/DEBIAN/postinst" "$ROOT/DEBIAN/prerm"

mkdir -p dist
dpkg-deb --root-owner-group --build "$ROOT" "dist/$NAME.deb" >/dev/null
# Con un nombre fijo, el enlace "latest/download/nochebeat_all.deb" siempre apunta a lo último.
cp "dist/$NAME.deb" dist/nochebeat_all.deb
echo "Listo: dist/$NAME.deb"
