"""Tic-Tac-Toe for two players in the terminal.

Fields are numbered 0-8:

    0 1 2
    3 4 5
    6 7 8

    python tictactoe.py
"""
from __future__ import annotations

Board = list[list[str]]
EMPTY = " "


def new_board() -> Board:
    return [[EMPTY] * 3 for _ in range(3)]


def winner(board: Board) -> str | None:
    """Return 'X' or 'O' if someone has three in a row, else None."""
    lines = [list(row) for row in board]                                   # rows
    lines += [[board[r][c] for r in range(3)] for c in range(3)]           # columns
    lines += [[board[i][i] for i in range(3)], [board[i][2 - i] for i in range(3)]]  # diagonals
    for line in lines:
        if line[0] != EMPTY and line.count(line[0]) == 3:
            return line[0]
    return None


def place(board: Board, field: int, mark: str) -> None:
    """Put a mark on a field 0-8; raises ValueError if that is not possible."""
    if not 0 <= field <= 8:
        raise ValueError("The number must be between 0 and 8.")
    row, col = divmod(field, 3)
    if board[row][col] != EMPTY:
        raise ValueError("That field is already taken.")
    board[row][col] = mark


def play() -> None:
    while True:
        board, marks, turns = new_board(), ("X", "O"), 0
        print("\nBoard:\n['0', '1', '2']\n['3', '4', '5']\n['6', '7', '8']")
        result = None
        while turns < 9 and result is None:
            mark = marks[turns % 2]
            try:
                place(board, int(input(f"\nPlayer {turns % 2 + 1} ({mark}), your move: ")), mark)
            except ValueError as error:
                print(error if str(error).startswith(("The", "That")) else "Please enter a number.")
                continue
            for row in board:
                print(row)
            result = winner(board)
            turns += 1
        print(f"\nPlayer {marks.index(result) + 1} ({result}) wins!" if result else "\nDraw!")
        if input("Play again? (y for yes) ").strip().lower() != "y":
            break


if __name__ == "__main__":
    play()
