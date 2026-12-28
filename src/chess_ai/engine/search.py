"""Move search. White maximizes the score and Black minimizes it."""

from __future__ import annotations

import math
import random
from typing import Callable

from .board import Board
from .constants import Color

SearchResult = tuple[float, Board | None]


def minimax(board: Board, depth: int, side: Color) -> SearchResult:
    """Return the best score and the board after the best move for `side`."""
    if depth == 0:
        return board.evaluate(side), board

    best_board = None
    if side is Color.WHITE:
        best_score = -math.inf
        for successor in board.successors(side):
            score, _ = minimax(successor, depth - 1, side.opponent)
            if score >= best_score:
                best_score, best_board = score, successor
    else:
        best_score = math.inf
        for successor in board.successors(side):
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
        return board.evaluate(side), board

    best_board = None
    if side is Color.WHITE:
        for successor in board.successors(side):
            score, _ = alphabeta(successor, depth - 1, side.opponent, alpha, beta)
            if score > alpha:
                alpha, best_board = score, successor
            if alpha >= beta:
                break
        return alpha, best_board

    for successor in board.successors(side):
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
