# Python experiments

A small collection of scripts from my years of learning Python (2018-2026): maths
experiments, a few games, some automation tools, data structures and graphics.
Comments were originally in German and are now English; some user-facing text
still mentions German card names (Skat).

| Folder | What's inside |
|---|---|
| `math/` | darts (which scores are possible?), iterated maps, π approximations, numerical methods, number theory, contest problems, bitwise-operation animations, a string-matching automaton, binary partition, Pythagorean dates, a Fibonacci benchmark |
| `games/` | Conway's Game of Life, Snake, Woyna (card game), Tic-Tac-Toe |
| `tools/` | an autoclicker (hotkey and local HTTP API), a virtual-piano player, `showtree` (a folder-tree command) |
| `data_structures/` | doubly linked list, binary tree traversals, a train as a linked stack, weighted graph (Odysseus' journey) |
| `graphics/` | polygon spirals (see `polygon_spiral_example.png`), Lissajous-style curves with turtle, images and video frames as ASCII art |
| `manim/` | a vertical (9:16) animation about a date that is a Pythagorean triple (video text in German) |
| `snooker_d/` | covering the D with ball shadows: viewer and CMA-ES optimizer |

## Running

Every folder has its own `requirements.txt`:

```
pip install -r math/requirements.txt
python math/darts.py
```

Each script has a docstring at the top and a small demo under `if __name__ == "__main__"`.
A few take command-line arguments, for example:

```
python math/bitwise_animation.py xor 12 10
python math/string_automaton.py sos "Help! sOs"
python math/pythagorean_dates.py
python graphics/polygon_spiral.py pentagon -k 60
python graphics/ascii_art.py photo.png --cols 80
```

The animation needs [manim](https://www.manim.community/) and its system
dependencies (ffmpeg, Cairo, Pango):

```
manim -qh manim/pythagoras_date.py PythagorasDatum
```

`tools/show_tree/` is a small command-line tool that prints a folder as a tree
(`showtree`, `showtree -L 2`, `showtree /?` for help).  To install it as a command:

```
pipx install --editable tools/show_tree
```

`tools/autoclicker_api.py` needs a secret token in the environment variable
`AUTOCLICKER_TOKEN` (see the docstring for how to create one).