"""Snake with pygame.  Arrow keys steer; hitting a wall or yourself ends the game.

    python snake.py
"""
from __future__ import annotations

import random

import pygame
import pygame.freetype


class Colors:
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    RED = (213, 50, 80)


LEFT, UP, RIGHT, DOWN = (-1, 0), (0, -1), (1, 0), (0, 1)
KEYS = {pygame.K_LEFT: LEFT, pygame.K_UP: UP, pygame.K_RIGHT: RIGHT, pygame.K_DOWN: DOWN}


class Snake:
    """The snake lives on a grid; positions are (column, row)."""

    def __init__(self, start: tuple[int, int]):
        self.cells = [start]          # head first
        self.direction = LEFT         # direction of the last move
        self._next = LEFT             # direction requested for the next move

    @property
    def head(self) -> tuple[int, int]:
        return self.cells[0]

    def steer(self, direction: tuple[int, int]) -> None:
        """Request a direction; reversing straight into the neck is ignored."""
        if (direction[0] + self.direction[0], direction[1] + self.direction[1]) != (0, 0):
            self._next = direction

    def move(self, grow: bool) -> None:
        self.direction = self._next
        head = (self.head[0] + self.direction[0], self.head[1] + self.direction[1])
        self.cells.insert(0, head)
        if not grow:
            self.cells.pop()


class Field:
    def __init__(self, columns: int = 30, rows: int = 20, block: int = 20, speed: int = 10):
        pygame.init()
        pygame.freetype.init()
        self.columns, self.rows, self.block, self.speed = columns, rows, block, speed
        self.screen = pygame.display.set_mode((columns * block, rows * block))
        pygame.display.set_caption("Snake")
        self.font = pygame.freetype.SysFont("dejavusans", 24)
        self.clock = pygame.time.Clock()
        self.snake = Snake((columns // 2, rows // 2))
        self.food = self.new_food()
        self.score = 0

    def new_food(self) -> tuple[int, int]:
        free = [(c, r) for c in range(self.columns) for r in range(self.rows)
                if (c, r) not in self.snake.cells]
        return random.choice(free)

    def is_dead(self) -> bool:
        c, r = self.snake.head
        return not (0 <= c < self.columns and 0 <= r < self.rows) or self.snake.head in self.snake.cells[1:]

    def tick(self) -> bool:
        """Advance one step; returns False when the game is over."""
        ate = self.snake.head[0] + self.snake._next[0], self.snake.head[1] + self.snake._next[1]
        eating = ate == self.food
        self.snake.move(grow=eating)
        if eating:
            self.score += 1
            self.food = self.new_food()
        return not self.is_dead()

    def draw(self) -> None:
        self.screen.fill(Colors.BLACK)
        b = self.block
        pygame.draw.rect(self.screen, Colors.RED, (self.food[0] * b, self.food[1] * b, b, b))
        for c, r in self.snake.cells:
            pygame.draw.rect(self.screen, Colors.WHITE, (c * b, r * b, b, b))
        self.font.render_to(self.screen, (4, 4), str(self.score), Colors.WHITE, Colors.BLACK)
        pygame.display.update()

    def run(self) -> int:
        alive = True
        while alive:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    alive = False
                elif event.type == pygame.KEYDOWN and event.key in KEYS:
                    self.snake.steer(KEYS[event.key])
            if alive:
                alive = self.tick()
                self.draw()
                self.clock.tick(self.speed)
        pygame.quit()
        return self.score


if __name__ == "__main__":
    print("Final score:", Field().run())
