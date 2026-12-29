import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame
import pytest

from chess_ai.engine.constants import PieceType
from chess_ai.ui import theme
from chess_ai.ui.board2d import LEFT, SQUARE, TOP
from chess_ai.ui.board3d.camera import Camera
from chess_ai.ui.board3d.view import Board3D, Unavailable3D
from chess_ai.ui.controls import Controls
from chess_ai.ui.match import Match, Settings

SIZE: tuple[int, int] = (1000, theme.HEIGHT)


@pytest.fixture(scope="module")
def surface() -> pygame.Surface:
    pygame.init()
    return pygame.display.set_mode((theme.WIDTH, theme.HEIGHT))


@pytest.fixture(scope="module")
def board3d() -> Board3D:
    try:
        return Board3D(SIZE)
    except Unavailable3D as error:
        pytest.skip(f"no OpenGL 3.3: {error}")


def click(match: Match, position: tuple[int, int]) -> None:
    match.controls.mouse = position
    for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        match.handle(pygame.event.Event(kind, pos=position, button=1))


def click_square(match: Match, square: str) -> None:
    """Click a square, or the upper part of the piece on it."""
    row, col = 8 - int(square[1]), ord(square[0]) - ord("a")
    if match.view == "2d":
        click(match, (LEFT + col * SQUARE + 40, TOP + row * SQUARE + 40))
        return
    is_empty = match.game.board.get_piece(row, col) is None
    point = np.array([[col - 3.5, 0.06 if is_empty else 0.7, row - 3.5]])
    x, y = match.board3d.camera.project(point, *SIZE)[0]
    click(match, (round(x), round(y)))


def run(match: Match, surface: pygame.Surface, moves: int) -> None:
    """Let the time pass until the history has the given length."""
    deadline = time.monotonic() + 10
    while len(match.game.history) < moves or match._slide or match._playback:
        assert time.monotonic() < deadline
        match.update(0.1)
        time.sleep(0.001)
    match.draw(surface)


def test_game_in_2d_against_the_computer(surface: pygame.Surface) -> None:
    match = Match(Settings(depth=1), None, Controls(), lambda: None)
    match.draw(surface)
    click_square(match, "e2")
    click_square(match, "e4")
    run(match, surface, 2)
    assert match.game.history[0].name == "e4"
    match.undo()
    assert not match.game.history


def test_undo_stops_a_running_search(surface: pygame.Surface) -> None:
    match = Match(Settings(depth=5), None, Controls(), lambda: None)
    click_square(match, "e2")
    click_square(match, "e4")
    for _ in range(10):
        match.update(0.1)
    assert match._worker is not None
    match.undo()
    match.draw(surface)
    assert match._worker is None and not match.game.history


def test_promotion_waits_for_a_choice(surface: pygame.Surface) -> None:
    match = Match(Settings(vs_computer=False), None, Controls(), lambda: None)
    for move in ("a2a4", "b7b5", "a4b5", "a7a6", "b5a6", "h7h6", "a6a7", "h6h5"):
        click_square(match, move[:2])
        click_square(match, move[2:])
        run(match, surface, 1)
    click_square(match, "a7")
    click_square(match, "b8")
    match.draw(surface)
    assert len(match.game.history) == 8
    match.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_n))
    assert match.game.board.get_piece(0, 1).kind is PieceType.KNIGHT


@pytest.mark.parametrize("view", ("3d", "search"))
def test_game_in_3d(surface: pygame.Surface, board3d: Board3D, view: str) -> None:
    match = Match(Settings(view, depth=1), board3d, Controls(), lambda: None)
    match.draw(surface)
    click_square(match, "d2")
    click_square(match, "d4")
    run(match, surface, 2)
    assert match.game.history[0].name == "d4"


def test_dragging_turns_the_board_without_selecting(
    surface: pygame.Surface, board3d: Board3D
) -> None:
    match = Match(Settings("3d"), board3d, Controls(), lambda: None)
    match.draw(surface)
    yaw = board3d.camera.yaw
    event = pygame.event.Event
    match.handle(event(pygame.MOUSEBUTTONDOWN, pos=(500, 600), button=1))
    match.handle(event(pygame.MOUSEMOTION, pos=(600, 600), rel=(100, 0)))
    match.handle(event(pygame.MOUSEBUTTONUP, pos=(600, 600), button=1))
    assert board3d.camera.yaw != yaw
    assert match.game.selected is None


@pytest.mark.parametrize("yaw", (-170, -45, 0, 100))
@pytest.mark.parametrize("pitch", (10, 45, 89))
def test_ray_goes_back_through_the_projected_point(yaw: float, pitch: float) -> None:
    camera = Camera((yaw, pitch, 25))
    point = np.array([2.5, 0.0, -1.5])
    x, y = camera.project(point[None], *SIZE)[0]
    origin, direction = camera.ray(x, y, *SIZE)
    distance = -origin[1] / direction[1]
    assert np.allclose(origin + direction * distance, point, atol=1e-6)
