"""State of one game, independent of the window that shows it."""

from __future__ import annotations

from dataclasses import dataclass

from .engine.board import Board, Moves, Square
from .engine.constants import COLS, Color, PieceType
from .engine.move import Move, Undo
from .engine.piece import Piece
from .notation import ENGLISH, move_name


@dataclass(frozen=True)
class PlayedMove:
    """A move of the game history."""

    undo: Undo
    name: str
    origin: Square
    target: Square
    # Where the rook came from and went to, when the move is a castling.
    rook: tuple[Square, Square] | None = None


class Game:
    """Board, turn, selected piece, history and result."""

    def __init__(self, letters: dict[PieceType, str] = ENGLISH) -> None:
        self.letters = letters
        self.board = Board()
        self.turn = Color.WHITE
        self.selected: Piece | None = None
        self.valid_moves: Moves = {}
        self.history: list[PlayedMove] = []
        self.check = False
        self.is_over = False

    @property
    def last_move(self) -> PlayedMove | None:
        return self.history[-1] if self.history else None

    @property
    def winner(self) -> Color | None:
        """Return the winner of a finished game, or None after a stalemate."""
        return self.turn.opponent if self.is_over and self.check else None

    def select(self, square: Square) -> bool:
        """Select a piece of the player to move. Return False if there is none."""
        piece = self.board.get_piece(*square)
        if self.is_over or piece is None or piece.color is not self.turn:
            self.deselect()
            return False
        self.selected = piece
        self.valid_moves = self.board.get_valid_moves(piece)
        return True

    def deselect(self) -> None:
        self.selected = None
        self.valid_moves = {}

    def needs_promotion(self, target: Square) -> bool:
        """Return True if the selected piece is promoted on the target square."""
        return (
            self.selected is not None
            and target in self.valid_moves
            and self.board.is_promotion(self.selected, target[0])
        )

    def name_move(self, origin: Square, target: Square, promotion: PieceType) -> str:
        piece = self.board.get_piece(*origin)
        return move_name(self.board, piece, target, promotion, self.letters)

    def play(
        self,
        origin: Square,
        target: Square,
        promotion: PieceType = PieceType.QUEEN,
    ) -> PlayedMove:
        """Play a legal move and pass the turn."""
        piece = self.board.get_piece(*origin)
        if self.is_over or piece is None or piece.color is not self.turn:
            raise ValueError(f"no piece to move on {origin}")
        moves = self.board.get_valid_moves(piece)
        if target not in moves:
            raise ValueError(f"illegal move from {origin} to {target}")

        name = self.name_move(origin, target, promotion)
        rook = self._castling_rook(piece, target)
        undo = self.board.make(Move(piece, *target, moves[target], promotion))
        self.turn = self.turn.opponent
        self.deselect()
        self._update_status()
        if self.check:
            name += "#" if self.is_over else "+"
        played = PlayedMove(undo, name, origin, target, rook)
        self.history.append(played)
        return played

    def undo(self) -> None:
        """Take back the last move."""
        if not self.history:
            return
        self.board.undo(self.history.pop().undo)
        self.turn = self.turn.opponent
        self.deselect()
        self._update_status()

    @staticmethod
    def _castling_rook(piece: Piece, target: Square) -> tuple[Square, Square] | None:
        row, col = target
        if piece.kind is not PieceType.KING or abs(col - piece.col) < 2:
            return None
        if col > piece.col:
            return (row, COLS - 1), (row, col - 1)
        return (row, 0), (row, col + 1)

    def _update_status(self) -> None:
        self.check = self.board.gives_check(self.turn.opponent)
        self.is_over = not self.board.has_legal_move(self.turn)
