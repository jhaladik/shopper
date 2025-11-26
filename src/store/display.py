import pygame
from src.settings import COLOR_DISPLAY, TILE_SIZE


class Display:
    """A display stand/promotional area - acts as obstacle."""

    def __init__(self, x: int, y: int, width: int, height: int):
        self.x = x * TILE_SIZE
        self.y = y * TILE_SIZE
        self.width = width * TILE_SIZE
        self.height = height * TILE_SIZE
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0)):
        """Draw the display."""
        draw_rect = pygame.Rect(
            self.x - camera_offset[0],
            self.y - camera_offset[1],
            self.width,
            self.height
        )

        # Main display body
        pygame.draw.rect(surface, COLOR_DISPLAY, draw_rect)
        # Border
        pygame.draw.rect(surface, (70, 70, 70), draw_rect, 2)
        # Diagonal pattern to distinguish from shelves
        pygame.draw.line(
            surface, (120, 120, 120),
            (draw_rect.left + 5, draw_rect.top + 5),
            (draw_rect.right - 5, draw_rect.bottom - 5),
            2
        )
