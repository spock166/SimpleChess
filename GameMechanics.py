import random

from Pieces import *

# Define Piece Prototypes
EmptySquare = Piece()
BlackPawn = Piece(piece_name=Names.PAWN, piece_color=Color.BLACK,piece_value=1)
WhitePawn = Piece(piece_name=Names.PAWN, piece_color=Color.WHITE,piece_value=1)

BlackBishop = Piece(piece_name=Names.BISHOP, piece_color=Color.BLACK,piece_value=3)
WhiteBishop = Piece(piece_name=Names.BISHOP, piece_color=Color.WHITE,piece_value=3)

BlackRook = Piece(piece_name=Names.ROOK, piece_color=Color.BLACK,piece_value=5)
WhiteRook = Piece(piece_name=Names.ROOK, piece_color=Color.WHITE,piece_value=5)

BlackKing = Piece(piece_name=Names.KING, piece_color=Color.BLACK,piece_value=200)
WhiteKing = Piece(piece_name=Names.KING, piece_color=Color.WHITE,piece_value=200)

BlackQueen = Piece(piece_name=Names.QUEEN, piece_color=Color.BLACK,piece_value=8)
WhiteQueen = Piece(piece_name=Names.QUEEN, piece_color=Color.WHITE,piece_value=8)


PIECES = {str(piece): piece for piece in (
    WhitePawn, WhiteBishop, WhiteRook, WhiteKing, WhiteQueen,
    BlackPawn, BlackBishop, BlackRook, BlackKing, BlackQueen,
)}
STARTING_FEN = "rbqkbr/pppppp/6/6/PPPPPP/RBQKBR w 0 1"
QUIET_LIMIT = 50


def ReadFEN(FEN_string: str):
    """Read the four-field SimpleChess FEN, validating its dimensions and clocks."""
    fields = FEN_string.split()
    if len(fields) != 4:
        raise ValueError("Expected four FEN fields: board, turn, quiet plies, fullmove.")
    positions, turn, half, full = fields
    rows = positions.split("/")
    if len(rows) != 6:
        raise ValueError("FEN must contain six ranks.")
    board = []
    for rank in reversed(rows):
        row = []
        for char in rank:
            if char in "123456":
                row.extend([EmptySquare] * int(char))
            elif char in PIECES:
                row.append(PIECES[char])
            else:
                raise ValueError(f"Invalid FEN piece or empty-square count: {char!r}")
        if len(row) != 6:
            raise ValueError("Each FEN rank must contain six squares.")
        board.append(row)
    if turn not in ("w", "b"):
        raise ValueError("Side to move must be w or b.")
    if not half.isascii() or not full.isascii() or not half.isdecimal() or not full.isdecimal():
        raise ValueError("Clocks must be non-negative integers.")
    half, full = int(half), int(full)
    if full < 1:
        raise ValueError("Fullmove must be at least 1.")
    # A captured king can be absent in an exported final position.
    kings = [str(piece) for row in board for piece in row]
    if kings.count("K") > 1 or kings.count("k") > 1 or not ("K" in kings or "k" in kings):
        raise ValueError("FEN must have at most one king of each color and at least one king.")
    return board, Color.WHITE if turn == "w" else Color.BLACK, half, full


def WriteFEN(board, player, half, full):
    ranks = []
    for row in reversed(board):
        rank = ""
        empty = 0
        for piece in row:
            if piece.piece_name == Names.EMPTY:
                empty += 1
            else:
                if empty:
                    rank += str(empty)
                    empty = 0
                rank += str(piece)
        if empty:
            rank += str(empty)
        ranks.append(rank)
    return f"{'/'.join(ranks)} {'w' if player == Color.WHITE else 'b'} {half} {full}"


def parse_square(square):
    square = square.strip().lower()
    if len(square) != 2 or square[0] not in "abcdef" or square[1] not in "123456":
        raise ValueError("Enter a square from a1 to f6.")
    return int(square[1]) - 1, "abcdef".index(square[0])


def square_name(row, col):
    return f"{'abcdef'[col]}{row + 1}"


def parse_move(text):
    text = text.strip().lower().replace("-", "").replace(" ", "")
    if len(text) != 4:
        raise ValueError("Enter a move like a2a3 or a2-a3.")
    return (*parse_square(text[:2]), *parse_square(text[2:]))


def move_name(move):
    return square_name(*move[:2]) + square_name(*move[2:])


def other_color(color):
    return Color.BLACK if color == Color.WHITE else Color.WHITE


def color_name(color):
    return color.name.title()


