"""Filtro de ecualización de tres bandas para mpv."""

from nochebeat.i18n import N_

BANDS = [N_("Graves"), N_("Medios"), N_("Agudos")]
PRESETS = {N_("Plano"): [0, 0, 0], N_("Más graves"): [7, 0, 1], N_("Voces"): [-2, 5, 2]}


def mpv_filter(gains):
    """Cadena para la opción `af` de mpv; vacía si no hay nada que cambiar."""
    low, mid, high = gains
    if not any(gains):
        return ""
    # El limitador del final evita que el audio se sature al subir bandas.
    return (f"lavfi=[bass=g={low}:f=100,equalizer=f=1000:t=q:w=0.8:g={mid},"
            f"treble=g={high}:f=6000,alimiter=limit=0.95:level=false]")
