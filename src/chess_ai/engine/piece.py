from dataclasses import dataclass

from .constants import Color, PieceType


@dataclass(eq=False)
class Piece:
    """A chess piece and its position on the board."""

    row: int
    col: int
    color: Color
    kind: PieceType

    def move(self, row: int, col: int) -> None:
        self.row = row
        self.col = col
