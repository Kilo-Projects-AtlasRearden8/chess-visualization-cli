# boardviz

Local-first chess board visualization drill. Given a FEN, name square colors, coordinates, and
legal piece mobility — no account, no internet, no GUI. Built for adult beginner and club-level
players who want sharper board sight, one terminal drill at a time.

Published by Asdale Dynamics, LLC (Indiana), alongside beginner-friendly AI education, books, and
practical tools. Credit: Asdale Dynamics, LLC.

## Usage

Install from the current folder:

```bash
pip install -e .
```

Show a board with square colors and coordinates:

```bash
boardviz show "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
```

List every legal destination for the side to move:

```bash
boardviz mobility "r1bqkb1r/pppp1ppp/2n2n2/4p3/2PP4/5N2/PP2PPPP/RNBQKB1R w KQkq - 4 4"
```

Inspect one piece only:

```bash
boardviz mobility "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1" --piece b1
```

Run an interactive drill (square colors by default):

```bash
boardviz drill "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1" --kind color --count 10
```

Drill coordinates or legal mobility instead:

```bash
boardviz drill "r1bqkb1r/pppp1ppp/2n2n2/4p3/2PP4/5N2/PP2PPPP/RNBQKB1R w KQkq - 4 4" --kind mobility --count 6
```

View local drill progress (stored in JSON at `~/.local/share/boardviz/progress.json`):

```bash
boardviz stats
```

Override the storage location:

```bash
BOARDVIZ_DATA_DIR=/tmp/boardviz-data boardviz drill "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1" --kind coordinate --count 5
BOARDVIZ_DATA_DIR=/tmp/boardviz-data boardviz stats
```

Run without installing:

```bash
python -m boardviz show "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
```

## Why

Players miss tactics from weak board sight: not knowing instantly whether a square is light or dark,
what its coordinate is, or where a piece can legally go. This tool drills exactly those three skills
from any FEN, keeps results in a local JSON file, and works entirely offline.

## Commands

| Command | Purpose |
|---------|---------|
| `boardviz show FEN` | Print the board with piece symbols, coordinates, and square colors `(d)`/`(l)` |
| `boardviz mobility FEN [--piece SQUARE]` | Legal destination squares for the side to move, optionally one piece |
| `boardviz drill FEN [--kind color\|coordinate\|mobility] [--count N]` | Interactive drill with local-score tracking |
| `boardviz stats [--storage PATH]` | Summary of drill records in the local JSON store |

## Storage

Drill results are appended to a local JSON file (`~/.local/share/boardviz/progress.json` by
default, or `$BOARDVIZ_DATA_DIR/progress.json` when set). No network, no telemetry, no accounts.

## Tests

```bash
pip install -e .
pytest
```

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC. See LICENSE.

## About

Asdale Dynamics, LLC is a registered Indiana LLC (formed October 2026) founded by Dylan Asdale,
registered nurse turned AI author of *The Massive AI Manual* and publisher of dylanasdale.github.io,
explaining AI "like a friend would": plain English, step by step, never condescending.
