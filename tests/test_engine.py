"""Engine-core tests: move generation, FEN, make/unmake, search."""

import pytest

from rakaska_chess import (
    BISHOP,
    EMPTY,
    KING,
    KNIGHT,
    PAWN,
    QUEEN,
    ROOK,
    RetroChessFull,
)
from tests.conftest import (
    KIWIPETE_FEN,
    POSITION3_FEN,
    POSITION5_FEN,
    STARTPOS_FEN,
    apply_generated_move,
    board_key,
    fen_placement,
    move_to_uci,
    perft,
    restore_board,
    side_pseudo_moves,
    snapshot_board,
)

# Official perft(startpos) through depth 3 matches this engine's pseudo-legal
# generator because no side can leave its king in check that early, and
# startpos has no castling/EP/promotion moves yet.
# Kiwipete/Position-3 differ from Stockfish: get_pseudo_moves does not emit
# castling or en passant (those are applied via apply_uci_move / handle_castling).
STARTPOS_PERFT = {
    1: 20,
    2: 400,
    3: 8902,
}

KIWIPETE_PERFT = {
    1: 46,  # Stockfish 48: the two missing moves are e1g1 / e1c1
    2: 1870,
}

POSITION3_PERFT = {
    1: 16,
    2: 276,
    3: 4820,
}

POSITION5_PERFT = {
    1: 40,
    2: 1394,
}


@pytest.mark.parametrize("depth,expected", sorted(STARTPOS_PERFT.items()))
def test_perft_startpos(startpos, depth, expected):
    assert perft(startpos, depth, white=True) == expected


@pytest.mark.parametrize("depth,expected", sorted(KIWIPETE_PERFT.items()))
def test_perft_kiwipete_without_castling(game, depth, expected):
    game.set_fen(KIWIPETE_FEN)
    assert perft(game, depth, white=True) == expected


@pytest.mark.parametrize("depth,expected", sorted(POSITION3_PERFT.items()))
def test_perft_position3(game, depth, expected):
    game.set_fen(POSITION3_FEN)
    assert perft(game, depth, white=True) == expected


@pytest.mark.parametrize("depth,expected", sorted(POSITION5_PERFT.items()))
def test_perft_position5(game, depth, expected):
    game.set_fen(POSITION5_FEN)
    assert perft(game, depth, white=True) == expected


def test_startpos_black_also_has_20_moves(startpos):
    assert len(side_pseudo_moves(startpos, white=False)) == 20


def test_kiwipete_generates_captures_and_promotions_are_not_needed():
    game = RetroChessFull(level=24, player_white=True)
    game.set_fen(KIWIPETE_FEN)
    moves = side_pseudo_moves(game, white=True)
    captures = [m for m in moves if game.board[m[2]][m[3]] < 0]
    assert captures, "Kiwipete should offer captures for White"
    dests = {(m[2], m[3]) for m in moves}
    assert (5, 5) in dests or any(game.board[m[2]][m[3]] != EMPTY for m in moves)


def test_castling_not_in_pseudo_moves_but_uci_applies(game):
    game.set_fen(KIWIPETE_FEN)
    uci_moves = {move_to_uci(m) for m in side_pseudo_moves(game, white=True)}
    assert "e1g1" not in uci_moves
    assert "e1c1" not in uci_moves

    snap = snapshot_board(game)
    game.apply_uci_move("e1g1")
    assert game.board[7][1] == KING
    assert game.board[6][1] == ROOK
    assert game.board[5][1] == EMPTY
    assert game.board[8][1] == EMPTY

    restore_board(game, snap)
    game.apply_uci_move("e1c1")
    assert game.board[3][1] == KING
    assert game.board[4][1] == ROOK
    assert game.board[5][1] == EMPTY
    assert game.board[1][1] == EMPTY


def test_black_castling_via_uci(game):
    game.set_fen(KIWIPETE_FEN)
    game.apply_uci_move("e8g8")
    assert game.board[7][8] == -KING
    assert game.board[6][8] == -ROOK
    assert game.board[5][8] == EMPTY
    assert game.board[8][8] == EMPTY


def test_handle_castling_kingside_and_queenside(game):
    assert game.handle_castling("K")
    assert game.board[7][1] == KING
    assert game.board[6][1] == ROOK

    game.setup_board()
    assert game.handle_castling("Q")
    assert game.board[3][1] == KING
    assert game.board[4][1] == ROOK


def test_en_passant_applied_by_uci_move(game):
    game.set_fen("8/8/8/3pP3/8/8/8/4K2k w - d6 0 1")
    assert game.board[4][5] == -PAWN
    assert game.board[5][5] == PAWN
    game.apply_uci_move("e5d6")
    assert game.board[4][6] == PAWN
    assert game.board[5][5] == EMPTY
    assert game.board[4][5] == EMPTY, "en passant must remove the captured pawn"


def test_promotion_via_uci_and_auto_queen(game):
    game.set_fen("8/4P3/8/8/8/8/8/k6K w - - 0 1")
    game.apply_uci_move("e7e8q")
    assert game.board[5][8] == QUEEN
    assert game.board[5][7] == EMPTY

    game.set_fen("8/4P3/8/8/8/8/8/k6K w - - 0 1")
    game.apply_uci_move("e7e8n")
    assert game.board[5][8] == KNIGHT

    game.set_fen("k6K/8/8/8/8/8/4p3/8 b - - 0 1")
    game.apply_uci_move("e2e1r")
    assert game.board[5][1] == -ROOK
    assert game.board[5][2] == EMPTY


