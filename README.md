# Chess vs AI Player

A chess game written in Python with pygame. Play against another person or a computer opponent that searches moves with minimax or alpha-beta pruning.

![Chess board with the legal squares of a selected bishop](docs/screenshot.png)

## Installation

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Usage

```bash
python -m chess_ai                                   # two players
python -m chess_ai --vs-AI                           # play White against the computer
python -m chess_ai --vs-AI --depth 4                 # stronger, slower computer
python -m chess_ai --vs-AI --algorithm minimax       # search without pruning
```

Click a piece to see its moves, then click a highlighted square.

## Project structure

```text
src/chess_ai/
├── __main__.py      # command line options and main loop
├── engine/          # rules and search, independent of pygame
│   ├── board.py     # move generation, check detection, make and undo
│   ├── evaluation.py
│   ├── move.py
│   ├── search.py    # minimax and alpha-beta
│   ├── piece.py
│   └── constants.py
└── ui/              # window, rendering and piece images
tests/
```

## Tests

```bash
python -m pytest
```

## Known limitations

- Draws by repetition, the fifty-move rule and insufficient material are not detected.
- The computer searches to a fixed depth, so it can misjudge a position in the middle of an exchange.
