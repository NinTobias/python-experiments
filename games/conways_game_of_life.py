"""Conway's Game of Life with pygame.

Rules: a live cell with 2 or 3 live neighbours survives, a dead cell with
exactly 3 live neighbours comes alive, everything else dies.  The border of the
grid counts as dead cells.

    python conways_game_of_life.py

Close the window to quit.
"""
from __future__ import annotations

import numpy as np
import pygame

COLOR_ALIVE = (255, 255, 255)
COLOR_BACKGROUND = (0, 0, 0)

# A 39 x 9 starting pattern, placed near the top-left corner of the grid.
PATTERN = np.array([
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [1,1,0,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [1,1,0,1,1,0,1,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0],
    [1,1,1,0,0,1,0,1,0,0,0,1,1,0,0,1,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0],
    [1,1,0,0,1,0,0,0,1,1,1,1,1,0,0,0,1,0,0,0,1,1,1,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [1,1,0,0,0,1,0,0,0,0,0,1,0,1,1,0,1,1,0,0,0,1,1,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,1,0,1,1,1,1,0,0,1,0,0,0,1,0,1,0,1,1,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,1,0,0,0,0,1,1,1,0,1,0,0,0,1,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,1,1,1,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
])


def step(cells: np.ndarray) -> np.ndarray:
    """Next generation of a 0/1 grid; cells outside the grid count as dead."""
    padded = np.pad(cells, 1)
    h, w = cells.shape
    neighbours = sum(
        padded[1 + dr:1 + dr + h, 1 + dc:1 + dc + w]
        for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)
    )
    return ((neighbours == 3) | ((cells == 1) & (neighbours == 2))).astype(cells.dtype)


def initial_grid(width: int, height: int, offset: tuple[int, int] = (3, 3)) -> np.ndarray:
    cells = np.zeros((height, width), dtype=np.uint8)
    r, c = offset
    cells[r:r + PATTERN.shape[0], c:c + PATTERN.shape[1]] = PATTERN
    return cells


def draw(surface: pygame.Surface, cells: np.ndarray, size: int) -> None:
    surface.fill(COLOR_BACKGROUND)
    for r, c in zip(*np.nonzero(cells)):
        pygame.draw.rect(surface, COLOR_ALIVE, (c * size, r * size, size - 1, size - 1))


def main(width: int = 200, height: int = 100, cell_size: int = 6, fps: int = 30,
         max_frames: int | None = None) -> None:
    pygame.init()
    surface = pygame.display.set_mode((width * cell_size, height * cell_size))
    pygame.display.set_caption("John Conway's Game of Life")
    clock = pygame.time.Clock()
    cells = initial_grid(width, height)

    frame = 0
    running = True
    while running and (max_frames is None or frame < max_frames):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        draw(surface, cells, cell_size)
        pygame.display.update()
        cells = step(cells)
        clock.tick(fps)
        frame += 1
    pygame.quit()


if __name__ == "__main__":
    main()
