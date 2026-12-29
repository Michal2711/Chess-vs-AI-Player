"""Move search. White maximizes the score and Black minimizes it."""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable
from dataclasses import dataclass

from .board import Board, Square
from .constants import Color, PieceType
from .evaluation import PIECE_VALUES, evaluate
from .move import Move

SearchResult = tuple[float, Move | None]

MATE_SCORE: float = 1_000_000


class SearchCancelled(Exception):
    """The result of the search is no longer needed."""


class SearchStats:
    """Counts the evaluated positions and lets another thread stop the search."""

    def __init__(self, is_cancelled: Callable[[], bool] = lambda: False) -> None:
        self.positions = 0
        self._is_cancelled = is_cancelled

    def count(self) -> None:
        self.positions += 1
        if self._is_cancelled():
            raise SearchCancelled


@dataclass(frozen=True)
class RootMove:
    """Work spent on one of the moves available in the searched position.

    `score` is exact only when `is_best` is true. Alpha-beta stops analysing
    any other move as soon as it is known to be no better than the best one.
    """

    origin: Square
    target: Square
    promotion: PieceType
    positions: int
    score: float
    is_best: bool  # better than every move searched before it


@dataclass(frozen=True)
class Analysis:
    """Result of a finished search."""

    best: RootMove
    root_moves: tuple[RootMove, ...]
    positions: int
    seconds: float

    @property
    def score(self) -> float:
        return self.best.score


def _final_score(board: Board, side: Color, depth: int) -> float:
    """Score a position in which `side` has no legal move.

    The remaining depth makes a faster checkmate score higher.
    """
    if not board.gives_check(side.opponent):
        return 0.0
    score = MATE_SCORE + depth
    return -score if side is Color.WHITE else score


def _move_priority(move: Move) -> int:
    """Rank promising moves first, so alpha-beta can skip more branches."""
    priority = 0
    if move.captured is not None:
        gain = 10 * PIECE_VALUES[move.captured.kind]
        priority += gain - PIECE_VALUES[move.piece.kind]
    if move.piece.kind is PieceType.PAWN and move.row in (0, 7):
        priority += PIECE_VALUES[move.promotion]
    return priority


def _quiescence(
    board: Board,
    side: Color,
    alpha: float,
    beta: float,
    stats: SearchStats | None = None,
) -> float:
    """Play out captures, so a position is not scored in the middle of an exchange.

    A side may also stop capturing and keep the current score.
    """
    if stats is not None:
        stats.count()
    score = evaluate(board)
    if side is Color.WHITE:
        alpha = max(alpha, score)
    else:
        beta = min(beta, score)
    if alpha >= beta:
        return alpha if side is Color.WHITE else beta

    captures = board.legal_captures(side)
    for move in sorted(captures, key=_move_priority, reverse=True):
        undo = board.make(move)
        score = _quiescence(board, side.opponent, alpha, beta, stats)
        board.undo(undo)
        if side is Color.WHITE:
            alpha = max(alpha, score)
        else:
            beta = min(beta, score)
        if alpha >= beta:
            break
    return alpha if side is Color.WHITE else beta


def minimax(
    board: Board, depth: int, side: Color, stats: SearchStats | None = None
) -> SearchResult:
    """Return the best score and the best move for `side`."""
    if depth == 0:
        if stats is not None:
            stats.count()
        return evaluate(board), None

    moves = board.legal_moves(side)
    if not moves:
        return _final_score(board, side, depth), None

    best_move = None
    best_score = -math.inf if side is Color.WHITE else math.inf
    for move in moves:
        undo = board.make(move)
        score, _ = minimax(board, depth - 1, side.opponent, stats)
        board.undo(undo)
        if score > best_score if side is Color.WHITE else score < best_score:
            best_score, best_move = score, move
    return best_score, best_move


def alphabeta(
    board: Board,
    depth: int,
    side: Color,
    alpha: float = -math.inf,
    beta: float = math.inf,
    quiescence: bool = True,
    stats: SearchStats | None = None,
) -> SearchResult:
    """Return the best score and move, skipping branches that cannot matter.

    Without quiescence search the score is the same as in `minimax`.
    """
    if depth == 0:
        if quiescence:
            return _quiescence(board, side, alpha, beta, stats), None
        if stats is not None:
            stats.count()
        return evaluate(board), None

    moves = board.legal_moves(side)
    if not moves:
        return _final_score(board, side, depth), None

    best_move = None
    for move in sorted(moves, key=_move_priority, reverse=True):
        undo = board.make(move)
        score, _ = alphabeta(
            board, depth - 1, side.opponent, alpha, beta, quiescence, stats
        )
        board.undo(undo)
        if side is Color.WHITE and score > alpha:
            alpha, best_move = score, move
        elif side is Color.BLACK and score < beta:
            beta, best_move = score, move
        if alpha >= beta:
            break
    return (alpha if side is Color.WHITE else beta), best_move


def analyse(
    board: Board,
    depth: int,
    side: Color,
    algorithm: str = "alphabeta",
    on_move: Callable[[RootMove], None] = lambda root_move: None,
    is_cancelled: Callable[[], bool] = lambda: False,
) -> Analysis:
    """Search like `ALGORITHMS[algorithm]` and report the work on every move.

    `on_move` is called after each move of the searched position. The position
    must have at least one legal move.
    """
    started = time.perf_counter()
    stats = SearchStats(is_cancelled)
    prunes = algorithm == "alphabeta"
    moves = board.legal_moves(side)
    if prunes:
        moves.sort(key=_move_priority, reverse=True)

    alpha, beta = -math.inf, math.inf
    best: RootMove | None = None
    root_moves: list[RootMove] = []
    for move in moves:
        origin, before = (move.piece.row, move.piece.col), stats.positions
        undo = board.make(move)
        if prunes:
            score, _ = alphabeta(
                board, depth - 1, side.opponent, alpha, beta, stats=stats
            )
        else:
            score, _ = minimax(board, depth - 1, side.opponent, stats)
        board.undo(undo)

        is_best = score > alpha if side is Color.WHITE else score < beta
        target = (move.row, move.col)
        positions = stats.positions - before
        root_move = RootMove(origin, target, move.promotion, positions, score, is_best)
        if is_best:
            best = root_move
            if side is Color.WHITE:
                alpha = score
            else:
                beta = score
        root_moves.append(root_move)
        on_move(root_move)

    if best is None:
        raise ValueError("no legal move to analyse")
    seconds = time.perf_counter() - started
    return Analysis(best, tuple(root_moves), stats.positions, seconds)


def random_move(board: Board, side: Color) -> Move | None:
    """Return a random move, useful as a baseline opponent."""
    moves = board.legal_moves(side)
    return random.choice(moves) if moves else None


ALGORITHMS: dict[str, Callable[..., SearchResult]] = {
    "minimax": minimax,
    "alphabeta": alphabeta,
}
