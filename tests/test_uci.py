"""UCI wrapper tests using mocked stdin/stdout (no subprocess)."""

import io
import re
import sys

import pytest

from rakaska_chess import PAWN
from rakaska_uci import (
    STARTPOS_FEN,
    UCIEngine,
    _parse_position,
    _side_to_move,
    handle,
    main,
)
from tests.conftest import KIWIPETE_FEN, board_key, fen_placement

BESTMOVE_RE = re.compile(r"^bestmove (0000|[a-h][1-8][a-h][1-8][qrbn]?)$", re.MULTILINE)


@pytest.fixture
def engine():
    uci = UCIEngine()
    uci.set_skill(1, initial=True)
    return uci


def run_uci(engine, commands, monkeypatch):
    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)
    keep_going = True
    for cmd in commands:
        keep_going = handle(engine, cmd)
        if not keep_going:
            break
    return buf.getvalue(), keep_going


def test_uci_initialization(engine, monkeypatch):
    out, keep = run_uci(engine, ["uci"], monkeypatch)
    lines = [ln for ln in out.splitlines() if ln]
    assert any(ln.startswith("id name") for ln in lines)
    assert any(ln.startswith("id author") for ln in lines)
    assert lines[-1] == "uciok"
    assert keep is True


def test_isready(engine, monkeypatch):
    out, keep = run_uci(engine, ["isready"], monkeypatch)
    assert out.strip() == "readyok"
    assert keep is True


@pytest.mark.parametrize(
    "line,fen,moves",
    [
        ("position startpos", STARTPOS_FEN, []),
        ("position startpos moves e2e4 e7e5", STARTPOS_FEN, ["e2e4", "e7e5"]),
        (
            f"position fen {KIWIPETE_FEN} moves e1g1",
            KIWIPETE_FEN,
            ["e1g1"],
        ),
        ("position", STARTPOS_FEN, []),
    ],
)
def test_parse_position(line, fen, moves):
    got_fen, got_moves = _parse_position(line)
    assert got_fen == fen
    assert got_moves == moves


@pytest.mark.parametrize(
    "fen_side,move_count,expected",
    [
        ("w", 0, "w"),
        ("w", 1, "b"),
        ("b", 0, "b"),
        ("b", 1, "w"),
        ("w", 2, "w"),
    ],
)
def test_side_to_move(fen_side, move_count, expected):
    assert _side_to_move(fen_side, move_count) == expected


def test_position_startpos(engine):
    engine.set_position("position startpos")
    assert fen_placement(engine.game) == STARTPOS_FEN.split()[0]
    assert engine.inverted is True  # White to move → board is rotated for search


def test_position_startpos_moves(engine):
    engine.set_position("position startpos moves e2e4 e7e5")
    assert engine.inverted is True  # White to move after two plies
    # After the 180° flip, original e4/e5 pawns sit on the computer side.
    assert any(
        engine.game.board[x][y] == -PAWN
        for x in range(1, 9)
        for y in range(1, 9)
    )


def test_position_fen_with_moves(engine):
    engine.set_position(f"position fen {KIWIPETE_FEN} moves e2e4")
    assert engine.inverted is False  # Black to move
    assert engine.game.board[5][4] == PAWN


def test_go_depth_2_emits_info_and_bestmove(engine, monkeypatch):
    engine.set_position("position startpos")
    out, keep = run_uci(engine, ["go depth 2"], monkeypatch)
    assert keep is True
    assert "info" in out
    match = BESTMOVE_RE.search(out)
    assert match, out
    assert match.group(1) != "0000"


def test_go_movetime_emits_bestmove(engine, monkeypatch):
    engine.set_position("position startpos moves e2e4")
    out, _ = run_uci(engine, ["go movetime 100"], monkeypatch)
    match = BESTMOVE_RE.search(out)
    assert match, out


def test_go_with_no_moves_returns_0000(engine, monkeypatch):
    engine.set_position("position fen 8/8/8/8/8/8/8/4K3 b - - 0 1")
    out, _ = run_uci(engine, ["go"], monkeypatch)
    assert "bestmove 0000" in out


def test_ucinewgame_resets_state(engine):
    engine.set_position("position startpos moves e2e4 e7e5")
    dirty = board_key(engine.game)
    handle(engine, "ucinewgame")
    assert engine.inverted is False
    engine.set_position("position startpos")
    fresh = UCIEngine()
    fresh.set_skill(engine.skill, initial=True)
    fresh.set_position("position startpos")
    assert board_key(engine.game) == board_key(fresh.game)
    assert board_key(engine.game) != dirty


def test_stop_is_ignored_without_crash(engine, monkeypatch):
    out, keep = run_uci(engine, ["stop"], monkeypatch)
    assert keep is True
    assert out == ""


def test_quit_exits_loop(engine, monkeypatch):
    out, keep = run_uci(engine, ["quit"], monkeypatch)
    assert keep is False
    assert out == ""


@pytest.mark.parametrize(
    "cmd",
    ["", "foo", "debug on", "ponderhit", "goooo", "positionn startpos"],
)
def test_unknown_commands_are_ignored(engine, monkeypatch, cmd):
    out, keep = run_uci(engine, [cmd], monkeypatch)
    assert keep is True
    assert out == ""


def test_malformed_go_still_searches(engine, monkeypatch):
    engine.set_position("position startpos")
    out, keep = run_uci(engine, ["go depth"], monkeypatch)
    assert keep is True
    assert BESTMOVE_RE.search(out)


def test_setoption_skill_level(engine):
    handle(engine, "setoption name Skill Level value 8")
    assert engine.skill == 8
    handle(engine, "setoption name Skill Level value not-a-number")
    assert engine.skill == 8
    handle(engine, "setoption name Hash value 16")
    assert engine.skill == 8


def test_main_uci_then_quit(monkeypatch):
    stdin = io.StringIO("uci\nisready\nquit\n")
    stdout = io.StringIO()
    monkeypatch.setattr(sys, "stdin", stdin)
    monkeypatch.setattr(sys, "stdout", stdout)
    main()
    text = stdout.getvalue()
    assert "uciok" in text
    assert "readyok" in text


def test_main_exits_on_eof(monkeypatch):
    stdin = io.StringIO("isready\n")
    stdout = io.StringIO()
    monkeypatch.setattr(sys, "stdin", stdin)
    monkeypatch.setattr(sys, "stdout", stdout)
    main()
    assert "readyok" in stdout.getvalue()
