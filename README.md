Rakaska 1980 Chess Engine (Python / UCI Port)

A Python port and UCI-compatible wrapper of the classic 1980 chess engine by Rakaska, originally written in BASIC.
This port preserves the authentic 1980 search logic and evaluation formula while adding modern Universal Chess Interface (UCI) support so you can run the engine inside standard chess GUIs.

Features

• Authentic 1980 Logic: Retains the original piece weights, board representation, and evaluation formula (G! = P + B1 + B6!).
• UCI Protocol Support: Fully compatible with modern chess interfaces, tested and verified in Arena Chess GUI (with multiple full sample games played).
• Dual-Color Play: Automatically handles board and coordinate rotation (180°) when playing as White over UCI.
• Standalone Console Mode: Includes a faithful interactive CLI port with all original 1980 commands (castling, board edit mode, self-play, and adjustable skill levels 1–24).

Requirements

• Python 3.7 or higher (uses standard library modules only; no external dependencies required).

Usage


1. UCI Mode (for Chess GUIs like Arena)

To run the engine in UCI mode, execute:
`python rakaska_uci.py`

Adding to Arena Chess GUI:

1. Open Arena and go to Engines -> Install New Engine...
2. Select rakaska_uci.py (or create a .bat / shell wrapper executing python rakaska_uci.py).
3. Choose UCI as the engine protocol.
4. Start a new game and test the engine across different skill levels.

2. Console Mode (Standalone)

If your repository includes the standalone CLI version, run it directly in your terminal and type I during your turn to view the original 1980 command list (K, Q, X, S, M, L, I, EXIT).

Sample Games

A collection of test and sample games played in Arena Chess GUI is included in the repository to demonstrate the engine's behavior and playing style.
