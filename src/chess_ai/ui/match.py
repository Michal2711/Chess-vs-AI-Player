"""The game screen: board, side panel, computer opponent and animations."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import pygame

from ..engine.board import Square
from ..engine.constants import ROWS, Color, PieceType
from ..engine.evaluation import evaluate
from ..engine.search import MATE_SCORE, Analysis, RootMove
from ..game import Game, PlayedMove
from . import panel, texts, theme
from .assets import display, mono, piece_image, regular
from .board2d import LEFT, SQUARE, TOP, Board2D
from .board3d.view import PLAY_POSE, SEARCH_POSE, Board3D
from .controls import Action, Controls, paragraph, write
from .playback import SPEEDS, ColumnField, Playback
from .scene import PieceView, Scene, snapshot
from .worker import SearchWorker

VIEWS: tuple[str, ...] = ("2d", "3d", "search")
COMPUTER: Color = Color.BLACK
MOVE_SECONDS: float = 0.28
WIDE_PANEL: int = 816
NARROW_PANEL: int = 1000
DRAG_START: int = 5  # pixels the mouse must move before the board turns

PROMOTION_KEYS: dict[int, PieceType] = {
    pygame.K_q: PieceType.QUEEN,
    pygame.K_r: PieceType.ROOK,
    pygame.K_b: PieceType.BISHOP,
    pygame.K_n: PieceType.KNIGHT,
}


@dataclass(frozen=True)
class Settings:
    """Choices made in the menu or on the command line."""

    view: str = "2d"
    vs_computer: bool = True
    depth: int = 3
    algorithm: str = "alphabeta"


@dataclass
class _Slide:
    """The last move while it is still shown moving."""

    played: PlayedMove
    share: float = 0.0


@dataclass(frozen=True)
class _Finished:
    """A completed search, kept so it can be shown again."""

    pieces: list[PieceView]
    analysis: Analysis
    names: list[str]


class Match:
    """One game and everything needed to show and control it."""

    def __init__(
        self,
        settings: Settings,
        board3d: Board3D | None,
        controls: Controls,
        open_menu: Action,
    ) -> None:
        self.settings = settings
        self.controls = controls
        self.open_menu = open_menu
        self.board2d = Board2D()
        self.board3d = board3d
        self.speed = 1.0
        self.view = "2d"
        self._press: tuple[int, int] | None = None
        self._is_dragging = False
        self._worker: SearchWorker | None = None
        self._playback: Playback | None = None
        self.restart()
        self.set_view(settings.view)

    # --- Game flow ---

    def restart(self) -> None:
        self._stop_search()
        self.game = Game(texts.PIECE_LETTERS)
        self._slide: _Slide | None = None
        self._promotion: tuple[Square, Square] | None = None
        self._finished: _Finished | None = None
        self._names: list[str] = []
        self._total = 0  # legal moves in the position being searched
        self._field = ColumnField()

    def close(self) -> None:
        self._stop_search()

    def set_view(self, view: str) -> None:
        """Switch the board. The game goes on."""
        if view != "2d" and self.board3d is None:
            view = "2d"
        if view == "search" and not self.settings.vs_computer:
            view = "3d"
        if view != self.view and self.board3d is not None and view != "2d":
            self.board3d.camera.go_home(SEARCH_POSE if view == "search" else PLAY_POSE)
        self.view = view
        self._playback = None
        if view == "search" and self._worker is not None:
            self._start_playback()

    def undo(self) -> None:
        """Take back the last move, together with the reply of the computer."""
        self._stop_search()
        self._promotion = self._slide = self._finished = None
        self.game.undo()
        if self.settings.vs_computer and self.game.turn is COMPUTER:
            self.game.undo()

    def replay(self) -> None:
        """Show the last search again."""
        if self._finished is not None:
            self.game.deselect()
            finished = self._finished
            self._playback = Playback(finished.pieces, finished.analysis.root_moves)
            self._playback.speed = self.speed

    def _play(self, origin: Square, target: Square, promotion: PieceType) -> None:
        self._promotion = None
        self._playback = None
        self._slide = _Slide(self.game.play(origin, target, promotion))

    def _is_computer_turn(self) -> bool:
        is_turn = self.settings.vs_computer and self.game.turn is COMPUTER
        return is_turn and not self.game.is_over

    def _start_search(self) -> None:
        settings, board = self.settings, self.game.board
        self._names = []
        self._total = len(board.legal_moves(COMPUTER))
        self._worker = SearchWorker(board, settings.depth, COMPUTER, settings.algorithm)
        if self.view == "search":
            self._start_playback()

    def _start_playback(self) -> None:
        pieces = snapshot(self.game.board)
        self._playback = Playback(pieces, self._worker.root_moves)
        self._playback.speed = self.speed

    def _stop_search(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
        self._worker = self._playback = None

    def _finish_search(self, analysis: Analysis) -> None:
        pieces = snapshot(self.game.board)
        self._finished = _Finished(pieces, analysis, self._names)
        self._worker = None
        best = analysis.best
        self._play(best.origin, best.target, best.promotion)

    def update(self, seconds: float) -> bool:
        """Advance searches and animations. Return True if the window changed."""
        changed = False
        if self.board3d is not None and self.view != "2d":
            changed |= self.board3d.camera.update(seconds)
        if self._slide is not None:
            self._slide.share += seconds / MOVE_SECONDS
            if self._slide.share >= 1:
                self._slide = None
            changed = True
        elif self._worker is None and self._is_computer_turn():
            self._start_search()
            changed = True

        analysis = self._worker.poll() if self._worker is not None else None
        changed |= self._name_moves()
        if self._playback is not None:
            shown = self._playback.shown
            is_replay = self._worker is None
            is_done = is_replay or analysis is not None
            has_ended = self._playback.update(seconds, is_done)
            changed |= self._playback.shown != shown
            if has_ended:
                self._playback = None
                changed = True
                if analysis is not None:
                    self._finish_search(analysis)
        elif analysis is not None:
            self._finish_search(analysis)
            changed = True

        work = self._playback.work() if self._playback is not None else {}
        return self._field.update(seconds, work) or changed

    def _name_moves(self) -> bool:
        """Name the moves reported by the search since the last frame."""
        if self._worker is None:
            return False
        new = self._worker.root_moves[len(self._names) :]
        for move in new:
            name = self.game.name_move(move.origin, move.target, move.promotion)
            self._names.append(name)
        return bool(new)

    # --- Input ---

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self._press_key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if not self.controls.click() and self._promotion is None:
                self._press = event.pos
                self._is_dragging = False
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self._press is not None and not self._is_dragging:
                self._click_board(event.pos)
            self._press = None
        elif event.type == pygame.MOUSEMOTION and self._press is not None:
            self._drag(event)
        elif event.type == pygame.MOUSEWHEEL and self.view != "2d":
            self.board3d.camera.zoom(event.y)

    def _press_key(self, key: int) -> None:
        if self._promotion is not None:
            if key in PROMOTION_KEYS:
                self._play(*self._promotion, PROMOTION_KEYS[key])
            elif key == pygame.K_ESCAPE:
                self._promotion = None
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.set_view(VIEWS[key - pygame.K_1])
        elif key == pygame.K_BACKSPACE:
            self.undo()
        elif key == pygame.K_SPACE:
            self._toggle_pause()
        elif key == pygame.K_r and self.board3d is not None:
            self.board3d.camera.go_home()
        elif key == pygame.K_ESCAPE:
            self.open_menu()

    def _drag(self, event: pygame.event.Event) -> None:
        if self.view == "2d":
            return
        x, y = self._press
        if math.dist((x, y), event.pos) >= DRAG_START:
            self._is_dragging = True
        if self._is_dragging:
            self.board3d.camera.rotate(*event.rel)

    def _click_board(self, position: tuple[int, int]) -> None:
        if self._playback is not None or self._slide is not None:
            return
        if self._is_computer_turn() or self.game.is_over:
            return
        is_flat = self.view == "2d"
        squares = (self.board2d if is_flat else self.board3d).pick(position)
        for square in squares:
            if square in self.game.valid_moves:
                self._move_selected(square)
                return
        selected = self.game.selected
        for square in squares:
            piece = self.game.board.get_piece(*square)
            if piece is not None and piece is not selected and self.game.select(square):
                return
        self.game.deselect()

    def _move_selected(self, target: Square) -> None:
        origin = (self.game.selected.row, self.game.selected.col)
        if self.game.needs_promotion(target):
            self._promotion = (origin, target)
        else:
            self._play(origin, target, PieceType.QUEEN)

    def _toggle_pause(self) -> None:
        if self._playback is not None:
            self._playback.is_paused = not self._playback.is_paused

    def _set_speed(self, speed: float) -> None:
        self.speed = speed
        if self._playback is not None:
            self._playback.speed = speed

    # --- Scene ---

    def _scene(self) -> Scene:
        if self._playback is not None:
            current = self._playback.current
            return Scene(
                self._playback.pieces,
                columns=self._field.columns(),
                current=current.target if current is not None else None,
            )
        game, last = self.game, self.game.last_move
        selected = game.selected
        return Scene(
            self._sliding_pieces(),
            selected=(selected.row, selected.col) if selected is not None else None,
            targets={
                square: captured is not None
                for square, captured in game.valid_moves.items()
            },
            last_move=(last.origin, last.target) if last is not None else (),
            check=self._checked_king(),
            columns=self._field.columns(),
        )

    def _checked_king(self) -> Square | None:
        if not self.game.check:
            return None
        for piece in self.game.board.get_pieces(self.game.turn):
            if piece.kind is PieceType.KING:
                return piece.row, piece.col
        return None

    def _sliding_pieces(self) -> list[PieceView]:
        """Return the pieces, with the last moved one still on its way."""
        pieces = snapshot(self.game.board)
        if self._slide is None:
            return pieces
        share = min(self._slide.share, 1.0)
        share = share * share * (3 - 2 * share)
        played = self._slide.played
        slides = {played.target: (played.origin, math.sin(math.pi * share) * 0.45)}
        if played.rook is not None:
            slides[played.rook[1]] = (played.rook[0], 0.0)
        for index, piece in enumerate(pieces):
            slide = slides.get((round(piece.row), round(piece.col)))
            if slide is not None:
                (row, col), lift = slide
                pieces[index] = replace(
                    piece,
                    row=row + (piece.row - row) * share,
                    col=col + (piece.col - col) * share,
                    lift=lift + 0.01,
                )
        captured = played.undo.move.captured
        if captured is not None and share < 0.7:
            pieces.append(
                PieceView(captured.color, captured.kind, captured.row, captured.col)
            )
        return pieces

    # --- Drawing ---

    def draw(self, surface: pygame.Surface) -> None:
        self.controls.begin()
        surface.fill(theme.BACKGROUND)
        if self.view == "2d":
            self.board2d.draw(surface, self._scene())
            self._draw_score_bar(surface)
            self._draw_wide_panel(surface)
        else:
            self.board3d.draw(surface, self._scene())
            self._draw_heading(surface)
            self._draw_narrow_panel(surface)
        if self._promotion is not None:
            self._draw_promotion(surface)

    def _status(self) -> str:
        game = self.game
        if game.is_over:
            if game.winner is None:
                return texts.STALEMATE
            if not self.settings.vs_computer:
                return texts.WON[game.winner]
            is_lost = game.winner is COMPUTER
            return texts.COMPUTER_WON if is_lost else texts.YOU_WON
        if self._is_computer_turn() or self._playback is not None:
            return texts.THINKING
        if game.check:
            return texts.CHECK
        if self.settings.vs_computer:
            return texts.YOUR_TURN
        return texts.TURN[game.turn]

    def _score(self) -> float:
        """Return the score found by the search, or of the current position."""
        if self.game.is_over:
            winner = self.game.winner
            if winner is None:
                return 0.0
            return MATE_SCORE if winner is Color.WHITE else -MATE_SCORE
        if self.settings.vs_computer and self._finished is not None:
            return self._finished.analysis.score
        return evaluate(self.game.board)

    def _draw_score_bar(self, surface: pygame.Surface) -> None:
        height = SQUARE * ROWS
        share = 0.5 + 0.5 * math.tanh(self._score() / 500)
        white = round(height * share)
        surface.fill(theme.RED, (24, TOP, 14, height))
        surface.fill(theme.TEXT, (24, TOP + height - white, 14, white))
        middle = TOP + height // 2
        surface.fill(theme.GOLD, (20, middle - 1, 22, 3))

    def _draw_views(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        options: list[tuple[str, bool, Action | None]] = []
        for view in VIEWS:
            is_available = view == "2d" or self.board3d is not None
            if view == "search" and not self.settings.vs_computer:
                is_available = False
            action = (lambda view=view: self.set_view(view)) if is_available else None
            options.append((texts.VIEW_NAMES[view], view == self.view, action))
        self.controls.segments(surface, rect, options)

    def _draw_heading(self, surface: pygame.Surface) -> None:
        write(surface, self._status(), display(38), theme.TEXT, topleft=(40, 34))
        paragraph(surface, self._lead(), (40, 88), 330, theme.TEXT)
        hint = (40, theme.HEIGHT - 40)
        write(surface, texts.ROTATE_HINT, regular(15), theme.MUTED, bottomleft=hint)

    def _lead(self) -> str:
        if self._playback is not None:
            best = self._playback.best
            total = len(self._finished.names) if self._worker is None else self._total
            if best is not None and self._playback.shown == total:
                return texts.SEARCH_BEST.format(self._name_of(best))
            return texts.SEARCH_LEAD
        if not self.settings.vs_computer:
            return ""
        last = self.game.last_move
        if self.view == "search" and self._finished is None:
            return texts.SEARCH_IDLE
        if last is None:
            return texts.WHITE_STARTS
        if self._is_computer_turn() or self.game.turn is COMPUTER:
            return ""
        return texts.COMPUTER_PLAYED.format(last.name)

    def _name_of(self, move: RootMove) -> str:
        names = self._names if self._worker is not None else self._finished.names
        return names[self._playback.moves.index(move)]

    def _draw_wide_panel(self, surface: pygame.Surface) -> None:
        panel.background(surface, WIDE_PANEL)
        left, width = WIDE_PANEL + 32, theme.WIDTH - WIDE_PANEL - 64
        self._draw_views(surface, pygame.Rect(left, 32, width, 42))
        write(surface, self._status(), display(28), theme.TEXT, topleft=(left, 96))
        y = panel.rule(surface, left, 148, width)
        score = panel.score_text(self._score())
        if self.settings.vs_computer:
            y = self._draw_search(surface, left, y, width, score)
        else:
            y = panel.stat(surface, left, y, texts.SCORE, score)
        y = panel.rule(surface, left, y, width) - 4
        rows = (theme.HEIGHT - 100 - y) // 26
        panel.move_list(surface, left, y, width, self.game.history, rows)
        self._draw_game_buttons(surface, left, width)

    def _draw_search(
        self, surface: pygame.Surface, left: int, y: int, width: int, score: str
    ) -> int:
        """Show the running search, or the last finished one."""
        moves: list[RootMove] = []
        names, total, seconds = self._names, self._total, "…"
        if self._worker is not None:
            moves = self._worker.root_moves[: len(names)]
        elif self._finished is not None:
            analysis = self._finished.analysis
            moves, names = list(analysis.root_moves), self._finished.names
            total = len(moves)
            seconds = f"{texts.decimal(analysis.seconds)} s"
        positions = texts.number(sum(move.positions for move in moves))
        panel.stat(surface, left, y, texts.POSITIONS, positions if moves else "–")
        panel.stat(surface, left + 150, y, texts.TIME, seconds if moves else "–")
        y = panel.stat(surface, left + 290, y, texts.SCORE, score)
        y = panel.work_chart(surface, left, y, width, moves, max(total, 1))
        return panel.improvements(surface, left, y, width, list(zip(moves, names)))

    def _draw_narrow_panel(self, surface: pygame.Surface) -> None:
        panel.background(surface, NARROW_PANEL)
        left, width = NARROW_PANEL + 28, theme.WIDTH - NARROW_PANEL - 56
        self._draw_views(surface, pygame.Rect(left, 32, width, 42))
        y = 98
        is_playing = self._playback is not None
        if is_playing:
            y = self._draw_playback(surface, left, y, width)
        elif self.settings.vs_computer and self._finished is not None:
            analysis = self._finished.analysis
            positions = texts.number(analysis.positions)
            seconds = f"{texts.decimal(analysis.seconds)} s"
            y = panel.stat(surface, left, y, texts.POSITIONS, positions)
            y = panel.stat(surface, left, y, texts.TIME, seconds)
        if not is_playing:
            score = panel.score_text(self._score())
            y = panel.stat(surface, left, y, texts.SCORE, score)
        y = panel.rule(surface, left, y, width) - 4
        bottom = theme.HEIGHT - (252 if self.view == "search" else 156)
        rows = (bottom - y) // 26
        panel.move_list(surface, left, y, width, self.game.history, rows)

        if self.view == "search":
            self._draw_search_buttons(surface, left, width)
        camera = pygame.Rect(left, theme.HEIGHT - 130, width, 44)
        reset = self.board3d.camera.go_home
        self.controls.button(surface, camera, texts.RESET_VIEW, reset)
        self._draw_game_buttons(surface, left, width)

    def _draw_playback(
        self, surface: pygame.Surface, left: int, y: int, width: int
    ) -> int:
        playback = self._playback
        total = len(self._finished.names) if self._worker is None else self._total
        if playback.current is not None:
            name = self._name_of(playback.current)
            write(surface, name, mono(15), theme.TEXT, topleft=(left, y))
        progress = texts.MOVE_OF.format(playback.shown, total)
        right = left + width
        write(surface, progress, mono(14), theme.MUTED, topright=(right, y))
        surface.fill(theme.LINE, (left, y + 30, width, 6))
        surface.fill(theme.GOLD, (left, y + 30, width * playback.shown // total, 6))
        y = panel.stat(
            surface, left, y + 54, texts.POSITIONS, texts.number(playback.positions)
        )
        best = playback.best
        name = self._name_of(best) if best is not None else "–"
        bottom = panel.stat(surface, left, y, texts.BEST_SO_FAR, name)
        if best is not None:
            score = panel.score_text(best.score)
            write(surface, score, mono(16), theme.MUTED, topright=(right, y + 26))
        return bottom

    def _draw_search_buttons(
        self, surface: pygame.Surface, left: int, width: int
    ) -> None:
        y = theme.HEIGHT - 234
        rect = pygame.Rect(left + 64, y, width - 64, 38)
        middle = (left, rect.centery)
        write(surface, texts.SPEED, regular(15), theme.MUTED, midleft=middle)
        options = [
            (
                f"{speed:g}×".replace(".", ","),
                speed == self.speed,
                lambda speed=speed: self._set_speed(speed),
            )
            for speed in SPEEDS
        ]
        self.controls.segments(surface, rect, options, digits=True)
        rect = pygame.Rect(left, y + 50, width, 44)
        if self._playback is not None:
            label = texts.RESUME if self._playback.is_paused else texts.PAUSE
            self.controls.button(surface, rect, label, self._toggle_pause)
        else:
            enabled = self._finished is not None and self._slide is None
            label = texts.REPLAY
            self.controls.button(surface, rect, label, self.replay, enabled)

    def _draw_game_buttons(
        self, surface: pygame.Surface, left: int, width: int
    ) -> None:
        half = (width - 10) // 2
        y = theme.HEIGHT - 76
        undo = pygame.Rect(left, y, half, 44)
        self.controls.button(
            surface, undo, texts.UNDO, self.undo, bool(self.game.history)
        )
        menu = pygame.Rect(left + width - half, y, half, 44)
        if self.game.is_over:
            self.controls.button(
                surface, menu, texts.NEW_GAME, self.restart, primary=True
            )
        else:
            self.controls.button(surface, menu, texts.MENU, self.open_menu)

    def _draw_promotion(self, surface: pygame.Surface) -> None:
        """Let the player choose a piece. The rest of the window waits."""
        self.controls.block()
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((*theme.BACKGROUND, 170))
        surface.blit(shade, (0, 0))
        center = LEFT + SQUARE * 4 if self.view == "2d" else NARROW_PANEL // 2
        rect = pygame.Rect(0, 0, 468, 190)
        rect.center = (center, theme.HEIGHT // 2 - 10)
        pygame.draw.rect(surface, theme.PANEL, rect, border_radius=10)
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=10)
        title = (rect.centerx, rect.top + 20)
        write(surface, texts.PROMOTION, display(20), theme.TEXT, midtop=title)
        origin, target = self._promotion
        for index, (key, kind) in enumerate(PROMOTION_KEYS.items()):
            cell = pygame.Rect(rect.left + 24 + index * 107, rect.top + 60, 98, 108)
            self.controls.button(
                surface, cell, "", lambda kind=kind: self._play(origin, target, kind)
            )
            image = piece_image(self.game.turn, kind, 72)
            surface.blit(image, image.get_rect(midtop=(cell.centerx, cell.top + 6)))
            label = (cell.centerx, cell.bottom - 7)
            letter = pygame.key.name(key).upper()
            write(surface, letter, mono(14), theme.MUTED, midbottom=label)