# Function to display the board and its pieces
def DisplayBoard(board):
    print("  _____________")
    for r in range(len(board) - 1, -1, -1):
        row = str(r + 1) + " |"
        for c in board[r]:
            row += str(c) + "|"
        print(row)
    print("   a b c d e f")


def isValidPawnMove(piece_row, piece_col, dest_row, dest_col, board):
    selected_piece = board[piece_row][piece_col]
    piece_color = selected_piece.piece_color

    # Unlike in normal chess pawns always move one square at a time.
    # Double moving the first move doesn't work as well on a 6x6 board.
    # A double move variant could be fun to try in the future.

    if piece_color == Color.WHITE:
        forward = 1
    elif piece_color == Color.BLACK:
        forward = -1

    # If the square in front of the pawn is free it may move forward.
    # Otherwise, check if we can attack diagonally.
    if piece_col == dest_col and piece_row + forward == dest_row and board[dest_row][dest_col].piece_color == Color.NONE:
        return True
    elif abs(piece_col - dest_col) == 1 and piece_row + forward == dest_row:
        if piece_color == Color.WHITE and board[dest_row][dest_col].piece_color == Color.BLACK:
            return True
        elif piece_color == Color.BLACK and board[dest_row][dest_col].piece_color == Color.WHITE:
            return True
        return False

    return False


def isValidBishopMove(piece_row, piece_col, dest_row, dest_col, board):
    selected_piece = board[piece_row][piece_col]
    piece_color = selected_piece.piece_color

    # First check if move is diagonal.
    if abs(piece_col - dest_col) != abs(piece_row - dest_row) or (piece_col == dest_col and piece_row == dest_row):
        return False

    # Move right?
    if 0 < dest_col - piece_col:
        col_adj = 1
    else:
        col_adj = -1

    # Move up?
    if 0 < dest_row - piece_row:
        row_adj = 1
    else:
        row_adj = -1

    # Check to see if there's a piece blocking the path.
    for i in range(1, abs(piece_col - dest_col) + 1):
        # We don't mind if the final square contains an enemy.
        if i == abs(piece_col - dest_col):
            if board[piece_row + (i * row_adj)][piece_col + (i * col_adj)].piece_color == piece_color:
                return False
        else:
            if board[piece_row + (i * row_adj)][piece_col + (i * col_adj)].piece_color != Color.NONE:
                # We've run into a piece along our path.  This is a problem.
                return False
    return True


def isValidRookMove(piece_row, piece_col, dest_row, dest_col, board):
    selected_piece = board[piece_row][piece_col]
    piece_color = selected_piece.piece_color

    # Which direction are we moving?
    if piece_col - dest_col == 0 and piece_row - dest_row == 0:
        # We need to move to a new square
        return False
    elif piece_col - dest_col == 0:
        # We're moving along a file
        if 0 < dest_row - piece_row:
            row_adj = 1
        else:
            row_adj = -1

        for i in range(1, abs(piece_row - dest_row) + 1):
            if i == abs(piece_row - dest_row):
                if board[piece_row + (i * row_adj)][piece_col].piece_color == piece_color:
                    return False
            else:
                if board[piece_row + (i * row_adj)][piece_col].piece_color != Color.NONE:
                    return False
        return True
    elif piece_row - dest_row == 0:
        # We're moving along a rank.
        if 0 < dest_col - piece_col:
            col_adj = 1
        else:
            col_adj = -1

        for i in range(1, abs(piece_col - dest_col) + 1):
            if i == abs(piece_col - dest_col):
                if board[piece_row][piece_col + (i * col_adj)].piece_color == piece_color:
                    return False
            else:
                if board[piece_row][piece_col + (i * col_adj)].piece_color != Color.NONE:
                    return False
        return True
    else:
        # The rook is not going along a rank or file.  This is not good, not fine.
        return False


def isValidKingMove(piece_row, piece_col, dest_row, dest_col, board):
    # Moving left/right or up/down
    if (piece_row == dest_row and abs(piece_col - dest_col) == 1) or (piece_col == dest_col and abs(piece_row - dest_row) == 1):
        return isValidRookMove(piece_row, piece_col, dest_row, dest_col, board)
    elif abs(piece_col - dest_col) == 1 and abs(piece_row - dest_row) == 1:
        return isValidBishopMove(piece_row, piece_col, dest_row, dest_col, board)
    else:
        return False


