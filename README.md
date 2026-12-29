# Chess vs AI Player

A chess game written in Python. Play against another person or a computer opponent built from scratch with minimax and alpha-beta pruning, on a flat board, on a 3D board, or while watching the algorithm search.

![The search view: squares rise with the number of positions evaluated after a move to them](docs/search.png)

| 2D with engine statistics | 3D board you can turn |
|---|---|
| ![Flat board with the search statistics next to it](docs/board-2d.png) | ![3D board with the legal squares of a selected bishop](docs/board-3d.png) |

## Features

- Three views that can be switched during a game: 2D, 3D and the algorithm
- Search visualization: the more positions the engine evaluates after a move to a square, the higher that square rises
- Engine statistics: evaluated positions, time, score and the work spent on every move
- 3D board rendered with custom shaders, shadows and piece models generated in code
- Legal move generation, including castling, en passant and promotion
- Checkmate and stalemate detection
- Computer opponent with adjustable search depth
- Move generator tested against [python-chess](https://python-chess.readthedocs.io/)

## Installation

Requires Python 3.10 or newer. The 3D views also need a graphics driver with OpenGL 3.3. Without it the game runs in 2D.

```bash
git clone https://github.com/Michal2711/Chess-vs-AI-Player.git
cd Chess-vs-AI-Player
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Usage

```bash
python -m chess_ai                                   # menu with every option
python -m chess_ai --view 2d                         # skip the menu: 2d, 3d or search
python -m chess_ai --view 3d --two-players           # play against another person
python -m chess_ai --view search --depth 4           # stronger, slower computer
python -m chess_ai --view 2d --algorithm minimax     # search without pruning
```

Click a piece to see its moves, then click a highlighted square. The window is in Polish. All its texts are in `src/chess_ai/ui/texts.py`.

| Control | Action |
|---|---|
| Drag, mouse wheel | Turn and zoom the 3D board |
| `R` | Reset the 3D view |
| `1`, `2`, `3` | Switch to 2D, 3D or the search view |
| `Space` | Pause the search visualization |
| `Backspace` | Take back a move |
| `Q`, `R`, `B`, `N` | Choose the piece when a pawn is promoted |
| `Esc` | Open the menu, the game can be resumed |

## How the computer chooses a move

1. **Search.** The engine looks a fixed number of half-moves ahead. White maximizes the score and Black minimizes it.
2. **Pruning.** Alpha-beta skips branches that cannot change the result, so it finds the same score as minimax with less work.
3. **Move ordering.** Captures of valuable pieces are searched first, which lets alpha-beta skip more branches.
4. **Quiescence search.** At the end of the search, captures are played out before the position is scored, so the engine does not stop in the middle of an exchange.
5. **Evaluation.** A position is scored by material plus a small bonus for central pieces. Faster checkmates score higher.

### What the search view shows

The engine reports how many positions it evaluated for each of its possible moves. The view adds them up by target square and replays them slowly, because the search itself usually takes a fraction of a second. High columns are moves that had to be analysed in depth. Low ones were refuted quickly by alpha-beta. The search runs in a separate thread, so the board can be turned in the meantime.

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
├── __main__.py          # command line options
├── game.py              # turn, history and result, independent of the window
├── notation.py          # algebraic notation of moves
├── engine/              # rules and search, independent of pygame
│   ├── board.py         # move generation, check detection, make and undo
│   ├── evaluation.py    # position score
│   ├── search.py        # minimax, alpha-beta and search statistics
│   ├── move.py
│   ├── piece.py
│   └── constants.py
└── ui/
    ├── app.py           # window and main loop
    ├── menu.py          # start screen
    ├── match.py         # game screen: input, animations and computer moves
    ├── board2d.py       # flat board
    ├── board3d/         # camera, meshes, shaders and drawing with OpenGL
    ├── playback.py      # search visualization
    ├── worker.py        # search in a separate thread
    ├── panel.py         # statistics and move list
    ├── texts.py         # every text shown in the window
    └── theme.py         # colors
tests/
tools/build_knight.py    # builds the 3D knight from the 2D image
```

## Tests

```bash
python -m pytest
```

The tests play random games and compare every set of legal moves with python-chess. They also check that undoing a move restores the board and that alpha-beta without quiescence search returns the same score as minimax. The window is tested without a display: moves are clicked on the 2D and 3D boards. The 3D tests are skipped where OpenGL is missing.

## Known limitations

- Draws by repetition, the fifty-move rule and insufficient material are not detected.
- Beyond the chosen depth the computer looks only at captures, so it can miss quiet threats.

## Credits

Fonts: [Archivo](https://github.com/Omnibus-Type/Archivo) and [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), both under the SIL Open Font License.
