import pygame
from src.settings import COLOR_ITEM, TILE_SIZE


class Item:
    """Represents an item that can be collected from a shelf.

    Items can be collected by BOTH player and AI independently
    (like a real store with multiple items on the shelf).
    """

    def __init__(self, name: str, shelf_id: int, position: tuple[float, float]):
        self.name = name
        self.shelf_id = shelf_id
        self.x, self.y = position

        # Track collection separately for player and AI
        self.collected_by_player = False
        self.collected_by_ai = False

        # Position where player should stand to pick up this item (set by Shelf)
        self.access_position: tuple[float, float] | None = None

    @property
    def position(self) -> tuple[float, float]:
        return (self.x, self.y)

    @property
    def collected(self) -> bool:
        """Item is fully collected when BOTH have taken it."""
        return self.collected_by_player and self.collected_by_ai

    def is_collected_by(self, collector: str) -> bool:
        """Check if a specific collector has picked up this item."""
        if collector == 'player':
            return self.collected_by_player
        elif collector == 'ai':
            return self.collected_by_ai
        return False

    def is_available_for(self, collector: str) -> bool:
        """Check if item is still available for a collector."""
        return not self.is_collected_by(collector)

    def get_access_position(self) -> tuple[float, float]:
        """Get the position where a player should stand to collect this item."""
        if self.access_position:
            return self.access_position
        # Fallback to item position if no access point defined
        return self.position

    def collect(self, collector: str):
        """Mark item as collected by player or AI."""
        if collector == 'player':
            self.collected_by_player = True
        elif collector == 'ai':
            self.collected_by_ai = True

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0)):
        """Draw item indicator on shelf."""
        # Only hide if BOTH have collected
        if self.collected:
            return

        draw_x = self.x - camera_offset[0]
        draw_y = self.y - camera_offset[1]

        # Different colors based on who has collected
        if self.collected_by_player and not self.collected_by_ai:
            # Player got it, AI can still get it - show in red tint
            color = (255, 150, 150)
            border = (200, 100, 100)
        elif self.collected_by_ai and not self.collected_by_player:
            # AI got it, player can still get it - show in blue tint
            color = (150, 150, 255)
            border = (100, 100, 200)
        else:
            # Neither has it - gold
            color = COLOR_ITEM
            border = (200, 170, 0)

        pygame.draw.circle(surface, color, (int(draw_x), int(draw_y)), 6)
        pygame.draw.circle(surface, border, (int(draw_x), int(draw_y)), 6, 2)