def isValidMove(piece_row, piece_col, dest_row, dest_col, board):
    """
    Checks if it is possible for the piece at rp,cp to move to rd,cd.
    :param piece_row:
    :param piece_col:
    :param dest_row:
    :param dest_col:
    :param board:
    :return: Returns True if move is valid, False otherwise.
    """

    # We can't move off the board
    if piece_col < 0 or piece_col > 5 or dest_row < 0 or dest_row > 5 or piece_row < 0 or piece_row > 5 or dest_col < 0 or dest_col > 5:
        return False

    selected_piece = board[piece_row][piece_col]

    # Depending on what the piece is, see if it can move
    if selected_piece.piece_name == Names.PAWN:
        return isValidPawnMove(piece_row, piece_col, dest_row, dest_col, board)

    if selected_piece.piece_name == Names.BISHOP:
        return isValidBishopMove(piece_row, piece_col, dest_row, dest_col, board)

    if selected_piece.piece_name == Names.ROOK:
        return isValidRookMove(piece_row, piece_col, dest_row, dest_col, board)

    if selected_piece.piece_name == Names.QUEEN:
        return isValidBishopMove(piece_row, piece_col, dest_row, dest_col, board) or isValidRookMove(piece_row, piece_col, dest_row, dest_col, board)

    if selected_piece.piece_name == Names.KING:
        return isValidKingMove(piece_row, piece_col, dest_row, dest_col, board)

    return False


def iter_moves(board, player_color):
    """Yield legal moves in stable board order, without consuming random state."""
    for piece_row in range(6):
        for piece_col in range(6):
            if board[piece_row][piece_col].piece_color == player_color:
                for dest_row in range(6):
                    for dest_col in range(6):
                        if isValidMove(piece_row, piece_col, dest_row, dest_col, board):
                            yield [piece_row, piece_col, dest_row, dest_col]


def has_legal_move(board, player_color):
    return next(iter_moves(board, player_color), None) is not None


def validMoves(board, player_color, shuffle=True):
    moves = list(iter_moves(board, player_color))
    if shuffle:
        random.shuffle(moves)
    return moves


def Move(piece_row, piece_col, dest_row, dest_col, board):
    """
    Moves piece located at rp,cp to rd,cd.  Use isValidMove to ensure move is legal
    :param piece_row:
    :param piece_col:
    :param dest_row:
    :param dest_col:
    :param board:
    :return: Returns True if there was a pawn move or a capture.
    """

    # We want to keep track of pawn moves, captures, and if the game is over.
    # The former is used to determine draws, the latter to determine wins/losses.
    pawn_or_capture = False
    game_over = False

    selected_piece = board[piece_row][piece_col]
    target_piece = board[dest_row][dest_col]

    # If we're capturing a king, then the game is over.
    if target_piece.piece_name == Names.KING:
        game_over = True

    # Check if a pawn move or capture has been done.  Necessary for 50 move rule.
    if selected_piece.piece_name == Names.PAWN or (
            selected_piece.piece_color == Color.BLACK and target_piece.piece_color == Color.WHITE) or (
            selected_piece.piece_color == Color.WHITE and target_piece.piece_color == Color.BLACK):
        pawn_or_capture = True

    # Update board
    board[dest_row][dest_col] = selected_piece
    board[piece_row][piece_col] = EmptySquare

    # Promote pawns if necessary.
    if selected_piece.piece_name == Names.PAWN:
        if selected_piece.piece_color == Color.WHITE and dest_row == 5:
            board[dest_row][dest_col] = WhiteQueen
        elif selected_piece.piece_color == Color.BLACK and dest_row == 0:
            board[dest_row][dest_col] = BlackQueen

    return pawn_or_capture, game_over


def make_move(current_board, player):
    """Legacy two-prompt API with safe input and useful errors."""
    while True:
        try:
            first = input(f"Select a {color_name(player)} piece: ")
            if len(first.strip().replace("-", "").replace(" ", "")) == 4:
                move = parse_move(first)
            else:
                source = parse_square(first)
                if current_board[source[0]][source[1]].piece_color != player:
                    raise ValueError("Select one of your own pieces.")
                target = input("Target square (skip to reselect): ")
                if target.strip().lower() == "skip":
                    continue
                move = (*source, *parse_square(target))
            if current_board[move[0]][move[1]].piece_color != player or not isValidMove(*move, current_board):
                raise ValueError("Illegal move.")
            return Move(*move, current_board)
        except ValueError as exc:
            print(exc)


def HypotheticalMove(piece_row, piece_col, dest_row, dest_col, board):
    """Return an independent board after a move; piece prototypes are never mutated."""
    new_board = [row[:] for row in board]
    _, game_over = Move(piece_row, piece_col, dest_row, dest_col, new_board)
    return new_board, game_over
