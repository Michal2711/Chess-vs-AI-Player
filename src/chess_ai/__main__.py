import argparse

import pygame

from .engine.constants import Color
from .engine.search import ALGORITHMS
from .ui.constants import FPS, HEIGHT, SQUARE_SIZE, WIDTH
from .ui.game import Game

DEFAULT_DEPTH: int = 3
RESULT_DELAY_MS: int = 5000


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="chess_ai", description="Play chess.")
    parser.add_argument(
        "--vs-AI",
        dest="vs_ai",
        action="store_true",
        help="play White against the computer (default: two players)",
    )
    parser.add_argument(
        "--algorithm",
        choices=ALGORITHMS,
        default="alphabeta",
        help="search algorithm used by the computer (default: %(default)s)",
    )
    parser.add_argument(
        "--depth",
        type=int,
        choices=range(1, 6),
        default=DEFAULT_DEPTH,
        help="number of half-moves the computer looks ahead (default: %(default)s)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    search = ALGORITHMS[args.algorithm]

    window = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Chess")
    clock = pygame.time.Clock()
    game = Game(window)

    running = True
    while running:
        clock.tick(FPS)

        if args.vs_ai and game.turn is Color.BLACK:
            _, move = search(game.board, args.depth, Color.BLACK)
            game.ai_move(move)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                x, y = event.pos
                game.select(y // SQUARE_SIZE, x // SQUARE_SIZE)

        game.update()
        if game.result is not None:
            print(game.result)
            pygame.time.delay(RESULT_DELAY_MS)
            running = False
    pygame.quit()


if __name__ == "__main__":
    main()