@pytest.mark.parametrize(
    "fen",
    [
        STARTPOS_FEN,
        KIWIPETE_FEN,
        POSITION3_FEN,
        POSITION5_FEN,
        "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
        "4k3/8/8/8/8/8/8/4K3 w - - 0 1",
    ],
)
def test_fen_parse_and_placement_round_trip(game, fen):
    side = game.set_fen(fen)
    expected_side = fen.split()[1] if len(fen.split()) > 1 else "w"
    assert side == expected_side
    placement = fen.split()[0]
    assert fen_placement(game) == placement

    key = board_key(game)
    game.set_fen(fen_placement(game) + " " + side)
    assert board_key(game) == key


def test_invalid_fen_raises(game):
    with pytest.raises(ValueError):
        game.set_fen("8/8/8/8/8/8/8 w")
    with pytest.raises(ValueError):
        game.set_fen("pppppppp/8/8/8/8/8/8/8 w")
    with pytest.raises(ValueError):
        game.set_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNx w")


def test_make_and_unmake_restore_board_and_hash(startpos):
    """There is no native unmake; restore via snapshot must match exactly."""
    before = snapshot_board(startpos)
    before_key = board_key(startpos)
    moves = side_pseudo_moves(startpos, white=True)
    assert moves
    for move in moves[:8]:
        apply_generated_move(startpos, move)
        restore_board(startpos, before)
        assert startpos.board == before
        assert board_key(startpos) == before_key


def test_uci_make_unmake_castling_ep_promotion(game):
    samples = [
        (KIWIPETE_FEN, "e1g1"),
        (KIWIPETE_FEN, "e1c1"),
        ("8/8/8/3pP3/8/8/8/4K2k w - d6 0 1", "e5d6"),
        ("8/4P3/8/8/8/8/8/k6K w - - 0 1", "e7e8q"),
        (STARTPOS_FEN, "e2e4"),
    ]
    for fen, uci in samples:
        game.set_fen(fen)
        before = snapshot_board(game)
        before_key = board_key(game)
        game.apply_uci_move(uci)
        assert board_key(game) != before_key
        restore_board(game, before)
        assert board_key(game) == before_key
        assert game.board == before


def test_zobrist_not_implemented_board_key_is_stable(startpos):
    assert not hasattr(startpos, "zobrist")
    assert not hasattr(startpos, "hash_key")
    a = board_key(startpos)
    startpos.apply_uci_move("e2e4")
    startpos.apply_uci_move("e7e5")
    startpos.apply_uci_move("e4e2")
    startpos.apply_uci_move("e5e7")
    assert board_key(startpos) == a


def test_search_finds_mate_in_one_king_capture(game):
    # Original engine mates by capturing the king (KING == 99).
    game.set_fen("k7/8/8/8/8/8/8/q6K b - - 0 1")
    move, score, player_king = game.find_best_move()
    assert move == (1, 1, 8, 1)
    assert game.board[8][1] == KING
    assert score >= KING
    assert player_king == (8, 1)


def test_search_finds_adjacent_king_capture(game):
    game.set_fen("8/8/8/8/8/8/7q/7K b - - 0 1")
    move, score, _ = game.find_best_move()
    assert move == (8, 2, 8, 1)
    assert score >= KING


def test_search_wins_hanging_queen(game):
    game.set_fen("7k/8/8/8/3q4/8/8/3Q3K b - - 0 1")
    move, score, _ = game.find_best_move()
    assert move is not None
    assert (move[2], move[3]) == (4, 1)
    assert game.board[4][1] == QUEEN
    assert score > QUEEN


def test_search_mate_in_two_position_returns_legal_move(game):
    """Search is one computer ply plus a reply term, not full mate-in-2.

    This ladder-like net must still produce a pseudo-legal move and not crash.
    """
    game.set_fen("k7/8/8/8/5q2/8/8/7K b - - 0 1")
    move, score, _ = game.find_best_move()
    assert move is not None
    assert move in side_pseudo_moves(game, white=False)
    assert isinstance(score, float)


def test_search_startpos_returns_pseudo_legal_computer_move(startpos):
    move, _, _ = startpos.find_best_move()
    assert move is not None
    assert move in side_pseudo_moves(startpos, white=False)
    x1, y1, x2, y2 = move
    assert startpos.board[x1][y1] < 0
    startpos.apply_engine_move(*move)
    assert startpos.board[x2][y2] < 0
    assert startpos.board[x1][y1] == EMPTY


def test_search_no_computer_pieces_returns_none(game):
    game.set_fen("8/8/8/8/8/8/8/4K3 w - - 0 1")
    move, score, _ = game.find_best_move()
    assert move is None
    assert score == pytest.approx(-99.0)


def test_apply_engine_move_promotes_computer_pawn(game):
    game.clear_playfield()
    game.board[5][2] = -PAWN
    captured = game.apply_engine_move(5, 2, 5, 1)
    assert captured == EMPTY
    assert game.board[5][1] == -QUEEN


def test_flip_board_twice_restores_occupancy(startpos):
    key = board_key(startpos)
    startpos.flip_board()
    startpos.flip_board()
    assert board_key(startpos) == key


@pytest.mark.parametrize(
    "piece,origin,must_include",
    [
        (KNIGHT, (2, 1), {(3, 3), (1, 3)}),
        (PAWN, (5, 2), {(5, 3), (5, 4)}),
        (-PAWN, (5, 7), {(5, 6), (5, 5)}),
        (ROOK, (1, 1), set()),
        (BISHOP, (3, 1), set()),
        (QUEEN, (4, 1), set()),
        (KING, (5, 1), set()),
    ],
)
def test_startpos_piece_targets(startpos, piece, origin, must_include):
    x, y = origin
    assert startpos.board[x][y] == piece
    dests = set(startpos.get_pseudo_moves(x, y))
    assert must_include <= dests
