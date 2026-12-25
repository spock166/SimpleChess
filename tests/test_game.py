import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from Bots import alphaBeta, minMax, find_best_alpha_beta_move, find_best_min_max_move
from Game import Game
from GameMechanics import Color, ReadFEN, WriteFEN, Move, HypotheticalMove, parse_move, parse_square, STARTING_FEN
from SimpleChess import console_play, main, automated_game


class GameTests(unittest.TestCase):
    def test_fen_round_trip(self):
        for fen in (STARTING_FEN, "5k/6/6/6/R5/K5 b 49 22", "6/6/6/6/6/K5 b 0 2"):
            self.assertEqual(WriteFEN(*ReadFEN(fen)), fen)

    def test_bad_fen(self):
        for fen in ("wrong", "5k/6/6/6/6/7 w 0 1", "5k/6/6/6/6/5K x 0 1",
                    "5k/6/6/6/6/5K w -1 1", "5k/6/6/6/6/5K w 0 0",
                    "5k/6/6/6/6/4KK w 0 1", "5k/6/6/6/6/4NK w 0 1",
                    "6/6/6/6/6/6 w 0 1"):
            with self.subTest(fen=fen), self.assertRaises(ValueError):
                ReadFEN(fen)

    def test_move_parser(self):
        for move in ("a2a3", "A2-A3", "a2 a3"):
            self.assertEqual(parse_move(move), (1, 0, 2, 0))
        for square in ("a0", "g2", "a7", "", "a22", "1a"):
            with self.subTest(square=square), self.assertRaises(ValueError):
                parse_square(square)

    def test_wrong_side_and_illegal_move_do_not_change_state(self):
        game = Game()
        for move in ("a5a4", "a2a4", "a2a2", "a1a2"):
            with self.assertRaises(ValueError):
                game.play(parse_move(move))
        self.assertEqual(game.fen, STARTING_FEN)
        self.assertFalse(game.history)

    def test_undo_and_turn_counters(self):
        game = Game()
        game.play(parse_move("a2a3"))
        game.play(parse_move("f5f4"))
        self.assertEqual((game.player, game.half, game.full), (Color.WHITE, 0, 2))
        self.assertTrue(game.undo_turn(Color.WHITE))
        self.assertEqual(game.fen, STARTING_FEN)
        self.assertFalse(game.moves)

    def test_promotion_and_reset(self):
        game = Game("5k/P5/6/6/6/5K w 49 1")
        game.play(parse_move("a5a6"))
        self.assertEqual(str(game.board[5][0]), "Q")
        self.assertEqual(game.half, 0)
        self.assertIsNone(game.result)

    def test_capture_and_undo(self):
        fen = "5k/6/6/6/6/K4R w 49 1"
        game = Game(fen)
        board, _, _, _ = ReadFEN(fen)
        move = parse_move("f1f6")
        child, ended = HypotheticalMove(*move, board)
        self.assertTrue(ended)
        game.play(move)
        self.assertEqual(WriteFEN(child, game.player, game.half, game.full), game.fen)
        self.assertEqual(game.result, Color.WHITE)
        self.assertEqual(Game(game.fen).result, Color.WHITE)
        self.assertEqual(str(game.board[5][5]), "R")
        self.assertTrue(game.undo())
        self.assertEqual(game.fen, fen)
        self.assertIsNone(game.result)

    def test_draw_on_exactly_fiftieth_quiet_ply(self):
        game = Game("5k/6/6/6/6/K5 w 49 1")
        game.play(parse_move("a1b1"))
        self.assertEqual((game.half, game.result), (50, Color.NONE))
        with self.assertRaises(ValueError):
            game.play(parse_move("f6e6"))
        self.assertEqual(game.legal_moves, [])

    def test_no_move_draw(self):
        game = Game("KP4/PP4/6/6/6/5k w 0 1")
        self.assertEqual(game.result, Color.NONE)
        self.assertEqual(game.reason, "no legal moves")
        self.assertEqual(automated_game(game, 1, 1, quiet=True), Color.NONE)
        self.assertEqual(find_best_alpha_beta_move(game.board, 1, game.player), (None, 0))

    def test_search_clock_and_capture_precedence(self):
        for search in (alphaBeta, minMax):
            game = Game("5k/6/6/6/6/K4R w 49 1")
            self.assertEqual(search(game.board, 1, True, game.player, game.player, False, half=49), 5000)
            game = Game("5k/6/6/6/6/K5 w 49 1")
            self.assertEqual(search(game.board, 1, True, game.player, game.player, False, half=49), 0)

    def test_search_algorithms_agree(self):
        for fen in ("r4k/6/6/6/R5/5K b 0 1", "5k/6/6/6/6/K4R w 48 1",
                    "5k/P5/6/6/6/5K w 49 1", STARTING_FEN):
            game = Game(fen)
            for depth in (0, 1, 2):
                with self.subTest(fen=fen, depth=depth):
                    a, av = find_best_alpha_beta_move(game.board, depth, game.player, game.half)
                    b, bv = find_best_min_max_move(game.board, depth, game.player, game.half)
                    self.assertEqual(av, bv)
                    self.assertIn(a, game.legal_moves)
                    self.assertIn(b, game.legal_moves)
                    self.assertEqual(game.fen, fen)

    def test_console_invalid_input_and_undo(self):
        game = Game()
        output = StringIO()
        with patch("builtins.input", side_effect=["g2", "a2a4", "a2", "a3", "history", "undo", "fen", "menu"]), redirect_stdout(output):
            console_play(game)
        self.assertIn("Illegal move", output.getvalue())
        self.assertIn("a2a3", output.getvalue())
        self.assertIn(STARTING_FEN, output.getvalue())
        self.assertEqual(game.fen, STARTING_FEN)

    def test_bad_menu_selection_and_eof(self):
        with patch("builtins.input", side_effect=["foo", "9", EOFError]), redirect_stdout(StringIO()) as out:
            main([])
        self.assertIn("Enter a number", out.getvalue())


if __name__ == "__main__":
    unittest.main()
