"""Formato de textos."""


def clock(seconds):
    seconds = int(seconds or 0)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def wrappable(text):
    """Permite partir palabras muy largas bajo la carátula."""
    return " ".join("​".join(word[i:i + 8] for i in range(0, len(word), 8))
                    if len(word) > 12 else word for word in text.split(" "))
