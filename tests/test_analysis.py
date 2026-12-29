import pytest

from chess_ai.engine.board import Board
from chess_ai.engine.constants import Color
from chess_ai.engine.search import (
    ALGORITHMS,
    RootMove,
    SearchCancelled,
    SearchStats,
    analyse,
)
from chess_ai.ui.playback import Playback


@pytest.mark.parametrize("algorithm", ALGORITHMS)
@pytest.mark.parametrize("side", Color)
@pytest.mark.parametrize("depth", (1, 2))
def test_analysis_agrees_with_the_search(
    algorithm: str, side: Color, depth: int
) -> None:
    board, stats = Board(), SearchStats()
    score, move = ALGORITHMS[algorithm](board, depth, side, stats=stats)
    reported: list[RootMove] = []
    analysis = analyse(board, depth, side, algorithm, reported.append)

    assert analysis.score == score
    assert analysis.best.origin == (move.piece.row, move.piece.col)
    assert analysis.best.target == (move.row, move.col)
    assert analysis.positions == stats.positions
    assert analysis.positions == sum(root.positions for root in reported)
    assert analysis.root_moves == tuple(reported)
    assert len(reported) == len(board.legal_moves(side))


def test_search_can_be_cancelled() -> None:
    with pytest.raises(SearchCancelled):
        analyse(Board(), 5, Color.WHITE, is_cancelled=lambda: True)


def test_playback_shows_every_move_and_then_ends() -> None:
    analysis = analyse(Board(), 2, Color.WHITE)
    playback = Playback([], analysis.root_moves)
    assert not playback.update(0.01, is_search_done=True)
    playback.is_paused = True
    assert not playback.update(60, is_search_done=True)
    assert playback.shown == 1

    playback.is_paused = False
    frames = 0
    while not playback.update(0.05, is_search_done=True):
        frames += 1
        assert frames < 1000
    assert playback.shown == len(analysis.root_moves)
    assert playback.best == analysis.best
    assert sum(playback.work().values()) == analysis.positions
