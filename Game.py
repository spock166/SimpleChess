"""Shared game state for interactive, automated and GUI play."""
from GameMechanics import (
    Color, Names, ReadFEN, WriteFEN, Move, validMoves, isValidMove, has_legal_move,
    other_color, color_name, move_name, STARTING_FEN, QUIET_LIMIT,
)


class Game:
    def __init__(self, fen=STARTING_FEN):
        self.board, self.player, self.half, self.full = ReadFEN(fen)
        self.revision = 0
        self.history = []
        self.moves = []
        self.result = None
        self.reason = ""
        self._update_result()

    @property
    def fen(self):
        return WriteFEN(self.board, self.player, self.half, self.full)

    @property
    def status(self):
        if self.result == Color.NONE:
            return f"Draw ({self.reason})"
        if self.result is not None:
            return f"{color_name(self.result)} wins ({self.reason})"
        return f"Move {self.full} · {color_name(self.player)} to move"

    @property
    def legal_moves(self):
        return validMoves(self.board, self.player, shuffle=False) if self.result is None else []

    def _update_result(self):
        kings = {p.piece_color for row in self.board for p in row if p.piece_name == Names.KING}
        self.result, self.reason = None, ""
        if Color.WHITE not in kings:
            self.result, self.reason = Color.BLACK, "king captured"
        elif Color.BLACK not in kings:
            self.result, self.reason = Color.WHITE, "king captured"
        elif self.half >= QUIET_LIMIT:
            self.result, self.reason = Color.NONE, "50 quiet plies"
        elif not has_legal_move(self.board, self.player):
            self.result, self.reason = Color.NONE, "no legal moves"

    def play(self, move):
        move = tuple(move)
        if self.result is not None:
            raise ValueError("Game is over. Undo or start a new game.")
        if len(move) != 4 or not isValidMove(*move, self.board):
            raise ValueError("Illegal move.")
        if self.board[move[0]][move[1]].piece_color != self.player:
            raise ValueError("Select one of your own pieces.")
        self.history.append(self.fen)
        self.revision += 1
        resets, _ = Move(*move, self.board)
        self.moves.append(move_name(move))
        self.half = 0 if resets else self.half + 1
        if self.player == Color.BLACK:
            self.full += 1
        self.player = other_color(self.player)
        self._update_result()

    def undo(self, plies=1):
        if plies <= 0 or not self.history:
            return False
        plies = min(plies, len(self.history))
        self.revision += 1
        fen = self.history[-plies]
        del self.history[-plies:]
        del self.moves[-plies:]
        self.board, self.player, self.half, self.full = ReadFEN(fen)
        self._update_result()
        return True

    def undo_turn(self, human_color=None):
        if human_color is None:
            return self.undo()
        plies = next((n for n, fen in enumerate(reversed(self.history), 1)
                      if ReadFEN(fen)[1] == human_color), 0)
        return bool(plies and self.undo(plies))
