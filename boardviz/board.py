"""Chess board visualization core: FEN parsing, square colors, coordinates, legal mobility."""

FILES = "abcdefgh"
RANKS = "12345678"

PIECE_NAMES = {
    "P": "Pawn",
    "N": "Knight",
    "B": "Bishop",
    "R": "Rook",
    "Q": "Queen",
    "K": "King",
}

UNICODE_PIECES = {
    ("w", "P"): "\u2659",
    ("w", "N"): "\u2658",
    ("w", "B"): "\u2657",
    ("w", "R"): "\u2656",
    ("w", "Q"): "\u2655",
    ("w", "K"): "\u2654",
    ("b", "P"): "\u265F",
    ("b", "N"): "\u265E",
    ("b", "B"): "\u265D",
    ("b", "R"): "\u265C",
    ("b", "Q"): "\u265B",
    ("b", "K"): "\u265A",
}

# (file_delta, rank_delta)
KNIGHT_OFFSETS = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))
KING_OFFSETS = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
BISHOP_DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
ROOK_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))
QUEEN_DIRS = BISHOP_DIRS + ROOK_DIRS

# castling: code -> (color, king square, rook square, between squares, squares that must not be attacked)
CASTLING = {
    "K": ("w", 4, 7, (5, 6), (5, 6)),
    "Q": ("w", 4, 0, (3, 2), (3, 2)),
    "k": ("b", 60, 63, (61, 62), (61, 62)),
    "q": ("b", 60, 56, (59, 58), (59, 58)),
}

STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def square_index(file_idx, rank_idx):
    return rank_idx * 8 + file_idx


