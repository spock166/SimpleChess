"""Optional pygame desktop interface."""
from pathlib import Path
from queue import SimpleQueue, Empty
from threading import Thread
import random

import pygame
import pygame_gui

from Bots import find_best_alpha_beta_move
from Game import Game
from GameMechanics import Color, Names, STARTING_FEN, QUIET_LIMIT, parse_square, color_name

WIDTH, HEIGHT = 1024, 768
CELL, LEFT, TOP = 112, 40, 40
BOARD_SIZE = 6 * CELL
ASSETS = Path(__file__).resolve().parent


class SimpleChessGUI:
    def __init__(self, fen=STARTING_FEN):
        pygame.init()
        pygame.display.set_caption("SimpleChess")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.manager = pygame_gui.UIManager((WIDTH, HEIGHT), str(ASSETS / "theme.json"))
        self.font = pygame.font.SysFont("sans", 18)
        self.large = pygame.font.SysFont("sans", 30, bold=True)
        self.small = pygame.font.SysFont("sans", 15)
        self.images = {}
        for color in ("white", "black"):
            for piece in "kqbrp":
                path = ASSETS / "images" / f"{color}-{piece}.png"
                image = pygame.image.load(str(path)).convert_alpha()
                image = pygame.transform.smoothscale(image, (CELL - 12, CELL - 12))
                self.images[(color, piece)] = image
        self.fen = fen
        self.game = Game(fen)
        self.depth = 3
        self.side = "Random"
        self.human_color = None
        self.flipped = False
        self.selected = None
        self.buttons = {}
        self.page = ""
        self.message = ""
        self.worker = None
        self.responses = SimpleQueue()
        self.show_menu()

    def button(self, name, label, x, y, w=244, h=42):
        element = pygame_gui.elements.UIButton(
            pygame.Rect(x, y, w, h), label, self.manager
        )
        self.buttons[name] = element
        return element

    def clear(self, page):
        self.manager.clear_and_reset()
        self.buttons.clear()
        self.page = page

    def show_menu(self):
        self.clear("menu")
        self.button("pvp", "Human vs. Human", 390, 276)
        self.button("pvb", "Human vs. Bot", 390, 330)
        self.button("exit", "Exit", 390, 384)

    def show_settings(self):
        self.clear("settings")
        self.button("side", f"Play as: {self.side}", 390, 262)
        self.button("depth_down", "−", 390, 328, 50)
        self.button("depth_up", "+", 584, 328, 50)
        self.button("start", "Start game", 390, 414)
        self.button("back", "Back", 390, 468)

    def start(self, against_bot):
        self.human_color = None
        if against_bot:
            self.human_color = (random.choice([Color.WHITE, Color.BLACK]) if self.side == "Random"
                                else Color.WHITE if self.side == "White" else Color.BLACK)
        self.flipped = self.human_color == Color.BLACK
        self.restart()
        self.clear("game")
        self.button("undo", "Undo", 752, 492)
        self.button("flip", "Flip board", 752, 546)
        self.button("restart", "Restart game", 752, 600)
        self.button("back", "Main menu", 752, 654)

    def restart(self):
        self.game = Game(self.fen)
        self.selected = None
        self.message = ""

    def undo(self):
        if self.game.undo_turn(self.human_color):
            self.selected = None
            self.message = ""

    def handle_button(self, element):
        name = next((key for key, value in self.buttons.items() if value == element), None)
        if name == "exit":
            return False
        if name == "pvp":
            self.start(False)
        elif name == "pvb":
            self.show_settings()
        elif name == "side":
            sides = ("Random", "White", "Black")
            self.side = sides[(sides.index(self.side) + 1) % len(sides)]
            element.set_text(f"Play as: {self.side}")
        elif name == "depth_down":
            self.depth = max(1, self.depth - 1)
        elif name == "depth_up":
            self.depth = min(5, self.depth + 1)
        elif name == "start":
            self.start(True)
        elif name == "back":
            self.show_menu()
        elif name == "undo":
            self.undo()
        elif name == "flip":
            self.flipped = not self.flipped
        elif name == "restart":
            self.restart()
        return True

    def to_screen(self, r, c):
        row, col = (r, 5 - c) if self.flipped else (5 - r, c)
        return pygame.Rect(LEFT + col * CELL, TOP + row * CELL, CELL, CELL)

    def from_screen(self, pos):
        x, y = pos
        if not (LEFT <= x < LEFT + BOARD_SIZE and TOP <= y < TOP + BOARD_SIZE):
            return None
        row, col = (y - TOP) // CELL, (x - LEFT) // CELL
        return (row, 5 - col) if self.flipped else (5 - row, col)

    def board_click(self, pos):
        if self.game.result is not None or (self.human_color is not None and self.game.player != self.human_color):
            return
        square = self.from_screen(pos)
        if square is None:
            return
        r, c = square
        if self.game.board[r][c].piece_color == self.game.player:
            self.selected = None if self.selected == square else square
            self.message = ""
        elif self.selected is not None:
            try:
                self.game.play((*self.selected, r, c))
                self.selected = None
                self.message = ""
            except ValueError:
                self.message = "Illegal move. Choose a marked square."

    def update_bot(self):
        # A worker owns a separate snapshot. Ignore results from old positions after undo/restart.
        try:
            game, revision, move, error = self.responses.get_nowait()
        except Empty:
            pass
        else:
            self.worker = None
            if self.page == "game" and game is self.game and revision == game.revision:
                if error:
                    self.message = f"Bot error: {error}"
                    return
                if move is not None and game.result is None and game.player != self.human_color:
                    game.play(move)
        if (self.page != "game" or self.human_color is None or self.game.result is not None
                or self.game.player == self.human_color or self.worker is not None
                or self.message.startswith("Bot error:")):
            return
        game = self.game
        revision = game.revision
        snapshot = Game(game.fen)
        depth = self.depth

        def search():
            try:
                move, _ = find_best_alpha_beta_move(snapshot.board, depth, snapshot.player, snapshot.half)
                self.responses.put((game, revision, move, None))
            except Exception as exc:
                self.responses.put((game, revision, None, str(exc)))

        self.worker = Thread(target=search, daemon=True)
        self.worker.start()

    def text(self, text, x, y, font=None, color="#e8efe9"):
        self.screen.blit((font or self.font).render(text, True, color), (x, y))

    def draw_board(self):
        last = []
        if self.game.moves:
            move = self.game.moves[-1]
            last = [parse_square(move[:2]), parse_square(move[2:])]
        targets = {tuple(m[2:]) for m in self.game.legal_moves if tuple(m[:2]) == self.selected} if self.selected else set()
        for r in range(6):
            for c in range(6):
                rect = self.to_screen(r, c)
                square = (r, c)
                fill = "#e7e4d5" if (r + c) % 2 else "#829e8d"
                if square in last:
                    fill = "#d8bf78" if (r + c) % 2 else "#baa25d"
                pygame.draw.rect(self.screen, fill, rect)
                if square == self.selected:
                    pygame.draw.rect(self.screen, "#f0be53", rect, 5)
                piece = self.game.board[r][c]
                if piece.piece_name != Names.EMPTY:
                    self.screen.blit(self.images[(piece.piece_color.name.lower(), piece.piece_char)], (rect.x + 6, rect.y + 6))
                if square in targets:
                    if piece.piece_name == Names.EMPTY:
                        pygame.draw.circle(self.screen, "#335449", rect.center, 10)
                    else:
                        pygame.draw.rect(self.screen, "#335449", rect.inflate(-8, -8), 4)
        for i in range(6):
            rect = self.to_screen(i, 5 if self.flipped else 0)
            self.text(str(i + 1), LEFT - 20, rect.centery - 8, self.small)
            rect = self.to_screen(5 if self.flipped else 0, i)
            self.text("abcdef"[i], rect.centerx - 5, TOP + BOARD_SIZE + 8, self.small)

    def draw(self):
        self.screen.fill("#202b2b")
        if self.page == "game":
            self.draw_board()
            self.text("SimpleChess", 752, 40, self.large)
            self.text(self.game.status, 752, 94, self.font)
            self.text(f"Quiet plies: {self.game.half}/{QUIET_LIMIT}", 752, 126)
            if self.human_color is not None:
                self.text(f"You: {color_name(self.human_color)}  |  Depth {self.depth}", 752, 158)
            self.text("Recent moves", 752, 212, self.font)
            for i, move in enumerate(self.game.moves[-7:]):
                self.text(move, 752, 241 + 22 * i, self.small)
            if self.message:
                # Keep status inside the sidebar, even for a long exception.
                words, line, y = self.message.split(), "", 412
                for word in words:
                    if self.small.size(line + " " + word)[0] > 240:
                        self.text(line, 752, y, self.small, "#f2c987")
                        line, y = "", y + 20
                    if y >= 472:
                        break
                    line = (line + " " + word).strip()
                if y < 472:
                    self.text(line, 752, y, self.small, "#f2c987")
            elif self.game.result is None and self.human_color is not None and self.game.player != self.human_color:
                self.text("Bot thinking…", 752, 434)
            elif self.game.result is None:
                self.text("Choose a marked square" if self.selected else "Select a piece to move", 752, 434)
        else:
            self.text("SimpleChess", 415, 130, self.large)
            self.text("6 × 6  ·  Capture the king", 404, 184)
            if self.page == "settings":
                self.text(f"Depth {self.depth}", 468, 339)
        self.manager.draw_ui(self.screen)
        pygame.display.flip()

    def runApp(self):
        clock = pygame.time.Clock()
        running = True
        try:
            while running:
                dt = clock.tick(60) / 1000
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame_gui.UI_BUTTON_PRESSED:
                        running = self.handle_button(event.ui_element)
                    elif self.page == "game" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.board_click(event.pos)
                    elif self.page == "game" and event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            self.selected = None
                        elif event.key == pygame.K_u:
                            self.undo()
                        elif event.key == pygame.K_f:
                            self.flipped = not self.flipped
                    self.manager.process_events(event)
                    if not running:
                        break
                if not running:
                    break
                self.update_bot()
                self.manager.update(dt)
                self.draw()
        finally:
            pygame.quit()
