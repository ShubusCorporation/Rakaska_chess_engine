#!/usr/bin/env python3

import sys
import time

# Piece weights (same as the original)
EMPTY = 1
PAWN = 2
KNIGHT = 4
BISHOP = 5
ROOK = 7
QUEEN = 9
KING = 99

PIECE_CHARS = {
    EMPTY: ".",
    PAWN: "P",
    KNIGHT: "N",
    BISHOP: "B",
    ROOK: "R",
    QUEEN: "Q",
    KING: "K",
    -PAWN: "p",
    -KNIGHT: "n",
    -BISHOP: "b",
    -ROOK: "r",
    -QUEEN: "q",
    -KING: "k",
}


class RetroChessFull:
    def __init__(self, player_name="HUMAN", level=1, player_white=True):
        self.player_name = player_name[:9] if player_name else "HUMAN"
        self.board = [[0] * 10 for _ in range(10)]
        self.player_white = player_white
        self.self_play = False
        self.set_level(level, initial=True)
        self.setup_board()

    def set_level(self, level, initial=False):
        if level <= 0:
            level = 1
        self.level = level
        # В оригинале: строка 310 при старте и строка 3360 при смене командой 'L'
        if initial:
            if level == 1:
                self.threshold = 1 + 0.3116351 / 2
            else:
                self.threshold = (level + 1) / 2 + 0.3116351 / 2
        else:
            self.threshold = level / 2.0

    def setup_board(self):
        back_rank = [ROOK, KNIGHT, BISHOP, QUEEN, KING, BISHOP, KNIGHT, ROOK]
        for x in range(1, 9):
            self.board[x][8] = -back_rank[x - 1]
            self.board[x][7] = -PAWN
            for y in range(3, 7):
                self.board[x][y] = EMPTY
            self.board[x][2] = PAWN
            self.board[x][1] = back_rank[x - 1]

        # Если человек играет чёрными, меняем местами ферзя и короля и переворачиваем (строки 1110, 3800)
        if not self.player_white:
            self.board[4][1], self.board[5][1] = KING, QUEEN
            self.board[4][8], self.board[5][8] = -KING, -QUEEN

    def flip_board(self):
        """Команда 'X' и основа режима 'S' (строка 3800)"""
        new_board = [[0] * 10 for _ in range(10)]
        for x in range(1, 9):
            for y in range(1, 9):
                val = self.board[9 - x][9 - y]
                new_board[x][y] = -val if val != EMPTY else EMPTY
        self.board = new_board
        self.player_white = not self.player_white

    def print_board(self):
        print("\n    A B C D E F G H")
        print("  +-----------------+")
        for y in range(8, 0, -1):
            row_str = f"{y} | "
            for x in range(1, 9):
                piece = self.board[x][y]
                ch = PIECE_CHARS[piece]
                if not self.player_white and piece != EMPTY:
                    ch = ch.swapcase()
                row_str += ch + " "
            print(row_str + f"| {y}")
        print("  +-----------------+")
        print("    A B C D E F G H")
        side_str = "Whites" if self.player_white else "Blacks"
        print(f"Игрок ({self.player_name}): {side_str} | Level: {self.level}\n")

    def print_instructions(self):
        """Subroutine 3500"""
        print("\n--- INSTRUCTIONS (1980 ORIGINAL) ---")
        print("Special commands during your turn:")
        print("  K  - Kingside castling")
        print("  Q  - Queenside castling")
        print("  X  - Swap sides (flip the board) and pass the turn to the computer")
        print("  S  - Autoplay mode (computer plays against itself; Ctrl+C to stop)")
        print("  M  - Board edit mode (e.g.: E4 C Q -> place computer's queen on E4)")
        print("  L  - View or change skill level (1–24)")
        print("  I  - Show these instructions")
        print("  EXIT - Exit the program")
        print("Note: the computer will call checkmate if you leave your king in check.\n")

    def modify_board(self):
        """Подпрограмма 3100: редактирование позиции"""
        print("\n--- BOARD EDIT MODE ---")
        print("Format: <Square> <Side: C-computer, P-player, E-empty> <Piece: S,P,N,B,R,Q,K>")
        print("Example: 'E4 C Q' (computer's queen on E4), 'D2 E S' (clear D2). Enter 'Z' to exit.")
        piece_map = {
            "S": EMPTY,
            "P": PAWN,
            "N": KNIGHT,
            "B": BISHOP,
            "R": ROOK,
            "Q": QUEEN,
            "K": KING,
        }
        while True:
            self.print_board()
            raw = input("MODIFY> ").strip().upper()
            if raw == "Z":
                print("Exiting edit mode. Turn passes to the computer.")
                return
            parts = raw.split()
            if len(parts) != 3:
                print("Format error. Example: E4 C Q or Z to exit.")
                continue
            sq, owner, p_code = parts[0], parts[1], parts[2]
            pos = self.parse_square(sq)
            if not pos or owner not in ("C", "P", "E") or p_code not in piece_map:
                print("Invalid parameters.")
                continue
            x, y = pos
            val = piece_map[p_code]
            if owner == "E" or val == EMPTY:
                self.board[x][y] = EMPTY
            elif owner == "C":
                self.board[x][y] = -val
            else:
                self.board[x][y] = val

    def get_pseudo_moves(self, x, y):
        """Генерация псевдо-легальных ходов (строки 510–790)"""
        piece = self.board[x][y]
        abs_p = abs(piece)
        moves = []

        if abs_p in (ROOK, QUEEN):
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                nx, ny = x + dx, y + dy
                while 1 <= nx <= 8 and 1 <= ny <= 8:
                    target = self.board[nx][ny]
                    if target == EMPTY:
                        moves.append((nx, ny))
                    elif (target > 0) != (piece > 0):
                        moves.append((nx, ny))
                        break
                    else:
                        break
                    nx += dx
                    ny += dy

        if abs_p in (BISHOP, QUEEN):
            for dx, dy in [(1, 1), (-1, -1), (-1, 1), (1, -1)]:
                nx, ny = x + dx, y + dy
                while 1 <= nx <= 8 and 1 <= ny <= 8:
                    target = self.board[nx][ny]
                    if target == EMPTY:
                        moves.append((nx, ny))
                    elif (target > 0) != (piece > 0):
                        moves.append((nx, ny))
                        break
                    else:
                        break
                    nx += dx
                    ny += dy

        if abs_p == KNIGHT:
            for dx, dy in [
                (2, 1),
                (2, -1),
                (-2, 1),
                (-2, -1),
                (1, 2),
                (1, -2),
                (-1, 2),
                (-1, -2),
            ]:
                nx, ny = x + dx, y + dy
                if 1 <= nx <= 8 and 1 <= ny <= 8:
                    target = self.board[nx][ny]
                    if target == EMPTY or (target > 0) != (piece > 0):
                        moves.append((nx, ny))

        if abs_p == KING:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 1 <= nx <= 8 and 1 <= ny <= 8:
                        target = self.board[nx][ny]
                        if target == EMPTY or (target > 0) != (piece > 0):
                            moves.append((nx, ny))

        if piece == PAWN:
            if y + 1 <= 8 and self.board[x][y + 1] == EMPTY:
                moves.append((x, y + 1))
                if y <= 2 and self.board[x][y + 2] == EMPTY:
                    moves.append((x, y + 2))
            for dx in (-1, 1):
                nx, ny = x + dx, y + 1
                if 1 <= nx <= 8 and ny <= 8 and self.board[nx][ny] < 0:
                    moves.append((nx, ny))

        if piece == -PAWN:
            if y - 1 >= 1 and self.board[x][y - 1] == EMPTY:
                moves.append((x, y - 1))
                if y >= 7 and self.board[x][y - 2] == EMPTY:
                    moves.append((x, y - 2))
            for dx in (-1, 1):
                nx, ny = x + dx, y - 1
                if 1 <= nx <= 8 and ny >= 1 and self.board[nx][ny] > EMPTY:
                    moves.append((nx, ny))

        return moves

    def is_square_defended_by_computer(self, tx, ty):
        for cx in range(1, 9):
            for cy in range(1, 9):
                if self.board[cx][cy] < 0 and (tx, ty) in self.get_pseudo_moves(cx, cy):
                    return True
        return False

    def evaluate_move(self, x1, y1, x2, y2, player_king_pos):
        """Формула G! = P + B1 + B6! (строки 940–980)"""
        captured = self.board[x2][y2]
        moving_piece = self.board[x1][y1]

        self.board[x2][y2] = moving_piece
        self.board[x1][y1] = EMPTY

        b1 = 0
        for px in range(1, 9):
            for py in range(1, 9):
                attacker = self.board[px][py]
                if attacker > EMPTY:
                    for rx, ry in self.get_pseudo_moves(px, py):
                        target = self.board[rx][ry]
                        if target < 0:
                            if target == -KING:
                                b1 = -KING
                            else:
                                penalty = target
                                if abs(target) <= attacker:
                                    saved_target = self.board[rx][ry]
                                    self.board[rx][ry] = attacker
                                    self.board[px][py] = EMPTY
                                    if self.is_square_defended_by_computer(rx, ry):
                                        penalty = 0
                                    self.board[px][py] = attacker
                                    self.board[rx][ry] = saved_target
                                b1 = min(b1, penalty)

        if player_king_pos in self.get_pseudo_moves(x2, y2):
            b1 += 1

        self.board[x1][y1] = moving_piece
        self.board[x2][y2] = captured

        b6 = 1.0 / (abs(4.5 - x2) + abs(4.5 - y2) + 1.0)
        if -QUEEN < moving_piece < -PAWN and player_king_pos:
            kx, ky = player_king_pos
            b6 += 1.0 / (abs(kx - x2) + abs(ky - y2) + 5.0) + 0.3116351 / 15.0

        return captured + b1 + b6

    def find_best_move(self):
        """2-полуходовый поиск с отсечением B7! (строки 340–390). Без I/O."""
        best_score = -99.0
        best_move = None

        player_king_pos = None
        for j in range(1, 9):
            for k in range(1, 9):
                if self.board[j][k] == KING:
                    player_king_pos = (j, k)

        cutoff = False
        for x in range(1, 9):
            for y in range(1, 9):
                if self.board[x][y] < 0:
                    for nx, ny in self.get_pseudo_moves(x, y):
                        score = self.evaluate_move(x, y, nx, ny, player_king_pos)
                        if score > best_score:
                            best_score = score
                            best_move = (x, y, nx, ny)
                        if best_score >= self.threshold:
                            cutoff = True
                            break
                if cutoff:
                    break
            if cutoff:
                break

        return best_move, best_score, player_king_pos

    def apply_engine_move(self, x1, y1, x2, y2):
        """Исполняет ход компьютера, включая превращение в ферзя на 1-й горизонтали."""
        captured = self.board[x2][y2]
        self.board[x2][y2] = self.board[x1][y1]
        self.board[x1][y1] = EMPTY
        if self.board[x2][y2] == -PAWN and y2 == 1:
            self.board[x2][y2] = -QUEEN
        return captured

    def computer_move(self):
        best_move, best_score, player_king_pos = self.find_best_move()

        if best_score < -9 or best_move is None:
            print("COMPUTER: I CONCEED!")
            return False

        x1, y1, x2, y2 = best_move
        captured = self.apply_engine_move(x1, y1, x2, y2)

        move_str = f"{chr(x1 + 64)}{y1} - {chr(x2 + 64)}{y2}"
        print(f"COMPUTER'S MOVE: {move_str} (evaluation: {best_score:.2f})")

        if captured == KING:
            self.print_board()
            print(f"MATE {self.player_name}!")
            return False

        if player_king_pos in self.get_pseudo_moves(x2, y2):
            print("CHECK!")

        return True

    def clear_playfield(self):
        self.board = [[0] * 10 for _ in range(10)]
        for x in range(1, 9):
            for y in range(1, 9):
                self.board[x][y] = EMPTY

    def set_fen(self, fen):
        """Стандартная ориентация: белые > 0 снизу, чёрные < 0 сверху."""
        fen_map = {
            "P": PAWN,
            "N": KNIGHT,
            "B": BISHOP,
            "R": ROOK,
            "Q": QUEEN,
            "K": KING,
            "p": -PAWN,
            "n": -KNIGHT,
            "b": -BISHOP,
            "r": -ROOK,
            "q": -QUEEN,
            "k": -KING,
        }
        parts = fen.split()
        placement = parts[0] if parts else fen
        turn = parts[1] if len(parts) > 1 else "w"

        if turn not in ("w", "b"):
            raise ValueError("invalid FEN active color")

        if placement.count("K") > 1 or placement.count("k") > 1:
            raise ValueError("invalid king count")

        ranks = placement.split("/")
        if len(ranks) != 8:
            raise ValueError("invalid FEN rank count")

        if any(p in ranks[0] or p in ranks[7] for p in ("P", "p")):
            raise ValueError("invalid FEN pawn placement")

        self.clear_playfield()

        for rank_idx, rank in enumerate(ranks):
            y = 8 - rank_idx
            x = 1
            for ch in rank:
                if ch.isdigit():
                    x += int(ch)
                    continue
                if ch not in fen_map or not (1 <= x <= 8):
                    raise ValueError("invalid FEN piece")
                self.board[x][y] = fen_map[ch]
                x += 1
            if x != 9:
                raise ValueError("invalid FEN rank width")
        return parts[1] if len(parts) > 1 else "w"

    def apply_uci_move(self, move):
        """Применяет UCI-ход в стандартной ориентации (рокировка, э.п., превращение)."""
        move = move.strip().lower()
        if len(move) < 4:
            raise ValueError("invalid UCI move")
        x1 = ord(move[0]) - 96
        y1 = int(move[1])
        x2 = ord(move[2]) - 96
        y2 = int(move[3])
        promo = move[4] if len(move) > 4 else ""
        if not (1 <= x1 <= 8 and 1 <= y1 <= 8 and 1 <= x2 <= 8 and 1 <= y2 <= 8):
            raise ValueError("invalid UCI coordinates")

        piece = self.board[x1][y1]
        promo_map = {"q": QUEEN, "r": ROOK, "b": BISHOP, "n": KNIGHT, "p": PAWN}

        if abs(piece) == KING and abs(x2 - x1) == 2:
            self.board[x2][y2] = piece
            self.board[x1][y1] = EMPTY
            if x2 > x1:
                self.board[x1 + 1][y1] = self.board[8][y1]
                self.board[8][y1] = EMPTY
            else:
                self.board[x1 - 1][y1] = self.board[1][y1]
                self.board[1][y1] = EMPTY
            return

        if abs(piece) == PAWN and x1 != x2 and self.board[x2][y2] == EMPTY:
            self.board[x2][y1] = EMPTY

        self.board[x2][y2] = piece
        self.board[x1][y1] = EMPTY

        if promo in promo_map:
            sign = -1 if piece < 0 else 1
            self.board[x2][y2] = sign * promo_map[promo]
        elif piece == PAWN and y2 == 8:
            self.board[x2][y2] = QUEEN
        elif piece == -PAWN and y2 == 1:
            self.board[x2][y2] = -QUEEN

    def parse_square(self, s):
        if len(s) != 2:
            return None
        col = ord(s[0].upper()) - 64
        if not (1 <= col <= 8) or not s[1].isdigit():
            return None
        row = int(s[1])
        if not (1 <= row <= 8):
            return None
        return col, row

    def handle_castling(self, side):
        if side == "K" and self.board[5][1] == KING and self.board[8][1] == ROOK:
            self.board[5][1], self.board[8][1] = EMPTY, EMPTY
            self.board[7][1], self.board[6][1] = KING, ROOK
            return True
        if side == "Q" and self.board[5][1] == KING and self.board[1][1] == ROOK:
            self.board[5][1], self.board[1][1] = EMPTY, EMPTY
            self.board[3][1], self.board[4][1] = KING, ROOK
            return True
        if side == "K" and self.board[4][1] == KING and self.board[1][1] == ROOK:
            self.board[4][1], self.board[1][1] = EMPTY, EMPTY
            self.board[2][1], self.board[3][1] = KING, ROOK
            return True
        if side == "Q" and self.board[4][1] == KING and self.board[8][1] == ROOK:
            self.board[4][1], self.board[8][1] = EMPTY, EMPTY
            self.board[6][1], self.board[5][1] = KING, ROOK
            return True
        return False

    def human_move(self):
        while True:
            cmd = input(f"ХОД {self.player_name} (E2 E4 или K, Q, X, S, M, L, I, EXIT): ").strip().upper()
            if cmd == "EXIT":
                sys.exit(0)
            if cmd == "I":
                self.print_instructions()
                self.print_board()
                continue
            if cmd == "L":
                print(f"Текущий уровень = {self.level}")
                ans = input("Изменить уровень? (Y/N): ").strip().upper()
                if ans == "Y":
                    try:
                        new_lvl = int(input("Новый уровень (1–24): "))
                        self.set_level(new_lvl, initial=False)
                    except ValueError:
                        print("Неверный ввод.")
                continue
            if cmd == "X":
                print("Смена сторон...")
                self.flip_board()
                self.print_board()
                return  # Передаём ход компьютеру (строка 2930)
            if cmd == "S":
                print("SELF-PLAYING mode activated (press Ctrl+C to stop)...")
                self.self_play = True
                self.threshold = 3 * 0.3116351  # Строка 430 оригинала
                self.flip_board()
                return
            if cmd == "M":
                self.modify_board()
                return  # После выхода по 'Z' ход переходит компьютеру (строка 3280)
            if cmd in ("K", "Q"):
                if self.handle_castling(cmd):
                    return
                print("Castling is impossible!")
                continue

            parts = cmd.replace("-", " ").split()
            if len(parts) != 2:
                print("Input error. Enter a move (e.g., E2 E4) or a command.")
                continue

            start = self.parse_square(parts[0])
            end = self.parse_square(parts[1])
            if not start or not end:
                print("Неверные координаты.")
                continue

            x1, y1 = start
            x2, y2 = end

            if self.board[x1][y1] <= EMPTY:
                print("На начальной клетке нет вашей фигуры.")
                continue

            en_passant = (
                self.board[x1][y1] == PAWN and y1 == 5 and y2 == 6 and self.board[x2][y2] == EMPTY and abs(x2 - x1) == 1
            )

            if not en_passant and (x2, y2) not in self.get_pseudo_moves(x1, y1):
                print("Invalid move.")
                continue

            self.board[x2][y2] = self.board[x1][y1]
            self.board[x1][y1] = EMPTY
            if en_passant:
                self.board[x2][y2 - 1] = EMPTY

            if self.board[x2][y2] == PAWN and y2 == 8:
                while True:
                    promo = input("Promote pawn to (P, N, B, R, Q): ").strip().upper()
                    promo_map = {
                        "P": PAWN,
                        "N": KNIGHT,
                        "B": BISHOP,
                        "R": ROOK,
                        "Q": QUEEN,
                    }
                    if promo in promo_map:
                        self.board[x2][y2] = promo_map[promo]
                        break
            return

    def play(self):
        if not self.player_white:
            self.print_board()
            if not self.computer_move():
                return

        try:
            while True:
                self.print_board()
                if not self.self_play:
                    self.human_move()
                    self.print_board()
                else:
                    time.sleep(0.8)
                    self.flip_board()

                if not self.computer_move():
                    break
        except KeyboardInterrupt:
            print("\nGame interrupted by user.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("uci", "--uci"):
        from rakaska_uci import main as uci_main

        uci_main()
        sys.exit(0)

    border = "═" * 80
    print(border)
    print("       CHESS BY M. C. RAKASKA, IDES OF MARCH 1980         ")
    print("   ADAPTED BY S. W. HUGGINS, DEC 1981 (PYTHON FULL PORT)  ")
    print("\n\n" + " " * 38 + "IPCO")
    print("\n\n" + " " * 24 + "PERSONAL COMPUTER OWNERS GROUP")
    print("\n\n" + " " * 18 + "p.o. box 10426, pittsburgh, pennsylvania 15234")
    print(border)

    if input("Show instructions? (Y/N): ").strip().upper().startswith("Y"):
        RetroChessFull().print_instructions()

    name = input("Your name: ").strip() or "HUMAN"
    try:
        lvl = int(input("Skill level (1–24, default 1): ") or 1)
    except ValueError:
        lvl = 1
    is_white = input(f"Do you want to play as White, {name}? (Y/N): ").strip().upper() != "N"

    game = RetroChessFull(player_name=name, level=lvl, player_white=is_white)
    game.play()
