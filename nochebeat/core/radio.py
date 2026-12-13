"""Radio por internet: directorio radio-browser.info, caché y emisoras favoritas.

Todo esto es lógica sin ventanas, para poder probarla sola.
"""
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from nochebeat.i18n import N_

SERVERS = ["https://all.api.radio-browser.info", "https://de1.api.radio-browser.info",
           "https://de2.api.radio-browser.info", "https://fi1.api.radio-browser.info"]
USER_AGENT = "NocheBeat/Desktop"
FRESH_SECONDS = 6 * 60 * 60  # una lista guardada sirve seis horas
LIMIT = 60

# Etiqueta del directorio y nombre mostrado (se traduce al dibujarlo).
GENRES = [("pop", N_("Pop")), ("rock", N_("Rock")), ("jazz", N_("Jazz")), ("salsa", N_("Salsa")),
          ("reggaeton", N_("Reguetón")), ("latin", N_("Latina")), ("electronic", N_("Electrónica")),
          ("hip hop", N_("Hip hop")), ("classical", N_("Música clásica")), ("news", N_("Noticias")),
          ("country", N_("Country")), ("oldies", N_("Oldies")), ("christian", N_("Cristiana"))]

COUNTRY_CODES = (
    "AD AE AF AG AL AM AO AR AT AU AZ BA BB BD BE BF BG BH BI BJ BN BO BR BS BT BW BY BZ CA CD "
    "CF CG CH CI CL CM CN CO CR CU CV CY CZ DE DJ DK DM DO DZ EC EE EG ER ES ET FI FJ FR GA GB "
    "GD GE GH GM GN GQ GR GT GW GY HK HN HR HT HU ID IE IL IN IQ IR IS IT JM JO JP KE KG KH KR "
    "KW KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MG MK ML MM MN MO MR MT MU MV MW MX MY "
    "MZ NA NE NG NI NL NO NP NZ OM PA PE PG PH PK PL PR PT PY QA RO RS RU RW SA SB SC SD SE SG "
    "SI SK SL SN SO SR SV SY SZ TD TG TH TJ TM TN TR TT TW TZ UA UG US UY UZ VE VN YE ZA ZM ZW"
).split()


def make_station(item):
    """Convierte un dato del directorio (o uno guardado) en una emisora, o None."""
    try:
        url = str(item.get("url_resolved") or item.get("url") or "").strip()
        name = str(item.get("name") or "").strip()
        ident = str(item.get("stationuuid") or item.get("id") or "").strip()
        if not name or not url.startswith("http") or not ident:
            return None
        tags = [t.strip() for t in str(item.get("tags") or "").split(",") if t.strip()]
        icon = str(item.get("favicon") or item.get("icon") or "")
        return {"id": ident, "name": name, "url": url,
                "country": str(item.get("country") or ""),
                "tags": ", ".join(tags[:2]),
                "icon": icon if icon.startswith("http") else "",
                "site": str(item.get("homepage") or item.get("site") or "")}
    except AttributeError:
        return None


def parse(text):
    """Lista de emisoras de la respuesta del directorio; repetidos por nombre fuera."""
    data = json.loads(text)
    seen, result = set(), []
    for item in data if isinstance(data, list) else []:
        station = make_station(item) if isinstance(item, dict) else None
        if station and station["name"].lower() not in seen:
            seen.add(station["name"].lower())
            result.append(station)
    return result


def search_path(name="", country="", tag=""):
    query = {"hidebroken": "true", "order": "clickcount", "reverse": "true", "limit": LIMIT}
    if name:
        query["name"] = name
    if country:
        query["countrycode"] = country
    if tag:
        query["tagExact"] = "true"
        query["tag"] = tag
    return "/json/stations/search?" + urllib.parse.urlencode(query)


def get(path, servers=SERVERS, opener=urllib.request.urlopen):
    """Pide `path` al primer servidor que responda; None si ninguno."""
    for server in servers:
        try:
            request = urllib.request.Request(server + path, headers={"User-Agent": USER_AGENT})
            with opener(request, timeout=8) as response:
                if getattr(response, "status", 200) == 200:
                    return response.read().decode("utf-8")
        except Exception:  # este servidor falló: se prueba el siguiente
            continue
    return None


def find(name="", country="", tag="", fetch=get):
    """Emisoras que cumplen el filtro; None si no hubo conexión."""
    text = fetch(search_path(name, country, tag))
    if text is None:
        return None
    try:
        return parse(text)
    except (ValueError, TypeError):
        return None


