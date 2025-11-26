import pygame
from src.settings import COLOR_CHECKOUT, TILE_SIZE, CHECKOUT_TIME


class Checkout:
    """Checkout lane where players complete their shopping."""

    def __init__(self, checkout_id: int, x: int, y: int, width: int = 2, height: int = 3):
        self.checkout_id = checkout_id
        self.x = x * TILE_SIZE
        self.y = y * TILE_SIZE
        self.width = width * TILE_SIZE
        self.height = height * TILE_SIZE
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

        # Interaction zone (where player stands to checkout)
        self.interaction_rect = pygame.Rect(
            self.x - TILE_SIZE,
            self.y,
            TILE_SIZE,
            self.height
        )

        # Checkout state
        self.in_use_by = None  # 'player' or 'ai'
        self.checkout_timer = 0.0
        self.checkout_complete = False

    def start_checkout(self, user: str):
        """Begin checkout process."""
        self.in_use_by = user
        self.checkout_timer = CHECKOUT_TIME
        self.checkout_complete = False

    def update(self, dt: float) -> bool:
        """Update checkout timer. Returns True if checkout just completed."""
        if self.in_use_by and self.checkout_timer > 0:
            self.checkout_timer -= dt
            if self.checkout_timer <= 0:
                self.checkout_complete = True
                return True
        return False

    def reset(self):
        """Reset checkout state."""
        self.in_use_by = None
        self.checkout_timer = 0.0
        self.checkout_complete = False

    def is_available(self) -> bool:
        """Check if checkout is available."""
        return self.in_use_by is None

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0)):
        """Draw the checkout lane."""
        draw_rect = pygame.Rect(
            self.x - camera_offset[0],
            self.y - camera_offset[1],
            self.width,
            self.height
        )

        # Main checkout body
        color = COLOR_CHECKOUT if self.is_available() else (150, 150, 50)
        pygame.draw.rect(surface, color, draw_rect)
        pygame.draw.rect(surface, (30, 100, 30), draw_rect, 3)

        # Draw checkout number
        font = pygame.font.Font(None, 24)
        text = font.render(str(self.checkout_id), True, (255, 255, 255))
        text_rect = text.get_rect(center=draw_rect.center)
        surface.blit(text, text_rect)

        # Draw progress bar if in use
        if self.in_use_by and self.checkout_timer > 0:
            bar_width = self.width - 10
            bar_height = 8
            progress = 1 - (self.checkout_timer / CHECKOUT_TIME)

            bar_rect = pygame.Rect(
                draw_rect.x + 5,
                draw_rect.bottom - 15,
                bar_width,
                bar_height
            )
            pygame.draw.rect(surface, (50, 50, 50), bar_rect)
            pygame.draw.rect(
                surface, (100, 255, 100),
                (bar_rect.x, bar_rect.y, int(bar_width * progress), bar_height)
            )
