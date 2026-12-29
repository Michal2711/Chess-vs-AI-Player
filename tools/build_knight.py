"""Build the 3D knight from the silhouette of the 2D piece.

Run it again only after changing the knight image. It needs scipy and scikit-image:
    python tools/build_knight.py
"""

from pathlib import Path

import numpy as np
import pygame
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes

UI_DIR: Path = Path(__file__).parents[1] / "src" / "chess_ai" / "ui"
CELLS: int = 88
DEPTH_CELLS: int = 40
SIZE: float = 1.12  # width and height of the image, in board squares
HALF_THICKNESS: float = 0.17
ROUNDING: float = 0.15  # distance from the outline at which the full thickness starts
BASE_HEIGHT: float = 0.16


def main() -> None:
    image = pygame.image.load(UI_DIR / "pieces" / "black_knight.png")
    image = pygame.transform.smoothscale(image, (CELLS * 4, CELLS * 4))
    alpha = pygame.surfarray.array_alpha(image).T[::-1] / 255.0  # row 0 is the bottom
    step = SIZE / CELLS
    inside = distance_transform_edt(alpha > 0.5) * step / 4
    distance = gaussian_filter(inside, 3)[2::4, 2::4]

    rounded = np.clip(distance / ROUNDING, 0, 1)
    thickness = HALF_THICKNESS * np.sqrt(1 - (1 - rounded) ** 2)
    height = np.linspace(0, 1, CELLS)[:, None]
    thickness *= np.interp(height, [0.1, 0.5, 1.0], [1.15, 1.0, 0.72])

    depth = (np.arange(DEPTH_CELLS) - (DEPTH_CELLS - 1) / 2) * step
    field = np.where(distance > 0, thickness, -step)[:, :, None] - np.abs(depth)
    field = gaussian_filter(field, 0.9)
    points, faces, normals, _ = marching_cubes(field, 0.0)

    rows, columns, layers = (points * step).T
    solid = np.flatnonzero(alpha.max(axis=1) > 0.5)
    rows = rows - solid[0] * step / 4 + BASE_HEIGHT
    filled = np.flatnonzero(alpha[solid[0] + 8] > 0.5)
    columns = columns - (filled[0] + filled[-1]) / 2 * step / 4
    layers = layers - (DEPTH_CELLS - 1) / 2 * step
    # The model looks along -x, y is up.
    positions = np.stack([columns, rows, layers], axis=1).astype(np.float16)
    directions = np.stack([normals[:, 1], normals[:, 0], normals[:, 2]], axis=1)
    np.savez_compressed(
        UI_DIR / "board3d" / "knight.npz",
        positions=positions,
        normals=-np.round(directions * 127).astype(np.int8),
        faces=faces.astype(np.uint16),
    )
    print(f"{len(positions)} vertices, {len(faces)} triangles")


if __name__ == "__main__":
    main()
