import pygame

from ..engine.board import Board, Moves
from ..engine.constants import Color
from ..engine.piece import Piece
from .renderer import Renderer


class Game:
    """Current game state: turn, selected piece and result."""

    def __init__(self, window: pygame.Surface) -> None:
        self.renderer = Renderer(window)
        self.board = Board()
        self.turn = Color.WHITE
        self.selected: Piece | None = None
        self.valid_moves: Moves = {}
        self.check = False
        self.checkmate = False
        self.result: str | None = None

    def update(self) -> None:
        """Redraw the window."""
        self.renderer.draw_board(self.board)
        self.renderer.draw_moves(self.valid_moves)
        if self.check:
            self.renderer.draw_check(self.board, self.turn, self.checkmate)
        pygame.display.update()

    def select(self, row: int, col: int) -> None:
        """Move the selected piece to a square, or select the piece on it."""
        if self.selected is not None:
            if self._move_selected(row, col):
                return
            self.selected = None

        piece = self.board.get_piece(row, col)
        if piece is not None and piece.color is self.turn:
            self.selected = piece
            self.valid_moves = self.board.get_valid_moves(piece)

    def ai_move(self, board: Board) -> None:
        """Replace the board with the position chosen by the engine."""
        self.board = board
        self._change_turn()

    def _move_selected(self, row: int, col: int) -> bool:
        if (row, col) not in self.valid_moves:
            return False
        captured = self.valid_moves[(row, col)]
        if captured is not None:
            self.board.remove(captured)
        self.board.move(self.selected, row, col)
        self._update_status()
        self._change_turn()
        return True

    def _update_status(self) -> None:
        """Detect check and checkmate after a move by the current player."""
        self.check = self.board.update_check(self.turn)
        self.checkmate = self.board.is_checkmate(self.turn)
        if self.checkmate:
            self.result = f"{self.turn.value.capitalize()} won"
        elif self.board.is_stalemate(self.turn):
            self.result = "Draw by stalemate"
        elif self.check:
            print("Check")

    def _change_turn(self) -> None:
        self.valid_moves = {}
        self.turn = self.turn.opponent
