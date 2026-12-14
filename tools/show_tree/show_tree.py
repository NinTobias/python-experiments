"""Print a folder as a tree.

    showtree                  the current folder
    showtree path/to/folder
    showtree -L 2             only two levels deep
    showtree -d               folders only
    showtree -I "*.png" -I notes     also hide these names (wildcards work)
    showtree -a               do not hide __pycache__, .git, .venv, ...
    showtree --ascii          plain |-- \\-- lines for old Windows consoles
    showtree --help           all options with examples  (showtree /? works too)

Without installing, run it as:  python show_tree.py [options]
"""

from __future__ import annotations

import argparse
import fnmatch
import sys
from collections.abc import Iterator
from pathlib import Path

DEFAULT_IGNORE = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".DS_Store"}

EXAMPLES = """examples:
  showtree                    the current folder
  showtree C:\\some\\folder     another folder
  showtree -L 2               only two levels deep
  showtree -d                 folders only
  showtree -I "*.png" -I docs hide matching names (repeatable)
  showtree -a                 also show __pycache__, .git, .venv, ...
  showtree --ascii            plain |-- lines for old consoles

help:  showtree --help   or   showtree /?
"""

UNICODE_GLYPHS = ("├─ ", "└─ ", "│  ", "   ")  # branch, last branch, pipe, blank
ASCII_GLYPHS = ("|-- ", "\\-- ", "|   ", "    ")


def walk(
    folder: Path,
    ignore,
    patterns,
    max_depth,
    dirs_only,
    glyphs,
    counts,
    prefix: str = "",
    depth: int = 1,
) -> Iterator[str]:
    """Yield one text line per entry below `folder`."""
    try:
        entries = [
            p
            for p in folder.iterdir()
            if p.name not in ignore
            and not any(fnmatch.fnmatch(p.name, pat) for pat in patterns)
            and not (dirs_only and not p.is_dir())
        ]
    except PermissionError:
        yield prefix + "[permission denied]"
        return
    entries.sort(key=lambda p: (not p.is_dir(), p.name.lower()))  # folders first

    branch, last_branch, pipe, blank = glyphs
    for i, path in enumerate(entries):
        is_last = i == len(entries) - 1
        is_dir = path.is_dir()
        yield (
            prefix
            + (last_branch if is_last else branch)
            + path.name
            + ("/" if is_dir else "")
        )
        if is_dir:
            counts["dirs"] += 1
            # symlinked folders are shown but not entered (they could loop forever)
            if (max_depth is None or depth < max_depth) and not path.is_symlink():
                yield from walk(
                    path,
                    ignore,
                    patterns,
                    max_depth,
                    dirs_only,
                    glyphs,
                    counts,
                    prefix + (blank if is_last else pipe),
                    depth + 1,
                )
        else:
            counts["files"] += 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="showtree",
        description="Print a folder as a tree.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "path", nargs="?", default=".", help="folder to show (default: current folder)"
    )
    parser.add_argument(
        "-L", "--depth", type=int, metavar="N", help="show at most N levels"
    )
    parser.add_argument(
        "-d", "--dirs-only", action="store_true", help="show folders only"
    )
    parser.add_argument(
        "-I",
        "--ignore",
        action="append",
        default=[],
        metavar="NAME",
        help="also hide entries with this name (wildcards allowed, repeatable)",
    )
    parser.add_argument(
        "-a",
        "--all",
        action="store_true",
        help="do not hide __pycache__, .git, .venv, node_modules, ...",
    )
    parser.add_argument("--ascii", action="store_true", help="use plain ASCII lines")
    argv = sys.argv[1:] if argv is None else list(argv)
    if "/?" in argv or "-?" in argv:  # Windows-style help
        argv = ["--help"]
    args = parser.parse_args(argv)

    root = Path(args.path)
    if not root.exists():
        parser.error(f"'{args.path}' does not exist")
    if not root.is_dir():
        parser.error(f"'{args.path}' is not a folder")
    if args.depth is not None and args.depth < 1:
        parser.error("--depth must be at least 1")

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # box-drawing characters on Windows

    resolved = root.resolve()
    counts = {"dirs": 0, "files": 0}
    glyphs = ASCII_GLYPHS if args.ascii else UNICODE_GLYPHS
    ignore = set() if args.all else DEFAULT_IGNORE
    try:
        print((resolved.name or str(resolved)) + "/")
        for line in walk(
            resolved, ignore, args.ignore, args.depth, args.dirs_only, glyphs, counts
        ):
            print(line)
        print(f"\n{counts['dirs']} directories, {counts['files']} files")
    except BrokenPipeError:
        pass  # e.g. piped into `head`
    return 0


if __name__ == "__main__":
    sys.exit(main())
