from collections.abc import Iterable

import pygame

from ..engine.board import Board, Square
from ..engine.constants import COLS, ROWS, Color, PieceType
from ..engine.piece import Piece
from .assets import load_piece_images
from .constants import (
    CHECK,
    CHECKMATE,
    DARK_SQUARE,
    LIGHT_SQUARE,
    MOVE_HINT,
    RGB,
    SQUARE_SIZE,
)


class Renderer:
    """Draws the board, pieces and highlights on a pygame surface."""

    def __init__(self, window: pygame.Surface) -> None:
        self.window = window
        self.images = load_piece_images()

    def draw_board(self, board: Board) -> None:
        self.window.fill(DARK_SQUARE)
        for row in range(ROWS):
            for col in range(row % 2, COLS, 2):
                self._fill_square(row, col, LIGHT_SQUARE)
        for color in Color:
            for piece in board.get_pieces(color):
                self._draw_piece(piece)

    def draw_moves(self, moves: Iterable[Square]) -> None:
        for row, col in moves:
            center = (
                col * SQUARE_SIZE + SQUARE_SIZE // 2,
                row * SQUARE_SIZE + SQUARE_SIZE // 2,
            )
            pygame.draw.circle(self.window, MOVE_HINT, center, 15)

    def draw_check(self, board: Board, color: Color, checkmate: bool) -> None:
        """Highlight the king of `color`."""
        for piece in board.get_pieces(color):
            if piece.kind is PieceType.KING:
                background = CHECKMATE if checkmate else CHECK
                self._fill_square(piece.row, piece.col, background)
                self._draw_piece(piece)

    def _fill_square(self, row: int, col: int, color: RGB) -> None:
        rect = (col * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
        pygame.draw.rect(self.window, color, rect)

    def _draw_piece(self, piece: Piece) -> None:
        position = (piece.col * SQUARE_SIZE, piece.row * SQUARE_SIZE)
        self.window.blit(self.images[piece.color, piece.kind], position)
