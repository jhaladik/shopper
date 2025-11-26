import pygame
from src.settings import (
    PLAYER_SIZE, PLAYER_SPEED, COLOR_PLAYER, PICKUP_RADIUS, DEFAULT_CART_CAPACITY
)
from src.entities.cart import Cart


class Player:
    """Human-controlled player entity."""

    def __init__(self, x: float, y: float, cart_capacity: int = DEFAULT_CART_CAPACITY):
        self.x = x
        self.y = y
        self.radius = PLAYER_SIZE
        self.speed = PLAYER_SPEED
        self.color = COLOR_PLAYER

        # Movement
        self.vx = 0.0
        self.vy = 0.0

        # Bump velocity (from collisions, decays over time)
        self.bump_vx = 0.0
        self.bump_vy = 0.0

        # Shopping
        self.cart = Cart(cart_capacity)
        self.shopping_list: list[str] = []
        self.checked_out_items: list[str] = []

        # State
        self.is_checking_out = False
        self.finished = False
        self.distance_traveled = 0.0

    @property
    def position(self) -> tuple[float, float]:
        return (self.x, self.y)

    @property
    def rect(self) -> pygame.Rect:
        """Get bounding rect for collision."""
        return pygame.Rect(
            self.x - self.radius,
            self.y - self.radius,
            self.radius * 2,
            self.radius * 2
        )

    def set_shopping_list(self, items: list[str]):
        """Set the shopping list."""
        self.shopping_list = items.copy()

    def get_remaining_items(self) -> list[str]:
        """Get items still needed."""
        cart_items = self.cart.get_item_names()
        remaining = []
        for item in self.shopping_list:
            if item not in cart_items and item not in self.checked_out_items:
                remaining.append(item)
        return remaining

    def items_remaining_count(self) -> int:
        """Number of items still to collect."""
        return len(self.get_remaining_items())

    def handle_input(self, keys):
        """Process keyboard input for movement."""
        self.vx = 0.0
        self.vy = 0.0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vx = -self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.vy = -self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.vy = self.speed

        # Normalize diagonal movement
        if self.vx != 0 and self.vy != 0:
            factor = 0.707  # 1/sqrt(2)
            self.vx *= factor
            self.vy *= factor

    def update(self, dt: float, collision_check):
        """Update player position with collision detection."""
        if self.is_checking_out or self.finished:
            return

        # Apply bump velocity decay
        decay = 0.9 ** (dt * 60)  # Decay factor
        self.bump_vx *= decay
        self.bump_vy *= decay

        # Zero out very small bump velocities
        if abs(self.bump_vx) < 1:
            self.bump_vx = 0
        if abs(self.bump_vy) < 1:
            self.bump_vy = 0

        # Calculate new position (normal velocity + bump velocity)
        total_vx = self.vx + self.bump_vx
        total_vy = self.vy + self.bump_vy
        new_x = self.x + total_vx * dt
        new_y = self.y + total_vy * dt

        # Track distance
        dx = new_x - self.x
        dy = new_y - self.y

        # Try X movement
        if collision_check(new_x, self.y, self.radius):
            self.x = new_x

        # Try Y movement
        if collision_check(self.x, new_y, self.radius):
            self.y = new_y

        # Update distance traveled
        actual_dx = self.x - (self.x - dx)
        actual_dy = self.y - (self.y - dy)
        self.distance_traveled += (actual_dx**2 + actual_dy**2) ** 0.5

    def try_pickup_item(self, item) -> bool:
        """Try to pick up an item if in range and needed."""
        # Check if item is available for player (not already collected by player)
        if not item.is_available_for('player'):
            return False

        # Check if item is on shopping list and not already in cart
        if item.name not in self.shopping_list:
            return False

        if self.cart.has_item(item.name):
            return False

        if item.name in self.checked_out_items:
            return False

        # Check distance
        dx = item.x - self.x
        dy = item.y - self.y
        distance = (dx**2 + dy**2) ** 0.5

        if distance <= PICKUP_RADIUS:
            if self.cart.add_item(item):
                item.collect('player')
                return True

        return False

    def checkout(self) -> list[str]:
        """Process checkout - return items that were checked out."""
        items = self.cart.get_item_names()
        self.checked_out_items.extend(items)
        self.cart.clear()
        return items

    def has_completed_shopping(self) -> bool:
        """Check if all shopping list items have been checked out."""
        for item in self.shopping_list:
            if item not in self.checked_out_items:
                return False
        return True

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0)):
        """Draw the player."""
        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw player body
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius)
        pygame.draw.circle(surface, (0, 50, 150), (draw_x, draw_y), self.radius, 3)

        # Draw direction indicator
        if self.vx != 0 or self.vy != 0:
            # Normalize velocity for indicator
            mag = (self.vx**2 + self.vy**2) ** 0.5
            if mag > 0:
                nx, ny = self.vx / mag, self.vy / mag
                end_x = draw_x + int(nx * self.radius * 0.8)
                end_y = draw_y + int(ny * self.radius * 0.8)
                pygame.draw.line(surface, (255, 255, 255), (draw_x, draw_y), (end_x, end_y), 3)

        # Draw cart indicator
        cart_count = len(self.cart)
        if cart_count > 0:
            font = pygame.font.Font(None, 20)
            text = font.render(str(cart_count), True, (255, 255, 255))
            text_rect = text.get_rect(center=(draw_x, draw_y - self.radius - 10))
            pygame.draw.rect(surface, (50, 50, 50), text_rect.inflate(6, 4))
            surface.blit(text, text_rect)
