"""Window size, colors and other values that define the look of the game."""

from __future__ import annotations

FPS: int = 60
WIDTH: int = 1280
HEIGHT: int = 800

RGB = tuple[int, int, int]

BACKGROUND: RGB = (9, 8, 12)
PANEL: RGB = (18, 16, 23)
RAISED: RGB = (28, 24, 36)
LINE: RGB = (44, 39, 51)
BORDER: RGB = (91, 82, 98)
TEXT: RGB = (247, 243, 236)
MUTED: RGB = (182, 174, 188)
FAINT: RGB = (154, 145, 163)
GOLD: RGB = (247, 209, 61)
CORAL: RGB = (255, 155, 122)
RED: RGB = (207, 68, 70)
MAGENTA: RGB = (165, 44, 96)

LIGHT_SQUARE: RGB = (122, 109, 128)
DARK_SQUARE: RGB = (42, 36, 53)
LIGHT_LAST_MOVE: RGB = (142, 122, 76)
DARK_LAST_MOVE: RGB = (95, 76, 43)

# Colors of the search visualization, from little to a lot of work.
HEAT: tuple[RGB, ...] = (
    (27, 12, 65),
    (74, 12, 107),
    (120, 28, 109),
    (165, 44, 96),
    (207, 68, 70),
    (237, 105, 37),
    (251, 155, 6),
    (247, 209, 61),
    (252, 255, 164),
)


def heat_color(value: float) -> RGB:
    """Return the color of a value from 0 to 1."""
    position = min(max(value, 0.0), 1.0) * (len(HEAT) - 1)
    index = min(int(position), len(HEAT) - 2)
    share = position - index
    low, high = HEAT[index], HEAT[index + 1]
    red, green, blue = (round(a + (b - a) * share) for a, b in zip(low, high))
    return red, green, blue
