# NocheBeat

🇪🇸 Español · 🇬🇧 [English](README.en.md)

Reproductor de música local para Linux y Windows, hecho con Python, PySide6 y mpv.

[![Descargar Windows](https://img.shields.io/badge/Descargar-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-Setup.exe)
[![Descargar .deb](https://img.shields.io/badge/Descargar-.deb-A81D33?style=for-the-badge&logo=debian&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb)
[![Descargar AppImage](https://img.shields.io/badge/Descargar-AppImage-2D7DD2?style=for-the-badge&logo=appimage&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-x86_64.AppImage)
[![Descargar Flatpak](https://img.shields.io/badge/Descargar-Flatpak-4A90D9?style=for-the-badge&logo=flatpak&logoColor=white)](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat.flatpak)

<sub>Un clic baja la última versión. Qué hacer después con cada archivo está más abajo, en [Instalar](#instalar).</sub>

![NocheBeat en acción](docs/demo.gif)

| Canciones | Listas de reproducción | Ajustes |
| --- | --- | --- |
| ![Canciones](docs/canciones.png) | ![Listas](docs/listas.png) | ![Ajustes](docs/ajustes.png) |

<sub>Las canciones y carátulas de las imágenes son inventadas, solo para la demostración.</sub>

## Instalar

### Windows 10 y 11 (64 bits)

Descarga [`NocheBeat-Setup.exe`](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-Setup.exe), ábrelo y sigue los pasos. No pide permisos de
administrador y trae todo lo que necesita (Python, Qt, mpv y ffmpeg).

El instalador todavía no está firmado digitalmente, así que Windows puede mostrar «Windows protegió su PC».
Es normal con programas nuevos: pulsa **Más información** y luego **Ejecutar de todos modos**.

También hay una versión **portable**: baja [`NocheBeat-Windows-portable.zip`](https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-Windows-portable.zip),
descomprímela y abre `NocheBeat.exe`, sin instalar nada. Limitaciones de esta versión: todavía no responde a las
teclas multimedia ni muestra controles en el panel de volumen de Windows (MPRIS es solo de Linux).

### Ubuntu, Debian, Linux Mint, Pop!_OS (.deb)

Necesita Ubuntu 24.04 o Debian 13 (o más nuevos). Baja el paquete de la
[última versión](https://github.com/ronnypro1/nochebeat/releases/latest) e instálalo; `apt` pone solo lo que falte:

    curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb
    sudo apt install ./nochebeat_all.deb

Luego busca **NocheBeat** en el menú de aplicaciones.

### Cualquier distro (AppImage)

Un solo archivo que trae todo lo que necesita (Python, Qt, mpv y ffmpeg). Descárgalo de la
[última versión](https://github.com/ronnypro1/nochebeat/releases/latest), dale permiso y ábrelo:

    curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/NocheBeat-x86_64.AppImage
    chmod +x NocheBeat-x86_64.AppImage
    ./NocheBeat-x86_64.AppImage

Se actualiza desde la propia app (barra "Actualizar"). Para tener acceso directo en el menú puedes usar
[Gear Lever](https://flathub.org/apps/it.mijorus.gearlever) o AppImageLauncher. Si tu sistema es muy nuevo y
falla por FUSE, usa `./NocheBeat-x86_64.AppImage --appimage-extract-and-run`.

### Flatpak

Descarga `NocheBeat.flatpak` de la [última versión](https://github.com/ronnypro1/nochebeat/releases/latest) e instálalo
(necesita [Flathub](https://flathub.org/setup) activado, porque de ahí baja KDE Platform):

    flatpak install --user NocheBeat.flatpak
    flatpak run io.github.ronnypro1.NocheBeat

Limitaciones de esta versión: todavía no tiene los controles de la barra del sistema (MPRIS), y al cambiar el
idioma hay que cerrar y abrir la app a mano. Para actualizar, instala el `.flatpak` nuevo encima.

### Arch, CachyOS, Manjaro

    sudo pacman -S --needed pyside6 qt6-svg mpv python-mpv python-mutagen python-numpy ffmpeg python-gobject
    git clone https://github.com/ronnypro1/nochebeat.git && cd nochebeat
    python install.py

O como paquete: `cd packaging/arch && makepkg -si`.

### Fedora y otras distribuciones

Instala `mpv` (con su librería), `ffmpeg` y Python 3.10 o más nuevo. En Fedora, `ffmpeg` viene de
[RPM Fusion](https://rpmfusion.org). Después:

    sudo dnf install pipx        # o el gestor de tu distro
    pipx ensurepath
    pipx install "git+https://github.com/ronnypro1/nochebeat.git"
    nochebeat

Para el control desde la barra del sistema (MPRIS) instala también `PyGObject` con el gestor de tu distro
(`python3-gobject` en Fedora).

### Desde el código

    git clone https://github.com/ronnypro1/nochebeat.git && cd nochebeat
    python run.py            # abrir
    python install.py        # añadir al menú de aplicaciones

## Actualizar

La forma más rápida según cómo lo instalaste:

| Instalación | Comando |
| --- | --- |
| Windows (instalador) | Desde la app (barra "Actualizar"), o baja el `NocheBeat-Setup.exe` nuevo y ábrelo |
| Windows (portable) | Baja el zip nuevo y reemplaza la carpeta |
| AppImage | Desde la app (barra "Actualizar"), o baja el archivo nuevo |
| Flatpak | Instala el `NocheBeat.flatpak` nuevo encima |
| .deb (Ubuntu, Debian, Mint) | `curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb && sudo apt install ./nochebeat_all.deb` |
| Desde el código (git) | `cd nochebeat && git pull` |
| pipx | `pipx install --force "git+https://github.com/ronnypro1/nochebeat.git"` |
| Paquete de Arch | `cd packaging/arch && makepkg -si` (después de `git pull`) |

### Actualizar desde el programa (desde la 0.3.0)

Al abrir, NocheBeat revisa GitHub. Si hay una versión nueva aparece una barra arriba con **Actualizar**:

- Instalación desde el código (git): hace `git pull` solo.
- .deb: descarga el paquete y lo instala (te pide la contraseña del sistema).
- pipx: reinstala el paquete.
- AppImage: baja el archivo nuevo y reemplaza el actual.
- Windows (instalador): baja el instalador nuevo y, al pulsar **Reiniciar**, se instala solo y abre la app. La versión portable te lleva a GitHub.
- Flatpak, paquete de Arch u otra: te lleva a GitHub con las instrucciones.

Al terminar pulsa **Reiniciar** y listo. Puedes apagar el aviso automático o buscar a mano en *Ajustes → Actualizaciones*. La versión 0.2.0 todavía no trae esto, así que pasar a la 0.3.0 se hace una vez con la tabla de arriba.

Tus favoritos, listas y ajustes se conservan al actualizar. Para ver qué versión tienes: `python -c "import nochebeat; print(nochebeat.__version__)"`.

## Desinstalar

Windows: *Configuración → Aplicaciones → NocheBeat → Desinstalar* (la versión portable se borra con su carpeta).

    sudo apt remove nochebeat        # .deb
    pipx uninstall nochebeat         # pipx
    python install.py --remove       # quita el acceso directo del menú (desde el código)

## Funciones

- Abrir una carpeta de música (incluye subcarpetas)
- Diseño neón con la carátula de fondo y progreso en forma de onda
- Buscador, modo aleatorio y atajos: Espacio, ← →, Ctrl+F
- Reproducir, pausar, anterior, siguiente, progreso y volumen
- Repetir: no, lista, cola o canción
- Cola: clic derecho sobre una canción, "Añadir a la cola"
- Favoritos: corazón bajo la carátula, Ctrl+D o clic derecho
- Listas de reproducción: crear, renombrar, borrar y añadir canciones (botón + o clic derecho)
- Favoritos y listas se guardan en `~/.local/share/nochebeat/listas.json`
- Carátula incrustada o `cover.jpg`
- Letras sincronizadas: resalta la línea que suena y puedes hacer clic en una para saltar a ella. Lee la
  letra del archivo (MP3, FLAC, Ogg/Opus, M4A) o de un `.lrc` con el mismo nombre; si no hay, puede
  buscarla en [LRCLIB](https://lrclib.net) (opcional, apagado por defecto)
- Favoritos tiene pestañas **Recientes** y **Más escuchadas** (una canción cuenta tras 30 s sonando)
- El buscador encuentra por título, artista, álbum o carpeta
- La cola se reordena arrastrando (o con clic derecho: subir, bajar, quitar)
- Icono opcional en la bandeja del sistema con pausa, anterior y siguiente; puede seguir sonando al cerrar la ventana (Ajustes)
- Aviso de versión nueva con una notificación del sistema (una vez por versión, si la ventana no está a la vista)
- **Radio por internet** (sección «Radio»), con el directorio abierto [radio-browser.info](https://www.radio-browser.info):
  - Busca por nombre, país y género; ordena por popularidad o de la A a la Z
  - Favoritas con orden propio, y recuerda la última emisora, la pestaña, el género y el orden
  - Muestra el logo de cada emisora y el título de la canción que suena; el visualizador y la onda se mueven con la radio
  - «Revisar favoritas» marca las que ya no responden; copiar lo que suena
  - **Grabar** una emisora a MP3 en `Música/NocheBeat/Grabaciones` (solo para uso personal: respeta los derechos de autor de tu país)
  - Las listas se guardan 6 horas para gastar menos internet. Las favoritas están en `~/.local/share/nochebeat/radio.json`
  - Buscar logos en Google es opcional (Ajustes)
- Recuerda la última canción y el segundo donde te quedaste
- Temporizador para dormir (15 minutos a 2 horas)
- Visualizador de 48 barras finas con tres formas (barras, bloques, espejo) y cuatro colores (degradado, tu color, arcoíris, por altura), y tres temas: neón (oscuro), negro y claro. Todo en Ajustes
- Álbumes y Carpetas: cuadrículas con carátula; al abrir una ves sus canciones y suenan en ese orden (Esc o «Volver» regresa)
- Eliminar una canción del disco: clic derecho → «Eliminar del disco…». Pide confirmación y la manda a la papelera, así que se puede recuperar
- Orden de la lista: título, artista o recientes
- Visualizador que sigue el audio
- Ecualizador de graves, medios y agudos
- Color de la interfaz según la carátula
- Ajustes: 14 colores neón o uno propio, visualizador, columnas y lista compacta
- MPRIS: control desde la barra del sistema y teclas multimedia
- Español e inglés: *Ajustes → Idioma / Language* (Automático, Español o English). Al cambiarlo, la app ofrece reiniciar

## Estructura

    nochebeat/
      app.py          arranque
      config.py       valores comunes
      i18n.py         idiomas (textos en español + traducción al inglés)
      core/           lógica sin interfaz: biblioteca, listas, historial, radio, audio
      ui/             ventana, paneles, tema e iconos
      integrations/   conexión con el sistema (MPRIS)
      assets/         icono
    packaging/        .deb, AppImage, Flatpak, instalador de Windows y PKGBUILD de Arch
    docs/             imágenes del README
    tests/            pruebas de la lógica

## Pruebas

    python -m unittest discover -s tests -t .

## Code signing policy

Firma de código gratuita de [SignPath.io](https://signpath.io), con certificado de [SignPath Foundation](https://signpath.org).

- Los instaladores de Windows todavía no están firmados. Se firmarán cuando SignPath Foundation apruebe el proyecto.
- **Autor, revisor y aprobador:** [ronnypro1](https://github.com/ronnypro1). Cada versión firmada se construye en GitHub Actions desde este código y se aprueba a mano.
- **Privacidad:** NocheBeat no recopila datos personales ni usa cuentas. Se conecta a internet solo para: saber si hay una versión nueva (GitHub); la **Radio** (el directorio radio-browser.info y la dirección de cada emisora que escuchas); y, **solo si lo activas**, las letras en internet (lrclib.net: título y artista) y los logos de radio vía Google (el sitio web de la emisora). Todo lo demás (biblioteca, listas, historial y favoritos) queda en tu equipo.

## Licencia

Copyright (C) 2026 ronnypro1. NocheBeat es software libre: puedes usarlo, estudiarlo, copiarlo y mejorarlo
bajo los términos de la [GNU GPL v3](LICENSE). Si publicas una versión modificada, debe seguir con la misma licencia
y con su código disponible.
