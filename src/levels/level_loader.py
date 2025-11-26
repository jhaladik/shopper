import json
import os
from src.store.grid import StoreGrid
from src.systems.shopping_list import ShoppingListManager


class LevelLoader:
    """Loads and configures levels from JSON files."""

    def __init__(self, levels_dir: str = "levels"):
        self.levels_dir = levels_dir

    def load_level(self, level_number: int) -> dict:
        """Load a level configuration."""
        filename = os.path.join(self.levels_dir, f"level_{level_number}.json")

        if os.path.exists(filename):
            with open(filename, 'r') as f:
                return json.load(f)
        else:
            # Return default level if file doesn't exist
            return self.get_default_level(level_number)

    def get_default_level(self, level_number: int) -> dict:
        """Generate a default level configuration."""
        # Scale difficulty with level number
        base_size = 20
        size_increase = level_number * 5

        width = base_size + size_increase
        height = base_size + size_increase

        # More items and NPCs at higher levels
        num_items = 5 + level_number * 2
        num_npcs = 1 + level_number

        return {
            "name": f"Level {level_number}",
            "store": {
                "width": width,
                "height": height
            },
            "shelves": self._generate_shelf_layout(width, height, level_number),
            "displays": self._generate_display_layout(width, height, level_number),
            "checkouts": self._generate_checkout_layout(width, height),
            "items": {
                "count": num_items,
                "categories": None  # Use all categories
            },
            "npcs": num_npcs,
            "cart_capacity": 10,
            "dynamic_items": {
                "enabled": level_number > 1,
                "interval": max(20, 40 - level_number * 5),
                "max_items": level_number
            },
            "scoring": {
                "time_weight": 1.0,
                "distance_weight": 0.1,
                "items_weight": 100.0,
                "bonus_first": 500.0
            },
            "player_start": [2, height - 4],
            "ai_start": [4, height - 4]
        }

    def _generate_shelf_layout(self, width: int, height: int, level: int) -> list:
        """Generate shelf positions for a level with proper aisle access."""
        shelves = []

        # Standard aisle layout - pairs of shelves facing each other
        # Aisles need to be wide enough for AI body (at least 4 tiles for safe navigation)
        aisle_width = 4  # Space between shelf pairs for aisle
        shelf_length = min(8, height - 10)

        # Item pools for variety
        item_pools = [
            ["Milk", "Cheese", "Yogurt", "Butter"],
            ["Bread", "Rolls", "Bagels", "Muffins"],
            ["Apples", "Bananas", "Oranges", "Grapes"],
            ["Chicken", "Beef", "Fish", "Pork"],
            ["Rice", "Pasta", "Cereal", "Oats"],
            ["Water", "Juice", "Soda", "Tea"],
            ["Chips", "Cookies", "Candy", "Nuts"],
            ["Eggs", "Cream", "Milk", "Cheese"],
        ]

        x = 3
        shelf_pair = 0
        while x < width - 6:
            items = item_pools[shelf_pair % len(item_pools)][:3]

            # Left shelf of pair - accessible from RIGHT (into aisle)
            shelves.append({
                "x": x,
                "y": 3,
                "width": 1,
                "height": shelf_length,
                "accessible_from": "right",
                "items": items
            })

            # Right shelf of pair - accessible from LEFT (into aisle)
            shelves.append({
                "x": x + aisle_width + 1,
                "y": 3,
                "width": 1,
                "height": shelf_length,
                "accessible_from": "left",
                "items": item_pools[(shelf_pair + 1) % len(item_pools)][:3]
            })

            x += aisle_width + 5  # Move to next aisle pair with gap between pairs
            shelf_pair += 2

        return shelves

    def _generate_display_layout(self, width: int, height: int, level: int) -> list:
        """Generate display positions."""
        displays = []

        # Add some promotional displays
        if level > 0:
            displays.append({
                "x": width // 2 - 1,
                "y": height // 2 - 1,
                "width": 2,
                "height": 2
            })

        return displays

    def _generate_checkout_layout(self, width: int, height: int) -> list:
        """Generate checkout positions."""
        checkouts = []

        # Place checkouts at the bottom/exit
        num_checkouts = max(2, width // 10)
        spacing = width // (num_checkouts + 1)

        for i in range(num_checkouts):
            checkouts.append({
                "x": spacing * (i + 1),
                "y": height - 5
            })

        return checkouts

    def build_store(self, level_config: dict) -> StoreGrid:
        """Build a store grid from level configuration."""
        store_cfg = level_config['store']
        store = StoreGrid(store_cfg['width'], store_cfg['height'])

        # Add shelves
        for shelf_cfg in level_config.get('shelves', []):
            shelf = store.add_shelf(
                shelf_cfg['x'],
                shelf_cfg['y'],
                shelf_cfg['width'],
                shelf_cfg['height'],
                shelf_cfg.get('accessible_from', 'right')  # Default to right side
            )
            # Add items to shelf
            for item_name in shelf_cfg.get('items', []):
                shelf.add_item(item_name)

        # Add displays
        for display_cfg in level_config.get('displays', []):
            store.add_display(
                display_cfg['x'],
                display_cfg['y'],
                display_cfg['width'],
                display_cfg['height']
            )

        # Add checkouts
        for checkout_cfg in level_config.get('checkouts', []):
            store.add_checkout(checkout_cfg['x'], checkout_cfg['y'])

        return store

    def generate_shopping_list(self, level_config: dict,
                                shopping_manager: ShoppingListManager) -> list[str]:
        """Generate shopping list for level."""
        items_cfg = level_config.get('items', {})
        count = items_cfg.get('count', 5)
        categories = items_cfg.get('categories', None)

        return shopping_manager.generate_shopping_list(count, categories)
