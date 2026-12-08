"""Fondo de la ventana: la carátula desenfocada y oscurecida."""
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QRadialGradient

from nochebeat.ui.theme import P


def blurred(artwork):
    """Reducir mucho y volver a ampliar produce un desenfoque barato."""
    if artwork.isNull():
        return None
    smooth = Qt.SmoothTransformation
    tiny = artwork.scaled(14, 14, Qt.IgnoreAspectRatio, smooth)
    return tiny.scaled(96, 96, Qt.IgnoreAspectRatio, smooth)


def paint(widget, picture, accent, mode="neon"):
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    area = widget.rect()
    if mode == "black":
        painter.fillRect(area, QColor("black"))
        return
    painter.fillRect(area, QColor(P.base))
    if picture is not None:
        painter.setOpacity(0.22 if P.light else 0.35)
        painter.drawPixmap(area, picture)
        painter.setOpacity(1)
    for x, y, color in ((0.82, 0.15, accent), (0.12, 0.92, "#5b2bd6")):
        light = QRadialGradient(QPointF(area.width() * x, area.height() * y),
                                area.width() * 0.5)
        tone = QColor(color)
        tone.setAlpha(60 if P.light else 75)
        light.setColorAt(0, tone)
        tone.setAlpha(0)
        light.setColorAt(1, tone)
        painter.fillRect(area, light)
