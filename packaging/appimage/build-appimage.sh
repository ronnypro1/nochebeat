#!/bin/sh
# Arma NocheBeat-x86_64.AppImage en dist/.
# Pide: uv (pip install uv), patchelf, libmpv, ffmpeg y las librerías de Qt/xcb del sistema.
# En Ubuntu/Debian:  sudo apt install patchelf libmpv2 ffmpeg libxcb-cursor0 \
#   libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 \
#   libxcb-shape0 libxcb-xkb1 libxkbcommon-x11-0
# Conviene armarlo en una distro vieja (Ubuntu 22.04): así corre también en las nuevas.
set -eu
cd "$(dirname "$0")/../.."
ROOT=$(pwd)
[ "$(uname -m)" = "x86_64" ] || { echo "Solo x86_64 por ahora." >&2; exit 1; }

BUILD="$ROOT/build/appimage"
APPDIR="$BUILD/NocheBeat.AppDir"
TOOLS="$BUILD/tools"
ID=io.github.ronnypro1.NocheBeat
OUT="$ROOT/dist/NocheBeat-x86_64.AppImage"
export APPIMAGE_EXTRACT_AND_RUN=1   # las herramientas corren sin FUSE (sirve en CI)

rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr" "$TOOLS" "$ROOT/dist"

fetch() {  # fetch URL ARCHIVO
    [ -x "$2" ] || { curl -fsSL "$1" -o "$2" && chmod +x "$2"; }
}
fetch https://github.com/linuxdeploy/linuxdeploy/releases/download/continuous/linuxdeploy-x86_64.AppImage "$TOOLS/linuxdeploy"
fetch https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage "$TOOLS/appimagetool"

echo "==> libmpv, ffmpeg y librerías de Qt del sistema"
find_lib() { ldconfig -p | awk -v n="$1" '$1 == n && /x86-64/ {print $NF; exit}'; }
LIBMPV=$(find_lib libmpv.so.2); [ -n "$LIBMPV" ] || LIBMPV=$(find_lib libmpv.so.1)
[ -n "$LIBMPV" ] || { echo "No encuentro libmpv (instala libmpv2 o libmpv1)." >&2; exit 1; }
FFMPEG=$(command -v ffmpeg) || { echo "Falta ffmpeg." >&2; exit 1; }
EXTRA=""
for so in libxcb-cursor.so.0 libxcb-icccm.so.4 libxcb-image.so.0 libxcb-keysyms.so.1 \
          libxcb-randr.so.0 libxcb-render-util.so.0 libxcb-shape.so.0 libxcb-xkb.so.1 \
          libxkbcommon-x11.so.0; do
    path=$(find_lib "$so")
    [ -n "$path" ] && EXTRA="$EXTRA --library $path" || echo "aviso: falta $so"
done
# Se hace ANTES de copiar Python y Qt: linuxdeploy revisa todo lo que hay en AppDir y
# fallaría con librerías que a propósito se esperan del sistema (Tcl/Tk, Wayland...).
# shellcheck disable=SC2086
"$TOOLS/linuxdeploy" --appdir "$APPDIR" --library "$LIBMPV" --executable "$FFMPEG" $EXTRA
# python-mpv busca "libmpv"; dejamos un nombre fijo para AppRun
ls "$APPDIR"/usr/lib/libmpv.so*

echo "==> Python portátil"
uv python install 3.12
PYBIN=$(uv python find 3.12)
PYPREFIX=$(dirname "$(dirname "$(readlink -f "$PYBIN")")")
cp -a "$PYPREFIX/." "$APPDIR/usr/"
rm -f "$APPDIR/usr/lib/python3.12/EXTERNALLY-MANAGED"
PY="$APPDIR/usr/bin/python3"

echo "==> Paquetes de Python"
"$PY" -m pip install --no-warn-script-location --disable-pip-version-check \
    -r "$ROOT/packaging/appimage/requirements.txt"
# --no-deps: el proyecto pide "PySide6" completo y aquí basta PySide6-Essentials (mucho más liviano)
"$PY" -m pip install --no-warn-script-location --disable-pip-version-check --no-deps "$ROOT"

echo "==> Quitando lo que no se usa"
SITE=$("$PY" -c "import sysconfig; print(sysconfig.get_paths()['purelib'])")
PYLIB="$APPDIR/usr/lib/python3.12"
rm -rf "$PYLIB/test" "$PYLIB/idlelib" "$PYLIB/tkinter" "$PYLIB/turtledemo" "$PYLIB/lib2to3" \
       "$PYLIB"/config-* "$APPDIR/usr/include" "$APPDIR/usr/share/man" \
       "$APPDIR"/usr/lib/tcl* "$APPDIR"/usr/lib/tk* "$APPDIR"/usr/lib/itcl* \
       "$APPDIR"/usr/lib/libtcl* "$APPDIR"/usr/lib/libtk* "$APPDIR"/usr/lib/pkgconfig
