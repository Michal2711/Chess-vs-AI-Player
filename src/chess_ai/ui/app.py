"""Window, main loop and switching between the menu and the game."""

from __future__ import annotations

import sys
from dataclasses import replace
from functools import partial

import pygame

from ..engine.board import Board
from . import texts, theme
from .board2d import LEFT, SQUARE, TOP, Board2D
from .board3d.view import PLAY_POSE, SEARCH_POSE, Board3D, Unavailable3D
from .controls import Controls
from .match import Match, Settings
from .menu import CARD, PICTURE_HEIGHT, Menu
from .scene import Column, PieceView, Scene, snapshot

BOARD_SIZE: tuple[int, int] = (1000, theme.HEIGHT)
SCREEN_SHARE: float = 0.88  # largest part of the screen taken by the window
# Raised squares in the menu picture of the search view.
SAMPLE_WORK: dict[tuple[int, int], float] = {
    (3, 4): 1.0, (3, 3): 0.72, (2, 2): 0.5, (2, 5): 0.42, (3, 2): 0.3,
    (2, 3): 0.22, (2, 4): 0.18, (3, 5): 0.12, (4, 1): 0.08, (3, 6): 0.06,
}  # fmt: skip


class App:
    """Owns the window. The picture is drawn at a fixed size and then scaled."""

    def __init__(self, settings: Settings, skip_menu: bool) -> None:
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_caption(texts.WINDOW_TITLE)
        self.window = pygame.display.set_mode(self._window_size(), pygame.RESIZABLE)
        self.canvas = pygame.Surface((theme.WIDTH, theme.HEIGHT))
        self.controls = Controls()
        self.settings = settings
        self.board3d = self._create_board3d()
        self.previews = self._draw_previews()
        self.screen: Menu | Match | None = None
        if skip_menu:
            self.start(settings)
        else:
            self.open_menu()

    @staticmethod
    def _window_size() -> tuple[int, int]:
        width, height = pygame.display.get_desktop_sizes()[0]
        scale = min(
            1.0,
            width * SCREEN_SHARE / theme.WIDTH,
            height * SCREEN_SHARE / theme.HEIGHT,
        )
        return round(theme.WIDTH * scale), round(theme.HEIGHT * scale)

    @staticmethod
    def _create_board3d() -> Board3D | None:
        try:
            return Board3D(BOARD_SIZE)
        except Unavailable3D as error:
            print(f"3D is not available: {error}", file=sys.stderr)
            return None

    # --- Screens ---

    def open_menu(self) -> None:
        """Show the menu. An unfinished game waits and can be resumed."""
        resume = None
        if isinstance(self.screen, Match):
            match = self.screen
            match.close()
            self.settings = replace(match.settings, view=match.view)
            if match.game.history and not match.game.is_over:
                resume = partial(self._show, match)
        menu = Menu(self.settings, self.previews, self.controls, self.start, resume)
        self._show(menu)

    def start(self, settings: Settings) -> None:
        self.settings = settings
        if self.board3d is not None:
            is_search = settings.view == "search"
            camera = self.board3d.camera
            camera.home = SEARCH_POSE if is_search else PLAY_POSE
            camera.yaw, camera.pitch, camera.distance = camera.home
        self._show(Match(settings, self.board3d, self.controls, self.open_menu))

    def _show(self, screen: Menu | Match) -> None:
        self.controls.begin()
        self.screen = screen

    def _draw_previews(self) -> dict[str, pygame.Surface]:
        """Draw the pictures of the menu with the real boards."""
        pieces = [
            PieceView(piece.color, piece.kind, 4, 4)
            if (piece.row, piece.col) == (6, 4)
            else piece
            for piece in snapshot(Board())
        ]
        canvas = pygame.Surface((theme.WIDTH, theme.HEIGHT))
        canvas.fill(theme.BACKGROUND)
        Board2D().draw(canvas, Scene(pieces, last_move=((6, 4), (4, 4))))
        height = 8 * SQUARE * PICTURE_HEIGHT // CARD[0]
        lower_half = (LEFT, TOP + 8 * SQUARE - height, 8 * SQUARE, height)
        previews = {"2d": self._picture(canvas, lower_half)}
        if self.board3d is not None:
            columns = {s: Column(w, w) for s, w in SAMPLE_WORK.items()}
            views = {
                "3d": (PLAY_POSE, Scene(pieces, last_move=((6, 4), (4, 4)))),
                "search": (SEARCH_POSE, Scene(pieces, columns=columns, current=(3, 4))),
            }
            for name, ((yaw, pitch, distance), scene) in views.items():
                camera = self.board3d.camera
                camera.yaw, camera.pitch, camera.distance = yaw, pitch, distance
                self.board3d.draw(canvas, scene)
                previews[name] = self._picture(canvas, (0, 120, 1000, 561))
        return previews

    @staticmethod
    def _picture(
        canvas: pygame.Surface, area: tuple[int, int, int, int]
    ) -> pygame.Surface:
        part = canvas.subsurface(pygame.Rect(area).clip(canvas.get_rect()))
        return pygame.transform.smoothscale(part, (CARD[0], PICTURE_HEIGHT))

    # --- Main loop ---

    def run(self) -> None:
        clock = pygame.time.Clock()
        needs_drawing = True
        hovered: int | None = None
        while True:
            seconds = min(clock.tick(theme.FPS) / 1000, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    if isinstance(self.screen, Match):
                        self.screen.close()
                    pygame.quit()
                    return
                self._handle(event)
                needs_drawing |= event.type != pygame.MOUSEMOTION
                needs_drawing |= bool(getattr(event, "buttons", (0,))[0])
            needs_drawing |= self.screen.update(seconds)
            if self.controls.hovered() != hovered:
                hovered = self.controls.hovered()
                needs_drawing = True
            if needs_drawing:
                self.draw()
                needs_drawing = False

    def _handle(self, event: pygame.event.Event) -> None:
        """Pass an event on, with the mouse position in canvas pixels."""
        if hasattr(event, "pos"):
            area = self._area()
            scale = theme.WIDTH / area.width
            x, y = event.pos
            event.pos = round((x - area.left) * scale), round((y - area.top) * scale)
            self.controls.mouse = event.pos
        self.screen.handle(event)

    def _area(self) -> pygame.Rect:
        """Return the part of the window filled by the picture."""
        window = self.window.get_rect()
        return self.canvas.get_rect().fit(window)

    def draw(self) -> None:
        self.screen.draw(self.canvas)
        area = self._area()
        if area.size == self.canvas.get_size():
            picture = self.canvas
        else:
            picture = pygame.transform.smoothscale(self.canvas, area.size)
        self.window.fill(theme.BACKGROUND)
        self.window.blit(picture, area)
        pygame.display.flip()
