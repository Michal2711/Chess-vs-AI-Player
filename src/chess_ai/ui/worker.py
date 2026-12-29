"""Runs the search in the background, so the window keeps responding."""

from __future__ import annotations

import copy
import threading

from ..engine.board import Board
from ..engine.constants import Color
from ..engine.search import Analysis, RootMove, SearchCancelled, analyse


class SearchWorker:
    """One search on its own copy of the board."""

    def __init__(self, board: Board, depth: int, side: Color, algorithm: str) -> None:
        self.root_moves: list[RootMove] = []
        self.analysis: Analysis | None = None
        self._error: Exception | None = None
        self._cancelled = threading.Event()
        self._thread = threading.Thread(
            target=self._run,
            args=(copy.deepcopy(board), depth, side, algorithm),
            daemon=True,
        )
        self._thread.start()

    def _run(self, board: Board, depth: int, side: Color, algorithm: str) -> None:
        try:
            self.analysis = analyse(
                board,
                depth,
                side,
                algorithm,
                on_move=self.root_moves.append,
                is_cancelled=self._cancelled.is_set,
            )
        except SearchCancelled:
            pass
        except Exception as error:  # raised again in the main thread by `poll`
            self._error = error

    def poll(self) -> Analysis | None:
        """Return the result once the search has finished."""
        if self._error is not None:
            raise self._error
        return self.analysis

    def cancel(self) -> None:
        self._cancelled.set()
        self._thread.join()