def square_name(idx):
    return FILES[idx % 8] + str(idx // 8 + 1)


def square_color(idx):
    """Return 'dark' or 'light' for a square index. a1 is dark."""
    return "dark" if ((idx % 8) + (idx // 8)) % 2 == 0 else "light"


def square_color_short(idx):
    return "d" if square_color(idx) == "dark" else "l"


def parse_square(name):
    name = name.strip().lower()
    if len(name) != 2 or name[0] not in FILES or name[1] not in RANKS:
        raise ValueError(f"invalid square: {name!r}")
    return square_index(FILES.index(name[0]), int(name[1]) - 1)


class Board:
    """Mutable chess board parsed from a FEN string."""

    def __init__(self, squares, side_to_move="w", castling="KQkq", en_passant=None,
                 halfmove=0, fullmove=1):
        self.squares = list(squares)
        if len(self.squares) != 64:
            raise ValueError("board must have exactly 64 squares")
        self.side_to_move = side_to_move
        self.castling = castling
        self.en_passant = en_passant
        self.halfmove = halfmove
        self.fullmove = fullmove

    @classmethod
    def from_fen(cls, fen):
        parts = fen.split()
        if len(parts) < 4:
            raise ValueError(f"FEN needs at least 4 fields: {fen!r}")
        placement = parts[0]
        rows = placement.split("/")
        if len(rows) != 8:
            raise ValueError(f"FEN placement must have 8 ranks: {placement!r}")
        squares = [None] * 64
        rank_idx = 7
        for row in rows:
            file_idx = 0
            for ch in row:
                if ch in "12345678":
                    file_idx += int(ch)
                elif ch in "PNBRQKpnbrqk":
                    if file_idx > 7:
                        raise ValueError(f"rank overflow in FEN: {row!r}")
                    color = "w" if ch.isupper() else "b"
                    squares[square_index(file_idx, rank_idx)] = (color, ch.upper())
                    file_idx += 1
                else:
                    raise ValueError(f"invalid FEN character {ch!r}")
            if file_idx != 8:
                raise ValueError(f"FEN rank must span 8 files: {row!r}")
            rank_idx -= 1
        side_to_move = parts[1]
        if side_to_move not in ("w", "b"):
            raise ValueError(f"invalid side to move: {side_to_move!r}")
        castling = parts[2]
        ep = parts[3]
        if ep != "-":
            try:
                ep_idx = parse_square(ep)
            except ValueError:
                raise ValueError(f"invalid en passant square: {ep!r}")
        else:
            ep_idx = None
        halfmove = int(parts[4]) if len(parts) > 4 else 0
        fullmove = int(parts[5]) if len(parts) > 5 else 1
        return cls(squares, side_to_move, castling, ep_idx, halfmove, fullmove)

    def fen(self):
        rows = []
        for rank_idx in range(7, -1, -1):
            row = ""
            empty = 0
            for file_idx in range(8):
                piece = self.squares[square_index(file_idx, rank_idx)]
                if piece is None:
                    empty += 1
                else:
                    if empty:
                        row += str(empty)
                        empty = 0
                    ch = piece[1]
                    row += ch if piece[0] == "w" else ch.lower()
            if empty:
                row += str(empty)
            rows.append(row)
        ep = "-" if self.en_passant is None else square_name(self.en_passant)
        return " ".join([
            "/".join(rows),
            self.side_to_move,
            self.castling or "-",
            ep,
            str(self.halfmove),
            str(self.fullmove),
        ])

    def piece_at(self, idx):
        return self.squares[idx]

    def is_empty(self, idx):
        return self.squares[idx] is None

    def opponent(self, color):
        return "b" if color == "w" else "w"

    def king_square(self, color):
        for idx, piece in enumerate(self.squares):
            if piece and piece[0] == color and piece[1] == "K":
                return idx
        return None

    def is_attacked(self, idx, by_color):
        """True if square idx is attacked by a piece of by_color."""
        f, r = idx % 8, idx // 8
        opp = by_color
        # Pawn attacks: a white pawn on (ff, rr) attacks (ff+df, rr+1)
        for df in (-1, 1):
            pf, pr = f + df, r - (1 if opp == "w" else -1)
            if 0 <= pf <= 7 and 0 <= pr <= 7:
                piece = self.squares[square_index(pf, pr)]
                if piece and piece[0] == opp and piece[1] == "P":
                    return True
        # Knight
        for df, dr in KNIGHT_OFFSETS:
            nf, nr = f + df, r + dr
            if 0 <= nf <= 7 and 0 <= nr <= 7:
                piece = self.squares[square_index(nf, nr)]
                if piece and piece[0] == opp and piece[1] == "N":
                    return True
        # King adjacent
        for df, dr in KING_OFFSETS:
            nf, nr = f + df, r + dr
            if 0 <= nf <= 7 and 0 <= nr <= 7:
                piece = self.squares[square_index(nf, nr)]
                if piece and piece[0] == opp and piece[1] == "K":
                    return True
        # Sliders
        for df, dr in BISHOP_DIRS + ROOK_DIRS:
            nf, nr = f + df, r + dr
            while 0 <= nf <= 7 and 0 <= nr <= 7:
                piece = self.squares[square_index(nf, nr)]
                if piece is not None:
                    if piece[0] == opp:
                        kind = piece[1]
                        if kind == "Q":
                            return True
                        if kind in ("B", "R") and (df == 0 or dr == 0) == (kind == "R"):
                            return True
                    break
                nf += df
                nr += dr
        return False

    def is_in_check(self, color):
        ksq = self.king_square(color)
        if ksq is None:
            return True
        return self.is_attacked(ksq, self.opponent(color))

    def _apply(self, from_idx, to_idx, promotion=None, ep_capture=False):
        squares = list(self.squares)
        color, kind = squares[from_idx]
        is_pawn = kind == "P"
        if is_pawn and (to_idx // 8) in (0, 7):
            kind = promotion or "Q"
        castling = self.castling
        if kind == "K":
            castling = castling.replace("K" if color == "w" else "k", "").replace(
                "Q" if color == "w" else "q", "")
        elif kind == "R":
            if from_idx == 0:
                castling = castling.replace("Q" if color == "w" else "q", "")
            elif from_idx == 7:
                castling = castling.replace("K" if color == "w" else "k", "")
            elif from_idx == 56:
                castling = castling.replace("q", "")
            elif from_idx == 63:
                castling = castling.replace("k", "")
        squares[to_idx] = (color, kind)
        squares[from_idx] = None
        if ep_capture:
            squares[to_idx + (-8 if color == "w" else 8)] = None
        ep = None
        if is_pawn and abs(to_idx - from_idx) == 16:
            ep = (from_idx + to_idx) // 2
        captured = self.squares[to_idx] is not None
        halfmove = 0 if (is_pawn or captured) else self.halfmove + 1
        fullmove = self.fullmove + (1 if color == "b" else 0)
        return Board(squares, self.opponent(color), castling, ep, halfmove, fullmove)

    def _pseudo_legal_moves(self):
        moves = []
        for idx, piece in enumerate(self.squares):
            if piece is None or piece[0] != self.side_to_move:
                continue
            color, kind = piece
            f, r = idx % 8, idx // 8
            if kind == "P":
                direction = 1 if color == "w" else -1
                start_rank = 1 if color == "w" else 6
                # single step
                one = square_index(f, r + direction)
                if 0 <= r + direction <= 7 and self.squares[one] is None:
                    moves.append((idx, one, False, False))
                    # double step
                    two = square_index(f, r + 2 * direction)
                    if r == start_rank and self.squares[two] is None:
                        moves.append((idx, two, False, False))
                # captures
                for df in (-1, 1):
                    nf, nr = f + df, r + direction
                    if 0 <= nf <= 7 and 0 <= nr <= 7:
                        to = square_index(nf, nr)
                        target = self.squares[to]
                        if target is not None and target[0] == self.opponent(color):
                            moves.append((idx, to, True, False))
                    # en passant: destination is two ranks forward, capture the pawn on (nf, r)
                    ep_nf, ep_nr = f + df, r + 2 * direction
                    if 0 <= ep_nf <= 7 and 0 <= ep_nr <= 7:
                        ep_to = square_index(ep_nf, ep_nr)
                        if self.en_passant is not None and ep_to == self.en_passant:
                            captured = square_index(ep_nf, r + direction)
                            if (
                                self.squares[captured] is not None
                                and self.squares[captured][0] == self.opponent(color)
                            ):
                                moves.append((idx, ep_to, True, True))
            elif kind == "N":
                for df, dr in KNIGHT_OFFSETS:
                    nf, nr = f + df, r + dr
                    if 0 <= nf <= 7 and 0 <= nr <= 7:
                        to = square_index(nf, nr)
                        target = self.squares[to]
                        if target is None or target[0] == self.opponent(color):
                            moves.append((idx, to, False, False))
            elif kind in ("B", "R", "Q"):
                dirs = BISHOP_DIRS if kind == "B" else (ROOK_DIRS if kind == "R" else QUEEN_DIRS)
                for df, dr in dirs:
                    nf, nr = f + df, r + dr
                    while 0 <= nf <= 7 and 0 <= nr <= 7:
                        to = square_index(nf, nr)
                        target = self.squares[to]
                        if target is None:
                            moves.append((idx, to, False, False))
                        else:
                            if target[0] == self.opponent(color):
                                moves.append((idx, to, False, False))
                            break
                        nf += df
                        nr += dr
            elif kind == "K":
                for df, dr in KING_OFFSETS:
                    nf, nr = f + df, r + dr
                    if 0 <= nf <= 7 and 0 <= nr <= 7:
                        to = square_index(nf, nr)
                        target = self.squares[to]
                        if target is None or target[0] == self.opponent(color):
                            moves.append((idx, to, False, False))
                # castling
                for code, (c_color, k_idx, rook_idx, between, attacked) in CASTLING.items():
                    if c_color != color or code not in self.castling or idx != k_idx:
                        continue
                    if any(not self.is_empty(sq) for sq in between):
                        continue
                    rook = self.squares[rook_idx]
                    if rook is None or rook[0] != color or rook[1] != "R":
                        continue
                    moves.append((idx, None, False, True, code))
        return moves

    def legal_moves(self):
        """All legal (from, to, promotion, ep_capture) moves for the side to move."""
        legal = []
        for mv in self._pseudo_legal_moves():
            from_idx, to_idx, promotion, ep_capture = mv[0], mv[1], mv[2], mv[3]
            castle_code = mv[4] if len(mv) > 4 else None
            if castle_code is not None:
                _, _, _, _, attacked = CASTLING[castle_code]
                if self.is_in_check(self.side_to_move):
                    continue
                if any(self.is_attacked(sq, self.opponent(self.side_to_move)) for sq in attacked):
                    continue
                legal.append((from_idx, CASTLING[castle_code][1] + (2 if castle_code in ("K", "k") else -2),
                              False, False))
                continue
            after = self._apply(from_idx, to_idx, "Q" if promotion else "Q", ep_capture)
            if not after.is_in_check(self.side_to_move):
                legal.append((from_idx, to_idx, promotion, ep_capture))
        return legal

    def legal_moves_for_piece(self, idx):
        piece = self.squares[idx]
        if piece is None or piece[0] != self.side_to_move:
            return []
        return [mv for mv in self.legal_moves() if mv[0] == idx]
