# Snooker D coverage

**Can the balls on a snooker table lie so unluckily that the cue ball cannot be placed anywhere in the D?**

If the cue ball is potted, the next player must place it in the D. As far as I'm
aware, the official rules say nothing about the case where every spot in the D is
blocked. I wanted to know whether that can happen at all, and used an optimizer to find out.

## The model

- The D is a semicircle of radius 292.1 mm; the balls have radius 26.25 mm.
- A cue ball whose centre is within two ball radii of another ball's centre would overlap it.
  So each ball blocks a **shadow**: a disk of twice the ball radius around its centre.
- If the shadows of all balls together cover the whole D, there is no legal spot left.
- With the cue ball in hand, **21 balls** are on the table (15 reds and 6 colours). That is the default.
- Balls may not overlap. Two placement rules are available:
  - `d`: every ball lies completely inside the D (the original setup)
  - `table`: balls may lie anywhere on the table, so they can also sit outside the D

## Files

| File | What it does |
|---|---|
| `viewer.py` | interactive viewer: drag balls, watch the coverage percentage |
| `optimize.py` | CMA-ES search for the layout with the highest coverage |
| `geometry.py` | shared geometry; also validates layout files |
| `layouts/` | best layouts found (the coverage is part of the file name) |

## Running

```
pip install -r requirements.txt

python viewer.py                          # 21 random balls
python viewer.py layouts/table_22_balls_99.9980.npy
python optimize.py --seconds 300          # 21 balls inside the D, random start
python optimize.py --region table --balls 22 --start layouts/d_22_balls_99.9874.npy
python geometry.py "layouts/*.npy"        # check layouts: coverage, overlaps, balls outside the D
```

In the viewer: drag a ball to move it, drag empty space to pan, scroll to zoom.
`1`/`2` save and load `layout.npy`, `3` loads the optimizer's `best_layout.npy`,
`4` loads the best bundled layout for the current ball count.

The optimizer keeps the legal layout with the highest coverage in `best_layout.npy`
and archives layouts above 99.5 % in `layouts/` as `auto_*.npy`. Near full coverage it
also prefers one connected hole over many tiny ones (`--no-fragmentation` turns that off).

## Results

| Layout | Balls | Placement | Shadow coverage of the D | Uncovered |
|---|---|---|---|---|
| `d_21_balls_99.6696.npy` | 21 | inside the D | 99.6696 % | 443 mm² in 31 pieces |
| `d_22_balls_99.9874.npy` | 22 | inside the D | 99.9874 % | 17 mm² in 28 pieces |
| `table_21_balls_99.7232.npy` | 21 | anywhere on the table | 99.7232 % | 371 mm² in 34 pieces |
| `table_22_balls_99.9980.npy` | 22 | anywhere on the table | 99.9980 % | 2.7 mm² in 35 pieces |

The `d_` layouts are the best results of the original search with all balls inside the D.
Letting the balls leave the D improves both counts. Starting the table search from either
`d_` layout ends at the same `table_` layout (checked to within 0.001 mm; mirror images count as the same),
so these look like stable optima. That is not a proof that nothing better exists, and
no layout with full coverage has been found yet. A found layout with 100 % would prove
it is possible, but not finding one proves nothing.

## Some theory

Covering a region with equal disks is the *disk covering problem* (the continuous
*k-center problem*). Kershner (1939) showed that for the infinite plane the thinnest
covering is the hexagonal one, where the disks add up to about 1.21 times the area.

For this D (area about 134,000 mm²; one shadow disk about 8,700 mm²):

- at least 16 shadows are needed, simply by area
- about 19 in the ideal hexagonal case; the boundary of the D wastes area, so more
- 21 shadows add up to 1.36 times the area of the D, 22 to 1.42 times

The no-overlap rule is hardly a restriction: the balls must be one radius apart, while
the shadows must reach twice that, and a hexagonal arrangement needs a ratio of only 1.155.

## Limitations

- The whole area of the D is covered, including its edge. If the rules only require the
  cue ball to fit entirely inside the D, the region to cover is smaller.
- The table dimensions in `geometry.py` (1778 mm wide, baulk line about 737 mm from the
  cushion) are approximate.
- Balls are treated as perfect circles, and the colours' spots are ignored.
