"""Woyna - the Polish card game "Wojna" ("war") for two players.

Two variants:

    play_by_points()   both players flip through their stacks once; the winner of
                       a trick gets 1 point, or more after ties ("Woyna!")
    play_war()         classic war: the winner of a trick takes all cards on the
                       table (shuffled, otherwise the game can loop forever); the
                       first player to run out of cards loses

The deck has the ranks 6 7 8 9 U O K A (Skat cards: Unter, Ober, Koenig, Ass).

    python woyna.py
"""
from __future__ import annotations

import itertools
import random
from collections import deque
from time import sleep

RANKS = {1: "6", 2: "7", 3: "8", 4: "9", 5: "U", 6: "O", 7: "K", 8: "A"}


def deal(ranks: int = 8, suits: int = 4) -> tuple[list[int], list[int]]:
    """Shuffle a deck of `ranks` ranks (1..ranks) and split it between two players."""
    deck = [rank for rank, _ in itertools.product(range(1, ranks + 1), range(suits))]
    random.shuffle(deck)
    half = len(deck) // 2
    return deck[:half], deck[half:]


def name(card: int) -> str:
    return RANKS.get(card, str(card))


def play_by_points(ranks: int = 8, verbose: bool = True) -> int:
    """Returns 1 if player 1 wins, -1 if player 2 wins, 0 for a draw."""
    one, two = deal(ranks)
    score, points = 0, 1
    for a, b in zip(one, two):
        if a > b:
            score, points = score + points, 1
            if verbose:
                print(f"{name(a)} beats {name(b)}. Player 1 wins the trick!")
        elif a < b:
            score, points = score - points, 1
            if verbose:
                print(f"{name(b)} beats {name(a)}. Player 2 wins the trick!")
        else:
            points += 1
            if verbose:
                print(f"{name(a)} meets {name(b)} - Woyna!")
    return (score > 0) - (score < 0)


def play_war(ranks: int = 8, delay: float = 0.0, max_rounds: int = 10_000,
             verbose: bool = True) -> tuple[int, int]:
    """Returns (winner, rounds): winner is 1 or -1, or 0 if nobody wins within max_rounds."""
    one, two = (deque(stack) for stack in deal(ranks))
    table: list[int] = []
    round_number = 0
    for round_number in range(1, max_rounds + 1):
        if not one or not two:
            break
        a, b = one.popleft(), two.popleft()
        table += [a, b]
        if a > b:
            random.shuffle(table)
            one.extend(table)
            table.clear()
            result = f"{name(a)} > {name(b)}  Player 1 wins the trick"
        elif a < b:
            random.shuffle(table)
            two.extend(table)
            table.clear()
            result = f"{name(a)} < {name(b)}  Player 2 wins the trick"
        else:
            result = f"{name(a)} = {name(b)}  Woyna!"
        if verbose:
            print(f"Round {round_number:>4} | Player 1 [{len(one):>2}] : [{len(two):>2}] Player 2 | {result}")
        if delay:
            sleep(delay)
    if one and not two:
        return 1, round_number
    if two and not one:
        return -1, round_number
    return 0, round_number


if __name__ == "__main__":
    winner = play_by_points()
    print("Player 1 wins!" if winner > 0 else "Player 2 wins!" if winner < 0 else "Draw!")

    print()
    winner, rounds = play_war(verbose=False)
    who = "Player 1" if winner > 0 else "Player 2"
    print(f"{who} wins the war after {rounds} rounds." if winner else f"No winner after {rounds} rounds.")