def register_click(station_id, fetch=get):
    """Cuenta una escucha, como pide el directorio. Si falla no pasa nada."""
    try:
        fetch("/json/url/" + urllib.parse.quote(station_id, safe=""))
    except Exception:
        pass


def logo_candidates(station, allow_google=False):
    """Direcciones donde probar el logo, por orden."""
    result = [station["icon"]] if station.get("icon") else []
    if allow_google:
        site = station.get("site", "")
        host = urllib.parse.urlparse(site if site.startswith("http") else "http://" + site).hostname
        if host and "." in host:
            result.append("https://t1.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON"
                          "&fallback_opts=TYPE,SIZE,URL&size=128&url="
                          + urllib.parse.quote("http://" + host, safe=""))
    return result


def ffmpeg_input(url):
    """Argumentos de ffmpeg para leer `url`; si es de internet, que se reconecte solo."""
    network = ["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "5"]
    return [*(network if url.startswith("http") else []), "-i", url]


def check_stream(url, opener=urllib.request.urlopen):
    """True si la emisora responde y manda audio; False si no."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with opener(request, timeout=8) as response:
            return getattr(response, "status", 200) < 400 and bool(response.read(1))
    except Exception:
        return False


def recording_name(station, when):
    """Nombre de archivo de una grabación: emisora y fecha, sin símbolos raros."""
    clean = "".join(c if c.isalnum() or c in " -_" else " " for c in station["name"])
    clean = " ".join(clean.split())[:60] or "Radio"
    return f"{clean} {when.strftime('%Y-%m-%d %H-%M')}.mp3"


def song_for(station):
    """La emisora vista como «canción», para reutilizar el panel y el reproductor."""
    return {"path": station["url"], "title": station["name"],
            "artist": station["country"], "album": "", "length": 0,
            "radio": True, "station": station}


def _write(file, data):
    """Escribe aparte y reemplaza, para no dejar el archivo a medias."""
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        partial = file.with_suffix(file.suffix + ".tmp")
        partial.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(partial, file)
    except OSError as error:
        print(f"No se pudo guardar {file.name}: {error}", file=sys.stderr)


class ListCache:
    """Listas ya pedidas, guardadas en disco (se pueden borrar sin problema)."""

    def __init__(self, folder, now=time.time):
        self.folder, self.now = Path(folder), now

    def file(self, key):
        return self.folder / ("list_" + hashlib.sha1(key.encode()).hexdigest()[:12] + ".json")

    def read(self, key):
        """(emisoras, ¿sigue reciente?) o None si no hay nada guardado."""
        try:
            data = json.loads(self.file(key).read_text(encoding="utf-8"))
            stations = [s for s in map(make_station, data["stations"]) if s]
            return stations, self.now() - float(data["time"]) < FRESH_SECONDS
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def write(self, key, stations):
        _write(self.file(key), {"time": self.now(), "stations": stations})


class RadioBook:
    """Emisoras favoritas (en orden), última emisora y país elegido."""

    def __init__(self, file):
        self.file = Path(file)
        self.favorites, self.last = [], None
        self.view = {"mode": "top", "genre": "", "sort": ""}  # lo último que eligió
        self.country = None  # None: todavía no eligió; "" es «todos los países»
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            self.favorites = [s for s in map(make_station, data.get("favorites", [])) if s]
            self.last = make_station(data.get("last") or {})
            saved = data.get("view")
            if isinstance(saved, dict):
                for key in self.view:
                    if isinstance(saved.get(key), str):
                        self.view[key] = saved[key]
            if isinstance(data.get("country"), str):
                self.country = data["country"]
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def save(self):
        _write(self.file, {"favorites": self.favorites, "last": self.last,
                           "country": self.country, "view": self.view})

    def is_favorite(self, station_id):
        return any(s["id"] == station_id for s in self.favorites)

    def toggle(self, station):
        """Devuelve True si la emisora quedó como favorita."""
        if self.is_favorite(station["id"]):
            self.favorites = [s for s in self.favorites if s["id"] != station["id"]]
            on = False
        else:
            self.favorites.append(station)
            on = True
        self.save()
        return on

    def move(self, index, step):
        target = index + step
        if 0 <= index < len(self.favorites) and 0 <= target < len(self.favorites):
            self.favorites[index], self.favorites[target] = (
                self.favorites[target], self.favorites[index])
            self.save()

    def remember(self, station):
        self.last = station
        self.save()

    def set_view(self, key, value):
        if self.view.get(key) != value:
            self.view[key] = value
            self.save()

    def set_country(self, code):
        self.country = code
        self.save()
