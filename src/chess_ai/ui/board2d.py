"""The flat board."""

from __future__ import annotations

import pygame

from ..engine.board import Square
from ..engine.constants import COLS, ROWS
from . import theme
from .assets import mono, piece_image
from .controls import circle, write
from .scene import PieceView, Scene

SQUARE: int = 88
LEFT: int = 80
TOP: int = 40


class Board2D:
    """Draws a scene from above and finds the square under the mouse."""

    def draw(self, surface: pygame.Surface, scene: Scene) -> None:
        frame = pygame.Rect(LEFT, TOP, SQUARE * COLS, SQUARE * ROWS).inflate(2, 2)
        pygame.draw.rect(surface, theme.BORDER, frame, 1)
        for row in range(ROWS):
            for col in range(COLS):
                self._draw_square(surface, scene, (row, col))
        # A moving piece is drawn last, above the piece it captures.
        for piece in sorted(scene.pieces, key=lambda piece: piece.lift):
            self._draw_piece(surface, piece)
        self._draw_targets(surface, scene)
        self._draw_coordinates(surface)

    @staticmethod
    def _corner(row: float, col: float) -> tuple[int, int]:
        return LEFT + round(col * SQUARE), TOP + round(row * SQUARE)

    def _draw_square(
        self, surface: pygame.Surface, scene: Scene, square: Square
    ) -> None:
        is_light = sum(square) % 2 == 0
        color = theme.LIGHT_SQUARE if is_light else theme.DARK_SQUARE
        if square in scene.last_move:
            color = theme.LIGHT_LAST_MOVE if is_light else theme.DARK_LAST_MOVE
        if square == scene.check:
            color = theme.RED
        if square == scene.selected:
            color = theme.GOLD
        surface.fill(color, (*self._corner(*square), SQUARE, SQUARE))

    def _draw_piece(self, surface: pygame.Surface, piece: PieceView) -> None:
        image = piece_image(piece.color, piece.kind, SQUARE)
        surface.blit(image, self._corner(piece.row, piece.col))

    def _draw_targets(self, surface: pygame.Surface, scene: Scene) -> None:
        dot = circle(28, theme.GOLD, theme.BACKGROUND, 3)
        ring = circle(SQUARE - 8, None, theme.GOLD, 5)
        for square, is_capture in scene.targets.items():
            x, y = self._corner(*square)
            center = (x + SQUARE // 2, y + SQUARE // 2)
            mark = ring if is_capture else dot
            surface.blit(mark, mark.get_rect(center=center))

    def _draw_coordinates(self, surface: pygame.Surface) -> None:
        bottom = TOP + SQUARE * ROWS + 18
        for index in range(COLS):
            middle = index * SQUARE + SQUARE // 2
            rank, file = str(ROWS - index), "abcdefgh"[index]
            write(
                surface, rank, mono(14), theme.MUTED, center=(LEFT - 18, TOP + middle)
            )
            write(surface, file, mono(14), theme.MUTED, center=(LEFT + middle, bottom))

    def pick(self, position: tuple[int, int]) -> list[Square]:
        """Return the square under the mouse, or an empty list."""
        col, row = (position[0] - LEFT) // SQUARE, (position[1] - TOP) // SQUARE
        return [(row, col)] if 0 <= row < ROWS and 0 <= col < COLS else []
