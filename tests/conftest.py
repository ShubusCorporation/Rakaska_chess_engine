"""Shared fixtures and board helpers for the Rakaska engine tests."""

import pytest

from rakaska_chess import EMPTY, PIECE_CHARS, RetroChessFull

STARTPOS_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
KIWIPETE_FEN = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
POSITION3_FEN = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
POSITION5_FEN = "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8"

FEN_TO_PIECE = {ch: code for code, ch in PIECE_CHARS.items() if code != EMPTY}


@pytest.fixture
def game():
    return RetroChessFull(player_name="TEST", level=24, player_white=True)


@pytest.fixture
def startpos(game):
    game.set_fen(STARTPOS_FEN)
    return game


def snapshot_board(game):
    return [row[:] for row in game.board]


def restore_board(game, snap):
    game.board = [row[:] for row in snap]


def board_key(game):
    """Hashable board occupancy used in lieu of a Zobrist key."""
    return tuple(tuple(game.board[x][y] for x in range(1, 9)) for y in range(1, 9))


def fen_placement(game):
    ranks = []
    for y in range(8, 0, -1):
        empty = 0
        parts = []
        for x in range(1, 9):
            piece = game.board[x][y]
            if piece == EMPTY:
                empty += 1
                continue
            if empty:
                parts.append(str(empty))
                empty = 0
            parts.append(PIECE_CHARS[piece])
        if empty:
            parts.append(str(empty))
        ranks.append("".join(parts))
    return "/".join(ranks)


def side_pseudo_moves(game, white):
    moves = []
    for x in range(1, 9):
        for y in range(1, 9):
            piece = game.board[x][y]
            if white and piece > EMPTY:
                for nx, ny in game.get_pseudo_moves(x, y):
                    moves.append((x, y, nx, ny))
            elif (not white) and piece < 0:
                for nx, ny in game.get_pseudo_moves(x, y):
                    moves.append((x, y, nx, ny))
    return moves


def apply_generated_move(game, move):
    """Make a generated pseudo-legal move (auto-queen on last rank)."""
    from rakaska_chess import PAWN, QUEEN

    x1, y1, x2, y2 = move
    piece = game.board[x1][y1]
    captured = game.board[x2][y2]
    game.board[x2][y2] = piece
    game.board[x1][y1] = EMPTY
    if piece == PAWN and y2 == 8:
        game.board[x2][y2] = QUEEN
    elif piece == -PAWN and y2 == 1:
        game.board[x2][y2] = -QUEEN
    return captured, piece


def perft(game, depth, white):
    if depth == 0:
        return 1
    nodes = 0
    snap = snapshot_board(game)
    for move in side_pseudo_moves(game, white):
        apply_generated_move(game, move)
        nodes += perft(game, depth - 1, not white)
        restore_board(game, snap)
    return nodes


def sq_to_uci(x, y):
    return chr(x + 96) + str(y)


def move_to_uci(move):
    x1, y1, x2, y2 = move
    return sq_to_uci(x1, y1) + sq_to_uci(x2, y2)
