"""Command-line interface for the board visualization drill tool."""

import argparse
import sys

from . import __version__
from .board import Board, STARTING_FEN, FILES, square_color_short, square_name, UNICODE_PIECES
from .drill import run_drill
from .storage import PROGRESS_FILE, record, stats


def _show_board(board):
    lines = []
    header = "     " + "   ".join(FILES.upper())
    lines.append(header)
    for rank_idx in range(7, -1, -1):
        cells = []
        for file_idx in range(8):
            idx = rank_idx * 8 + file_idx
            piece = board.squares[idx]
            cell = UNICODE_PIECES[piece] if piece else "\u00b7"
            cells.append(f"{cell}({square_color_short(idx)})")
        lines.append(f"{rank_idx + 1}  " + " ".join(cells) + f"  {rank_idx + 1}")
    lines.append(header)
    return "\n".join(lines)


def cmd_show(args):
    board = Board.from_fen(args.fen)
    print(f"FEN: {board.fen()}")
    print(f"Side to move: {'white' if board.side_to_move == 'w' else 'black'}")
    print()
    print(_show_board(board))
    print()
    print("Square colors: (d) = dark, (l) = light. a1 is dark.")
    return 0


def _format_move(board, to_idx):
    return f"{square_name(to_idx)} ({square_color_short(to_idx)})"


def cmd_mobility(args):
    board = Board.from_fen(args.fen)
    print(f"FEN: {board.fen()}")
    print(f"Side to move: {'white' if board.side_to_move == 'w' else 'black'}")
    print()
    moves = board.legal_moves()
    by_piece = {}
    for from_idx, to_idx, _promotion, _ep in moves:
        by_piece.setdefault(from_idx, []).append(to_idx)
    if args.piece:
        from .board import parse_square
        try:
            idx = parse_square(args.piece)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        targets = [m for m in moves if m[0] == idx]
        if not targets:
            piece = board.squares[idx]
            print(f"No legal moves for the piece on {args.piece}." + (
                f" There is no {'white' if board.side_to_move == 'w' else 'black'} piece there."
                if piece is None or piece[0] != board.side_to_move else ""))
            return 0
        from_idx = targets[0][0]
        piece = board.squares[from_idx]
        dests = ", ".join(_format_move(board, m[1]) for m in targets)
        print(f"{piece[1]} on {square_name(from_idx)}: {dests}")
        return 0
    if not moves:
        print("No legal moves (checkmate or stalemate).")
        return 0
    for from_idx in sorted(by_piece):
        piece = board.squares[from_idx]
        dests = ", ".join(_format_move(board, to_idx) for to_idx in by_piece[from_idx])
        print(f"{piece[1]} on {square_name(from_idx)}: {dests}")
    return 0


def cmd_drill(args):
    try:
        run_drill(args.fen, args.kind, args.count, seed=args.seed)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_stats(args):
    summary = stats(args.storage)
    print(f"Drill records: {summary['total']}")
    print(f"Correct:       {summary['correct']}")
    print(f"Accuracy:      {summary['accuracy']}%")
    if summary["by_kind"]:
        print("By kind:")
        for kind, bucket in sorted(summary["by_kind"].items()):
            print(f"  {kind:10s} {bucket['correct']}/{bucket['total']}  ({bucket['accuracy']}%)")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="boardviz",
        description=("Local-first chess board visualization drill: given a FEN, name square "
                     "colors, coordinates, and legal piece mobility."),
    )
    parser.add_argument("--version", action="version", version=f"boardviz {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_show = sub.add_parser("show", help="Print the board for a FEN with square colors and coordinates.")
    p_show.add_argument("fen", help="FEN string (quote it, e.g. 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')")
    p_show.set_defaults(func=cmd_show)

    p_mob = sub.add_parser("mobility", help="List legal destination squares for each side-to-move piece.")
    p_mob.add_argument("fen", help="FEN string")
    p_mob.add_argument("--piece", help="Square of one piece to inspect, e.g. b1")
    p_mob.set_defaults(func=cmd_mobility)

    p_drill = sub.add_parser("drill", help="Interactive drill of square colors, coordinates, or mobility.")
    p_drill.add_argument("fen", help="FEN string")
    p_drill.add_argument("--kind", choices=["color", "coordinate", "mobility"], default="color",
                         help="Drill kind (default: color)")
    p_drill.add_argument("--count", type=int, default=5, help="Number of questions (default: 5)")
    p_drill.add_argument("--seed", type=int, default=None, help="Random seed for repeatable drills")
    p_drill.set_defaults(func=cmd_drill)

    p_stats = sub.add_parser("stats", help="Show local drill progress statistics.")
    p_stats.add_argument("--storage", default=str(PROGRESS_FILE), help="Path to the JSON progress store")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())