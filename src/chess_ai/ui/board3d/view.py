"""The 3D board: drawn off screen with OpenGL and copied to the pygame window."""

from __future__ import annotations

import math

import moderngl
import numpy as np
import pygame

from ...engine.board import Square
from ...engine.constants import COLS, ROWS, Color, PieceType
from .. import theme
from ..assets import mono
from ..scene import PieceView, Scene
from . import shaders
from .camera import Camera, Pose, look_at
from .meshes import HEIGHTS, box, piece_mesh, ring, turned

PLAY_POSE: Pose = (-14.0, 50.0, 25.5)
SEARCH_POSE: Pose = (-45.0, 33.0, 25.5)

SAMPLES: int = 4
SHADOW_SIZE: int = 2048
SUN: np.ndarray = np.array([-0.9, 1.15, 0.35]) / np.linalg.norm([-0.9, 1.15, 0.35])
TILE_HEIGHT: float = 0.06
BOARD_HALF: float = 4.32
COLUMN_HEIGHT: float = 2.6
# Height of the foot, its radius and the radius above it, for finding clicks.
FOOT_HEIGHT: float = 0.25
FOOT_RADIUS: float = 0.35
BODY_RADIUS: float = 0.2

# Bottom and top color of the pieces.
PIECE_COLORS: dict[Color, tuple[theme.RGB, theme.RGB]] = {
    Color.WHITE: ((206, 194, 196), (255, 252, 244)),
    Color.BLACK: ((190, 44, 60), (255, 128, 80)),
}
KNIGHT_TURN: dict[Color, float] = {
    Color.WHITE: -math.pi / 2 + 0.8,
    Color.BLACK: math.pi / 2 + 0.8,
}

INSTANCE_FORMAT: str = "3f 3f 1f 3f 3f 1f/i"
INSTANCE_FIELDS: tuple[str, ...] = (
    "offset", "scale", "turn", "bottom_color", "top_color", "glow",
)  # fmt: skip
INSTANCE_BYTES: int = 14 * 4
MAX_COPIES: int = 256  # of one mesh: squares, columns and the frame of a column
SHADOW_FORMAT: str = "3f 3f 1f 28x/i"

Instance = tuple[float, ...]


class Unavailable3D(Exception):
    """OpenGL 3.3 does not work on this computer."""


def _create_context() -> moderngl.Context:
    errors = []
    options: tuple[dict[str, str], ...] = (
        {},
        {"backend": "egl"},
        {"backend": "egl", "libgl": "libGL.so.1", "libegl": "libEGL.so.1"},
    )
    for settings in options:
        try:
            return moderngl.create_context(standalone=True, require=330, **settings)
        except Exception as error:  # each driver raises its own error type
            errors.append(str(error))
    raise Unavailable3D("; ".join(errors))


def _instance(
    x: float,
    y: float,
    z: float,
    color: theme.RGB,
    scale: tuple[float, float, float] = (1, 1, 1),
    top: theme.RGB | None = None,
    turn: float = 0.0,
    glow: float = 0.0,
) -> Instance:
    bottom = [channel / 255 for channel in color]
    upper = [channel / 255 for channel in top or color]
    return (x, y, z, *scale, turn, *bottom, *upper, glow)


def _center(row: float, col: float) -> tuple[float, float]:
    """Return the x and z coordinates of the center of a square."""
    return col - (COLS - 1) / 2, row - (ROWS - 1) / 2


class _Batch:
    """All copies of one mesh, drawn with a single call."""

    def __init__(
        self,
        context: moderngl.Context,
        program: moderngl.Program,
        shadow_program: moderngl.Program,
        mesh: np.ndarray,
    ) -> None:
        vertices = context.buffer(mesh.astype("f4").tobytes())
        size = MAX_COPIES * INSTANCE_BYTES
        self.instances = context.buffer(reserve=size, dynamic=True)
        self.count = 0
        self.scene = context.vertex_array(
            program,
            [
                (vertices, "3f 3f", "in_position", "in_normal"),
                (self.instances, INSTANCE_FORMAT, *INSTANCE_FIELDS),
            ],
        )
        self.shadow = context.vertex_array(
            shadow_program,
            [
                (vertices, "3f 12x", "in_position"),
                (self.instances, SHADOW_FORMAT, *INSTANCE_FIELDS[:3]),
            ],
        )

    def fill(self, instances: list[Instance]) -> None:
        self.count = len(instances)
        if instances:
            self.instances.orphan()
            self.instances.write(np.array(instances, dtype="f4").tobytes())


