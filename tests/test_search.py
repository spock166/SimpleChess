import unittest

from Bots import alphaBeta, minMax
from GameMechanics import Color, ReadFEN


def board_snapshot(board):
    return tuple(tuple(str(piece) for piece in row) for row in board)


class SearchTests(unittest.TestCase):
    def test_search_follows_capture_and_reply(self):
        # Black can take the undefended rook on a2. Other moves let White
        # take the black rook on a6, so the capture is the best response.
        for search in (alphaBeta, minMax):
            for maximizing, bot, expected in (
                (True, Color.BLACK, 5),
                (False, Color.WHITE, -5),
            ):
                with self.subTest(search=search.__name__, maximizing=maximizing):
                    board, player, _, _ = ReadFEN("r4k/6/6/6/R5/5K b 0 1")
                    before = board_snapshot(board)
                    self.assertEqual(
                        search(board, 2, maximizing, player, bot, False), expected
                    )
                    self.assertEqual(board_snapshot(board), before)

    def test_search_scores_king_capture_on_child_board(self):
        for search in (alphaBeta, minMax):
            for maximizing, bot, expected in (
                (True, Color.BLACK, 5000),
                (False, Color.WHITE, -5000),
            ):
                with self.subTest(search=search.__name__, maximizing=maximizing):
                    board, player, _, _ = ReadFEN("r4k/6/6/6/6/K5 b 0 1")
                    self.assertEqual(
                        search(board, 1, maximizing, player, bot, False), expected
                    )


if __name__ == "__main__":
    unittest.main()
