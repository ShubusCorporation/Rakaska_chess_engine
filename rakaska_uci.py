#!/usr/bin/env python3
"""Minimal UCI wrapper around RetroChessFull.

The engine always plays as negative pieces moving top-to-bottom.
If it is White's turn in UCI, the board and coordinates are rotated 180°
(like the 'X' command / line 3800), the move is searched as usual, and then
the coordinates are mapped back. The search and the G! = P + B1 + B6! formula
remain unchanged.
"""

import sys

from rakaska_chess import PAWN, RetroChessFull

STARTPOS_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def _out(line):
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def _inv_sq(x, y):
    return 9 - x, 9 - y


def _sq_to_uci(x, y):
    return chr(x + 96) + str(y)


def _engine_move_uci(game, inverted, move):
    x1, y1, x2, y2 = move
    promoted = game.board[x1][y1] == -PAWN and y2 == 1
    if inverted:
        x1, y1 = _inv_sq(x1, y1)
        x2, y2 = _inv_sq(x2, y2)
    text = _sq_to_uci(x1, y1) + _sq_to_uci(x2, y2)
    if promoted:
        text += "q"
    return text


def _side_to_move(fen_side, move_count):
    white = fen_side != "b"
    if move_count % 2:
        white = not white
    return "w" if white else "b"


def _parse_position(line):
    tokens = line.split()
    i = 1
    if i >= len(tokens):
        return STARTPOS_FEN, []
    if tokens[i] == "startpos":
        fen = STARTPOS_FEN
        i += 1
    elif tokens[i] == "fen":
        i += 1
        fen_tokens = []
        while i < len(tokens) and tokens[i] != "moves":
            fen_tokens.append(tokens[i])
            i += 1
        fen = " ".join(fen_tokens) if fen_tokens else STARTPOS_FEN
    else:
        return STARTPOS_FEN, []
    moves = tokens[i + 1 :] if i < len(tokens) and tokens[i] == "moves" else []
    return fen, moves


class UCIEngine:
    def __init__(self):
        self.skill = 24
        self.game = RetroChessFull(player_name="UCI", level=24, player_white=True)
        self.inverted = False

    def set_skill(self, level, initial=True):
        try:
            level = int(level)
        except (TypeError, ValueError):
            return
        level = max(1, min(24, level))
        self.skill = level
        self.game.set_level(level, initial=initial)

    def new_game(self):
        self.game = RetroChessFull(
            player_name="UCI", level=self.skill, player_white=True
        )
        self.inverted = False

    def set_position(self, line):
        fen, moves = _parse_position(line)
        fen_side = self.game.set_fen(fen)
        for mv in moves:
            self.game.apply_uci_move(mv)
        stm = _side_to_move(fen_side, len(moves))
        self.inverted = stm == "w"
        if self.inverted:
            self.game.flip_board()

    def go(self):
        move, score, _ = self.game.find_best_move()
        if move is None:
            _out("bestmove 0000")
            return
        _out(f"info string G!={score:.4f} inverted={int(self.inverted)}")
        uci = _engine_move_uci(self.game, self.inverted, move)
        self.game.apply_engine_move(*move)
        _out(f"bestmove {uci}")


def handle(engine, line):
    if not line:
        return True
    if line == "uci":
        _out("id name Rakaska 1980")
        _out("id author M. C. Rakaska / S. W. Huggins")
        _out("option name Skill Level type spin default 24 min 1 max 24")
        _out("uciok")
    elif line == "isready":
        _out("readyok")
    elif line == "ucinewgame":
        engine.new_game()
    elif line.startswith("setoption"):
        lower = line.lower()
        if "skill level" in lower and "value" in lower:
            value = line.split("value", 1)[1].strip()
            engine.set_skill(value, initial=True)
    elif line.startswith("position"):
        engine.set_position(line)
    elif line.startswith("go"):
        engine.go()
    elif line == "quit":
        return False
    return True


def main():
    engine = UCIEngine()
    while True:
        raw = sys.stdin.readline()
        if raw == "":
            break
        if not handle(engine, raw.strip()):
            break


if __name__ == "__main__":
    main()
