"""What a board view has to draw, independent of how it draws it."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..engine.board import Board, Square
from ..engine.constants import Color, PieceType


@dataclass(frozen=True)
class PieceView:
    """A piece as drawn. While it moves, `row` and `col` are fractions."""

    color: Color
    kind: PieceType
    row: float
    col: float
    lift: float = 0.0


@dataclass(frozen=True)
class Column:
    """A raised square. `height` and `heat` go from 0 to 1."""

    height: float
    heat: float


@dataclass
class Scene:
    """Pieces and highlights of one frame."""

    pieces: list[PieceView]
    selected: Square | None = None
    # Maps each legal target square to True when the move is a capture.
    targets: dict[Square, bool] = field(default_factory=dict)
    last_move: tuple[Square, ...] = ()
    check: Square | None = None
    columns: dict[Square, Column] = field(default_factory=dict)
    current: Square | None = None


def snapshot(board: Board) -> list[PieceView]:
    """Copy the pieces, so they can be drawn after the board has changed."""
    return [
        PieceView(piece.color, piece.kind, piece.row, piece.col)
        for color in Color
        for piece in board.get_pieces(color)
    ]
