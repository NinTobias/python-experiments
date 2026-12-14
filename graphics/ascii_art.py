"""Turn images into ASCII art - a single picture, or a folder of video frames
played back as a terminal animation.

    python ascii_art.py photo.png --cols 80
    python ascii_art.py photo.png --cols 80 --simple -o photo.txt
    python ascii_art.py frames/ --cols 60 --fps 30      # play frames in the terminal

Brightness is mapped onto a character ramp ordered from sparse to dense, so on
a dark terminal bright pixels become dense characters.  Use --invert for dark
text on a light background.  The long ramp is Paul Bourke's 70-character ramp
(http://paulbourke.net/dataformats/asciiart/).

For a video, first export the frames (e.g. with ffmpeg: ffmpeg -i video.mp4 frames/pic%d.png)
and play the folder.  Frames are sorted by the number in their file name
(pic2 comes before pic10).  Press Ctrl+C to stop.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

RESAMPLE_BOX = getattr(Image, "Resampling", Image).BOX  # averages all pixels of a tile

# Ordered from sparse to dense.
RAMP_DETAILED = "$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\\|()1{}[]?-_+~<>i!lI;:,\"^`'. "[::-1]
RAMP_SIMPLE = "@%#*+=-:. "[::-1]

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}


def image_to_ascii(image, cols: int = 80, scale: float = 0.6,
                   ramp: str = RAMP_DETAILED, invert: bool = False) -> list[str]:
    """Convert an image (PIL image or file path) into a list of text rows.

    cols    number of characters per row
    scale   width / height of one character cell; 0.6 suits most terminal fonts
    """
    if not isinstance(image, Image.Image):
        image = Image.open(image)
    gray = image.convert("L")
    width, height = gray.size

    tile_width = width / cols
    tile_height = tile_width / scale
    rows = int(height / tile_height)
    if cols > width or rows < 1:
        raise ValueError(f"the image ({width}x{height}) is too small for {cols} columns")

    levels = np.asarray(gray.resize((cols, rows), RESAMPLE_BOX), dtype=float)
    if invert:
        levels = 255 - levels
    indices = np.rint(levels * (len(ramp) - 1) / 255).astype(int)  # nearest ramp character
    characters = np.array(list(ramp))
    return ["".join(row) for row in characters[indices]]


def frame_paths(folder) -> list[Path]:
    """Image files of a folder in natural order (pic2 before pic10)."""
    def natural_key(path: Path):
        return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]

    files = [p for p in Path(folder).iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS]
    return sorted(files, key=natural_key)


def play(frames, cols: int = 60, scale: float = 0.6, ramp: str = RAMP_DETAILED,
         invert: bool = False, fps: float = 30, skip_late_frames: bool = True,
         out=sys.stdout) -> int:
    """Show frames one after another in the terminal; returns how many were shown.

    If rendering cannot keep up, frames are skipped so the animation stays in sync.
    """
    if os.name == "nt":
        os.system("")  # enables ANSI escape codes in the Windows console
    out.write("\033[2J\033[?25l")  # clear the screen, hide the cursor
    shown, start = 0, time.perf_counter()
    try:
        for i, path in enumerate(frames):
            due = start + i / fps
            if skip_late_frames and time.perf_counter() > due + 1 / fps:
                continue
            art = "\n".join(image_to_ascii(path, cols, scale, ramp, invert))
            out.write("\033[H" + art + "\n")  # jump to the top-left corner and redraw
            out.flush()
            shown += 1
            delay = due - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\033[?25h")  # show the cursor again
        out.flush()
    return shown


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Image or frame folder to ASCII art.")
    parser.add_argument("source", help="an image file, or a folder of frames to play")
    parser.add_argument("--cols", type=int, default=80, help="characters per row (default 80)")
    parser.add_argument("--scale", type=float, default=0.6, help="character width/height (default 0.6)")
    parser.add_argument("--simple", action="store_true", help="use the short 10-character ramp")
    parser.add_argument("--invert", action="store_true", help="dark text on a light background")
    parser.add_argument("--fps", type=float, default=30, help="frames per second for a folder (default 30)")
    parser.add_argument("--no-skip", action="store_true", help="never skip frames when playback is slow")
    parser.add_argument("-o", "--output", help="write a single image to this text file")
    args = parser.parse_args(argv)

    ramp = RAMP_SIMPLE if args.simple else RAMP_DETAILED
    source = Path(args.source)
    try:
        if source.is_dir():
            frames = frame_paths(source)
            if not frames:
                parser.error(f"no image files found in {source}")
            play(frames, args.cols, args.scale, ramp, args.invert, args.fps, not args.no_skip)
        else:
            text = "\n".join(image_to_ascii(source, args.cols, args.scale, ramp, args.invert))
            if args.output:
                Path(args.output).write_text(text + "\n", encoding="utf-8")
            else:
                print(text)
    except BrokenPipeError:
        pass  # e.g. piped into `head`
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
