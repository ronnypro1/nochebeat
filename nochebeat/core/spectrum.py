"""Análisis del audio para el visualizador."""
import numpy as np

RATE = 11025      # muestras por segundo, suficiente para dibujar
WINDOW = 1024     # muestras que se analizan en cada cuadro
BARS = 48


def levels(samples, at):
    """Altura (0 a 1) de cada barra en el segundo `at`."""
    start = max(int(at * RATE), 0)
    chunk = samples[start:start + WINDOW]
    if len(chunk) < WINDOW:
        return np.zeros(BARS)
    spectrum = np.abs(np.fft.rfft(chunk * np.hanning(WINDOW))) / (WINDOW / 4)
    # Bandas repartidas de forma logarítmica: más detalle en los graves.
    edges = np.geomspace(3, len(spectrum), BARS + 1).astype(int)
    peaks = np.array([spectrum[a:max(b, a + 1)].max()
                      for a, b in zip(edges[:-1], edges[1:])])
    decibels = 20 * np.log10(peaks + 1e-6)
    return np.clip((decibels + 55) / 50, 0, 1)


def peaks(samples, count):
    """Volumen (0 a 1) de `count` tramos de la canción, para la forma de onda."""
    if len(samples) < count or count < 1:
        return np.zeros(max(count, 0))
    size = len(samples) // count
    blocks = samples[:size * count].reshape(count, size)
    loudness = np.sqrt((blocks ** 2).mean(axis=1))
    top = loudness.max()
    return loudness / top if top > 0 else loudness
