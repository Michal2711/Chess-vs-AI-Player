import random

import chess
import pytest

from chess_ai.engine.constants import Color, PieceType
from chess_ai.game import Game

PROMOTIONS: dict[int | None, PieceType] = {
    None: PieceType.QUEEN,
    chess.QUEEN: PieceType.QUEEN,
    chess.ROOK: PieceType.ROOK,
    chess.BISHOP: PieceType.BISHOP,
    chess.KNIGHT: PieceType.KNIGHT,
}


def to_square(square: int) -> tuple[int, int]:
    return 7 - chess.square_rank(square), chess.square_file(square)


def play(game: Game, moves: str) -> None:
    for name in moves.split():
        move = chess.Move.from_uci(name)
        promotion = PROMOTIONS[move.promotion]
        game.play(to_square(move.from_square), to_square(move.to_square), promotion)


@pytest.mark.parametrize("seed", range(12))
def test_names_and_undo_match_python_chess(seed: int) -> None:
    rng = random.Random(seed)
    game, reference = Game(), chess.Board()
    names = []
    while len(names) < 120 and any(reference.legal_moves):
        move = rng.choice(list(reference.legal_moves))
        names.append(reference.san(move))
        reference.push(move)
        play(game, move.uci())
        assert game.is_over is not any(reference.legal_moves)
        assert game.check is reference.is_check()
    assert [played.name for played in game.history] == names

    while game.history:
        game.undo()
    start = Game()
    assert [
        [piece and (piece.color, piece.kind) for piece in row]
        for row in game.board.squares
    ] == [
        [piece and (piece.color, piece.kind) for piece in row]
        for row in start.board.squares
    ]
    assert game.turn is Color.WHITE


def test_checkmate_ends_the_game_until_it_is_taken_back() -> None:
    game = Game()
    play(game, "f2f3 e7e5 g2g4 d8h4")
    assert game.is_over and game.winner is Color.BLACK
    assert not game.select((6, 0))
    game.undo()
    assert not game.is_over and game.turn is Color.BLACK


def test_castling_reports_the_rook() -> None:
    game = Game()
    play(game, "e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 e1g1")
    assert game.last_move.rook == ((7, 7), (7, 5))


def test_illegal_move_is_rejected() -> None:
    with pytest.raises(ValueError):
        play(Game(), "e2e5")
