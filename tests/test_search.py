import random

import pytest

from chess_ai.engine.board import Board
from chess_ai.engine.constants import Color
from chess_ai.engine.move import Move
from chess_ai.engine.search import MATE_SCORE, alphabeta, minimax


def snapshot(board: Board) -> tuple:
    """Return the full board state in a form that can be compared."""
    pieces = [
        (piece.row, piece.col, piece.color, piece.kind)
        for color in Color
        for piece in board.get_pieces(color)
    ]
    state = {key: value for key, value in vars(board).items() if key != "squares"}
    return pieces, state


def play(board: Board, moves: str) -> None:
    """Play moves such as "e2e4 e7e5"."""
    for text in moves.split():
        piece = board.get_piece(8 - int(text[1]), ord(text[0]) - ord("a"))
        row, col = 8 - int(text[3]), ord(text[2]) - ord("a")
        board.make(Move(piece, row, col, board.get_valid_moves(piece)[(row, col)]))


@pytest.mark.parametrize("seed", range(10))
def test_undo_restores_board(seed: int) -> None:
    rng = random.Random(seed)
    board, color = Board(), Color.WHITE
    for _ in range(100):
        moves = board.legal_moves(color)
        if not moves:
            break
        before = snapshot(board)
        for move in moves:
            board.undo(board.make(move))
            assert snapshot(board) == before
        board.make(rng.choice(moves))
        color = color.opponent


@pytest.mark.parametrize("seed", range(5))
def test_alphabeta_matches_minimax(seed: int) -> None:
    rng = random.Random(seed)
    board, color = Board(), Color.WHITE
    for _ in range(12):
        board.make(rng.choice(board.legal_moves(color)))
        color = color.opponent
    score, _ = alphabeta(board, 2, color, quiescence=False)
    assert score == minimax(board, 2, color)[0]


@pytest.mark.parametrize("search", [minimax, alphabeta])
def test_finds_mate_in_one(search) -> None:
    board = Board()
    play(board, "f2f3 e7e5 g2g4")
    score, move = search(board, 2, Color.BLACK)
    assert score <= -MATE_SCORE
    board.make(move)
    assert board.is_checkmate(Color.BLACK)


def test_does_not_trade_queen_for_pawn() -> None:
    board = Board()
    play(board, "e2e4 e7e5 d1h5 b8c6")
    _, move = alphabeta(board, 1, Color.WHITE)
    assert move.captured is None


def test_captures_undefended_queen() -> None:
    board = Board()
    play(board, "e2e4 d7d5 d1g4")
    _, move = alphabeta(board, 3, Color.BLACK)
    assert (move.row, move.col) == (4, 6)
