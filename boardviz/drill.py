"""Interactive board-sight drill question generation."""

import random

from .board import Board, square_color, square_name
from .storage import PROGRESS_FILE, record


def _rng(seed=None):
    return random.Random(seed)


def color_questions(board, count, rng):
    squares = list(range(64))
    rng.shuffle(squares)
    qs = []
    for idx in squares[:count]:
        qs.append({
            "kind": "color",
            "fen": board.fen(),
            "square": idx,
            "prompt": f"What color is square {square_name(idx)}?",
            "answer": square_color(idx),
        })
    return qs


def coordinate_questions(board, count, rng):
    squares = list(range(64))
    rng.shuffle(squares)
    qs = []
    for idx in squares[:count]:
        qs.append({
            "kind": "coordinate",
            "fen": board.fen(),
            "square": idx,
            "prompt": f"What is the algebraic coordinate of square index {idx}?",
            "answer": square_name(idx),
        })
    return qs


def mobility_questions(board, count, rng):
    pieces = [i for i, p in enumerate(board.squares)
              if p is not None and p[0] == board.side_to_move]
    rng.shuffle(pieces)
    qs = []
    for idx in pieces[:count]:
        moves = board.legal_moves_for_piece(idx)
        destinations = sorted(square_name(m[1]) for m in moves)
        piece = board.squares[idx]
        qs.append({
            "kind": "mobility",
            "fen": board.fen(),
            "square": idx,
            "prompt": (f"What are the legal destination squares for the {piece[1]} "
                       f"on {square_name(idx)}?"),
            "answer": ", ".join(destinations),
        })
    return qs


KIND_GENERATORS = {
    "color": color_questions,
    "coordinate": coordinate_questions,
    "mobility": mobility_questions,
}


def make_questions(fen, kind, count, seed=None):
    board = Board.from_fen(fen)
    rng = _rng(seed)
    if kind not in KIND_GENERATORS:
        raise ValueError(f"unknown drill kind: {kind!r} (use {', '.join(KIND_GENERATORS)})")
    if kind == "mobility":
        count = min(count, len(pieces_ok(board)))
    else:
        count = min(count, 64)
    return KIND_GENERATORS[kind](board, count, rng)


def pieces_ok(board):
    return [i for i, p in enumerate(board.squares) if p is not None and p[0] == board.side_to_move]


def ask_question(q):
    """Present one question, read the answer, return (correct, user_answer)."""
    print(q["prompt"])
    try:
        user = input("> ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise
    if q["kind"] == "mobility":
        user_set = {s.strip().lower() for s in user.replace(",", " ").split() if s.strip()}
        answer_set = {s.strip().lower() for s in q["answer"].split(",") if s.strip()}
        correct = user_set == answer_set and bool(user_set)
    else:
        correct = user.lower() == q["answer"].lower()
    print(("Correct. " if correct else f"Wrong. Answer: {q['answer']} "))
    return correct, user


def run_drill(fen, kind, count, seed=None, storage=None):
    store = storage if storage is not None else PROGRESS_FILE
    qs = make_questions(fen, kind, count, seed)
    score = 0
    for i, q in enumerate(qs, 1):
        print(f"[{i}/{len(qs)}] ", end="")
        try:
            correct, user = ask_question(q)
        except (EOFError, KeyboardInterrupt):
            print(f"\nDrill ended early: {score}/{i - 1} correct.")
            return
        if correct:
            score += 1
        record(q["kind"], q["fen"], q["prompt"], user, correct, q["answer"], path=store)
    print(f"Drill complete: {score}/{len(qs)} correct.")
    return score, len(qs)
