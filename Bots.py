import random

from GameMechanics import *


def randomMove(board, bot_color):
    moves = validMoves(board, bot_color)
    if not moves:
        raise ValueError("No legal moves.")
    move = random.choice(moves)
    print(f"{color_name(bot_color)} plays {move_name(move)}.")
    return Move(*move, board)


def simpleBoardValue(board, player_color):
    opponent_color = Color.BLACK if player_color == Color.WHITE else Color.WHITE
    value = 0
    my_king = False
    opp_king = False
    for r in range(len(board)):
        for c in range(len(board[r])):
            if board[r][c] == EmptySquare:
                pass
            multiplier = 0
            if board[r][c].piece_color == player_color:
                multiplier = 1
            elif board[r][c].piece_color == opponent_color:
                multiplier = -1
            value += multiplier * board[r][c].piece_value

            if board[r][c].piece_color == player_color and board[r][c].piece_name == Names.KING:
                my_king = True
            elif board[r][c].piece_color == opponent_color and board[r][c].piece_name == Names.KING:
                opp_king = True

    if not my_king:
        return -5000

    if not opp_king:
        return 5000

    # value += 0.1 * (len(validMoves(board, player_color)) - len(validMoves(board, opponent_color)))

    return value


def boardValue(board, player_color):
    default_square_values = [[0.25, 0.25, 0.25, 0.25, 0.25, 0.25],
                             [0.25, 0.40, 0.40, 0.40, 0.40, 0.25],
                             [0.25, 0.40, 1.00, 1.00, 0.40, 0.25],
                             [0.25, 0.40, 1.00, 1.00, 0.40, 0.25],
                             [0.25, 0.40, 1.40, 0.40, 0.40, 0.25],
                             [0.25, 0.25, 0.25, 0.25, 0.25, 0.25]]

    bishop_square_values =  [[1.00, 0.25, 0.25, 0.25, 0.25, 1.00],
                             [0.25, 1.00, 0.40, 0.40, 1.00, 0.25],
                             [0.25, 0.40, 1.00, 1.00, 0.40, 0.25],
                             [0.25, 0.40, 1.00, 1.00, 0.40, 0.25],
                             [0.25, 1.00, 1.40, 0.40, 1.00, 0.25],
                             [1.00, 0.25, 0.25, 0.25, 0.25, 1.00]]

    opponent_color = Color.BLACK if player_color == Color.WHITE else Color.WHITE
    my_king = False
    opp_king = False
    value = 0
    for r in range(len(board)):
        for c in range(len(board[r])):
            if board[r][c] == EmptySquare:
                pass

            sqr_values = default_square_values

            if board[r][c].piece_name == Names.BISHOP:
                sqr_values = bishop_square_values

            multiplier = 0
            if board[r][c].piece_color == player_color:
                multiplier = 1
            elif board[r][c].piece_color == opponent_color:
                multiplier = -1
            value += multiplier * board[r][c].piece_value * sqr_values[r][c]

            if board[r][c].piece_color == player_color and board[r][c].piece_name == Names.KING:
                my_king = True
            elif board[r][c].piece_color == opponent_color and board[r][c].piece_name == Names.KING:
                opp_king = True
    if not my_king:
        return -5000

    if not opp_king:
        return 5000


    for move in validMoves(board, player_color):
        if board[move[2]][move[3]].piece_color == opponent_color:
            value -= 0.2 * (board[move[0]][move[1]].piece_value - board[move[2]][move[3]].piece_value)

    for move in validMoves(board, opponent_color):
        if board[move[2]][move[3]].piece_color == player_color:
            value += 0.2 * (board[move[0]][move[1]].piece_value - board[move[2]][move[3]].piece_value)

    value += 0.1 * (len(validMoves(board, player_color)) - len(validMoves(board, opponent_color)))

    return value


def _next_half(board, move, half):
    r, c, dr, dc = move
    if board[r][c].piece_name == Names.PAWN or board[dr][dc].piece_name != Names.EMPTY:
        return 0
    return half + 1


def _search(board, depth, maximizing, player, bot, game_over, half, alpha, beta, prune):
    if game_over:
        return simpleBoardValue(board, bot)
    if half >= QUIET_LIMIT:
        return 0
    if depth <= 0:
        return simpleBoardValue(board, bot) if has_legal_move(board, player) else 0
    moves = validMoves(board, player)
    if not moves:
        return 0
    # Search captures first, keeping random tie ordering within each group.
    if prune:
        moves.sort(key=lambda m: board[m[2]][m[3]].piece_value, reverse=True)
    best = float("-inf") if maximizing else float("inf")
    opponent = other_color(player)
    for move in moves:
        child, ended = HypotheticalMove(*move, board)
        value = _search(child, depth - 1, not maximizing, opponent, bot,
                        ended, _next_half(board, move, half), alpha, beta, prune)
        if maximizing:
            best = max(best, value)
            alpha = max(alpha, best)
        else:
            best = min(best, value)
            beta = min(beta, best)
        if prune and beta <= alpha:
            break
    return best


def minMax(board, depth, maximizing_player, player_color, bot_color, game_over, half=0):
    return _search(board, depth, maximizing_player, player_color, bot_color,
                   game_over, half, float("-inf"), float("inf"), False)


def alphaBeta(board, depth, maximizing_player, player_color, bot_color, game_over,
              alpha=float("-inf"), beta=float("inf"), half=0):
    return _search(board, depth, maximizing_player, player_color, bot_color,
                   game_over, half, alpha, beta, True)


def _find_best(board, max_depth, bot_color, half, prune):
    if max_depth < 0:
        raise ValueError("Depth cannot be negative.")
    possible_moves = validMoves(board, bot_color)
    if not possible_moves or half >= QUIET_LIMIT:
        return None, 0
    if prune:
        possible_moves.sort(key=lambda m: board[m[2]][m[3]].piece_value, reverse=True)
    best_move, best_eval = None, float("-inf")
    for move in possible_moves:
        child, ended = HypotheticalMove(*move, board)
        value = _search(child, max_depth, False, other_color(bot_color), bot_color,
                        ended, _next_half(board, move, half),
                        best_eval if prune else float("-inf"), float("inf"), prune)
        if value > best_eval:
            best_eval, best_move = value, move
    return best_move, best_eval


def find_best_min_max_move(board, max_depth, bot_color, half=0):
    return _find_best(board, max_depth, bot_color, half, False)


def find_best_alpha_beta_move(board, max_depth, bot_color, half=0):
    return _find_best(board, max_depth, bot_color, half, True)


def _bot_move(board, bot_color, depth, suppress_messages, half, find):
    move, value = find(board, depth, bot_color, half)
    if move is None:
        raise ValueError("No legal moves or the game is drawn.")
    if not suppress_messages:
        print(f"{color_name(bot_color)} plays {move_name(move)} (evaluation {value}).")
    return Move(*move, board)


def minMaxMove(board, bot_color, depth, suppress_messages=False, half=0):
    return _bot_move(board, bot_color, depth, suppress_messages, half, find_best_min_max_move)


def alphaBetaMove(board, bot_color, depth, suppress_messages=False, half=0):
    return _bot_move(board, bot_color, depth, suppress_messages, half, find_best_alpha_beta_move)
