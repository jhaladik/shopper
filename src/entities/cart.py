from src.store.item import Item
from src.settings import DEFAULT_CART_CAPACITY


class Cart:
    """Shopping cart with limited capacity."""

    def __init__(self, capacity: int = DEFAULT_CART_CAPACITY):
        self.capacity = capacity
        self.items: list[Item] = []

    def add_item(self, item: Item) -> bool:
        """Add item to cart. Returns False if cart is full."""
        if len(self.items) >= self.capacity:
            return False
        self.items.append(item)
        return True

    def remove_item(self, item: Item) -> bool:
        """Remove item from cart."""
        if item in self.items:
            self.items.remove(item)
            return True
        return False

    def clear(self):
        """Empty the cart."""
        self.items.clear()

    def get_item_names(self) -> list[str]:
        """Get names of items in cart."""
        return [item.name for item in self.items]

    def has_item(self, item_name: str) -> bool:
        """Check if cart contains item by name."""
        return item_name in self.get_item_names()

    def is_full(self) -> bool:
        """Check if cart is at capacity."""
        return len(self.items) >= self.capacity

    def is_empty(self) -> bool:
        """Check if cart is empty."""
        return len(self.items) == 0

    @property
    def count(self) -> int:
        """Number of items in cart."""
        return len(self.items)

    def __len__(self) -> int:
        return len(self.items)
