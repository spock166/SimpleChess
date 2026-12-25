"""SimpleChess command-line entry point. The optional GUI lives in GUI.py."""
import argparse
import random
import time

from Bots import find_best_alpha_beta_move
from Game import Game
from GameMechanics import (
    Color, DisplayBoard, WriteFEN, STARTING_FEN, QUIET_LIMIT,
    parse_move, parse_square, move_name, color_name,
)
from ELO import update_score

starting_fen = STARTING_FEN
WIDTH, HEIGHT = 1024, 768
HELP = """Enter a2a3 (or a2 a3), or select a2 and then its destination.
Commands: moves [square], undo, fen, history, board, help, menu.
The king must be captured. No check, castling or double pawn moves.
A pawn promotes to a queen. 50 consecutive quiet plies is a draw."""


def ask_int(prompt, minimum, maximum):
    while True:
        try:
            choice = int(input(prompt))
            if minimum <= choice <= maximum:
                return choice
        except ValueError:
            pass
        print(f"Enter a number from {minimum} to {maximum}.")


def ask_color():
    while True:
        choice = input("Play as White, Black or Random [w/b/r, default r]: ").strip().lower()
        if choice in ("", "r", "random"):
            return random.choice([Color.WHITE, Color.BLACK])
        if choice in ("w", "white"):
            return Color.WHITE
        if choice in ("b", "black"):
            return Color.BLACK
        print("Enter w, b or r.")


def show_position(game, hide_board=False):
    if not hide_board:
        DisplayBoard(game.board)
    print(f"{game.status} | Quiet plies: {game.half}/{QUIET_LIMIT}")


def console_play(game, human_color=None, depth=3, hide_board=False):
    print(HELP)
    while True:
        show_position(game, hide_board)
        if game.result is None and human_color is not None and game.player != human_color:
            move, value = find_best_alpha_beta_move(game.board, depth, game.player, game.half)
            print(f"{color_name(game.player)} plays {move_name(move)} (evaluation {value}).")
            game.play(move)
            continue
        while True:
            try:
                prompt = "Game over [undo/menu]: " if game.result is not None else "Move: "
                command = input(prompt).strip().lower()
                if command in ("menu", "quit", "exit", "q"):
                    return game.result
                if command == "help":
                    print(HELP)
                elif command == "fen":
                    print(game.fen)
                elif command == "board":
                    DisplayBoard(game.board)
                elif command == "history":
                    print(" ".join(game.moves) or "No moves yet.")
                elif command == "undo":
                    if game.undo_turn(human_color):
                        break
                    print("No turn to undo yet.")
                elif command == "moves" or command.startswith("moves "):
                    moves = game.legal_moves
                    if command != "moves":
                        source = parse_square(command.split(maxsplit=1)[1])
                        moves = [m for m in moves if tuple(m[:2]) == source]
                    print(" ".join(sorted(map(move_name, moves))) or "No legal moves.")
                elif game.result is not None:
                    print("Undo or return to the menu.")
                else:
                    if len(command) == 2:
                        source = parse_square(command)
                        targets = [m for m in game.legal_moves if tuple(m[:2]) == source]
                        if not targets:
                            raise ValueError("That piece has no legal moves.")
                        print("Targets:", " ".join(move_name(m)[2:] for m in targets))
                        target = input("Target (skip to reselect): ").strip().lower()
                        if target == "skip":
                            continue
                        command += target
                    game.play(parse_move(command))
                    break
            except ValueError as exc:
                print(exc)


def humanVsHuman(game_board, cur_player, half, full):
    game = Game(WriteFEN(game_board, cur_player, half, full))
    result = console_play(game)
    game_board[:] = game.board
    return result


def humanVsComputer(game_board, cur_player, half, full, human_color, disable_board, depth):
    game = Game(WriteFEN(game_board, cur_player, half, full))
    result = console_play(game, human_color, depth, disable_board)
    game_board[:] = game.board
    return result


