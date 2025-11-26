import pygame
from src.settings import COLOR_SHELF, TILE_SIZE
from src.store.item import Item


class Shelf:
    """A shelf unit in the store that contains items.

    Accessible sides determine where players can pick up items from.
    For vertical shelves (height > width): 'left', 'right', or 'both'
    For horizontal shelves (width > height): 'top', 'bottom', or 'both'
    """

    def __init__(self, shelf_id: int, x: int, y: int, width: int, height: int,
                 accessible_from: str = 'right'):
        self.shelf_id = shelf_id
        self.x = x * TILE_SIZE
        self.y = y * TILE_SIZE
        self.width = width * TILE_SIZE
        self.height = height * TILE_SIZE
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.items: list[Item] = []
        self._font = None

        # Which side items are accessible from
        # 'left', 'right', 'top', 'bottom', or 'both'
        self.accessible_from = accessible_from

        # Calculate access points (pixel positions where player can stand to get items)
        self.access_positions: list[tuple[float, float]] = []

    def add_item(self, item_name: str) -> Item:
        """Add an item to this shelf on the accessible side."""
        item_count = len(self.items)

        if self.height > self.width:
            # Vertical shelf - spread items vertically along the accessible edge
            num_items = item_count + 1
            spacing = self.height // (num_items + 1)
            item_y = self.y + spacing * num_items

            # Position item on accessible side edge
            if self.accessible_from == 'left':
                item_x = self.x + 4  # Near left edge
                access_x = self.x - TILE_SIZE // 2  # Stand to the left
            elif self.accessible_from == 'right':
                item_x = self.x + self.width - 4  # Near right edge
                access_x = self.x + self.width + TILE_SIZE // 2  # Stand to the right
            else:  # 'both' - default to right
                item_x = self.x + self.width - 4
                access_x = self.x + self.width + TILE_SIZE // 2

            access_y = item_y
        else:
            # Horizontal shelf - spread items horizontally along the accessible edge
            num_items = item_count + 1
            spacing = self.width // (num_items + 1)
            item_x = self.x + spacing * num_items

            # Position item on accessible side edge
            if self.accessible_from == 'top':
                item_y = self.y + 4  # Near top edge
                access_y = self.y - TILE_SIZE // 2  # Stand above
            elif self.accessible_from == 'bottom':
                item_y = self.y + self.height - 4  # Near bottom edge
                access_y = self.y + self.height + TILE_SIZE // 2  # Stand below
            else:  # 'both' - default to bottom
                item_y = self.y + self.height - 4
                access_y = self.y + self.height + TILE_SIZE // 2

            access_x = item_x

        item = Item(item_name, self.shelf_id, (item_x, item_y))
        item.access_position = (access_x, access_y)  # Store where to stand to get this item
        self.items.append(item)
        self.access_positions.append((access_x, access_y))
        return item

    def get_available_items(self) -> list[Item]:
        """Get items that haven't been collected."""
        return [item for item in self.items if not item.collected]

    def get_item_names(self) -> list[str]:
        """Get names of all items on this shelf."""
        return [item.name for item in self.items]

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0),
             shopping_list: list[str] = None):
        """Draw the shelf with item labels."""
        if self._font is None:
            self._font = pygame.font.Font(None, 16)

        draw_rect = pygame.Rect(
            self.x - camera_offset[0],
            self.y - camera_offset[1],
            self.width,
            self.height
        )

        # Check if shelf has items on shopping list that PLAYER can still collect
        has_needed_items = False
        if shopping_list:
            for item in self.items:
                # Check if available for player (not yet collected by player)
                if item.is_available_for('player') and item.name in shopping_list:
                    has_needed_items = True
                    break

        # Highlight shelf if it has needed items for player
        if has_needed_items:
            highlight_rect = draw_rect.inflate(6, 6)
            pygame.draw.rect(surface, (255, 255, 100), highlight_rect, 3)

        # Main shelf body
        pygame.draw.rect(surface, COLOR_SHELF, draw_rect)
        # Shelf border
        pygame.draw.rect(surface, (100, 60, 30), draw_rect, 2)

        # Draw item labels along the shelf
        for i, item in enumerate(self.items):
            item_x = item.x - camera_offset[0]
            item_y = item.y - camera_offset[1]

            # Determine if item is needed by player and still available
            is_needed = shopping_list and item.name in shopping_list
            is_available_for_player = item.is_available_for('player')

            if is_available_for_player:
                # Draw item marker
                if is_needed:
                    # Bright color for needed items
                    color = (50, 255, 50)
                    marker_color = (255, 215, 0)
                else:
                    # Dimmer for other items
                    color = (150, 150, 150)
                    marker_color = (180, 180, 180)

                # Draw marker dot
                pygame.draw.circle(surface, marker_color, (int(item_x), int(item_y)), 5)

                # Draw item name label
                text = self._font.render(item.name, True, color)

                # Position label next to shelf
                if self.width < self.height:
                    # Vertical shelf - label to the right
                    label_x = draw_rect.right + 4
                    label_y = item_y - 6
                else:
                    # Horizontal shelf - label above
                    label_x = item_x - text.get_width() // 2
                    label_y = draw_rect.top - 14

                # Background for readability
                bg_rect = pygame.Rect(label_x - 2, label_y - 1,
                                      text.get_width() + 4, text.get_height() + 2)
                pygame.draw.rect(surface, (40, 40, 40), bg_rect)

                surface.blit(text, (label_x, label_y))
            else:
                # Item collected - show faded
                pygame.draw.circle(surface, (80, 80, 80), (int(item_x), int(item_y)), 3)