for name in _tkinter _dbm _gdbm _curses _curses_panel _sqlite3 readline nis ossaudiodev \
            spwd _crypt "xxlimited*" "_test*" _ctypes_test _xxtestfuzz; do
    rm -f "$PYLIB"/lib-dynload/$name.cpython-*.so
done
rm -rf "$SITE"/pip* "$SITE"/setuptools* "$SITE"/pkg_resources "$SITE"/wheel*
QT="$SITE/PySide6"
rm -rf "$QT/examples" "$QT/include" "$QT/typesystems" "$QT/glue" "$QT/scripts" \
       "$QT/Qt/qml" "$QT/Qt/translations" "$QT/Qt/metatypes" "$QT/Qt/libexec" \
       "$QT/Qt/plugins/designer" "$QT/Qt/plugins/qmltooling" "$QT/Qt/plugins/sqldrivers" \
       "$QT/Qt/plugins/scenegraph" "$QT/Qt/plugins/qmllint" "$QT/Qt/plugins/qmlls"
for name in Qml Quick Pdf Designer Help Test Sql UiTools; do
    rm -f "$QT"/Qt/lib/libQt6${name}*.so* "$QT"/Qt${name}*.so "$QT"/Qt${name}*.pyi
done
rm -f "$QT"/designer "$QT"/pyside6-* "$QT"/lupdate "$QT"/lrelease "$QT"/uic "$QT"/rcc \
      "$QT"/qmllint "$QT"/qmlformat "$QT"/qmlls "$QT"/assistant "$QT"/svgtoqml "$QT"/balsam* \
      "$QT"/qsb "$QT"/qmltyperegistrar "$QT"/qmlimportscanner "$QT"/lconvert "$QT"/linguist
find "$APPDIR" -name "__pycache__" -type d -prune -exec rm -rf {} +

echo "==> Acceso directo, icono y arranque"
install -Dm644 "$ROOT/nochebeat/assets/nochebeat.svg" "$APPDIR/$ID.svg" 2>/dev/null \
    || install -Dm644 "$(ls "$ROOT"/nochebeat/assets/*.svg | head -1)" "$APPDIR/$ID.svg"
install -Dm644 "$APPDIR/$ID.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/$ID.svg"
# .DirIcon debe ser un PNG de verdad (appimagetool rechaza un enlace a SVG)
install -Dm644 "$ROOT/packaging/appimage/nochebeat-256.png" "$APPDIR/.DirIcon"
install -Dm644 "$ROOT/packaging/appimage/nochebeat-256.png" "$APPDIR/usr/share/icons/hicolor/256x256/apps/$ID.png"
install -Dm644 "$ROOT/packaging/linux/$ID.desktop" "$APPDIR/$ID.desktop"
install -Dm644 "$ROOT/packaging/linux/$ID.desktop" "$APPDIR/usr/share/applications/$ID.desktop"
install -Dm644 "$ROOT/packaging/linux/$ID.metainfo.xml" "$APPDIR/usr/share/metainfo/$ID.metainfo.xml"
install -m755 "$ROOT/packaging/appimage/AppRun" "$APPDIR/AppRun"
"$PY" -m compileall -q -j 0 "$APPDIR/usr/lib/python3.12" || true   # arranque más rápido

echo "==> Empaquetando"
rm -f "$OUT"
# Información de actualización: AppImageUpdate y otras herramientas buscan aquí la versión nueva.
# Con zsyncmake instalado (paquete «zsync») también se crea el .zsync que va junto al AppImage.
UPDATE="gh-releases-zsync|ronnypro1|nochebeat|latest|NocheBeat-x86_64.AppImage.zsync"
rm -f "$OUT.zsync" "$ROOT/NocheBeat-x86_64.AppImage.zsync"
if command -v zsyncmake >/dev/null 2>&1; then
    ARCH=x86_64 "$TOOLS/appimagetool" --no-appstream -u "$UPDATE" "$APPDIR" "$OUT"
    # appimagetool deja el .zsync en la carpeta actual: se pasa junto al AppImage
    [ -f "$ROOT/NocheBeat-x86_64.AppImage.zsync" ] && mv "$ROOT/NocheBeat-x86_64.AppImage.zsync" "$OUT.zsync"
else
    echo "Aviso: sin zsyncmake no se crea el .zsync (sudo apt install zsync)." >&2
    ARCH=x86_64 "$TOOLS/appimagetool" --no-appstream -u "$UPDATE" "$APPDIR" "$OUT"
fi
ls -lh "$OUT" "$OUT.zsync" 2>/dev/null || ls -lh "$OUT"
