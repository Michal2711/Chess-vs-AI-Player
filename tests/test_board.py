from chess_ai.engine.board import Board
from chess_ai.engine.constants import Color


def test_starting_position_has_20_moves() -> None:
    board = Board()
    assert len(board.legal_moves(Color.WHITE)) == 20
    assert len(board.legal_moves(Color.BLACK)) == 20
