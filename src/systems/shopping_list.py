import random


class ShoppingListManager:
    """Manages shopping lists and dynamic item additions."""

    # Common grocery items
    ITEM_CATEGORIES = {
        'produce': ['Apples', 'Bananas', 'Oranges', 'Tomatoes', 'Lettuce', 'Carrots', 'Onions', 'Potatoes'],
        'dairy': ['Milk', 'Cheese', 'Yogurt', 'Butter', 'Eggs', 'Cream'],
        'meat': ['Chicken', 'Beef', 'Pork', 'Fish', 'Bacon', 'Sausages'],
        'bakery': ['Bread', 'Rolls', 'Bagels', 'Muffins', 'Croissants'],
        'frozen': ['Ice Cream', 'Pizza', 'Vegetables', 'Fries', 'Fish Sticks'],
        'beverages': ['Water', 'Juice', 'Soda', 'Coffee', 'Tea'],
        'snacks': ['Chips', 'Cookies', 'Crackers', 'Candy', 'Nuts'],
        'pantry': ['Rice', 'Pasta', 'Cereal', 'Soup', 'Sauce', 'Oil'],
    }

    def __init__(self):
        self.all_items = []
        for items in self.ITEM_CATEGORIES.values():
            self.all_items.extend(items)

        # Dynamic item settings
        self.dynamic_enabled = False
        self.dynamic_interval = 30.0  # seconds
        self.dynamic_timer = 0.0
        self.max_dynamic_items = 3

    def generate_shopping_list(self, count: int, categories: list[str] | None = None) -> list[str]:
        """Generate a random shopping list."""
        available_items = []

        if categories:
            for cat in categories:
                if cat in self.ITEM_CATEGORIES:
                    available_items.extend(self.ITEM_CATEGORIES[cat])
        else:
            available_items = self.all_items.copy()

        # Don't pick more items than available
        count = min(count, len(available_items))

        return random.sample(available_items, count)

    def configure_dynamic(self, enabled: bool, interval: float = 30.0, max_items: int = 3):
        """Configure dynamic item additions."""
        self.dynamic_enabled = enabled
        self.dynamic_interval = interval
        self.dynamic_timer = interval  # Start countdown
        self.max_dynamic_items = max_items
        self._dynamic_items_added = 0

    def update(self, dt: float) -> str | None:
        """Update and possibly return a new item to add."""
        if not self.dynamic_enabled:
            return None

        if self._dynamic_items_added >= self.max_dynamic_items:
            return None

        self.dynamic_timer -= dt
        if self.dynamic_timer <= 0:
            self.dynamic_timer = self.dynamic_interval
            self._dynamic_items_added += 1
            return random.choice(self.all_items)

        return None

    def reset(self):
        """Reset dynamic item state."""
        self.dynamic_timer = self.dynamic_interval
        self._dynamic_items_added = 0
