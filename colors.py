"""Elige un color de acento a partir de la carátula."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

GROUPS = 24  # franjas de tono


def luminance(color):
    def linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (0.2126 * linear(color.redF()) + 0.7152 * linear(color.greenF())
            + 0.0722 * linear(color.blueF()))


def accent_from(pixmap, fallback):
    """Tono vivo más presente en la imagen; `fallback` si no hay color."""
    if pixmap.isNull():
        return fallback
    image = pixmap.toImage().scaled(48, 48, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    weights = [0.0] * GROUPS
    samples = [[] for _ in range(GROUPS)]
    for x in range(image.width()):
        for y in range(image.height()):
            hue, saturation, value, _ = image.pixelColor(x, y).getHsvF()
            if hue < 0 or saturation < 0.25 or value < 0.2:
                continue  # grises y casi negros no sirven de acento
            group = int(hue * GROUPS) % GROUPS
            weights[group] += saturation * value
            samples[group].append((hue, saturation))
    best = max(range(GROUPS), key=weights.__getitem__)
    if weights[best] < 15:
        return fallback
    hue = sum(h for h, _ in samples[best]) / len(samples[best])
    saturation = sum(s for _, s in samples[best]) / len(samples[best])
    saturation = min(max(saturation, 0.5), 0.75)
    color = QColor.fromHsvF(hue, saturation, 1.0)
    # Los azules son oscuros: se aclaran para que se lean sobre el fondo.
    while luminance(color) < 0.25 and saturation > 0.05:
        saturation -= 0.05
        color = QColor.fromHsvF(hue, saturation, 1.0)
    return color.name()
