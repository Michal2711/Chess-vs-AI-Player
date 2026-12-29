# Chess vs AI Player

A chess game written in Python with pygame. Play against another person or a computer opponent built from scratch with minimax and alpha-beta pruning.

![Chess board with the legal squares of a selected bishop](docs/screenshot.png)

## Features

- Legal move generation, including castling, en passant and promotion
- Checkmate and stalemate detection
- Computer opponent with adjustable search depth
- Move generator tested against [python-chess](https://python-chess.readthedocs.io/)

## Installation

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Michal2711/Chess-vs-AI-Player.git
cd Chess-vs-AI-Player
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Usage

```bash
python -m chess_ai                                # two players
python -m chess_ai --vs-AI                        # play White against the computer
python -m chess_ai --vs-AI --depth 4              # stronger, slower computer
python -m chess_ai --vs-AI --algorithm minimax    # search without pruning
```

Click a piece to see its moves, then click a highlighted square. When a pawn reaches the last rank, press `Q`, `R`, `B` or `N` to choose the new piece.

## How the computer chooses a move

1. **Search.** The engine looks a fixed number of half-moves ahead. White maximizes the score and Black minimizes it.
2. **Pruning.** Alpha-beta skips branches that cannot change the result, so it finds the same score as minimax with less work.
3. **Move ordering.** Captures of valuable pieces are searched first, which lets alpha-beta skip more branches.
4. **Quiescence search.** At the end of the search, captures are played out before the position is scored, so the engine does not stop in the middle of an exchange.
5. **Evaluation.** A position is scored by material plus a small bonus for central pieces. Faster checkmates score higher.

## Performance

The first version copied the whole board for every move. Moves are now played and taken back on a single board, and check is detected by scanning outwards from the king.

Time to choose a move at depth 3 in one middlegame position:

| Version | Minimax | Alpha-beta |
|---|---:|---:|
| Copying the board | 8.4 s | 1.4 s |
| Make and undo | 1.7 s | 0.27 s |
| Faster check detection | 1.0 s | 0.14 s |
| Move ordering | not used | 0.09 s |
| Quiescence search | not used | 0.42 s |

Positions evaluated in the same search:

| Algorithm | Positions |
|---|---:|
| Minimax | 48,159 |
| Alpha-beta | 5,528 |
| Alpha-beta with move ordering | 1,740 |
| Alpha-beta with move ordering and quiescence search | 9,087 |

Quiescence search costs time but makes the engine stronger. In 32 test games at depth 2 against the engine without it, it won 17, lost none and left 15 undecided within the move limit or drawn.

<details>
<summary>Test position</summary>

FEN: `r1bq1rk1/ppp2ppp/2np1n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 b - - 0 7`

Measured with Python 3.13. Times depend on the computer.

</details>

## Project structure

```text
src/chess_ai/
├── __main__.py          # command line options and main loop
├── engine/              # rules and search, independent of pygame
│   ├── board.py         # move generation, check detection, make and undo
│   ├── evaluation.py    # position score
│   ├── search.py        # minimax and alpha-beta
│   ├── move.py
│   ├── piece.py
│   └── constants.py
└── ui/                  # window, rendering and piece images
tests/
```

## Tests

```bash
python -m pytest
```

The tests play random games and compare every set of legal moves with python-chess. They also check that undoing a move restores the board and that alpha-beta without quiescence search returns the same score as minimax.

## Known limitations

- Draws by repetition, the fifty-move rule and insufficient material are not detected.
- Beyond the chosen depth the computer looks only at captures, so it can miss quiet threats.
