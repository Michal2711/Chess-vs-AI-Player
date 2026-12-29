import pygame

from ..engine.board import Board, Moves
from ..engine.constants import Color, PieceType
from ..engine.move import Move
from ..engine.piece import Piece
from .renderer import Renderer

PROMOTION_KEYS: dict[int, PieceType] = {
    pygame.K_q: PieceType.QUEEN,
    pygame.K_r: PieceType.ROOK,
    pygame.K_b: PieceType.BISHOP,
    pygame.K_n: PieceType.KNIGHT,
}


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

    def ai_move(self, move: Move) -> None:
        """Play the move chosen by the engine."""
        self.board.make(move)
        self._update_status()
        self._change_turn()

    def _move_selected(self, row: int, col: int) -> bool:
        if (row, col) not in self.valid_moves:
            return False
        captured = self.valid_moves[(row, col)]
        if captured is not None:
            self.board.remove(captured)
        promotion = PieceType.QUEEN
        if self.board.is_promotion(self.selected, row):
            promotion = self._ask_for_promotion()
        self.board.move(self.selected, row, col, promotion)
        self._update_status()
        self._change_turn()
        return True

    @staticmethod
    def _ask_for_promotion() -> PieceType:
        """Wait until the player presses Q, R, B or N."""
        pygame.display.set_caption("Promote pawn: Q, R, B or N")
        while True:
            event = pygame.event.wait()
            if event.type == pygame.QUIT:
                pygame.event.post(event)
                return PieceType.QUEEN
            if event.type == pygame.KEYDOWN and event.key in PROMOTION_KEYS:
                pygame.display.set_caption("Chess")
                return PROMOTION_KEYS[event.key]

    def _update_status(self) -> None:
        """Detect check and checkmate after a move by the current player."""
        self.check = self.board.gives_check(self.turn)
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
