"""Move search. White maximizes the score and Black minimizes it."""

from __future__ import annotations

import math
import random
from typing import Callable

from .board import Board
from .constants import Color, PieceType
from .evaluation import PIECE_VALUES, evaluate
from .move import Move

SearchResult = tuple[float, Move | None]

MATE_SCORE: float = 1_000_000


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


def _quiescence(board: Board, side: Color, alpha: float, beta: float) -> float:
    """Play out captures, so a position is not scored in the middle of an exchange.

    A side may also stop capturing and keep the current score.
    """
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
        score = _quiescence(board, side.opponent, alpha, beta)
        board.undo(undo)
        if side is Color.WHITE:
            alpha = max(alpha, score)
        else:
            beta = min(beta, score)
        if alpha >= beta:
            break
    return alpha if side is Color.WHITE else beta


def minimax(board: Board, depth: int, side: Color) -> SearchResult:
    """Return the best score and the best move for `side`."""
    if depth == 0:
        return evaluate(board), None

    moves = board.legal_moves(side)
    if not moves:
        return _final_score(board, side, depth), None

    best_move = None
    best_score = -math.inf if side is Color.WHITE else math.inf
    for move in moves:
        undo = board.make(move)
        score, _ = minimax(board, depth - 1, side.opponent)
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
) -> SearchResult:
    """Return the best score and move, skipping branches that cannot matter.

    Without quiescence search the score is the same as in `minimax`.
    """
    if depth == 0:
        if quiescence:
            return _quiescence(board, side, alpha, beta), None
        return evaluate(board), None

    moves = board.legal_moves(side)
    if not moves:
        return _final_score(board, side, depth), None

    best_move = None
    for move in sorted(moves, key=_move_priority, reverse=True):
        undo = board.make(move)
        score, _ = alphabeta(board, depth - 1, side.opponent, alpha, beta, quiescence)
        board.undo(undo)
        if side is Color.WHITE and score > alpha:
            alpha, best_move = score, move
        elif side is Color.BLACK and score < beta:
            beta, best_move = score, move
        if alpha >= beta:
            break
    return (alpha if side is Color.WHITE else beta), best_move


def random_move(board: Board, side: Color) -> Move | None:
    """Return a random move, useful as a baseline opponent."""
    moves = board.legal_moves(side)
    return random.choice(moves) if moves else None


ALGORITHMS: dict[str, Callable[[Board, int, Color], SearchResult]] = {
    "minimax": minimax,
    "alphabeta": alphabeta,
}
