"""Tests for boardviz: board, drill, storage, CLI."""

import json
import os
import tempfile

import pytest

from boardviz.board import (
    Board,
    STARTING_FEN,
    square_color,
    square_color_short,
    square_name,
    parse_square,
    square_index,
)
from boardviz.drill import make_questions
from boardviz.storage import record, stats
from boardviz.cli import main


def test_square_name_roundtrip():
    assert square_name(0) == "a1"
    assert square_name(63) == "h8"
    assert square_name(4) == "e1"
    assert square_name(26) == "c4"
    assert parse_square("e4") == square_index(4, 3)
    assert parse_square("a1") == 0
    assert parse_square("h8") == 63
    assert parse_square("c4") == 26
    with pytest.raises(ValueError):
        parse_square("i9")
    with pytest.raises(ValueError):
        parse_square("z1")


def test_square_color():
    assert square_color(0) == "dark"      # a1 dark
    assert square_color(1) == "light"     # b1 light
    assert square_color(7) == "light"     # h1 light
    assert square_color(8) == "light"     # a2 light
    assert square_color(63) == "dark"     # h8 dark
    assert square_color_short(0) == "d"
    assert square_color_short(1) == "l"


def test_from_fen_startpos():
    board = Board.from_fen(STARTING_FEN)
    assert board.piece_at(0) == ("w", "R")
    assert board.piece_at(4) == ("w", "K")
    assert board.piece_at(8) == ("w", "P")
    assert board.piece_at(60) == ("b", "K")
    assert board.side_to_move == "w"
    assert board.castling == "KQkq"
    assert board.en_passant is None


def test_from_fen_invalid():
    with pytest.raises(ValueError):
        Board.from_fen("invalid")
    with pytest.raises(ValueError):
        Board.from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR x KQkq - 0 1")


def test_fen_roundtrip():
    fen = "r1bqkb1r/pppp1ppp/2n2n2/4p3/2PP4/5N2/PP2PPPP/RNBQKB1R w KQkq - 4 4"
    board = Board.from_fen(fen)
    assert board.fen() == fen


def test_legal_moves_startpos():
    board = Board.from_fen(STARTING_FEN)
    moves = board.legal_moves()
    assert len(moves) == 20
    destinations = sorted(square_name(m[1]) for m in moves)
    assert "a3" in destinations
    assert "a4" in destinations


def test_pawn_blocked():
    fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
    board = Board.from_fen(fen)
    moves = board.legal_moves_for_piece(44)  # e4 pawn
    dests = [square_name(m[1]) for m in moves]
    assert dests == []


def test_check():
    fen = "4k3/8/8/8/4R3/8/8/4K3 w - - 0 1"
    board = Board.from_fen(fen)
    assert board.is_in_check("b")
    assert not board.is_in_check("w")


def test_legal_moves_exclude_check():
    fen = "rnb1kbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2"
    board = Board.from_fen(fen)
    moves = board.legal_moves()
    # e2-e4 would leave the white king on e1 exposed to the d5 bishop
    assert not any(m[0] == 12 and m[1] == 28 for m in moves)


def test_en_passant_capture():
    fen = "rnbqkbnr/pppp1ppp/8/3p4/4P3/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3"
    board = Board.from_fen(fen)
    moves = board.legal_moves_for_piece(28)  # e4 pawn
    dests = sorted(square_name(m[1]) for m in moves)
    assert "d6" in dests


def test_castling():
    fen = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    board = Board.from_fen(fen)
    moves = board.legal_moves_for_piece(4)  # e1 king
    dests = sorted(square_name(m[1]) for m in moves)
    assert "g1" in dests
    assert "c1" in dests


def test_castling_blocked_by_attack():
    # Bishop d3 attacks f1, so kingside castling (through f1 to g1) is illegal.
    fen = "r3k2r/8/8/8/8/4b3/8/R3K2R w KQkq - 0 1"
    board = Board.from_fen(fen)
    moves = board.legal_moves_for_piece(4)
    dests = sorted(square_name(m[1]) for m in moves)
    assert "g1" not in dests


def test_stalemate():
    # Black king a8 not in check; a7 and b8 both covered by queen c7.
    fen = "k7/2Q5/K7/8/8/8/8/8 b - - 0 1"
    board = Board.from_fen(fen)
    assert not board.is_in_check("b")
    assert len(board.legal_moves()) == 0


def test_checkmate():
    # Black king a8 in double check from rook a7 and rook h8; a7 defended by king b6, b8 covered by rook h8.
    fen = "k6R/R7/1K6/8/8/8/8/8 b - - 0 1"
    board = Board.from_fen(fen)
    assert board.is_in_check("b")
    assert len(board.legal_moves()) == 0


def test_make_questions_color():
    qs = make_questions(STARTING_FEN, "color", 5, seed=1)
    assert len(qs) == 5
    assert all(q["kind"] == "color" for q in qs)
    assert all(q["answer"] in ("dark", "light") for q in qs)


def test_make_questions_coordinate():
    qs = make_questions(STARTING_FEN, "coordinate", 3, seed=2)
    assert len(qs) == 3
    assert all(q["kind"] == "coordinate" for q in qs)


def test_make_questions_mobility():
    qs = make_questions(STARTING_FEN, "mobility", 4, seed=3)
    assert len(qs) == 4
    assert all(q["kind"] == "mobility" for q in qs)


def test_make_questions_unknown_kind():
    with pytest.raises(ValueError):
        make_questions(STARTING_FEN, "bogus", 2)


def test_record_and_stats(tmp_path):
    path = tmp_path / "progress.json"
    record("color", STARTING_FEN, "What color is e4?", "dark", True, path=path)
    record("color", STARTING_FEN, "What color is d4?", "light", False, path=path)
    record("mobility", STARTING_FEN, "Knight on b1?", "a3, c3", True, path=path)
    summary = stats(path)
    assert summary["total"] == 3
    assert summary["correct"] == 2
    assert summary["accuracy"] == 66.7
    assert summary["by_kind"]["color"]["total"] == 2
    assert summary["by_kind"]["color"]["correct"] == 1


def test_stats_empty(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text("[]")
    summary = stats(path)
    assert summary["total"] == 0
    assert summary["accuracy"] == 0.0


def test_cli_show_runs(monkeypatch, capsys):
    code = main(["show", STARTING_FEN])
    assert code == 0
    out = capsys.readouterr().out
    assert "FEN:" in out
    assert "Side to move:" in out


def test_cli_mobility_runs(monkeypatch, capsys):
    code = main(["mobility", STARTING_FEN])
    assert code == 0
    out = capsys.readouterr().out
    assert "P on a2:" in out


def test_cli_drill_runs(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "")
    code = main(["drill", STARTING_FEN, "--kind", "color", "--count", "2", "--seed", "1"])
    assert code == 0


def test_cli_stats_runs(tmp_path, monkeypatch, capsys):
    path = str(tmp_path / "progress.json")
    record("color", STARTING_FEN, "q", "dark", True, path=path)
    code = main(["stats", "--storage", path])
    assert code == 0
    out = capsys.readouterr().out
    assert "Drill records: 1" in out


def test_promotion_move():
    fen = "8/P7/8/8/8/8/8/K7 w - - 0 1"
    board = Board.from_fen(fen)
    moves = board.legal_moves_for_piece(48)  # a7 pawn
    dests = [square_name(m[1]) for m in moves]
    assert "a8" in dests
