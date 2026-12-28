from pathlib import Path

import pygame

from ..engine.constants import Color, PieceType
from .constants import SQUARE_SIZE

PIECES_DIR: Path = Path(__file__).parent / "pieces"

PieceImages = dict[tuple[Color, PieceType], pygame.Surface]


def load_piece_images() -> PieceImages:
    """Load every piece image, scaled to one board square."""
    images: PieceImages = {}
    for color in Color:
        for kind in PieceType:
            image = pygame.image.load(PIECES_DIR / f"{color.value}_{kind.value}.png")
            images[color, kind] = pygame.transform.scale(
                image, (SQUARE_SIZE, SQUARE_SIZE)
            )
    return images
