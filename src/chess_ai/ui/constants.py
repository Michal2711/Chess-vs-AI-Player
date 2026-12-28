from ..engine.constants import COLS

FPS: int = 60
WIDTH: int = 800
HEIGHT: int = 800
SQUARE_SIZE: int = WIDTH // COLS

RGB = tuple[int, int, int]
LIGHT_SQUARE: RGB = (255, 255, 255)
DARK_SQUARE: RGB = (67, 48, 5)
MOVE_HINT: RGB = (0, 255, 0)
CHECK: RGB = (255, 0, 0)
CHECKMATE: RGB = (187, 161, 79)
