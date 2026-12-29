"""The start screen."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pygame

from . import texts, theme
from .assets import display, regular, semibold
from .controls import Action, Controls, paragraph, write
from .match import VIEWS, Settings

LEFT: int = 80
WIDTH: int = theme.WIDTH - 2 * LEFT
CARD: tuple[int, int] = (360, 296)
PICTURE_HEIGHT: int = 202


class Menu:
    """Choice of the board, the opponent and the search depth."""

    def __init__(
        self,
        settings: Settings,
        previews: dict[str, pygame.Surface],
        controls: Controls,
        start: Callable[[Settings], None],
        resume: Action | None = None,
    ) -> None:
        self.settings = settings
        self.previews = previews  # views without a preview are not available
        self.controls = controls
        self._start = start
        self._resume = resume  # goes back to an unfinished game

    def update(self, seconds: float) -> bool:
        return False

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.controls.click()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._start(self.settings)
            elif event.key == pygame.K_ESCAPE and self._resume is not None:
                self._resume()
            elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                view = VIEWS[event.key - pygame.K_1]
                if self._is_available(view):
                    self._change(view=view)

    def _change(self, **changes: object) -> None:
        self.settings = replace(self.settings, **changes)
        if not self._is_available(self.settings.view):
            view = "3d" if "3d" in self.previews else "2d"
            self.settings = replace(self.settings, view=view)

    def _is_available(self, view: str) -> bool:
        is_possible = view != "search" or self.settings.vs_computer
        return view in self.previews and is_possible

    def draw(self, surface: pygame.Surface) -> None:
        self.controls.begin()
        surface.fill(theme.BACKGROUND)
        write(surface, texts.MENU_TITLE, display(52), theme.TEXT, topleft=(LEFT, 58))
        lead = (LEFT, 132)
        write(surface, texts.MENU_LEAD, regular(18), theme.MUTED, topleft=lead)
        for index, view in enumerate(VIEWS):
            left = LEFT + index * (WIDTH - CARD[0]) // 2
            self._draw_card(surface, pygame.Rect((left, 192), CARD), view)
        self._draw_options(surface)

    def _draw_card(self, surface: pygame.Surface, rect: pygame.Rect, view: str) -> None:
        is_available = self._is_available(view)
        is_hovered = is_available and self.controls.add_area(
            rect, lambda: self._change(view=view)
        )
        surface.fill(theme.PANEL, rect)
        if view in self.previews:
            picture = self.previews[view]
            picture.set_alpha(255 if is_available else 70)
            surface.blit(picture, rect)
        is_chosen = is_available and view == self.settings.view
        border = theme.GOLD if is_chosen else theme.MUTED if is_hovered else theme.LINE
        color = theme.TEXT if is_available else theme.BORDER
        name = (rect.left + 22, rect.top + PICTURE_HEIGHT + 16)
        write(surface, texts.VIEW_NAMES[view], display(24), color, topleft=name)
        write(
            surface,
            texts.VIEW_LEADS[view],
            regular(16),
            theme.MUTED if is_available else theme.BORDER,
            topleft=(name[0], name[1] + 40),
        )
        pygame.draw.rect(surface, border, rect, 2 if is_chosen else 1)

    def _draw_options(self, surface: pygame.Surface) -> None:
        top = 540
        settings = self.settings
        write(surface, texts.OPPONENT, semibold(16), theme.TEXT, topleft=(LEFT, top))
        opponents = [
            (
                name,
                settings.vs_computer is vs_computer,
                lambda vs_computer=vs_computer: self._change(vs_computer=vs_computer),
            )
            for name, vs_computer in zip(texts.OPPONENTS, (True, False))
        ]
        rect = pygame.Rect(LEFT, top + 32, CARD[0], 48)
        self.controls.segments(surface, rect, opponents)

        left = LEFT + (WIDTH - CARD[0]) // 2
        color = theme.TEXT if settings.vs_computer else theme.BORDER
        write(surface, texts.DEPTH, semibold(16), color, topleft=(left, top))
        depths = [
            (
                str(depth),
                settings.vs_computer and depth == settings.depth,
                (lambda depth=depth: self._change(depth=depth))
                if settings.vs_computer
                else None,
            )
            for depth in range(1, 6)
        ]
        rect = pygame.Rect(left, top + 32, CARD[0], 48)
        self.controls.segments(surface, rect, depths, digits=True)
        if settings.vs_computer:
            paragraph(surface, texts.DEPTH_HINT, (left, top + 94), CARD[0], size=15)

        start = pygame.Rect(LEFT + WIDTH - CARD[0], top + 32, CARD[0], 48)
        self.controls.button(
            surface,
            start,
            texts.START,
            lambda: self._start(self.settings),
            primary=True,
        )
        if self._resume is not None:
            back = start.move(0, 60)
            self.controls.button(surface, back, texts.RESUME_GAME, self._resume)
        if "3d" not in self.previews:
            write(
                surface,
                texts.NO_3D,
                regular(16),
                theme.CORAL,
                topleft=(LEFT, theme.HEIGHT - 72),
            )
