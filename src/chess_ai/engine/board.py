from __future__ import annotations

from .constants import COLS, ROWS, Color, PieceType
from .move import Move, Undo
from .piece import Piece

Square = tuple[int, int]
# Maps each target square to the piece captured there, or None.
Moves = dict[Square, Piece | None]

BACK_RANK: tuple[PieceType, ...] = (
    PieceType.ROOK,
    PieceType.KNIGHT,
    PieceType.BISHOP,
    PieceType.QUEEN,
    PieceType.KING,
    PieceType.BISHOP,
    PieceType.KNIGHT,
    PieceType.ROOK,
)

STRAIGHT: tuple[Square, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAGONAL: tuple[Square, ...] = ((-1, 1), (1, 1), (-1, -1), (1, -1))
KNIGHT_JUMPS: tuple[Square, ...] = (
    (-2, 1),
    (-1, 2),
    (1, 2),
    (2, 1),
    (2, -1),
    (1, -2),
    (-1, -2),
    (-2, -1),
)

PROMOTION_CHOICES: tuple[PieceType, ...] = (
    PieceType.QUEEN,
    PieceType.ROOK,
    PieceType.BISHOP,
    PieceType.KNIGHT,
)


class Board:
    """Piece placement and move generation.

    Row 0 is Black's back rank and row 7 is White's.
    """

    def __init__(self) -> None:
        self.squares: list[list[Piece | None]] = self._starting_position()
        self.white_queenside_castling = True
        self.white_kingside_castling = True
        self.black_queenside_castling = True
        self.black_kingside_castling = True
        self.en_passant_target: Square | None = None

    @staticmethod
    def _starting_position() -> list[list[Piece | None]]:
        squares: list[list[Piece | None]] = [[None] * COLS for _ in range(ROWS)]
        for col, kind in enumerate(BACK_RANK):
            squares[0][col] = Piece(0, col, Color.BLACK, kind)
            squares[1][col] = Piece(1, col, Color.BLACK, PieceType.PAWN)
            squares[6][col] = Piece(6, col, Color.WHITE, PieceType.PAWN)
            squares[7][col] = Piece(7, col, Color.WHITE, kind)
        return squares

    def get_piece(self, row: int, col: int) -> Piece | None:
        return self.squares[row][col]

    def get_pieces(self, color: Color) -> list[Piece]:
        return [
            piece
            for row in self.squares
            for piece in row
            if piece is not None and piece.color is color
        ]

    # --- Making moves ---

    @staticmethod
    def is_promotion(piece: Piece, row: int) -> bool:
        return piece.kind is PieceType.PAWN and row in (0, ROWS - 1)

    def move(
        self,
        piece: Piece,
        row: int,
        col: int,
        promotion: PieceType = PieceType.QUEEN,
    ) -> None:
        """Move a piece, handling the castling rook and pawn promotion.

        A captured piece must be removed with `remove` first.
        """
        self.squares[piece.row][piece.col] = None
        self.squares[row][col] = piece
        self._update_castling_rights()

        if piece.kind is PieceType.KING and abs(piece.col - col) > 1:
            self._move_castling_rook(row, col)
        self.en_passant_target = None
        if piece.kind is PieceType.PAWN and abs(row - piece.row) == 2:
            self.en_passant_target = ((row + piece.row) // 2, col)
        piece.move(row, col)

        if self.is_promotion(piece, row):
            piece.kind = promotion

    def remove(self, piece: Piece) -> None:
        self.squares[piece.row][piece.col] = None

    def legal_moves(self, color: Color) -> list[Move]:
        """Return every legal move of `color`, one per promotion choice."""
        moves = []
        for piece in self.get_pieces(color):
            for (row, col), captured in self.get_valid_moves(piece).items():
                is_promotion = self.is_promotion(piece, row)
                kinds = PROMOTION_CHOICES if is_promotion else PROMOTION_CHOICES[:1]
                moves += [Move(piece, row, col, captured, kind) for kind in kinds]
        return moves

    def legal_captures(self, color: Color) -> list[Move]:
        """Return the legal captures of `color`, promoting pawns to queens."""
        return [
            Move(piece, row, col, captured)
            for piece in self.get_pieces(color)
            for (row, col), captured in self._pseudo_legal_moves(piece).items()
            if captured is not None
            and self._is_king_safe_after(piece, (row, col), captured)
        ]

    def make(self, move: Move) -> Undo:
        """Play a move and return the data needed to take it back."""
        piece = move.piece
        undo = Undo(
            move,
            piece.row,
            piece.col,
            piece.kind,
            (
                self.white_queenside_castling,
                self.white_kingside_castling,
                self.black_queenside_castling,
                self.black_kingside_castling,
            ),
            self.en_passant_target,
        )
        if move.captured is not None:
            self.remove(move.captured)
        self.move(piece, move.row, move.col, move.promotion)
        return undo

    def undo(self, undo: Undo) -> None:
        """Take back the last move played with `make`."""
        move, piece = undo.move, undo.move.piece
        if undo.kind is PieceType.KING and abs(undo.col - move.col) > 1:
            self._undo_castling_rook(move.row, move.col)
        self.squares[move.row][move.col] = None
        self.squares[undo.row][undo.col] = piece
        piece.move(undo.row, undo.col)
        piece.kind = undo.kind
        if move.captured is not None:
            self.squares[move.captured.row][move.captured.col] = move.captured

        (
            self.white_queenside_castling,
            self.white_kingside_castling,
            self.black_queenside_castling,
            self.black_kingside_castling,
        ) = undo.castling_rights
        self.en_passant_target = undo.en_passant_target

    def _holds(self, row: int, col: int, color: Color, kind: PieceType) -> bool:
        piece = self.squares[row][col]
        return piece is not None and piece.color is color and piece.kind is kind

    def _update_castling_rights(self) -> None:
        """Drop castling rights once a king or rook has left its square."""
        black_king = self._holds(0, 4, Color.BLACK, PieceType.KING)
        white_king = self._holds(7, 4, Color.WHITE, PieceType.KING)
        if not (black_king and self._holds(0, 0, Color.BLACK, PieceType.ROOK)):
            self.black_queenside_castling = False
        if not (black_king and self._holds(0, 7, Color.BLACK, PieceType.ROOK)):
            self.black_kingside_castling = False
        if not (white_king and self._holds(7, 0, Color.WHITE, PieceType.ROOK)):
            self.white_queenside_castling = False
        if not (white_king and self._holds(7, 7, Color.WHITE, PieceType.ROOK)):
            self.white_kingside_castling = False

    def _move_castling_rook(self, row: int, king_col: int) -> None:
        old_col, new_col = (0, 3) if king_col == 2 else (7, 5)
        self._move_rook(row, old_col, new_col)

    def _undo_castling_rook(self, row: int, king_col: int) -> None:
        old_col, new_col = (0, 3) if king_col == 2 else (7, 5)
        self._move_rook(row, new_col, old_col)

    def _move_rook(self, row: int, from_col: int, to_col: int) -> None:
        rook = self.squares[row][from_col]
        self.squares[row][from_col] = None
        self.squares[row][to_col] = rook
        rook.move(row, to_col)

    # --- Check, checkmate and stalemate ---

    def gives_check(self, color: Color) -> bool:
        """Return True if `color` attacks the opposing king."""
        for king in self.get_pieces(color.opponent):
            if king.kind is PieceType.KING:
                return self._is_attacked(king.row, king.col, color)
        return False

    def _is_attacked(self, row: int, col: int, color: Color) -> bool:
        """Look from a square outwards for a piece of `color` attacking it."""
        for kind, directions in (
            (PieceType.ROOK, STRAIGHT),
            (PieceType.BISHOP, DIAGONAL),
        ):
            for d_row, d_col in directions:
                piece = self._first_piece(row, col, d_row, d_col)
                if piece is not None and piece.color is color:
                    if piece.kind in (kind, PieceType.QUEEN):
                        return True

        pawn_row = row + 1 if color is Color.WHITE else row - 1
        near = (
            (PieceType.PAWN, ((pawn_row, col - 1), (pawn_row, col + 1))),
            (PieceType.KNIGHT, ((row + r, col + c) for r, c in KNIGHT_JUMPS)),
            (PieceType.KING, ((row + r, col + c) for r, c in STRAIGHT + DIAGONAL)),
        )
        return any(
            self._is_on_board(r, c) and self._holds(r, c, color, kind)
            for kind, squares in near
            for r, c in squares
        )

    def _first_piece(self, row: int, col: int, d_row: int, d_col: int) -> Piece | None:
        """Return the first piece met when moving in one direction."""
        row, col = row + d_row, col + d_col
        while self._is_on_board(row, col):
            if self.squares[row][col] is not None:
                return self.squares[row][col]
            row, col = row + d_row, col + d_col
        return None

    def has_legal_move(self, color: Color) -> bool:
        return any(self.get_valid_moves(piece) for piece in self.get_pieces(color))

    def is_checkmate(self, color: Color) -> bool:
        """Return True if `color` has checkmated the opponent."""
        return self.gives_check(color) and not self.has_legal_move(color.opponent)

    def is_stalemate(self, color: Color) -> bool:
        """Return True if the opponent of `color` has no move but is not in check."""
        return not self.gives_check(color) and not self.has_legal_move(color.opponent)

    # --- Move generation ---

    def get_valid_moves(self, piece: Piece) -> Moves:
        """Return the legal moves of a piece."""
        moves = self._pseudo_legal_moves(piece)
        if piece.kind is PieceType.KING:
            moves.update(self._castling_moves(piece))
        return {
            square: captured
            for square, captured in moves.items()
            if self._is_king_safe_after(piece, square, captured)
        }

    def _is_king_safe_after(
        self, piece: Piece, square: Square, captured: Piece | None
    ) -> bool:
        """Try a move, check whether the own king is attacked, then undo it."""
        old_row, old_col = piece.row, piece.col
        row, col = square
        if captured is not None:
            self.remove(captured)
        self.squares[old_row][old_col] = None
        self.squares[row][col] = piece
        piece.move(row, col)

        is_safe = not self.gives_check(piece.color.opponent)

        self.squares[row][col] = None
        self.squares[old_row][old_col] = piece
        piece.move(old_row, old_col)
        if captured is not None:
            self.squares[captured.row][captured.col] = captured
        return is_safe

    def _pseudo_legal_moves(self, piece: Piece) -> Moves:
        """Return moves without checking the safety of the own king."""
        match piece.kind:
            case PieceType.PAWN:
                return self._pawn_moves(piece)
            case PieceType.KNIGHT:
                return self._knight_moves(piece)
            case PieceType.BISHOP:
                return self._sliding_moves(piece, DIAGONAL)
            case PieceType.ROOK:
                return self._sliding_moves(piece, STRAIGHT)
            case PieceType.QUEEN:
                return self._sliding_moves(piece, STRAIGHT + DIAGONAL)
            case PieceType.KING:
                return self._king_moves(piece)

    @staticmethod
    def _is_on_board(row: int, col: int) -> bool:
        return 0 <= row < ROWS and 0 <= col < COLS

    def _step(self, piece: Piece, row: int, col: int) -> Moves:
        """Return the move to a square, unless a friendly piece blocks it."""
        target = self.squares[row][col]
        if target is not None and target.color is piece.color:
            return {}
        return {(row, col): target}

    def _sliding_moves(self, piece: Piece, directions: tuple[Square, ...]) -> Moves:
        moves: Moves = {}
        for d_row, d_col in directions:
            row, col = piece.row + d_row, piece.col + d_col
            while self._is_on_board(row, col):
                moves.update(self._step(piece, row, col))
                if self.squares[row][col] is not None:
                    break
                row, col = row + d_row, col + d_col
        return moves

    def _knight_moves(self, piece: Piece) -> Moves:
        moves: Moves = {}
        for d_row, d_col in KNIGHT_JUMPS:
            row, col = piece.row + d_row, piece.col + d_col
            if self._is_on_board(row, col):
                moves.update(self._step(piece, row, col))
        return moves

    def _pawn_moves(self, piece: Piece) -> Moves:
        moves: Moves = {}
        row, col = piece.row, piece.col
        forward, start_row = (-1, 6) if piece.color is Color.WHITE else (1, 1)
        if not 0 <= row + forward < ROWS:
            return moves

        if self.squares[row + forward][col] is None:
            moves[(row + forward, col)] = None
            if row == start_row and self.squares[row + 2 * forward][col] is None:
                moves[(row + 2 * forward, col)] = None

        for target_col in (col + 1, col - 1):
            if self._is_on_board(row + forward, target_col):
                target = self.squares[row + forward][target_col]
                if (row + forward, target_col) == self.en_passant_target:
                    target = self.squares[row][target_col]
                if target is not None and target.color is not piece.color:
                    moves[(row + forward, target_col)] = target
        return moves

    def _king_moves(self, piece: Piece) -> Moves:
        moves: Moves = {}
        row, col = piece.row, piece.col
        if row - 1 >= 0:
            moves.update(self._step(piece, row - 1, col))
        if row + 1 < ROWS:
            moves.update(self._step(piece, row + 1, col))
        if col + 1 < COLS:
            moves.update(self._step(piece, row, col + 1))
        if col - 1 >= 0:
            moves.update(self._step(piece, row, col - 1))
        for d_row, d_col in DIAGONAL:
            if self._is_on_board(row + d_row, col + d_col):
                moves.update(self._step(piece, row + d_row, col + d_col))
        return moves

    def _castling_moves(self, king: Piece) -> Moves:
        if king.color is Color.WHITE:
            home_row = 7
            queenside = self.white_queenside_castling
            kingside = self.white_kingside_castling
        else:
            home_row = 0
            queenside = self.black_queenside_castling
            kingside = self.black_kingside_castling
        if not (queenside or kingside) or self.gives_check(king.color.opponent):
            return {}

        moves: Moves = {}
        rank = self.squares[home_row]
        if queenside and rank[1:4] == [None] * 3:
            if self._is_king_safe_after(king, (home_row, 3), None):
                moves[(home_row, 2)] = None
        if kingside and rank[5:7] == [None] * 2:
            if self._is_king_safe_after(king, (home_row, 5), None):
                moves[(home_row, 6)] = None
        return moves
