"""Print a folder as a tree.

    showtree                  the current folder
    showtree path/to/folder
    showtree -L 2             only two levels deep
    showtree -d               folders only
    showtree -I "*.png" -I notes     also hide these names (wildcards work)
    showtree -I .\\.pytest_cache\\   paths from tab completion work (= -I .pytest_cache)
    showtree -I docs/build           a path below the shown folder (only that one)
    showtree -D stuff0 2      show only 2 levels inside folders named stuff0
    showtree -D .\\a\\b\\ 0     show the folder a/b but not what is inside it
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
  showtree -I .\\.pytest_cache\\   tab-completed paths work too
  showtree -I docs/build      hide one folder by its path below the shown folder
  showtree -D stuff0 2        2 levels inside every folder named stuff0
  showtree -D .\\a\\b\\ 0       show the folder a/b, but nothing inside it
  showtree -L 1 -D src 3      top level only, except 3 levels inside src
  showtree -a                 also show __pycache__, .git, .venv, ...
  showtree --ascii            plain |-- lines for old consoles

help:  showtree --help   or   showtree /?
"""

UNICODE_GLYPHS = ("├─ ", "└─ ", "│  ", "   ")  # branch, last branch, pipe, blank
ASCII_GLYPHS = ("|-- ", "\\-- ", "|   ", "    ")


def normalize_pattern(pattern: str, root: Path) -> str:
    """Turn an -I argument into a usable pattern.

    PowerShell completes folders as paths like `.\\.pytest_cache\\`, but entries are
    matched by name, so that has to become `.pytest_cache`.  A path inside the shown
    folder (also an absolute one) becomes a path relative to it, e.g. `docs/build`.
    An empty result (for example from `.\\`) means "nothing to hide".
    """
    # strip stray quotes too: Windows can hand `.\\my dir\\` over as `.\\my dir"`
    text = pattern.strip().strip("\"'").replace("\\", "/")
    root_text = str(root).replace("\\", "/").rstrip("/")
    if root_text and text.lower().startswith(root_text.lower() + "/"):
        text = text[len(root_text) + 1 :]  # absolute path inside the shown folder
    while text.startswith("./"):
        text = text[2:]
    text = text.rstrip("/")
    return "" if text == "." else text


def matches(name: str, relative: str, pattern: str) -> bool:
    """Does an entry match a (normalised) pattern?

    `relative` is the entry's path below the shown folder, with forward slashes.  A
    pattern without a slash is matched against the name (so it matches at any depth);
    a pattern with a slash is matched against that relative path.
    """
    return fnmatch.fnmatch(relative if "/" in pattern else name, pattern)


def is_ignored(name: str, relative: str, ignore, patterns) -> bool:
    """True if an entry is hidden."""
    return name in ignore or any(matches(name, relative, p) for p in patterns)


def folder_depth(name: str, relative: str, depth_rules):
    """Levels to show inside this folder if a -D rule matches it, else None.

    `depth_rules` is a list of (pattern, levels); if several match, the last one wins.
    """
    result = None
    for pattern, levels in depth_rules:
        if matches(name, relative, pattern):
            result = levels
    return result


def walk(
    folder: Path,
    ignore,
    patterns,
    depth_rules,
    levels_left,
    dirs_only,
    glyphs,
    counts,
    prefix: str = "",
    relative_prefix: str = "",
) -> Iterator[str]:
    """Yield one text line per entry below `folder`.

    `levels_left` is how many levels to show below `folder` (None = no limit).
    """
    if levels_left is not None and levels_left <= 0:
        return
    try:
        entries = [
            p
            for p in folder.iterdir()
            if not is_ignored(p.name, relative_prefix + p.name, ignore, patterns)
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
            if not path.is_symlink():
                relative = relative_prefix + path.name
                inside = None if levels_left is None else levels_left - 1
                rule = folder_depth(path.name, relative, depth_rules)
                yield from walk(
                    path,
                    ignore,
                    patterns,
                    depth_rules,
                    inside if rule is None else rule,  # a -D rule overrides -L
                    dirs_only,
                    glyphs,
                    counts,
                    prefix + (blank if is_last else pipe),
                    relative + "/",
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
        help="also hide entries with this name, wildcard or path below the shown "
        "folder (repeatable; paths from tab completion like .\\build\\ work)",
    )
    parser.add_argument(
        "-a",
        "--all",
        action="store_true",
        help="do not hide __pycache__, .git, .venv, node_modules, ...",
    )
    parser.add_argument(
        "-D",
        "--depth-for",
        nargs=2,
        action="append",
        default=[],
        metavar=("PATTERN", "N"),
        help="show N levels inside the matching folder (0 = show the folder but not "
        "its contents), overriding -L for it; PATTERN works like -I; repeatable, "
        "the last matching rule wins",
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
    patterns = [
        pattern
        for pattern in (normalize_pattern(p, resolved) for p in args.ignore)
        if pattern
    ]
    depth_rules = []
    for pattern, levels in args.depth_for:
        if not levels.isdigit():
            parser.error(
                f"-D needs a whole number of levels (0 or more), not '{levels}'"
            )
        pattern = normalize_pattern(pattern, resolved)
        if pattern:
            depth_rules.append((pattern, int(levels)))
    try:
        print((resolved.name or str(resolved)) + "/")
        for line in walk(
            resolved,
            ignore,
            patterns,
            depth_rules,
            args.depth,
            args.dirs_only,
            glyphs,
            counts,
        ):
            print(line)
        print(f"\n{counts['dirs']} directories, {counts['files']} files")
    except BrokenPipeError:
        pass  # e.g. piped into `head`
    return 0


if __name__ == "__main__":
    sys.exit(main())
