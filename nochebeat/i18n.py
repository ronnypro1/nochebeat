"""Idiomas: el texto base está en español y aquí se traduce al inglés.

`tr("texto en español")` devuelve el texto en el idioma elegido. Si no hay
traducción, devuelve el mismo texto. `N_()` solo marca un texto que se
traduce más tarde (por ejemplo, listas definidas al importar el módulo).
El idioma se elige al abrir la app; cambiarlo en Ajustes pide reiniciar.
"""
import locale

CHOICES = ("auto", "es", "en")
_language = "es"


def system_language():
    """Idioma del sistema: 'es' si empieza con es, y 'en' en cualquier otro caso."""
    import os
    import sys
    if sys.platform == "win32":  # allí no hay LANG; Qt sabe el idioma de Windows
        try:
            from PySide6.QtCore import QLocale
            return "es" if QLocale.system().name().lower().startswith("es") else "en"
        except ImportError:
            pass
    name = ""
    for key in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        name = os.environ.get(key, "")
        if name and name != "C":
            break
    if not name or name == "C":
        try:
            name = locale.getlocale()[0] or ""
        except (ValueError, TypeError):
            name = ""
    return "es" if name.lower().startswith("es") else "en"


def resolve(choice):
    """'auto' se convierte en el idioma del sistema."""
    if choice in ("es", "en"):
        return choice
    return system_language()


def set_language(choice):
    global _language
    _language = resolve(choice)
    return _language


def language():
    return _language


def N_(text):
    """Marca un texto para traducirlo después con tr()."""
    return text


def tr(text, **values):
    """Texto traducido. Los {nombres} se rellenan con `values`."""
    if _language == "en":
        text = EN.get(text, text)
    return text.format(**values) if values else text


