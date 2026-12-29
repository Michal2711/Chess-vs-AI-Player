"""Triangle meshes: rows of position and normal, three rows per triangle."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from ...engine.constants import PieceType

KNIGHT_FILE: Path = Path(__file__).parent / "knight.npz"
SEGMENTS: int = 48
STEPS: int = 6  # rings between two points of a profile

Profile = tuple[tuple[float, float], ...]  # height and radius

# Outlines of the turned pieces, in board squares.
PROFILES: dict[PieceType, Profile] = {
    PieceType.PAWN: (
        (0, 0.3), (0.07, 0.31), (0.11, 0.24), (0.17, 0.2), (0.24, 0.13), (0.44, 0.1),
        (0.5, 0.17), (0.53, 0.17), (0.56, 0.1), (0.62, 0.15), (0.7, 0.175),
        (0.78, 0.15), (0.84, 0.07), (0.86, 0),
    ),
    PieceType.ROOK: (
        (0, 0.34), (0.08, 0.35), (0.13, 0.28), (0.2, 0.24), (0.3, 0.19), (0.68, 0.17),
        (0.76, 0.23), (0.8, 0.26), (0.94, 0.26), (0.95, 0.18), (0.9, 0.17), (0.9, 0),
    ),
    PieceType.BISHOP: (
        (0, 0.33), (0.08, 0.34), (0.13, 0.26), (0.22, 0.19), (0.36, 0.12), (0.66, 0.09),
        (0.72, 0.19), (0.75, 0.19), (0.78, 0.11), (0.88, 0.175), (0.98, 0.17),
        (1.1, 0.1), (1.18, 0.035), (1.2, 0.055), (1.24, 0.055), (1.27, 0),
    ),
    PieceType.QUEEN: (
        (0, 0.36), (0.09, 0.37), (0.14, 0.29), (0.24, 0.21), (0.42, 0.13), (0.82, 0.1),
        (0.9, 0.2), (0.93, 0.2), (0.97, 0.12), (1.1, 0.16), (1.26, 0.245), (1.28, 0.2),
        (1.32, 0.13), (1.36, 0.06), (1.4, 0.075), (1.45, 0.05), (1.47, 0),
    ),
    PieceType.KING: (
        (0, 0.37), (0.09, 0.38), (0.14, 0.3), (0.24, 0.22), (0.44, 0.145),
        (0.88, 0.115), (0.96, 0.22), (0.99, 0.22), (1.03, 0.13), (1.16, 0.165),
        (1.34, 0.215), (1.37, 0.16), (1.42, 0.06), (1.45, 0.05), (1.46, 0),
    ),
    PieceType.KNIGHT: (
        (0, 0.34), (0.08, 0.35), (0.13, 0.29), (0.18, 0.27), (0.2, 0.24), (0.21, 0),
    ),
}  # fmt: skip

HEIGHTS: dict[PieceType, float] = {
    PieceType.PAWN: 0.86,
    PieceType.KNIGHT: 1.1,
    PieceType.BISHOP: 1.27,
    PieceType.ROOK: 1.03,
    PieceType.QUEEN: 1.47,
    PieceType.KING: 1.66,
}


def turned(profile: Profile) -> np.ndarray:
    """Turn a profile around the y axis, like on a lathe."""
    heights, radii = [], []
    for (y0, r0), (y1, r1) in zip(profile, profile[1:]):
        for step in range(STEPS):
            share = step / STEPS
            heights.append(y0 + (y1 - y0) * share)
            radii.append(r0 + (r1 - r0) * share * share * (3 - 2 * share))
    heights.append(profile[-1][0])
    radii.append(profile[-1][1])
    height, radius = np.array(heights), np.array(radii)

    slope_y, slope_r = np.gradient(height), np.gradient(radius)
    length = np.hypot(slope_y, slope_r) + 1e-9
    angle = np.linspace(0, 2 * math.pi, SEGMENTS + 1)
    cos, sin = np.cos(angle), np.sin(angle)
    positions = np.stack(
        [np.outer(radius, cos), np.repeat(height[:, None], len(angle), 1),
         np.outer(radius, sin)], axis=2,
    )  # fmt: skip
    normals = np.stack(
        [np.outer(slope_y / length, cos),
         np.repeat((-slope_r / length)[:, None], len(angle), 1),
         np.outer(slope_y / length, sin)], axis=2,
    )  # fmt: skip
    grid = np.concatenate([positions, normals], axis=2)
    a, b = grid[:-1, :-1], grid[1:, :-1]
    c, d = grid[1:, 1:], grid[:-1, 1:]
    return np.stack([a, b, c, a, c, d], axis=2).reshape(-1, 6)


def box(
    center: tuple[float, float, float] = (0, 0.5, 0),
    size: tuple[float, float, float] = (1, 1, 1),
    angle: float = 0.0,
) -> np.ndarray:
    """Return a box, turned by `angle` radians around the y axis."""
    corners = np.array([(-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)]) / 2
    triangles = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for sign in (1, -1):
            face = np.zeros((6, 6))
            face[:, axis] = sign / 2
            face[:, u] = corners[:, 0] * sign
            face[:, v] = corners[:, 1]
            face[:, 3 + axis] = sign
            triangles.append(face)
    mesh = np.concatenate(triangles)
    mesh[:, :3] = mesh[:, :3] * size + center
    return rotated(mesh, angle)


def rotated(mesh: np.ndarray, angle: float) -> np.ndarray:
    cos, sin = math.cos(angle), math.sin(angle)
    turn = np.array([[cos, 0, sin], [0, 1, 0], [-sin, 0, cos]])
    return np.concatenate([mesh[:, :3] @ turn.T, mesh[:, 3:] @ turn.T], axis=1)


def ring(radius: float, tube: float) -> np.ndarray:
    """Return a ring that lies flat on the board."""
    circle = [
        (tube * math.sin(a), radius + tube * math.cos(a))
        for a in np.linspace(math.pi, -math.pi, 5)
    ]
    return turned(tuple(circle))


def _ball(radius: float, x: float, y: float, z: float) -> np.ndarray:
    points = np.linspace(-math.pi / 2, math.pi / 2, 4)
    profile = tuple((radius * math.sin(a), radius * math.cos(a)) for a in points)
    return turned(profile) + np.array([x, y, z, 0, 0, 0])


def _knight_head() -> np.ndarray:
    with np.load(KNIGHT_FILE) as data:
        mesh = np.c_[data["positions"], data["normals"] / 127]
        return mesh[data["faces"].ravel()]


def piece_mesh(kind: PieceType) -> np.ndarray:
    """Return the mesh of one piece standing on the origin."""
    parts = [turned(PROFILES[kind])]
    if kind is PieceType.ROOK:
        for angle in np.arange(6) * math.pi / 3:
            parts.append(box((0.215, 0.98, 0), (0.085, 0.1, 0.13), angle))
    elif kind is PieceType.QUEEN:
        for angle in np.arange(8) * math.pi / 4:
            x, z = 0.225 * math.cos(angle), 0.225 * math.sin(angle)
            parts.append(_ball(0.04, x, 1.29, z))
    elif kind is PieceType.KING:
        parts.append(box((0, 1.54, 0), (0.06, 0.24, 0.06)))
        parts.append(box((0, 1.56, 0), (0.18, 0.06, 0.06)))
    elif kind is PieceType.KNIGHT:
        parts.append(_knight_head())
    return np.concatenate(parts).astype("f4")