def automated_game(game, white_depth, black_depth, quiet=False, timing=False):
    times = []
    while game.result is None:
        if not quiet:
            show_position(game)
        depth = white_depth if game.player == Color.WHITE else black_depth
        start = time.perf_counter()
        move, value = find_best_alpha_beta_move(game.board, depth, game.player, game.half)
        times.append(time.perf_counter() - start)
        if not quiet:
            print(f"{color_name(game.player)} plays {move_name(move)} (evaluation {value}).")
        game.play(move)
        if timing:
            print(f"Depth {depth}: {times[-1]:.3f}s | Mean {sum(times)/len(times):.3f}s")
    if not quiet or timing:
        show_position(game, hide_board=quiet)
    return game.result


def computerVsComputer(game_board, cur_player, half, full, white_depth, black_depth, suppress_msg=False):
    game = Game(WriteFEN(game_board, cur_player, half, full))
    result = automated_game(game, white_depth, black_depth, suppress_msg)
    game_board[:] = game.board
    return result


def benchmark(game_board, cur_player, half, full, depth):
    return automated_game(Game(WriteFEN(game_board, cur_player, half, full)), depth, depth,
                          quiet=True, timing=True)


def consoleChess(fen=STARTING_FEN):
    while True:
        print("\nSimpleChess\n1. Human vs. Human\n2. Human vs. Computer\n"
              "3. Human vs. Computer (physical board)\n4. Bot Battle\n"
              "5. Benchmark KurisuBot\n6. ELO Tournament\n7. Exit\n8. Load position (FEN)")
        try:
            selection = ask_int("Choose 1-8: ", 1, 8)
            if selection == 7:
                return
            if selection == 8:
                candidate = input("FEN (blank for starting position): ").strip() or STARTING_FEN
                game = Game(candidate)
                fen = game.fen
                print("Starting position updated.")
            elif selection == 1:
                console_play(Game(fen))
            elif selection in (2, 3):
                color = ask_color()
                depth = ask_int("Bot depth (1-6): ", 1, 6)
                console_play(Game(fen), color, depth, selection == 3)
            elif selection == 4:
                white = ask_int("White depth (1-6): ", 1, 6)
                black = ask_int("Black depth (1-6): ", 1, 6)
                games = ask_int("Number of games (1-1000): ", 1, 1000)
                counts = {c: 0 for c in Color}
                for i in range(games):
                    result = automated_game(Game(fen), white, black, quiet=True)
                    counts[result] += 1
                    print(f"Game {i+1}/{games}: {color_name(result) if result != Color.NONE else 'Draw'}")
                print(f"White {counts[Color.WHITE]} | Black {counts[Color.BLACK]} | Draw {counts[Color.NONE]}")
            elif selection == 5:
                depth = ask_int("Maximum benchmark depth (1-6): ", 1, 6)
                for level in range(1, depth + 1):
                    automated_game(Game(fen), level, level, quiet=True, timing=True)
            elif selection == 6:
                games = ask_int("Number of games (1-1000): ", 1, 1000)
                ratings, levels = [500.0] * 3, [1, 3, 5]
                for i in range(games):
                    w, b = random.sample(range(3), 2)
                    result = automated_game(Game(fen), levels[w], levels[b], quiet=True)
                    score = {Color.WHITE: 1, Color.BLACK: 0, Color.NONE: 0.5}[result]
                    ratings[w], ratings[b] = update_score(ratings[w], ratings[b], score)
                    print(f"Game {i+1}: " + " | ".join(f"Depth {d}: {r:.0f}" for d, r in zip(levels, ratings)))
        except ValueError as exc:
            print(exc)
        except KeyboardInterrupt:
            print("\nReturning to menu.")
        except EOFError:
            return


def main(argv=None):
    parser = argparse.ArgumentParser(description="Play the 6×6 king-capture chess variant.")
    parser.add_argument("--gui", action="store_true", help="Open the graphical game")
    parser.add_argument("--fen", default=STARTING_FEN, help="Set the starting position (four-field FEN)")
    parser.add_argument("--seed", type=int, help="Seed bot move ordering and random color selection")
    args = parser.parse_args(argv)
    try:
        Game(args.fen)
    except ValueError as exc:
        parser.error(str(exc))
    if args.seed is not None:
        random.seed(args.seed)
    if args.gui:
        try:
            from GUI import SimpleChessGUI
        except ImportError:
            parser.error("GUI dependencies missing. Run python -m pip install -r requirements.txt.")
        SimpleChessGUI(args.fen).runApp()
    else:
        consoleChess(args.fen)


if __name__ == "__main__":
    main()
