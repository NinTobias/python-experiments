"""A finite automaton that detects a pattern (like "SOS") in a stream of characters.

The automaton is built from the pattern as a transition table: state k means
"the last k characters read match the first k characters of the pattern", and
state len(pattern) means "found it".  Reading a character is one table lookup,
so searching a text takes a single pass with no backtracking.

    automaton = SubstringAutomaton("sos", ignore_case=True)
    automaton.contains("Help! sOs!")        # True
    automaton.find_all("sosos")             # [0, 2]  (overlaps count)
    automaton.trace("sosx")                 # [('s', 1), ('o', 2), ('s', 3), ('x', 0)]
    print(automaton.table_string())

    python string_automaton.py              # asks for a text, looks for SOS
    python string_automaton.py abab "abababc"
"""
from __future__ import annotations

import argparse


class SubstringAutomaton:
    def __init__(self, pattern: str, ignore_case: bool = False):
        if not pattern:
            raise ValueError("the pattern must not be empty")
        self.pattern = pattern
        self.ignore_case = ignore_case
        self._p = pattern.lower() if ignore_case else pattern
        self.accepting = len(self._p)
        self.alphabet = sorted(set(self._p))
        self.table = self._build_table()

    def _failure(self) -> list[int]:
        """fail[i] = length of the longest proper prefix of p[:i+1] that is also its suffix."""
        p, fail, k = self._p, [0] * len(self._p), 0
        for i in range(1, len(p)):
            while k and p[i] != p[k]:
                k = fail[k - 1]
            if p[i] == p[k]:
                k += 1
            fail[i] = k
        return fail

    def _build_table(self) -> list[dict[str, int]]:
        p, m, fail = self._p, len(self._p), self._failure()
        table = []
        for state in range(m + 1):
            row = {}
            for ch in self.alphabet:
                s = fail[m - 1] if state == m else state  # after a match, continue with the overlap
                while s and p[s] != ch:
                    s = fail[s - 1]
                row[ch] = s + 1 if p[s] == ch else s
            table.append(row)
        return table

    def _norm(self, ch: str) -> str:
        return ch.lower() if self.ignore_case else ch

    def step(self, state: int, ch: str) -> int:
        """Next state; characters that are not in the pattern send us back to state 0."""
        return self.table[state].get(self._norm(ch), 0)

    def trace(self, text: str) -> list[tuple[str, int]]:
        """(character, state after reading it) for every character of the text."""
        state, steps = 0, []
        for ch in text:
            state = self.step(state, ch)
            steps.append((ch, state))
        return steps

    def find_all(self, text: str) -> list[int]:
        """Start index of every occurrence, overlapping ones included."""
        return [i - self.accepting + 1
                for i, (_, state) in enumerate(self.trace(text)) if state == self.accepting]

    def search(self, text: str) -> int:
        """Start index of the first occurrence, or -1."""
        found = self.find_all(text)
        return found[0] if found else -1

    def contains(self, text: str) -> bool:
        return self.search(text) != -1

    def table_string(self) -> str:
        width = max(len(repr(c)) for c in self.alphabet) + 1
        header = "state | " + " ".join(f"{c!r:>{width}}" for c in self.alphabet) + " | other"
        lines = [header, "-" * len(header)]
        for state, row in enumerate(self.table):
            mark = "  <- found" if state == self.accepting else ""
            cells = " ".join(f"{row[c]:>{width}}" for c in self.alphabet)
            lines.append(f"{state:>5} | {cells} | {0:>5}{mark}")
        return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search a text with a finite automaton.")
    parser.add_argument("pattern", nargs="?", default="SOS")
    parser.add_argument("text", nargs="?")
    parser.add_argument("--case-sensitive", action="store_true")
    args = parser.parse_args()

    automaton = SubstringAutomaton(args.pattern, ignore_case=not args.case_sensitive)
    print(f"Automaton looking for {args.pattern!r}:\n")
    print(automaton.table_string())
    text = args.text if args.text is not None else input("\nenter string to be checked\n")
    print("\n" + " ".join(f"{ch}->{state}" for ch, state in automaton.trace(text)))
    hits = automaton.find_all(text)
    print(f"found {args.pattern!r} at position(s) {hits}" if hits else f"{args.pattern!r} not found")
