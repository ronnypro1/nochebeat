# NocheBeat

Reproductor de música local para Linux, hecho con Python, PySide6 y mpv.

## Instalar (Arch / CachyOS)

    sudo pacman -S --needed pyside6 qt6-svg mpv python-mpv python-mutagen python-numpy ffmpeg python-gobject

## Ejecutar

    python run.py

Para añadirlo al menú de aplicaciones:

    python install.py

## Funciones

- Abrir una carpeta de música (incluye subcarpetas)
- Diseño neón con la carátula de fondo y progreso en forma de onda
- Buscador, modo aleatorio y atajos: Espacio, ← →, Ctrl+F
- Reproducir, pausar, anterior, siguiente, progreso y volumen
- Repetir: no, lista, cola o canción
- Cola: clic derecho sobre una canción, "Añadir a la cola"
- Carátula incrustada o `cover.jpg`
- Visualizador que sigue el audio
- Ecualizador de graves, medios y agudos
- Color de la interfaz según la carátula
- Ajustes: color fijo, visualizador, columnas y lista compacta
- MPRIS: control desde la barra del sistema y teclas multimedia

## Estructura

    nochebeat/
      app.py          arranque
      config.py       valores comunes
      core/           lógica sin interfaz: biblioteca, lista, audio
      ui/             ventana, paneles, tema e iconos
      integrations/   conexión con el sistema (MPRIS)
      assets/         icono
    tests/            pruebas de la lógica

## Pruebas

    python -m unittest discover -s tests -t .
