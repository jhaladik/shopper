import pygame
from src.settings import (
    TILE_SIZE, COLOR_BACKGROUND, COLOR_AISLE, COLOR_WALL
)
from src.store.shelf import Shelf
from src.store.display import Display
from src.store.checkout import Checkout


class StoreGrid:
    """The store layout grid managing all static elements."""

    def __init__(self, width_tiles: int, height_tiles: int):
        self.width_tiles = width_tiles
        self.height_tiles = height_tiles
        self.width = width_tiles * TILE_SIZE
        self.height = height_tiles * TILE_SIZE

        # Store elements
        self.shelves: list[Shelf] = []
        self.displays: list[Display] = []
        self.checkouts: list[Checkout] = []

        # Collision map: 0 = walkable, 1 = blocked
        self.collision_map = [[0] * width_tiles for _ in range(height_tiles)]

        # Entrance/exit position
        self.entrance = (1, height_tiles - 2)
        self.exit = (width_tiles - 2, height_tiles - 2)

    def add_shelf(self, x: int, y: int, width: int, height: int,
                  accessible_from: str = 'right') -> Shelf:
        """Add a shelf to the store.

        Args:
            accessible_from: Which side items can be accessed from.
                For vertical shelves: 'left', 'right', or 'both'
                For horizontal shelves: 'top', 'bottom', or 'both'
        """
        shelf_id = len(self.shelves)
        shelf = Shelf(shelf_id, x, y, width, height, accessible_from)
        self.shelves.append(shelf)
        self._mark_blocked(x, y, width, height)
        return shelf

    def add_display(self, x: int, y: int, width: int, height: int) -> Display:
        """Add a display to the store."""
        display = Display(x, y, width, height)
        self.displays.append(display)
        self._mark_blocked(x, y, width, height)
        return display

    def add_checkout(self, x: int, y: int) -> Checkout:
        """Add a checkout lane."""
        checkout_id = len(self.checkouts) + 1
        checkout = Checkout(checkout_id, x, y)
        self.checkouts.append(checkout)
        self._mark_blocked(x, y, 2, 3)
        return checkout

    def _mark_blocked(self, x: int, y: int, width: int, height: int):
        """Mark tiles as blocked in collision map."""
        for ty in range(y, min(y + height, self.height_tiles)):
            for tx in range(x, min(x + width, self.width_tiles)):
                if 0 <= tx < self.width_tiles and 0 <= ty < self.height_tiles:
                    self.collision_map[ty][tx] = 1

    def is_walkable(self, x: int, y: int) -> bool:
        """Check if a tile is walkable."""
        if x < 0 or x >= self.width_tiles or y < 0 or y >= self.height_tiles:
            return False
        return self.collision_map[y][x] == 0

    def is_position_walkable(self, px: float, py: float, radius: float) -> bool:
        """Check if a position (pixel coords) with given radius is walkable."""
        # Check 8 points around the circle (corners + edges)
        checks = [
            # Corners
            (px - radius, py - radius),
            (px + radius, py - radius),
            (px - radius, py + radius),
            (px + radius, py + radius),
            # Edges (cardinal directions)
            (px, py - radius),  # Top
            (px, py + radius),  # Bottom
            (px - radius, py),  # Left
            (px + radius, py),  # Right
        ]

        for check_x, check_y in checks:
            tile_x = int(check_x // TILE_SIZE)
            tile_y = int(check_y // TILE_SIZE)
            if not self.is_walkable(tile_x, tile_y):
                return False
        return True

    def get_obstacles(self) -> list[pygame.Rect]:
        """Get all obstacle rectangles for collision detection."""
        obstacles = []
        for shelf in self.shelves:
            obstacles.append(shelf.rect)
        for display in self.displays:
            obstacles.append(display.rect)
        for checkout in self.checkouts:
            obstacles.append(checkout.rect)
        return obstacles

    def get_all_items(self):
        """Get all items from all shelves."""
        items = []
        for shelf in self.shelves:
            items.extend(shelf.items)
        return items

    def update(self, dt: float):
        """Update store elements."""
        for checkout in self.checkouts:
            checkout.update(dt)

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0),
             shopping_list: list[str] = None):
        """Draw the store."""
        # Draw floor
        floor_rect = pygame.Rect(
            -camera_offset[0],
            -camera_offset[1],
            self.width,
            self.height
        )
        pygame.draw.rect(surface, COLOR_BACKGROUND, floor_rect)

        # Draw grid lines (subtle)
        for x in range(0, self.width, TILE_SIZE):
            pygame.draw.line(
                surface, COLOR_AISLE,
                (x - camera_offset[0], -camera_offset[1]),
                (x - camera_offset[0], self.height - camera_offset[1]),
                1
            )
        for y in range(0, self.height, TILE_SIZE):
            pygame.draw.line(
                surface, COLOR_AISLE,
                (-camera_offset[0], y - camera_offset[1]),
                (self.width - camera_offset[0], y - camera_offset[1]),
                1
            )

        # Draw walls
        wall_thickness = TILE_SIZE // 2
        walls = [
            pygame.Rect(-camera_offset[0], -camera_offset[1], self.width, wall_thickness),  # top
            pygame.Rect(-camera_offset[0], self.height - wall_thickness - camera_offset[1], self.width, wall_thickness),  # bottom
            pygame.Rect(-camera_offset[0], -camera_offset[1], wall_thickness, self.height),  # left
            pygame.Rect(self.width - wall_thickness - camera_offset[0], -camera_offset[1], wall_thickness, self.height),  # right
        ]
        for wall in walls:
            pygame.draw.rect(surface, COLOR_WALL, wall)

        # Draw store elements
        for shelf in self.shelves:
            shelf.draw(surface, camera_offset, shopping_list)
        for display in self.displays:
            display.draw(surface, camera_offset)
        for checkout in self.checkouts:
            checkout.draw(surface, camera_offset)
