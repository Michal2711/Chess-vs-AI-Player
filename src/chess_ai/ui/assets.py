"""Fonts and piece images."""

from __future__ import annotations

from functools import cache
from pathlib import Path

import pygame

from ..engine.constants import Color, PieceType

UI_DIR: Path = Path(__file__).parent


@cache
def _font(name: str, size: int) -> pygame.font.Font:
    return pygame.font.Font(UI_DIR / "fonts" / f"{name}.ttf", size)


def regular(size: int) -> pygame.font.Font:
    return _font("Archivo-Regular", size)


def semibold(size: int) -> pygame.font.Font:
    return _font("Archivo-SemiBold", size)


def display(size: int) -> pygame.font.Font:
    return _font("Archivo-ExpandedBold", size)


def mono(size: int) -> pygame.font.Font:
    return _font("JetBrainsMono-Regular", size)


@cache
def piece_image(color: Color, kind: PieceType, size: int) -> pygame.Surface:
    """Return the image of a piece, scaled to a square of `size` pixels."""
    path = UI_DIR / "pieces" / f"{color.value}_{kind.value}.png"
    image = pygame.image.load(path).convert_alpha()
    return pygame.transform.smoothscale(image, (size, size))