EN = {
    # Barra lateral
    "Canciones": "Songs",
    "Álbumes": "Albums",
    "Carpetas": "Folders",
    "Favoritos": "Favorites",
    "Listas": "Playlists",
    "Cola": "Queue",
    "Letra": "Lyrics",
    "Ecualizador": "Equalizer",
    "Ajustes": "Settings",
    "Radio": "Radio",
    "Buscar emisora por nombre": "Search station by name",
    "Buscar emisora": "Search station",
    "Buscar en mis favoritas": "Search my favorites",
    "Populares": "Popular",
    "Favoritas": "Favorites",
    "País": "Country",
    "Género": "Genre",
    "Todo el mundo": "Worldwide",
    "Más escuchadas": "Most played",
    "Borrar historial": "Clear history",
    "Aquí aparecerán las canciones que vayas escuchando.": "Songs you listen to will show up here.",
    "Aquí aparecerán tus canciones más escuchadas.": "Your most played songs will show up here.",
    "Subir en la cola": "Move up in the queue",
    "Bajar en la cola": "Move down in the queue",
    "Quitar de la cola": "Remove from the queue",
    "¿Borrar el historial?": "Clear the history?",
    "Se olvidan las canciones recientes y las más escuchadas. Tus archivos y favoritos no se tocan.": "Recent and most played songs are forgotten. Your files and favorites are not touched.",
    "Borrar": "Delete",
    "Reproducir": "Play",
    "Pausar": "Pause",
    "Anterior": "Previous",
    "Siguiente": "Next",
    "Mostrar NocheBeat": "Show NocheBeat",
    "Salir": "Quit",
    "Icono en la bandeja del sistema": "System tray icon",
    "Al cerrar la ventana, seguir sonando en la bandeja": "When closing the window, keep playing from the tray",
    "Para pausar o cambiar de canción sin abrir la ventana. Algunos escritorios (como GNOME) necesitan una extensión para mostrarlo.": "To pause or skip without opening the window. Some desktops (like GNOME) need an extension to show it.",
    "Necesita el icono de la bandeja. Para cerrar del todo, usa Salir en su menú.": "Needs the tray icon. To quit completely, use Quit in its menu.",
    "Revisar favoritas": "Check favorites",
    "Prueba cada favorita y marca las que no responden": "Tests each favorite and marks the ones that do not respond",
    "no responde": "not responding",
    "Revisando {count} favoritas…": "Checking {count} favorites…",
    "{count} favoritas no responden.": "{count} favorites are not responding.",
    "Todas las favoritas responden.": "All favorites respond.",
    "Copiar lo que suena": "Copy what is playing",
    "Grabar lo que suena": "Record what is playing",
    "Parar la grabación": "Stop recording",
    "Grabando en {path}": "Recording to {path}",
    "Grabación guardada en {path}": "Recording saved to {path}",
    "Grabaciones": "Recordings",
    "Copiado: {title}": "Copied: {title}",
    "No se pudo crear la carpeta: {error}": "Could not create the folder: {error}",
    "Orden original": "Original order",
    "A-Z": "A-Z",
    "NocheBeat: versión nueva": "NocheBeat: new version",
    "Ya está la versión {version}. Ábrela para actualizar.": "Version {version} is out. Open the app to update.",
    "Todos": "All",
    "Cargando…": "Loading…",
    "Aún no tienes favoritas. Marca una con el corazón.": "You have no favorites yet. Mark one with the heart.",
    "No hay conexión con el directorio de emisoras.": "Could not reach the station directory.",
    "Sin conexión: se muestra lo guardado.": "Offline: showing what was saved.",
    "No se encontró ninguna emisora.": "No station found.",
    "Añadir a favoritas": "Add to favorites",
    "Quitar de favoritas": "Remove from favorites",
    "Subir": "Move up",
    "Bajar": "Move down",
    "Escuchar": "Listen",
    "Doble clic para escuchar. Clic derecho para más opciones.": "Double-click to listen. Right-click for more options.",
    "EN VIVO": "LIVE",
    "La radio en vivo no trae letra.": "Live radio has no lyrics.",
    "No se pudo conectar con la emisora.": "Could not connect to the station.",
    "Reconectando…": "Reconnecting…",
    "Buscar logos de radio en Google": "Look up radio logos on Google",
    "Para las emisoras sin logo. Pide a Google el ícono del sitio web de la emisora; Google ve la dirección de ese sitio.": "For stations without a logo. Asks Google for the station website’s icon; Google sees that site’s address.",
    "Pop": "Pop",
    "Rock": "Rock",
    "Jazz": "Jazz",
    "Salsa": "Salsa",
    "Reguetón": "Reggaeton",
    "Latina": "Latin",
    "Electrónica": "Electronic",
    "Hip hop": "Hip hop",
    "Música clásica": "Classical",
    "Noticias": "News",
    "Country": "Country",
    "Oldies": "Oldies",
    "Cristiana": "Christian",
    # Ventana principal
    "Título": "Title",
    "Artista": "Artist",
    "Tiempo": "Time",
    "Recientes": "Recent",
    "Buscar canción, artista, álbum o carpeta  (Ctrl+F)": "Search song, artist, album or folder  (Ctrl+F)",
    "Buscar": "Search",
    "Ordenar por": "Sort by",
    "Abrir carpeta": "Open folder",
    "Carpeta de música": "Music folder",
    "Cola de reproducción": "Play queue",
    "Clic derecho en una canción para añadirla.": "Right-click a song to add it.",
    "No hay canciones con álbum en esta carpeta.": "There are no songs with an album in this folder.",
    "Abre una carpeta con música para verla aquí.": "Open a folder with music to see it here.",
    "Leyendo tu música…": "Reading your music…",
    "Doble clic en una canción": "Double-click a song",
    "Abre una carpeta para empezar": "Open a folder to start",
    "Buscando…": "Checking…",
    "No se pudo comprobar. ¿Hay internet?": "Could not check. Is there internet?",
    "Hay una versión nueva: {version}": "There is a new version: {version}",
    "Ya tienes la última versión ({version})": "You have the latest version ({version})",
    "Esta canción no trae letra. Activa «Buscar letras en internet» en Ajustes.":
        "This song has no lyrics. Turn on “Search lyrics online” in Settings.",
    "No se encontró la letra de esta canción.": "Lyrics for this song were not found.",
    "Se pausará en {minutes} min": "It will pause in {minutes} min",
    "Canción eliminada": "Song deleted",
    # Controles y carátula
    "Reproducir o pausar (Espacio)": "Play or pause (Space)",
    "Anterior (←)": "Previous (←)",
    "Siguiente (→)": "Next (→)",
    "Volumen": "Volume",
    "No repetir": "No repeat",
    "Repetir lista": "Repeat list",
    "Repetir cola": "Repeat queue",
    "Repetir canción": "Repeat song",
    "Aleatorio activado": "Shuffle on",
    "Aleatorio desactivado": "Shuffle off",
    "Progreso de la canción": "Song progress",
    "Sin carátula": "No cover",
    "Artista desconocido": "Unknown artist",
    "Añadir a favoritos (Ctrl+D)": "Add to favorites (Ctrl+D)",
    "Quitar de favoritos (Ctrl+D)": "Remove from favorites (Ctrl+D)",
    "Añadir a una lista": "Add to a playlist",
    # Letra
    "Reproduce una canción para ver su letra.": "Play a song to see its lyrics.",
    "Buscando la letra…": "Looking for the lyrics…",
    "Esta letra no trae tiempos: no se mueve sola.":
        "These lyrics have no timing: they will not scroll on their own.",
    # Ecualizador
    "Graves": "Bass",
    "Medios": "Mids",
    "Agudos": "Treble",
    "Plano": "Flat",
    "Más graves": "More bass",
    "Voces": "Vocals",
    # Favoritos y listas
    "Pulsa el corazón de una canción para guardarla aquí.":
        "Tap the heart on a song to save it here.",
    "Listas de reproducción": "Playlists",
    "Elegir lista": "Choose playlist",
    "Cambiar nombre": "Rename",
    "Borrar lista": "Delete playlist",
    "Nueva lista": "New playlist",
    "Nombre de la lista": "Playlist name",
    "Sin listas": "No playlists",
    "Pulsa + para crear tu primera lista.": "Press + to create your first playlist.",
    "Lista vacía. En Canciones, haz clic derecho sobre una y elige «Añadir a lista».":
        "Empty playlist. In Songs, right-click one and choose “Add to playlist”.",
    "Escribe el nombre y pulsa Enter (Esc cancela)": "Type the name and press Enter (Esc cancels)",
    "Ya existe una lista con ese nombre.": "A playlist with that name already exists.",
    "Pulsa otra vez la papelera para borrar «{name}». Las canciones no se borran del disco.":
        "Press the trash can again to delete “{name}”. The songs are not deleted from disk.",
    # Álbumes y carpetas
    "←  Volver": "←  Back",
    "canción": "song",
    "canciones": "songs",
    "Sin álbum": "No album",
    "Varios artistas": "Various artists",
    # Menú de cada canción
    "Nueva lista…": "New playlist…",
    "Añadir a la cola": "Add to queue",
    "Quitar de favoritos": "Remove from favorites",
    "Añadir a favoritos": "Add to favorites",
    "Añadir a lista": "Add to playlist",
    "Quitar de esta lista": "Remove from this playlist",
    "Eliminar del disco…": "Delete from disk…",
    "¿Eliminar esta canción?": "Delete this song?",
    "El archivo se enviará a la papelera. Podrás recuperarlo desde allí.":
        "The file will be moved to the trash. You can restore it from there.",
    "Eliminar": "Delete",
    "Cancelar": "Cancel",
    "Aceptar": "OK",
    "No se pudo eliminar": "Could not delete",
    "No hay permiso para borrar el archivo o tu sistema no tiene papelera.":
        "There is no permission to delete the file, or your system has no trash.",
    # Ajustes
    "Color según la carátula": "Color from the cover",
    "Fondo con la carátula": "Background from the cover",
    "Mostrar visualizador": "Show visualizer",
    "Mostrar columna Artista": "Show Artist column",
    "Mostrar columna Tiempo": "Show Time column",
    "Lista compacta": "Compact list",
    "Buscar letras en internet": "Search lyrics online",
    "Avisar de versiones nuevas": "Notify about new versions",
    "Para las canciones sin letra. Envía el título y el artista a lrclib.net.":
        "For songs without lyrics. Sends the title and artist to lrclib.net.",
    "Forma del visualizador": "Visualizer shape",
    "Color del visualizador": "Visualizer color",
    "Tema": "Theme",
    "Barras finas": "Thin bars",
    "Bloques": "Blocks",
    "Espejo": "Mirror",
    "Degradado": "Gradient",
    "Mi color": "My color",
    "Arcoíris": "Rainbow",
    "Por altura": "By height",
    "Neón (oscuro)": "Neon (dark)",
    "Negro": "Black",
    "Claro": "Light",
    "Color fijo": "Fixed color",
    "Color {name}": "{name} color",
    "Otro color…": "Other color…",
    "Color de acento": "Accent color",
    "Magenta": "Magenta",
    "Rosa": "Pink",
    "Rojo": "Red",
    "Naranja": "Orange",
    "Ámbar": "Amber",
    "Amarillo": "Yellow",
    "Lima": "Lime",
    "Verde": "Green",
    "Turquesa": "Turquoise",
    "Cian": "Cyan",
    "Azul": "Blue",
    "Índigo": "Indigo",
    "Violeta": "Violet",
    "Hielo": "Ice",
    "Buscar actualizaciones": "Check for updates",
    "Temporizador para dormir": "Sleep timer",
    "Apagado": "Off",
    "15 minutos": "15 minutes",
    "30 minutos": "30 minutes",
    "45 minutos": "45 minutes",
    "1 hora": "1 hour",
    "1 hora y media": "1 hour 30 minutes",
    "2 horas": "2 hours",
    "Atajos: Espacio pausa, ← → cambian de canción, Ctrl+F busca, Ctrl+D marca favorita.":
        "Shortcuts: Space pauses, ← → change song, Ctrl+F searches, Ctrl+D marks a favorite.",
    "Idioma / Language": "Idioma / Language",
    "Automático": "Automatic",
    "Español": "Spanish",
    "English": "English",
    "Reiniciar para cambiar el idioma": "Restart to change the language",
    "NocheBeat se cerrará y se abrirá de nuevo para usar el idioma elegido.":
        "NocheBeat will close and open again to use the chosen language.",
    "Reiniciar": "Restart",
    "Más tarde": "Later",
    "Idioma guardado": "Language saved",
    "Cierra NocheBeat y ábrela de nuevo para usar el idioma elegido.":
        "Close NocheBeat and open it again to use the chosen language.",
    "Esta versión no trae el AppImage.": "This version has no AppImage.",
    "Esta versión no trae el instalador de Windows.": "This version has no Windows installer.",
    # Actualizaciones
    "Hay una versión nueva: {version} (tienes {current})":
        "There is a new version: {version} (you have {current})",
    "Cómo actualizar": "How to update",
    "Actualizar": "Update",
    "Actualizando… no cierres la ventana.": "Updating… do not close the window.",
    "Listo: versión {version}. Reinicia para usarla.":
        "Done: version {version}. Restart to use it.",
    "No se pudo actualizar. {message}": "Could not update. {message}",
    "Ver en GitHub": "See on GitHub",
    "Cerrar": "Close",
    "Luego": "Later",
    "No se encontró «{command}».": "“{command}” was not found.",
    "Tardó demasiado.": "It took too long.",
    "No se pudo actualizar con git.": "Could not update with git.",
    "Esta versión no trae el paquete .deb.": "This version has no .deb package.",
    "No se pudo descargar: {error}": "Could not download: {error}",
    "Esta instalación no se puede actualizar desde aquí.":
        "This installation cannot be updated from here.",
}