class Board3D:
    """Draws a scene in 3D and finds the square under the mouse."""

    def __init__(self, size: tuple[int, int]) -> None:
        self.size = size
        self.camera = Camera(PLAY_POSE)
        self._context = context = _create_context()
        self._program = context.program(
            vertex_shader=shaders.SCENE_VERTEX, fragment_shader=shaders.SCENE_FRAGMENT
        )
        self._shadow_program = context.program(
            vertex_shader=shaders.SHADOW_VERTEX, fragment_shader=shaders.SHADOW_FRAGMENT
        )
        self._batches = self._create_batches()
        self._background = self._create_background()

        self._shadow_map = context.depth_texture((SHADOW_SIZE, SHADOW_SIZE))
        self._shadow_map.compare_func = "<="
        self._shadow_buffer = context.framebuffer(depth_attachment=self._shadow_map)
        samples = min(SAMPLES, context.max_samples)
        self._canvas = context.framebuffer(
            context.renderbuffer(size, 3, samples=samples),
            context.depth_renderbuffer(size, samples=samples),
        )
        self._resolved = context.framebuffer(context.renderbuffer(size, 3))
        self._pixels = bytearray(size[0] * size[1] * 3)
        self._scene: Scene | None = None

    def _create_batches(self) -> dict[object, _Batch]:
        meshes: dict[object, np.ndarray] = {
            kind: piece_mesh(kind) for kind in PieceType
        }
        meshes["box"] = box()
        meshes["dot"] = turned(((0, 0.15), (0.03, 0.15), (0.04, 0.13), (0.04, 0)))
        meshes["ring"] = ring(0.42, 0.035)
        return {
            name: _Batch(self._context, self._program, self._shadow_program, mesh)
            for name, mesh in meshes.items()
        }

    def _create_background(self) -> moderngl.VertexArray:
        program = self._context.program(
            vertex_shader=shaders.BACKGROUND_VERTEX,
            fragment_shader=shaders.BACKGROUND_FRAGMENT,
        )
        program["background"] = tuple(c / 255 for c in theme.BACKGROUND)
        program["halo"] = (0.13, 0.035, 0.105)
        program["aspect"] = self.size[0] / self.size[1]
        corners = np.array([-1, -1, 3, -1, -1, 3], dtype="f4")
        buffer = self._context.buffer(corners.tobytes())
        return self._context.vertex_array(program, [(buffer, "2f", "in_corner")])

    # --- Drawing ---

    def draw(self, surface: pygame.Surface, scene: Scene) -> None:
        """Draw the scene in the top left corner of the surface."""
        self._scene = scene
        for name, instances in self._collect(scene).items():
            self._batches[name].fill(instances)
        self._render()
        image = pygame.image.frombuffer(self._pixels, self.size, "RGB")
        surface.blit(image, (0, 0))
        self._draw_coordinates(surface)

    def _render(self) -> None:
        context = self._context
        batches = [batch for batch in self._batches.values() if batch.count]
        light = self._light_matrix().T.astype("f4").tobytes()

        context.enable(moderngl.DEPTH_TEST)
        self._shadow_buffer.use()
        self._shadow_buffer.clear()
        self._shadow_program["light"].write(light)
        for batch in batches:
            batch.shadow.render(instances=batch.count)

        width, height = self.size
        # OpenGL rows start at the bottom and pygame rows at the top.
        flip = np.diag([1.0, -1.0, 1.0, 1.0])
        camera = flip @ self.camera.matrix(width / height)
        self._program["camera"].write(camera.T.astype("f4").tobytes())
        self._program["light"].write(light)
        self._program["eye"] = tuple(self.camera.eye)
        self._program["sun"] = tuple(SUN)
        self._shadow_map.use(0)
        self._canvas.use()
        self._canvas.clear()
        for batch in batches:
            batch.scene.render(instances=batch.count)
        self._background.render()

        context.copy_framebuffer(self._resolved, self._canvas)
        self._resolved.read_into(self._pixels, components=3, alignment=1)

    @staticmethod
    def _light_matrix() -> np.ndarray:
        view = look_at(SUN * 20, np.zeros(3), np.array([0.0, 0.0, 1.0]))
        size, near, far = 7.6, 8.0, 32.0
        projection = np.diag([1 / size, 1 / size, -2 / (far - near), 1.0])
        projection[2, 3] = -(far + near) / (far - near)
        return projection @ view

    def _collect(self, scene: Scene) -> dict[object, list[Instance]]:
        """Turn the scene into copies of the meshes."""
        copies: dict[object, list[Instance]] = {name: [] for name in self._batches}
        slab = BOARD_HALF * 2
        copies["box"].append(
            _instance(0, -0.42, 0, (30, 26, 40), (slab, 0.42, slab), (62, 54, 71))
        )
        for row in range(ROWS):
            for col in range(COLS):
                self._add_square(copies, scene, (row, col))
        for piece in scene.pieces:
            x, z = _center(piece.row, piece.col)
            y = self._floor(scene, piece) + piece.lift
            bottom, top = PIECE_COLORS[piece.color]
            is_knight = piece.kind is PieceType.KNIGHT
            turn = KNIGHT_TURN[piece.color] if is_knight else 0.0
            copies[piece.kind].append(_instance(x, y, z, bottom, top=top, turn=turn))
        return copies

    def _add_square(
        self, copies: dict[object, list[Instance]], scene: Scene, square: Square
    ) -> None:
        row, col = square
        x, z = _center(row, col)
        is_light = (row + col) % 2 == 0
        color = theme.LIGHT_SQUARE if is_light else theme.DARK_SQUARE
        glow = 0.0
        if square in scene.last_move:
            color = theme.LIGHT_LAST_MOVE if is_light else theme.DARK_LAST_MOVE
        if square == scene.check:
            color, glow = theme.RED, 0.3
        if square == scene.selected:
            color, glow = theme.GOLD, 0.35
        tile = (0.985, TILE_HEIGHT, 0.985)
        copies["box"].append(_instance(x, 0, z, color, tile, glow=glow))

        column = scene.columns.get(square)
        if column is not None and column.height > 0.002:
            height = column.height * COLUMN_HEIGHT
            color = theme.heat_color(0.12 + 0.8 * column.heat)
            scale = (0.93, height, 0.93)
            copies["box"].append(_instance(x, TILE_HEIGHT, z, color, scale, glow=0.25))
            if square == scene.current:
                top = TILE_HEIGHT + height
                rim, inner = (0.97, 0.05, 0.97), (0.84, 0.06, 0.84)
                copies["box"].append(
                    _instance(x, top, z, theme.HEAT[-1], rim, glow=0.8)
                )
                copies["box"].append(_instance(x, top, z, color, inner, glow=0.25))
        if square in scene.targets:
            mesh = "ring" if scene.targets[square] else "dot"
            y = TILE_HEIGHT + (0.03 if scene.targets[square] else 0)
            copies[mesh].append(_instance(x, y, z, theme.GOLD, glow=0.45))

    @staticmethod
    def _floor(scene: Scene, piece: PieceView) -> float:
        """Return the height at which a piece stands."""
        column = scene.columns.get((round(piece.row), round(piece.col)))
        height = column.height if column is not None else 0.0
        return TILE_HEIGHT + height * COLUMN_HEIGHT

    def _draw_coordinates(self, surface: pygame.Surface) -> None:
        """Label the two edges that are closer to the camera."""
        eye = self.camera.eye
        edge = BOARD_HALF + 0.32
        front = math.copysign(edge, eye[2])
        side = math.copysign(edge, eye[0])
        labels, points = [], []
        for index in range(COLS):
            place = index - (COLS - 1) / 2
            labels += ["abcdefgh"[index], str(ROWS - index)]
            points += [(place, -0.2, front), (side, -0.2, place)]
        pixels = self.camera.project(np.array(points), *self.size)
        for label, center in zip(labels, pixels):
            text = mono(15).render(label, True, theme.MUTED)
            surface.blit(text, text.get_rect(center=center))

    # --- Mouse ---

    def pick(self, position: tuple[int, int]) -> list[Square]:
        """Return the squares under the mouse, the most likely one first.

        A piece can hide the square behind it, so both are returned.
        """
        origin, direction = self.camera.ray(*position, *self.size)
        hits: list[tuple[float, Square]] = []
        if direction[1] < 0:
            distance = (TILE_HEIGHT - origin[1]) / direction[1]
            x, _, z = origin + direction * distance
            row, col = math.floor(z + ROWS / 2), math.floor(x + COLS / 2)
            if 0 <= row < ROWS and 0 <= col < COLS:
                hits.append((distance, (row, col)))
        for piece in self._scene.pieces if self._scene else ():
            distance = self._hit_piece(origin, direction, piece)
            if distance is not None:
                hits.append((distance, (round(piece.row), round(piece.col))))
        return [square for _, square in sorted(hits)]

    @staticmethod
    def _hit_piece(
        origin: np.ndarray, direction: np.ndarray, piece: PieceView
    ) -> float | None:
        """Return the distance to a piece, treated as two cylinders, or None."""
        x, z = _center(piece.row, piece.col)
        cylinders = (
            (FOOT_RADIUS, 0.0, FOOT_HEIGHT),
            (BODY_RADIUS, FOOT_HEIGHT, HEIGHTS[piece.kind]),
        )
        ox, oz = origin[0] - x, origin[2] - z
        dx, dz = direction[0], direction[2]
        a = dx * dx + dz * dz
        b = ox * dx + oz * dz
        hits = []
        for radius, bottom, top in cylinders:
            root = b * b - a * (ox * ox + oz * oz - radius**2)
            if a < 1e-9 or root < 0:
                continue
            distance = (-b - math.sqrt(root)) / a
            if bottom <= origin[1] + direction[1] * distance <= top:
                hits.append(distance)
        return min(hits, default=None)
