"""Watch bitwise operations happen, one step at a time, in the terminal.

Operations
    and  or  xor      two numbers, computed bit by bit from the right
    not               flip every bit
    rotl  rotr        rotate left / right by --steps positions
    shl   shr         shift left / right by --steps (bits that fall off are lost,
                      the gap is filled with 0)

Examples
    python bitwise_animation.py                       # demo of everything
    python bitwise_animation.py xor 12 10
    python bitwise_animation.py rotl 181 --steps 5 --width 8
    python bitwise_animation.py and 975029347029370962930 975049237859583162939 --delay 0.02

Numbers are given in decimal.  The logic (the *_frames functions) is separate
from the printing, so it can be reused or tested without any delay.
"""
from __future__ import annotations

import argparse
import sys
from time import sleep
from typing import Iterator

# --------------------------------------------------------------------------
# Logic: every function yields the successive states as strings of 0 and 1
# --------------------------------------------------------------------------


def to_bits(n: int, width: int = 0) -> str:
    """Binary digits of a non-negative number, zero-padded to at least `width`."""
    if n < 0:
        raise ValueError("only non-negative numbers are supported")
    return format(n, "b").zfill(width)


def rotate_frames(bits: str, steps: int, direction: str = "left") -> Iterator[str]:
    state = list(bits)
    for _ in range(steps):
        if direction == "left":
            state.append(state.pop(0))
        else:
            state.insert(0, state.pop())
        yield "".join(state)


def shift_frames(bits: str, steps: int, direction: str = "left") -> Iterator[str]:
    state = bits
    for _ in range(steps):
        state = state[1:] + "0" if direction == "left" else "0" + state[:-1]
        yield state


def not_frames(bits: str) -> Iterator[str]:
    """Flip the bits one by one, starting from the right."""
    state = list(bits)
    for i in range(len(state) - 1, -1, -1):
        state[i] = "1" if state[i] == "0" else "0"
        yield "".join(state)


BINARY_OPS = {
    "and": lambda a, b: a & b,
    "or": lambda a, b: a | b,
    "xor": lambda a, b: a ^ b,
}


def binary_frames(op: str, a_bits: str, b_bits: str) -> Iterator[str]:
    """Fill in the result bit by bit from the right; unfinished places show as spaces."""
    function = BINARY_OPS[op]
    state = [" "] * len(a_bits)
    for i in range(len(a_bits) - 1, -1, -1):
        state[i] = str(function(int(a_bits[i]), int(b_bits[i])))
        yield "".join(state)


# --------------------------------------------------------------------------
# Display
# --------------------------------------------------------------------------


def animate(frames: Iterator[str], label: str, delay: float) -> str:
    """Print each frame on the same line; return the last one."""
    last = ""
    try:
        for step, last in enumerate(frames, start=1):
            prefix = f"{label:<5}" if label else ""  # keeps the result under the operands
            print(f"  {prefix}{last}   step {step}", end="\r", flush=True)
            sleep(delay)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(1)
    print()
    return last


def run(op: str, numbers: list[int], steps: int = 1, width: int = 0, delay: float = 0.1) -> int:
    """Run one operation with animation and return the result as an int."""
    if op in BINARY_OPS:
        if len(numbers) != 2:
            raise ValueError(f"'{op}' needs two numbers")
        width = max(width, numbers[0].bit_length(), numbers[1].bit_length(), 1)
        a, b = to_bits(numbers[0], width), to_bits(numbers[1], width)
        print(f"\n  {a}\n  {b}\n  {'-' * width}   {op.upper()}")
        result = animate(binary_frames(op, a, b), "", delay)
    else:
        if len(numbers) != 1:
            raise ValueError(f"'{op}' needs one number")
        width = max(width, numbers[0].bit_length(), 1)
        bits = to_bits(numbers[0], width)
        print(f"\n  {bits}   start   ({op.upper()}, width {width})")
        if op == "not":
            frames = not_frames(bits)
        elif op in ("rotl", "rotr"):
            frames = rotate_frames(bits, steps, "left" if op == "rotl" else "right")
        else:
            frames = shift_frames(bits, steps, "left" if op == "shl" else "right")
        result = animate(frames, op.upper(), delay) or bits
    value = int(result, 2)
    print(f"  = {result}  ({value})")
    return value


OPERATIONS = [*BINARY_OPS, "not", "rotl", "rotr", "shl", "shr"]


def demo(delay: float) -> None:
    x, y = 975_029_347_029_370_962_930, 975_049_237_859_583_162_939
    run("and", [x, y], delay=delay)
    run("xor", [181, 90], delay=delay)
    run("not", [181], width=8, delay=delay)
    run("rotl", [181], steps=8, width=8, delay=delay)
    run("shr", [181], steps=4, width=8, delay=delay)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Animated bitwise operations.")
    parser.add_argument("op", nargs="?", choices=OPERATIONS, help="leave out for a demo")
    parser.add_argument("numbers", nargs="*", type=int)
    parser.add_argument("--steps", type=int, default=1, help="for rotl/rotr/shl/shr (default 1)")
    parser.add_argument("--width", type=int, default=0, help="minimum number of bits to show")
    parser.add_argument("--delay", type=float, default=0.1, help="seconds per step (default 0.1)")
    args = parser.parse_args()

    if args.op is None:
        demo(args.delay)
    else:
        try:
            run(args.op, args.numbers, args.steps, args.width, args.delay)
        except ValueError as error:
            parser.error(str(error))
