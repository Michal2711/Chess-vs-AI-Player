from dataclasses import dataclass

from .constants import PieceType
from .piece import Piece


@dataclass(frozen=True)
class Move:
    """A move of a piece to a target square."""

    piece: Piece
    row: int
    col: int
    captured: Piece | None = None
    promotion: PieceType = PieceType.QUEEN


@dataclass(frozen=True)
class Undo:
    """State needed to take a move back."""

    move: Move
    row: int
    col: int
    kind: PieceType
    castling_rights: tuple[bool, bool, bool, bool]
    en_passant_target: tuple[int, int] | None
