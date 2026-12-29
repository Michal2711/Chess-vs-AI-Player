"""Move search. White maximizes the score and Black minimizes it."""

from __future__ import annotations

import math
import random
from typing import Callable

from .board import Board
from .constants import Color
from .evaluation import evaluate

SearchResult = tuple[float, Board | None]

MATE_SCORE: float = 1_000_000


def _final_score(board: Board, side: Color) -> float:
    """Score a position in which `side` has no legal move."""
    if not board.gives_check(side.opponent):
        return 0.0
    return -MATE_SCORE if side is Color.WHITE else MATE_SCORE


def minimax(board: Board, depth: int, side: Color) -> SearchResult:
    """Return the best score and the board after the best move for `side`."""
    if depth == 0:
        return evaluate(board), board

    successors = board.successors(side)
    if not successors:
        return _final_score(board, side), board

    best_board = None
    if side is Color.WHITE:
        best_score = -math.inf
        for successor in successors:
            score, _ = minimax(successor, depth - 1, side.opponent)
            if score >= best_score:
                best_score, best_board = score, successor
    else:
        best_score = math.inf
        for successor in successors:
            score, _ = minimax(successor, depth - 1, side.opponent)
            if score <= best_score:
                best_score, best_board = score, successor
    return best_score, best_board


def alphabeta(
    board: Board,
    depth: int,
    side: Color,
    alpha: float = -math.inf,
    beta: float = math.inf,
) -> SearchResult:
    """Return the same score as `minimax`, skipping branches that cannot matter."""
    if depth == 0:
        return evaluate(board), board

    successors = board.successors(side)
    if not successors:
        return _final_score(board, side), board

    best_board = None
    if side is Color.WHITE:
        for successor in successors:
            score, _ = alphabeta(successor, depth - 1, side.opponent, alpha, beta)
            if score > alpha:
                alpha, best_board = score, successor
            if alpha >= beta:
                break
        return alpha, best_board

    for successor in successors:
        score, _ = alphabeta(successor, depth - 1, side.opponent, alpha, beta)
        if score < beta:
            beta, best_board = score, successor
        if alpha >= beta:
            break
    return beta, best_board


def random_move(board: Board, side: Color) -> Board | None:
    """Return the board after a random move, useful as a baseline opponent."""
    successors = board.successors(side)
    return random.choice(successors) if successors else None


ALGORITHMS: dict[str, Callable[[Board, int, Color], SearchResult]] = {
    "minimax": minimax,
    "alphabeta": alphabeta,
}
