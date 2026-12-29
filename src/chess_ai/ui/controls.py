"""Buttons and drawing helpers.

Controls are drawn again on every frame. Each one registers its area, and a click
runs the action of the area under the mouse.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import lru_cache

import pygame

from . import theme
from .assets import mono, regular, semibold

Action = Callable[[], None]
SMOOTHING: int = 4  # shapes are drawn larger and scaled down for smooth edges


@lru_cache(maxsize=256)
def _rounded(
    size: tuple[int, int], radius: int, fill: theme.RGB | None, border: theme.RGB
) -> pygame.Surface:
    large = pygame.Surface((size[0] * SMOOTHING, size[1] * SMOOTHING), pygame.SRCALPHA)
    corner = radius * SMOOTHING
    pygame.draw.rect(large, border, large.get_rect(), border_radius=corner)
    inner = large.get_rect().inflate(-2 * SMOOTHING, -2 * SMOOTHING)
    color = (*fill, 255) if fill is not None else (0, 0, 0, 0)
    pygame.draw.rect(large, color, inner, border_radius=corner - SMOOTHING)
    return pygame.transform.smoothscale(large, size)


@lru_cache(maxsize=64)
def circle(
    diameter: int, fill: theme.RGB | None, border: theme.RGB, width: int
) -> pygame.Surface:
    """Return a smooth circle, or a ring when `fill` is None."""
    side = diameter * SMOOTHING
    large = pygame.Surface((side, side), pygame.SRCALPHA)
    center, radius = (side // 2, side // 2), side // 2
    pygame.draw.circle(large, border, center, radius)
    color = (*fill, 255) if fill is not None else (0, 0, 0, 0)
    pygame.draw.circle(large, color, center, radius - width * SMOOTHING)
    return pygame.transform.smoothscale(large, (diameter, diameter))


def write(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    color: theme.RGB,
    **anchor: int | tuple[int, int],
) -> pygame.Rect:
    """Draw one line of text at an anchor such as `topleft=(10, 20)`."""
    image = font.render(text, True, color)
    return surface.blit(image, image.get_rect(**anchor))


def wrap(text: str, font: pygame.font.Font, width: int) -> list[str]:
    """Split a text into lines that fit the width."""
    lines: list[str] = []
    for word in text.split():
        if lines and font.size(f"{lines[-1]} {word}")[0] <= width:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines


class Controls:
    """The clickable areas of the current frame."""

    def __init__(self) -> None:
        self.mouse: tuple[int, int] = (-1, -1)
        self._areas: list[tuple[pygame.Rect, Action]] = []

    def begin(self) -> None:
        self._areas.clear()

    def add_area(self, rect: pygame.Rect, action: Action) -> bool:
        """Make an area clickable. Return True if the mouse is over it."""
        self._areas.append((rect, action))
        return rect.collidepoint(self.mouse)

    def block(self) -> None:
        """Disable everything drawn so far, for example below a dialog."""
        self._areas.clear()

    def hovered(self) -> int | None:
        """Return the number of the area under the mouse."""
        for index in reversed(range(len(self._areas))):
            if self._areas[index][0].collidepoint(self.mouse):
                return index
        return None

    def click(self) -> bool:
        """Run the action under the mouse. Return False if there is none."""
        index = self.hovered()
        if index is None:
            return False
        self._areas[index][1]()
        return True

    def button(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        action: Action,
        enabled: bool = True,
        primary: bool = False,
    ) -> None:
        hover = enabled and self.add_area(rect, action)
        if primary:
            fill = border = theme.HEAT[-1] if hover else theme.GOLD
            color = theme.BACKGROUND
        else:
            fill = theme.RAISED if hover else theme.PANEL
            border = theme.GOLD if hover else theme.BORDER if enabled else theme.LINE
            color = theme.TEXT if enabled else theme.BORDER
        surface.blit(_rounded(rect.size, 6, fill, border), rect)
        write(surface, label, semibold(16), color, center=rect.center)

    def segments(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        options: Sequence[tuple[str, bool, Action | None]],
        digits: bool = False,
    ) -> None:
        """Draw a row of options: label, whether it is chosen, and the action.

        An option without an action is disabled.
        """
        surface.blit(_rounded(rect.size, 6, theme.BACKGROUND, theme.BORDER), rect)
        font = mono(15) if digits else semibold(15)
        # Every option gets the same space around its label.
        widths = [font.size(label)[0] for label, _, _ in options]
        spare = (rect.width - sum(widths)) / len(options)
        right = rect.left
        for index, (label, is_chosen, action) in enumerate(options):
            left = right
            right = rect.left + round(sum(widths[: index + 1]) + spare * (index + 1))
            cell = pygame.Rect(left, rect.top, right - left, rect.height)
            hover = action is not None and self.add_area(cell, action)
            color = theme.MUTED if action is not None else theme.BORDER
            if is_chosen:
                size = (cell.width - 6, cell.height - 6)
                chosen = _rounded(size, 4, theme.TEXT, theme.TEXT)
                surface.blit(chosen, (cell.left + 3, cell.top + 3))
                color = theme.BACKGROUND
            elif hover:
                color = theme.TEXT
            write(surface, label, font, color, center=cell.center)


def paragraph(
    surface: pygame.Surface,
    text: str,
    position: tuple[int, int],
    width: int,
    color: theme.RGB = theme.MUTED,
    size: int = 16,
) -> int:
    """Draw wrapped text and return the y coordinate below it."""
    x, y = position
    for line in wrap(text, regular(size), width):
        write(surface, line, regular(size), color, topleft=(x, y))
        y += round(size * 1.4)
    return y
