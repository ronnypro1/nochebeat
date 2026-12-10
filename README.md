# NocheBeat

🇪🇸 Español · 🇬🇧 [English](README.en.md)

Reproductor de música local para Linux, hecho con Python, PySide6 y mpv.

![NocheBeat en acción](docs/demo.gif)

| Canciones | Listas de reproducción | Ajustes |
| --- | --- | --- |
| ![Canciones](docs/canciones.png) | ![Listas](docs/listas.png) | ![Ajustes](docs/ajustes.png) |

<sub>Las canciones y carátulas de las imágenes son inventadas, solo para la demostración.</sub>

## Instalar

### Ubuntu, Debian, Linux Mint, Pop!_OS (.deb)

Necesita Ubuntu 24.04 o Debian 13 (o más nuevos). Baja el paquete de la
[última versión](https://github.com/ronnypro1/nochebeat/releases/latest) e instálalo; `apt` pone solo lo que falte:

    curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb
    sudo apt install ./nochebeat_all.deb

Luego busca **NocheBeat** en el menú de aplicaciones.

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
| .deb (Ubuntu, Debian, Mint) | `curl -LO https://github.com/ronnypro1/nochebeat/releases/latest/download/nochebeat_all.deb && sudo apt install ./nochebeat_all.deb` |
| Desde el código (git) | `cd nochebeat && git pull` |
| pipx | `pipx install --force "git+https://github.com/ronnypro1/nochebeat.git"` |
| Paquete de Arch | `cd packaging/arch && makepkg -si` (después de `git pull`) |

### Actualizar desde el programa (desde la 0.3.0)

Al abrir, NocheBeat revisa GitHub. Si hay una versión nueva aparece una barra arriba con **Actualizar**:

- Instalación desde el código (git): hace `git pull` solo.
- .deb: descarga el paquete y lo instala (te pide la contraseña del sistema).
- pipx: reinstala el paquete.
- Paquete de Arch u otra: te lleva a GitHub con las instrucciones.

Al terminar pulsa **Reiniciar** y listo. Puedes apagar el aviso automático o buscar a mano en *Ajustes → Actualizaciones*. La versión 0.2.0 todavía no trae esto, así que pasar a la 0.3.0 se hace una vez con la tabla de arriba.

Tus favoritos, listas y ajustes se conservan al actualizar. Para ver qué versión tienes: `python -c "import nochebeat; print(nochebeat.__version__)"`.

## Desinstalar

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
      core/           lógica sin interfaz: biblioteca, listas, audio
      ui/             ventana, paneles, tema e iconos
      integrations/   conexión con el sistema (MPRIS)
      assets/         icono
    packaging/        paquete .deb y PKGBUILD de Arch
    docs/             imágenes del README
    tests/            pruebas de la lógica

## Pruebas

    python -m unittest discover -s tests -t .

## Licencia

Copyright (C) 2026 ronnypro1. NocheBeat es software libre: puedes usarlo, estudiarlo, copiarlo y mejorarlo
bajo los términos de la [GNU GPL v3](LICENSE). Si publicas una versión modificada, debe seguir con la misma licencia
y con su código disponible.
