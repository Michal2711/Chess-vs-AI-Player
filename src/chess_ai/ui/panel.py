"""Parts of the side panel. Each one returns the y coordinate below it."""

from __future__ import annotations

from collections.abc import Sequence

import pygame

from ..engine.search import MATE_SCORE, RootMove
from ..game import PlayedMove
from . import texts, theme
from .assets import mono, regular
from .controls import write

CHART_HEIGHT: int = 110


def background(surface: pygame.Surface, left: int) -> None:
    surface.fill(theme.PANEL, (left, 0, theme.WIDTH - left, theme.HEIGHT))
    pygame.draw.line(surface, theme.LINE, (left, 0), (left, theme.HEIGHT))


def rule(surface: pygame.Surface, left: int, y: int, width: int) -> int:
    pygame.draw.line(surface, theme.LINE, (left, y), (left + width - 1, y))
    return y + 18


def stat(surface: pygame.Surface, x: int, y: int, name: str, value: str) -> int:
    write(surface, name, regular(14), theme.MUTED, topleft=(x, y))
    write(surface, value, mono(23), theme.TEXT, topleft=(x, y + 20))
    return y + 66


def score_text(score: float) -> str:
    return texts.score(score, MATE_SCORE)


def work_chart(
    surface: pygame.Surface,
    left: int,
    y: int,
    width: int,
    moves: Sequence[RootMove],
    total: int,
) -> int:
    """Draw one bar for each searched move. The best moves so far are gold."""
    label = texts.WORK.format(total) if moves else texts.WORK_EMPTY
    write(surface, label, regular(14), theme.MUTED, topleft=(left, y))
    base = y + 32 + CHART_HEIGHT
    if moves:
        highest = max(max(move.positions for move in moves), 1)
        limit = texts.WORK_MAX.format(texts.number(highest))
        write(surface, limit, mono(14), theme.MUTED, topright=(left + width, y))
        for index, move in enumerate(moves):
            x = left + index * width // total
            end = left + (index + 1) * width // total
            height = max(2, move.positions * CHART_HEIGHT // highest)
            color = theme.GOLD if move.is_best else theme.MAGENTA
            bar = (x, base - height, max(1, end - x - 3), height)
            surface.fill(color, bar)
    pygame.draw.line(surface, theme.BORDER, (left, base), (left + width - 1, base))
    return base + 16


def improvements(
    surface: pygame.Surface,
    left: int,
    y: int,
    width: int,
    moves: Sequence[tuple[RootMove, str]],
) -> int:
    """List the last three moves that became the best one during the search."""
    write(surface, texts.IMPROVEMENTS, regular(14), theme.MUTED, topleft=(left, y))
    y += 30
    best = [(move, name) for move, name in moves if move.is_best][-3:]
    cell = (width - 24) // 3
    for index, (move, name) in enumerate(best):
        x = left + index * (cell + 12)
        color = theme.GOLD if index == len(best) - 1 else theme.BORDER
        surface.fill(color, (x, y, cell, 2))
        write(surface, name, mono(15), theme.TEXT, topleft=(x, y + 9))
        value = score_text(move.score)
        write(surface, value, mono(14), theme.MUTED, topleft=(x, y + 30))
    return y + 62


def move_list(
    surface: pygame.Surface,
    left: int,
    y: int,
    width: int,
    history: Sequence[PlayedMove],
    rows: int,
) -> int:
    """Draw the last moves, White on the left and Black on the right."""
    pairs = (len(history) + 1) // 2
    for index in range(max(0, pairs - rows), pairs):
        moves = history[index * 2 : index * 2 + 2]
        write(surface, str(index + 1), mono(15), theme.FAINT, topleft=(left, y))
        for side, move in enumerate(moves):
            is_last = index * 2 + side == len(history) - 1
            color = theme.GOLD if is_last else (theme.TEXT, theme.CORAL)[side]
            x = left + 34 + side * (width - 34) // 2
            write(surface, move.name, mono(15), color, topleft=(x, y))
        y += 26
    return y
