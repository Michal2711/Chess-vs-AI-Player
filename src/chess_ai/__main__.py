from __future__ import annotations

import argparse
import sys

from .engine.search import ALGORITHMS
from .ui.app import App
from .ui.match import VIEWS, Settings

DEFAULTS: Settings = Settings()
# How often Python lets the window interrupt the search. The default is 5 ms.
SWITCH_INTERVAL: float = 0.001


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="chess_ai",
        description="Play chess. Without --view the game starts with a menu.",
    )
    parser.add_argument(
        "--view", choices=VIEWS, help="start a game right away with this board"
    )
    parser.add_argument(
        "--two-players",
        action="store_true",
        help="play against another person instead of the computer",
    )
    parser.add_argument(
        "--algorithm",
        choices=ALGORITHMS,
        default=DEFAULTS.algorithm,
        help="search algorithm used by the computer (default: %(default)s)",
    )
    parser.add_argument(
        "--depth",
        type=int,
        choices=range(1, 6),
        default=DEFAULTS.depth,
        help="number of half-moves the computer looks ahead (default: %(default)s)",
    )
    args = parser.parse_args()
    if args.view == "search" and args.two_players:
        parser.error("the search view needs the computer opponent")
    return args


def main() -> None:
    args = parse_args()
    settings = Settings(
        view=args.view or DEFAULTS.view,
        vs_computer=not args.two_players,
        depth=args.depth,
        algorithm=args.algorithm,
    )
    sys.setswitchinterval(SWITCH_INTERVAL)
    App(settings, skip_menu=args.view is not None).run()


if __name__ == "__main__":
    main()
