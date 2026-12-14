"""Play songs on a virtual piano website by pressing keys.

Made for https://recursivearts.com/virtual-piano/ - open it, run a song, and
click into the page during the countdown.  Press Esc to stop.  (The `keyboard`
package needs admin/root rights on some systems.)

A song is a string:   "(<sign>: <sharp notes>);(<note> <note> ...)"

    sign     only "#" is supported
    sharp    letters that are sharp throughout the song, e.g. "(#: c f g)"
    note     <length><pitch>   e.g. "3f5"  or  "2a4#"  or  "1p" (pause)

    length   one digit n: the note lasts 1/2^n of a bar (0 = whole, 2 = quarter, ...)
    pitch    letter c d e f g a h (h = B natural, as in German), octave 2..7,
             optionally followed by "#"; "p" is a pause.  Lowest c2, highest c7.
    repeat   {notes}n plays the notes n times; {notes} or {notes}0 plays them once

Example:  "(#: f);(3c4 3d4 3e4 3f4 3g4 3a4 3h4 3c5)"
"""
from __future__ import annotations

import re
from time import sleep

# Virtual-piano keyboard layout: each octave is 7 white keys; sharps use Shift.
_WHITE_KEYS = "1234567890qwertyuiopasdfghjklzxcvbnm"  # c2 d2 e2 f2 g2 a2 h2 c3 ... c7
_NOTE_NAMES = "cdefgah"


def _build_note_keys() -> dict[str, str | None]:
    keys: dict[str, str | None] = {"p": None}
    index = 0
    for octave in range(2, 8):
        for name in _NOTE_NAMES:
            if index >= len(_WHITE_KEYS):
                break
            key = _WHITE_KEYS[index]
            keys[f"{name}{octave}"] = key
            if name in "cdfga" and key != "m":  # notes that have a sharp (c7 is the last key)
                keys[f"{name}{octave}#"] = f"shift+{key}"
            index += 1
    return keys


NOTE_KEYS = _build_note_keys()


def expand_repeats(body: str) -> str:
    """Replace every {notes}n by the notes repeated n times (once for n = 0 or none)."""
    def repeat(match: re.Match) -> str:
        times = max(int(match.group(2) or 1), 1)
        return " ".join([match.group(1).strip()] * times)

    if re.search(r"\}\d*[^\d\s]", body):
        raise ValueError("a repetition {...} must be followed by a number, a space or the end")
    return re.sub(r"\{([^}]*)\}(\d*)", repeat, body)


def parse(song: str) -> list[tuple[int, str | None]]:
    """Turn a song string into a list of (length exponent, key); key None = pause."""
    header, body = song.split(";")
    header, body = header.strip(), body.strip()
    sign = header[1]
    if sign != "#":
        raise ValueError("only sharps (#) are supported in the header")
    sharp_letters = header[1:-1].split(":")[1].split()

    notes = []
    for token in expand_repeats(body[1:-1]).split():
        length, pitch = token[0], token[1:]
        if pitch[0] in sharp_letters and not pitch.endswith("#"):
            pitch += "#"
        notes.append((int(length), NOTE_KEYS[pitch]))
    return notes


def _play_notes(notes, bpm: float) -> None:
    import keyboard

    for length, key in notes:
        if keyboard.is_pressed("esc"):
            break
        if key is not None:
            keyboard.press_and_release(key)
        sleep(4 * 60 / bpm / 2**length)


def _countdown(seconds: int) -> None:
    print("Starting to play in:")
    sleep(1)
    for remaining in range(seconds, 0, -1):
        print(remaining)
        sleep(1)


def play(song: str, bpm: float = 60, countdown: int = 3) -> None:
    """Play one song string."""
    notes = parse(song)
    _countdown(countdown)
    _play_notes(notes, bpm)
    print("Done.")


def play_together(songs: list[str], bpm: float = 60, countdown: int = 3) -> None:
    """Play several songs (e.g. left and right hand) at the same time."""
    import multiprocessing

    parsed = [parse(song) for song in songs]
    _countdown(countdown)
    processes = [multiprocessing.Process(target=_play_notes, args=(notes, bpm)) for notes in parsed]
    for process in processes:
        process.start()
    for process in processes:
        process.join()


if __name__ == "__main__":
    # Right hand and left hand of a short pattern, both at 104 bpm.
    right = "(#: f);(8p 1h5 2d6 1a5 3g5 3a5 1h5 2d6 1a5 1h5 2d6 1a6 2g6 1d6 3c6 3h5 1a5 3g5 3a5)"
    left = "(#: f);(3c3 3g3 1e4 3c3 3a3 1f4 3c3 3g3 1e4 3c3 3a3 1f4 3h2 3h3 1a4 3a3# 3c4# 1g4)"
    play_together([right, left], bpm=104)
