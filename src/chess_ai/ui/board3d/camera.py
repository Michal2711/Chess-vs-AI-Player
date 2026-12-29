"""Orbit camera. The board lies on the xz plane, one unit per square."""

from __future__ import annotations

import math

import numpy as np

FIELD_OF_VIEW: float = math.radians(26)
NEAR: float = 1.0
FAR: float = 80.0
MIN_PITCH: float = 6.0
MAX_PITCH: float = 89.0
MIN_DISTANCE: float = 11.0
MAX_DISTANCE: float = 42.0
DEGREES_PER_PIXEL: float = 0.35
TARGET: np.ndarray = np.array([0.0, -0.35, 0.0])

Pose = tuple[float, float, float]  # yaw, pitch and distance


def look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    forward = target - eye
    forward = forward / np.linalg.norm(forward)
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    view = np.eye(4)
    view[0, :3] = right
    view[1, :3] = np.cross(right, forward)
    view[2, :3] = -forward
    view[:3, 3] = -view[:3, :3] @ eye
    return view


def perspective(aspect: float) -> np.ndarray:
    scale = 1 / math.tan(FIELD_OF_VIEW / 2)
    matrix = np.zeros((4, 4))
    matrix[0, 0] = scale / aspect
    matrix[1, 1] = scale
    matrix[2, 2] = (FAR + NEAR) / (NEAR - FAR)
    matrix[2, 3] = 2 * FAR * NEAR / (NEAR - FAR)
    matrix[3, 2] = -1
    return matrix


class Camera:
    """Turns around the board, tilts and zooms."""

    def __init__(self, home: Pose) -> None:
        self.home = home
        self.yaw, self.pitch, self.distance = home
        self._goal: Pose | None = None

    def rotate(self, dx: float, dy: float) -> None:
        """Turn the board with the mouse."""
        self._goal = None
        self.yaw -= dx * DEGREES_PER_PIXEL
        pitch = self.pitch + dy * DEGREES_PER_PIXEL
        self.pitch = min(max(pitch, MIN_PITCH), MAX_PITCH)

    def zoom(self, steps: float) -> None:
        self._goal = None
        distance = self.distance * 0.92**steps
        self.distance = min(max(distance, MIN_DISTANCE), MAX_DISTANCE)

    def go_home(self, home: Pose | None = None) -> None:
        """Glide back to the starting position, taking the shorter way round."""
        self.home = home or self.home
        yaw, pitch, distance = self.home
        self.yaw = yaw + (self.yaw - yaw + 180) % 360 - 180
        self._goal = (yaw, pitch, distance)

    def update(self, seconds: float) -> bool:
        """Advance the glide. Return True while the camera is moving."""
        if self._goal is None:
            return False
        share = 1 - math.exp(-9 * seconds)
        now = np.array([self.yaw, self.pitch, self.distance])
        step = (np.array(self._goal) - now) * share
        self.yaw, self.pitch, self.distance = (now + step).tolist()
        if np.abs(np.array(self._goal) - now - step).max() < 0.02:
            self.yaw, self.pitch, self.distance = self._goal
            self._goal = None
        return True

    @property
    def eye(self) -> np.ndarray:
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        direction = np.array(
            [
                math.sin(yaw) * math.cos(pitch),
                math.sin(pitch),
                math.cos(yaw) * math.cos(pitch),
            ]
        )
        return TARGET + direction * self.distance

    def matrix(self, aspect: float) -> np.ndarray:
        """Return the matrix that maps world points to clip space."""
        view = look_at(self.eye, TARGET, np.array([0.0, 1.0, 0.0]))
        return perspective(aspect) @ view

    def project(
        self, points: np.ndarray, width: int, height: int
    ) -> list[tuple[float, float]]:
        """Return the pixel position of each world point."""
        homogeneous = np.c_[points, np.ones(len(points))]
        clip = homogeneous @ self.matrix(width / height).T
        ndc = clip[:, :2] / clip[:, 3:]
        return [((x + 1) / 2 * width, (1 - y) / 2 * height) for x, y in ndc.tolist()]

    def ray(
        self, x: float, y: float, width: int, height: int
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return the origin and direction of the ray through a pixel."""
        inverse = np.linalg.inv(self.matrix(width / height))
        ndc = np.array([2 * x / width - 1, 1 - 2 * y / height, 1.0, 1.0])
        far = inverse @ ndc
        direction = far[:3] / far[3] - self.eye
        return self.eye, direction / np.linalg.norm(direction)
