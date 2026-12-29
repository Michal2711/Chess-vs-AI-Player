"""Shows a search move by move, slowly enough to follow."""

from __future__ import annotations

import math
from collections.abc import Sequence

from ..engine.board import Square
from ..engine.search import RootMove
from .scene import Column, PieceView

SECONDS_PER_MOVE: float = 0.09
SECONDS_AT_END: float = 1.1
SPEEDS: tuple[float, ...] = (0.5, 1.0, 2.0)
GROWTH: float = 11.0  # how fast columns approach their height


class Playback:
    """Adds up the work on each target square while it goes through the moves."""

    def __init__(self, pieces: list[PieceView], moves: Sequence[RootMove]) -> None:
        self.pieces = pieces
        self.moves = moves  # the search may still be adding to this list
        self.shown = 0
        self.speed = 1.0
        self.is_paused = False
        self._wait = 0.0
        self._is_at_end = False

    def update(self, seconds: float, is_search_done: bool) -> bool:
        """Advance the playback. Return True when it has ended."""
        if self.is_paused:
            return False
        self._wait -= seconds * self.speed
        while self._wait <= 0 and self.shown < len(self.moves):
            self.shown += 1
            self._wait += SECONDS_PER_MOVE
        self._wait = max(self._wait, 0.0)
        if not is_search_done or self.shown < len(self.moves):
            return False
        if not self._is_at_end:
            self._is_at_end = True
            self._wait = SECONDS_AT_END
        return self._wait == 0

    @property
    def visible(self) -> Sequence[RootMove]:
        return self.moves[: self.shown]

    @property
    def current(self) -> RootMove | None:
        return self.moves[self.shown - 1] if self.shown else None

    @property
    def best(self) -> RootMove | None:
        return next((move for move in reversed(self.visible) if move.is_best), None)

    @property
    def positions(self) -> int:
        return sum(move.positions for move in self.visible)

    def work(self) -> dict[Square, int]:
        """Return the evaluated positions by target square."""
        totals: dict[Square, int] = {}
        for move in self.visible:
            totals[move.target] = totals.get(move.target, 0) + move.positions
        return totals


class ColumnField:
    """Heights of the raised squares, changing smoothly."""

    def __init__(self) -> None:
        self._heights: dict[Square, float] = {}

    def update(self, seconds: float, work: dict[Square, int]) -> bool:
        """Move towards the given work. Return True while anything changes."""
        highest = max(work.values(), default=1)
        share = 1 - math.exp(-GROWTH * seconds)
        is_moving = False
        for square in self._heights.keys() | work.keys():
            goal = work.get(square, 0) / highest
            height = self._heights.get(square, 0.0)
            if abs(goal - height) < 0.002:
                self._heights[square] = goal
                continue
            self._heights[square] = height + (goal - height) * share
            is_moving = True
        self._heights = {s: h for s, h in self._heights.items() if h > 0 or s in work}
        return is_moving

    def columns(self) -> dict[Square, Column]:
        return {
            square: Column(height, height) for square, height in self._heights.items()
        }
