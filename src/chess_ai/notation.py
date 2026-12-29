"""Algebraic notation of moves."""

from __future__ import annotations

from .engine.board import Board, Square
from .engine.constants import COLS, ROWS, PieceType
from .engine.piece import Piece

# English letters, as used by python-chess and PGN files.
ENGLISH: dict[PieceType, str] = {
    PieceType.PAWN: "",
    PieceType.KNIGHT: "N",
    PieceType.BISHOP: "B",
    PieceType.ROOK: "R",
    PieceType.QUEEN: "Q",
    PieceType.KING: "K",
}
POLISH: dict[PieceType, str] = {
    PieceType.PAWN: "",
    PieceType.KNIGHT: "S",
    PieceType.BISHOP: "G",
    PieceType.ROOK: "W",
    PieceType.QUEEN: "H",
    PieceType.KING: "K",
}


def square_name(square: Square) -> str:
    row, col = square
    return f"{chr(ord('a') + col)}{ROWS - row}"


def move_name(
    board: Board,
    piece: Piece,
    target: Square,
    promotion: PieceType = PieceType.QUEEN,
    letters: dict[PieceType, str] = ENGLISH,
) -> str:
    """Name a legal move that has not been played yet, without check marks."""
    row, col = target
    if piece.kind is PieceType.KING and abs(col - piece.col) > 1:
        return "O-O" if col == COLS - 2 else "O-O-O"

    is_capture = board.get_valid_moves(piece).get(target) is not None
    origin = square_name((piece.row, piece.col))
    if piece.kind is PieceType.PAWN:
        prefix = origin[0] if is_capture else ""
    else:
        prefix = letters[piece.kind] + _origin_hint(board, piece, target)
    name = prefix + ("x" if is_capture else "") + square_name(target)
    if board.is_promotion(piece, row):
        name += "=" + letters[promotion]
    return name


def _origin_hint(board: Board, piece: Piece, target: Square) -> str:
    """Tell apart pieces of the same kind that can reach the same square."""
    rivals = [
        other
        for other in board.get_pieces(piece.color)
        if other is not piece
        and other.kind is piece.kind
        and target in board.get_valid_moves(other)
    ]
    file, rank = square_name((piece.row, piece.col))
    if not rivals:
        return ""
    if all(other.col != piece.col for other in rivals):
        return file
    if all(other.row != piece.row for other in rivals):
        return rank
    return file + rank
