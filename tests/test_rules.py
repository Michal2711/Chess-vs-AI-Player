import random

import chess
import pytest

from chess_ai.engine.board import Board
from chess_ai.engine.constants import Color, PieceType


def legal_moves(board: Board, color: Color) -> set[tuple[int, int]]:
    """Return moves as (from, to) square numbers used by python-chess."""
    return {
        (chess.square(piece.col, 7 - piece.row), chess.square(col, 7 - row))
        for piece in board.get_pieces(color)
        for row, col in board.get_valid_moves(piece)
    }


def play(board: Board, move: chess.Move) -> None:
    row = 7 - chess.square_rank(move.from_square)
    piece = board.get_piece(row, chess.square_file(move.from_square))
    target = 7 - chess.square_rank(move.to_square), chess.square_file(move.to_square)
    captured = board.get_valid_moves(piece)[target]
    if captured is not None:
        board.remove(captured)
    kind = PieceType(chess.piece_name(move.promotion or chess.QUEEN))
    board.move(piece, *target, kind)


@pytest.mark.parametrize("seed", range(20))
def test_moves_match_python_chess(seed: int) -> None:
    rng = random.Random(seed)
    board, reference = Board(), chess.Board()
    while not reference.is_game_over() and reference.ply() < 200:
        color = Color.WHITE if reference.turn else Color.BLACK
        expected = {(m.from_square, m.to_square) for m in reference.legal_moves}
        assert legal_moves(board, color) == expected, reference.fen()
        move = rng.choice(list(reference.legal_moves))
        play(board, move)
        reference.push(move)

    winner = Color.BLACK if reference.turn else Color.WHITE
    assert board.is_checkmate(winner) == reference.is_checkmate()
    assert board.is_stalemate(winner) == reference.is_stalemate()
