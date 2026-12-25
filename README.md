# SimpleChess

A 6×6 chess variant by Kevin Marshall. Play locally against another person or
KurisuBot, experiment with positions, or compare bot strengths.

## Quick start

Requires Python 3.10 or later. The terminal game uses only the standard library.

```sh
python SimpleChess.py
```

For the graphical game, preferably install the dependencies in a virtual environment:

```sh
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python SimpleChess.py --gui
```

The GUI uses pygame-ce and pygame_gui. Do not install the original pygame into
the same virtual environment because both projects expose the `pygame` module.

## Rules

- White moves first. The back rank is rook, bishop, queen, king, bishop, rook.
- The king is captured to win. Kings can move into attack, so there is no check or checkmate.
- Rooks, bishops, queens and kings move as in standard chess.
- Pawns advance one square or capture diagonally one square forward. Promotion to a queen is automatic.
- There are no knights, castling, en passant or double pawn moves.
- A game is drawn after 50 **plies** (individual turns) without a pawn move or capture, or when the player to move has no legal moves. A king capture takes precedence.
- There is no automatic draw for repetition or insufficient material.

## Playing

The console supports move strings such as `a2a3`, `a2-a3`, or `a2 a3`.
You can also enter a source square followed by a destination.

| Command | Effect |
| --- | --- |
| `moves` | List all legal moves |
| `moves a2` | List moves from a specific square |
| `undo` | Undo one ply in two-player mode, or return to your previous turn against the bot |
| `history` | Show moves played so far |
| `fen` | Print the current position |
| `board` | Show the board, even in physical-board mode |
| `help` | Show input and rule help |
| `menu` | Return to the main menu |

In the GUI, click a piece to highlight its legal destinations, then click a
destination. The last move is highlighted. Choose White, Black or Random when
setting up a bot match. The sidebar has undo, flip, restart and menu controls.
Use **U** for undo, **F** to flip and **Esc** to cancel a selection.
The bot searches off the UI thread so the window stays responsive.

## Experimenting with positions

SimpleChess uses a four-field, FEN-like notation: board, side to move, quiet
plies, fullmove number. Rows run from rank 6 to rank 1, digits represent empty
squares, and uppercase pieces are White.

```text
rbqkbr/pppppp/6/6/PPPPPP/RBQKBR w 0 1
```

Use menu option 8 or pass a quoted FEN at launch:

```sh
python SimpleChess.py --fen "5k/6/6/6/6/K4R w 49 1"
python SimpleChess.py --gui --fen "5k/6/6/6/6/K4R w 49 1"
```

The position above has an immediate winning rook capture. It can also be used
to check that a capture takes priority over the quiet-ply draw.

Bot Battle supports configurable White and Black depths and a finite game
count. The ELO tournament also asks for a game count. Pass `--seed 42` to
reproduce random move ordering and color selection in console experiments.

The original difficulty convention is preserved: depth N evaluates the
candidate move and up to N additional plies. Search keeps the original
material evaluation, accounts for the draw clock and searches captures first.
Tied choices are randomized.

## Development

- `GameMechanics.py`: move legality, FEN and board operations.
- `Game.py`: shared game state, history, turn counters and outcomes.
- `Bots.py`: material evaluation, minimax and alpha-beta search.
- `SimpleChess.py`: console menus and CLI.
- `GUI.py`: optional desktop interface.

Run the unit and smoke tests:

```sh
python -m unittest discover -s tests -v
```

GUI smoke tests use SDL's dummy video driver and are skipped when the optional
dependencies are absent.
