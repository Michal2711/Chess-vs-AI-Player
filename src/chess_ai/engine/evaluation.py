"""Position evaluation in centipawns. Positive scores favor White."""

from .board import Board
from .constants import COLS, ROWS, Color, PieceType

PIECE_VALUES: dict[PieceType, int] = {
    PieceType.PAWN: 100,
    PieceType.KNIGHT: 320,
    PieceType.BISHOP: 330,
    PieceType.ROOK: 500,
    PieceType.QUEEN: 900,
    PieceType.KING: 0,
}

# Bonus for each step towards the center; the king is safer near the edge.
CENTER_BONUS: dict[PieceType, int] = {
    PieceType.PAWN: 5,
    PieceType.KNIGHT: 10,
    PieceType.BISHOP: 5,
    PieceType.ROOK: 0,
    PieceType.QUEEN: 2,
    PieceType.KING: -10,
}


def _steps_from_edge(row: int, col: int) -> int:
    return min(row, col, ROWS - 1 - row, COLS - 1 - col)


def evaluate(board: Board) -> float:
    """Return material balance plus a small bonus for central pieces."""
    score = 0
    for color, sign in ((Color.WHITE, 1), (Color.BLACK, -1)):
        for piece in board.get_pieces(color):
            center = CENTER_BONUS[piece.kind] * _steps_from_edge(piece.row, piece.col)
            score += sign * (PIECE_VALUES[piece.kind] + center)
    return score
