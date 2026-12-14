from pathlib import Path

SKIP = {"__pycache__", ".git", ".venv", "node_modules"}


def tree(folder: Path, prefix: str = "") -> None:
    entries = sorted(
        (p for p in folder.iterdir() if p.name not in SKIP),
        key=lambda p: (p.is_file(), p.name.lower()),
    )
    for i, path in enumerate(entries):
        last = i == len(entries) - 1
        print(
            prefix
            + ("└─ " if last else "├─ ")
            + path.name
            + ("/" if path.is_dir() else "")
        )
        if path.is_dir():
            tree(path, prefix + ("   " if last else "│  "))


print(Path.cwd().name + "/")
tree(Path.cwd())
