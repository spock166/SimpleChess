"""Headless GUI smoke tests when the optional dependencies are installed."""
import importlib.util
import os
import time
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


@unittest.skipUnless(importlib.util.find_spec("pygame") and importlib.util.find_spec("pygame_gui"),
                     "GUI dependencies are optional")
class GUITests(unittest.TestCase):
    def setUp(self):
        import pygame
        from GUI import SimpleChessGUI
        self.pygame = pygame
        self.app = SimpleChessGUI()

    def tearDown(self):
        self.pygame.quit()

    def test_selection_flip_undo_and_restart(self):
        app = self.app
        app.start(False)
        self.assertIsNone(app.from_screen((712, 40)))
        app.board_click(app.to_screen(1, 0).center)
        self.assertEqual(app.selected, (1, 0))
        app.handle_button(app.buttons["flip"])
        self.assertEqual(app.from_screen(app.to_screen(2, 0).center), (2, 0))
        app.board_click(app.to_screen(2, 0).center)
        self.assertEqual(app.game.moves, ["a2a3"])
        app.handle_button(app.buttons["undo"])
        self.assertFalse(app.game.moves)
        app.board_click(app.to_screen(1, 1).center)
        app.handle_button(app.buttons["restart"])
        self.assertIsNone(app.selected)
        app.manager.update(0.016)
        app.draw()

    def test_bot_results_and_stale_game(self):
        app = self.app
        app.depth = 1
        app.side = "Black"
        app.start(True)
        app.update_bot()
        app.restart()
        old_worker = app.worker
        old_worker.join(3)
        self.assertFalse(old_worker.is_alive())
        app.update_bot()
        self.assertFalse(app.game.moves)
        app.worker.join(3)
        app.update_bot()
        self.assertEqual(len(app.game.moves), 1)
        self.assertIsNone(app.worker)


if __name__ == "__main__":
    unittest.main()
