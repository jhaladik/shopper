import pygame
import random
import heapq
from src.settings import (
    AI_SPEED, COLOR_AI_OPPONENT, PLAYER_SIZE, PICKUP_RADIUS, TILE_SIZE,
    DEFAULT_CART_CAPACITY
)
from src.entities.cart import Cart


class AIOpponent:
    """AI-controlled opponent that competes against the player."""

    def __init__(self, x: float, y: float, cart_capacity: int = DEFAULT_CART_CAPACITY):
        self.x = x
        self.y = y
        self.radius = PLAYER_SIZE
        self.speed = AI_SPEED
        self.color = COLOR_AI_OPPONENT

        # Movement
        self.vx = 0.0
        self.vy = 0.0

        # Bump velocity (from collisions, decays over time)
        self.bump_vx = 0.0
        self.bump_vy = 0.0

        # Pathfinding
        self.current_path: list[tuple[int, int]] = []
        self.target_position: tuple[float, float] | None = None
        self.path_index = 0
        self.recalculate_timer = 0.0

        # Shopping
        self.cart = Cart(cart_capacity)
        self.shopping_list: list[str] = []
        self.checked_out_items: list[str] = []
        self.target_item = None
        self.target_checkout = None

        # State
        self.is_checking_out = False
        self.finished = False
        self.distance_traveled = 0.0

        # Stuck detection
        self.prev_x = x
        self.prev_y = y
        self.stuck_timer = 0.0
        self.stuck_count = 0  # How many times stuck recently
        self.wait_timer = 0.0  # Wait before retrying when stuck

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

    def _create_inflated_collision_map(self, collision_map: list[list[int]]) -> list[list[int]]:
        """Create collision map that accounts for AI body radius.

        Tiles near obstacles are marked as blocked if AI body wouldn't fit.
        """
        if not collision_map:
            return []

        height = len(collision_map)
        width = len(collision_map[0]) if height > 0 else 0

        # How many tiles to inflate (based on radius vs tile size)
        # AI radius is 14px, tile is 32px - inflate by 1 for safe clearance
        inflate_amount = 1

        # Create new map
        inflated = [[0] * width for _ in range(height)]

        # Copy original blocked tiles and inflate them
        for y in range(height):
            for x in range(width):
                if collision_map[y][x] == 1:
                    # Mark this tile and neighbors as blocked
                    for dy in range(-inflate_amount, inflate_amount + 1):
                        for dx in range(-inflate_amount, inflate_amount + 1):
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < width and 0 <= ny < height:
                                inflated[ny][nx] = 1

        return inflated

    def _find_path(self, start: tuple[int, int], goal: tuple[int, int],
                   collision_map: list[list[int]]) -> list[tuple[int, int]]:
        """A* pathfinding with diagonal movement support and body size awareness."""
        if not collision_map:
            return []

        # Use inflated collision map to account for AI body size
        inflated_map = self._create_inflated_collision_map(collision_map)

        height = len(inflated_map)
        width = len(inflated_map[0]) if height > 0 else 0

        def heuristic(a, b):
            # Diagonal distance heuristic
            dx = abs(a[0] - b[0])
            dy = abs(a[1] - b[1])
            return max(dx, dy) + 0.414 * min(dx, dy)

        def is_walkable(x, y):
            """Check if tile is walkable in inflated map."""
            if not (0 <= x < width and 0 <= y < height):
                return False
            return inflated_map[y][x] == 0

        def get_neighbors(pos):
            neighbors = []
            # Cardinal directions (cost 1.0)
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                nx, ny = pos[0] + dx, pos[1] + dy
                if is_walkable(nx, ny):
                    neighbors.append(((nx, ny), 1.0))

            # Diagonal directions (cost 1.414)
            for dx, dy in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
                nx, ny = pos[0] + dx, pos[1] + dy
                if is_walkable(nx, ny):
                    # Check that we can actually move diagonally (no corner cutting)
                    if is_walkable(pos[0] + dx, pos[1]) and is_walkable(pos[0], pos[1] + dy):
                        neighbors.append(((nx, ny), 1.414))

            return neighbors

        # Check if start/goal are valid in inflated map
        # If not, try to find nearest valid position
        if not is_walkable(start[0], start[1]):
            start = self._find_nearest_walkable_in_map(start[0], start[1], inflated_map)
            if not start:
                return []

        if not is_walkable(goal[0], goal[1]):
            goal = self._find_nearest_walkable_in_map(goal[0], goal[1], inflated_map)
            if not goal:
                return []

        open_set = [(0, start)]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: heuristic(start, goal)}
        visited = set()

        while open_set:
            _, current = heapq.heappop(open_set)

            if current in visited:
                continue
            visited.add(current)

            if current == goal:
                # Reconstruct path
                path = [current]
                while current in came_from:
                    current = came_from[current]
                    path.append(current)
                path.reverse()
                return path

            for neighbor, cost in get_neighbors(current):
                if neighbor in visited:
                    continue

                tentative_g = g_score[current] + cost

                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

        return []  # No path found

    def _find_nearest_walkable_in_map(self, target_x: int, target_y: int,
                                       collision_map: list[list[int]]) -> tuple[int, int] | None:
        """Find nearest walkable tile in given collision map."""
        height = len(collision_map)
        width = len(collision_map[0]) if height > 0 else 0

        if (0 <= target_x < width and 0 <= target_y < height and
            collision_map[target_y][target_x] == 0):
            return (target_x, target_y)

        for radius in range(1, max(width, height)):
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    if abs(dx) != radius and abs(dy) != radius:
                        continue
                    nx, ny = target_x + dx, target_y + dy
                    if (0 <= nx < width and 0 <= ny < height and
                        collision_map[ny][nx] == 0):
                        return (nx, ny)
        return None

    def decide_action(self, store_grid, items):
        """Decide what to do next - find item or go to checkout."""
        remaining = self.get_remaining_items()

        # If cart is full or we have all remaining items, go to checkout
        if self.cart.is_full() or (not remaining and not self.cart.is_empty()):
            self._target_checkout(store_grid)
            return

        # Find nearest needed item that's still available for AI
        nearest_item = None
        nearest_dist = float('inf')

        for item in items:
            # Check if AI can still collect this item
            if not item.is_available_for('ai'):
                continue
            if item.name not in remaining:
                continue

            dx = item.x - self.x
            dy = item.y - self.y
            dist = (dx**2 + dy**2) ** 0.5

            if dist < nearest_dist:
                nearest_dist = dist
                nearest_item = item

        if nearest_item:
            self.target_item = nearest_item
            # Use access position (where to stand) instead of item position (on shelf)
            self.target_position = nearest_item.get_access_position()
            self._calculate_path(store_grid.collision_map)
        elif not self.cart.is_empty():
            self._target_checkout(store_grid)

    def _target_checkout(self, store_grid):
        """Set target to nearest available checkout."""
        nearest_checkout = None
        nearest_dist = float('inf')

        for checkout in store_grid.checkouts:
            if checkout.is_available() or checkout.in_use_by == 'ai':
                cx = checkout.x + checkout.width // 2
                cy = checkout.y + checkout.height // 2
                dx = cx - self.x
                dy = cy - self.y
                dist = (dx**2 + dy**2) ** 0.5

                if dist < nearest_dist:
                    nearest_dist = dist
                    nearest_checkout = checkout

        if nearest_checkout:
            self.target_checkout = nearest_checkout
            # Target the interaction zone
            self.target_position = (
                nearest_checkout.x - TILE_SIZE // 2,
                nearest_checkout.y + nearest_checkout.height // 2
            )
            self._calculate_path(store_grid.collision_map)

    def _find_nearest_walkable(self, target_x: int, target_y: int,
                                collision_map: list[list[int]]) -> tuple[int, int] | None:
        """Find the nearest walkable tile to target position."""
        height = len(collision_map)
        width = len(collision_map[0]) if height > 0 else 0

        # If target is already walkable, return it
        if (0 <= target_x < width and 0 <= target_y < height and
            collision_map[target_y][target_x] == 0):
            return (target_x, target_y)

        # Search in expanding radius for walkable tile
        for radius in range(1, max(width, height)):
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    if abs(dx) != radius and abs(dy) != radius:
                        continue  # Only check perimeter
                    nx, ny = target_x + dx, target_y + dy
                    if (0 <= nx < width and 0 <= ny < height and
                        collision_map[ny][nx] == 0):
                        return (nx, ny)
        return None

    def _calculate_path(self, collision_map):
        """Calculate path to target position."""
        if not self.target_position:
            return

        start = (int(self.x // TILE_SIZE), int(self.y // TILE_SIZE))
        goal = (int(self.target_position[0] // TILE_SIZE),
                int(self.target_position[1] // TILE_SIZE))

        # Find walkable tile near goal (items are on shelves which are blocked)
        walkable_goal = self._find_nearest_walkable(goal[0], goal[1], collision_map)
        if walkable_goal:
            goal = walkable_goal

        # Also ensure start is walkable
        walkable_start = self._find_nearest_walkable(start[0], start[1], collision_map)
        if walkable_start:
            start = walkable_start

        self.current_path = self._find_path(start, goal, collision_map)
        self.path_index = 1 if len(self.current_path) > 1 else 0

    def update(self, dt: float, collision_check, store_grid, items):
        """Update AI position and behavior."""
        if self.is_checking_out or self.finished:
            return

        # If waiting after being stuck, count down
        if self.wait_timer > 0:
            self.wait_timer -= dt
            # During wait, move backwards/sideways to clear the path
            import random
            import math
            if self.wait_timer > 0.3:
                # Move in a random direction to get unstuck
                angle = random.random() * math.pi * 2
                self.vx = math.cos(angle) * self.speed * 0.5
                self.vy = math.sin(angle) * self.speed * 0.5
            else:
                self.vx = 0
                self.vy = 0
            # Skip normal pathfinding while waiting
            # Still apply movement below
        else:
            # Periodically reconsider action
            self.recalculate_timer -= dt
            if self.recalculate_timer <= 0:
                self.decide_action(store_grid, items)
                self.recalculate_timer = 0.5  # Reconsider every 0.5 seconds

        # Follow path (only if not in wait mode)
        if self.wait_timer <= 0 and self.current_path and self.path_index < len(self.current_path):
            target_tile = self.current_path[self.path_index]
            is_last_waypoint = (self.path_index == len(self.current_path) - 1)

            if is_last_waypoint and self.target_position:
                # For final waypoint, move to exact target position
                target_x, target_y = self.target_position
            else:
                # For intermediate waypoints, move to tile center
                target_x = target_tile[0] * TILE_SIZE + TILE_SIZE // 2
                target_y = target_tile[1] * TILE_SIZE + TILE_SIZE // 2

            dx = target_x - self.x
            dy = target_y - self.y
            dist = (dx**2 + dy**2) ** 0.5

            # Threshold for reaching waypoint
            threshold = PICKUP_RADIUS // 2 if is_last_waypoint else TILE_SIZE // 2

            if dist < threshold:
                # Reached this waypoint, move to next
                self.path_index += 1
            elif dist > 0:
                # Move towards target
                self.vx = (dx / dist) * self.speed
                self.vy = (dy / dist) * self.speed
        elif self.target_position:
            # Path complete but not at target - move directly to target
            dx = self.target_position[0] - self.x
            dy = self.target_position[1] - self.y
            dist = (dx**2 + dy**2) ** 0.5

            if dist > PICKUP_RADIUS // 2:
                self.vx = (dx / dist) * self.speed
                self.vy = (dy / dist) * self.speed
            else:
                self.vx = 0
                self.vy = 0
        else:
            self.vx = 0
            self.vy = 0

        # Apply bump velocity decay
        decay = 0.9 ** (dt * 60)
        self.bump_vx *= decay
        self.bump_vy *= decay

        if abs(self.bump_vx) < 1:
            self.bump_vx = 0
        if abs(self.bump_vy) < 1:
            self.bump_vy = 0

        # Apply movement with collision (normal velocity + bump velocity)
        total_vx = self.vx + self.bump_vx
        total_vy = self.vy + self.bump_vy
        new_x = self.x + total_vx * dt
        new_y = self.y + total_vy * dt

        old_x, old_y = self.x, self.y

        if collision_check(new_x, self.y, self.radius):
            self.x = new_x
        if collision_check(self.x, new_y, self.radius):
            self.y = new_y

        # Track distance
        dx = self.x - old_x
        dy = self.y - old_y
        self.distance_traveled += (dx**2 + dy**2) ** 0.5

        # Stuck detection - if AI isn't moving despite trying to
        moved_dist = ((self.x - self.prev_x)**2 + (self.y - self.prev_y)**2) ** 0.5
        has_velocity = abs(self.vx) > 0.1 or abs(self.vy) > 0.1 or abs(self.bump_vx) > 10 or abs(self.bump_vy) > 10

        if has_velocity and moved_dist < 2.0 and self.wait_timer <= 0:
            self.stuck_timer += dt
            if self.stuck_timer > 0.3:  # Stuck for 0.3 seconds
                self.stuck_count += 1
                self.stuck_timer = 0.0

                # If stuck multiple times, wait longer and move randomly
                if self.stuck_count >= 3:
                    self.wait_timer = 0.8  # Wait and wander
                    self.stuck_count = 0
                else:
                    self.wait_timer = 0.4  # Short wait

                # Force recalculation of path after wait
                self.recalculate_timer = 0.0
                self.current_path = []

                # Give a random bump to help get unstuck
                import random
                import math
                angle = random.random() * math.pi * 2
                self.bump_vx = math.cos(angle) * 150
                self.bump_vy = math.sin(angle) * 150
        elif moved_dist > 5.0:
            # Moving well, reset stuck count
            self.stuck_timer = 0.0
            if self.stuck_count > 0:
                self.stuck_count -= 1

        self.prev_x = self.x
        self.prev_y = self.y

    def try_pickup_item(self, item) -> bool:
        """Try to pick up an item if in range and needed."""
        # Check if item is available for AI (not already collected by AI)
        if not item.is_available_for('ai'):
            return False

        if item.name not in self.shopping_list:
            return False

        if self.cart.has_item(item.name):
            return False

        if item.name in self.checked_out_items:
            return False

        # Check distance to item's access position (where we should stand)
        # This is more accurate than checking distance to item on shelf
        access_pos = item.get_access_position()
        dx = access_pos[0] - self.x
        dy = access_pos[1] - self.y
        distance_to_access = (dx**2 + dy**2) ** 0.5

        # Also check direct distance to item (for cases without access position)
        dx_item = item.x - self.x
        dy_item = item.y - self.y
        distance_to_item = (dx_item**2 + dy_item**2) ** 0.5

        # Can pickup if near the access point OR directly near the item
        if distance_to_access <= PICKUP_RADIUS or distance_to_item <= PICKUP_RADIUS:
            if self.cart.add_item(item):
                item.collect('ai')
                if item == self.target_item:
                    self.target_item = None
                return True

        return False

    def checkout(self) -> list[str]:
        """Process checkout."""
        items = self.cart.get_item_names()
        self.checked_out_items.extend(items)
        self.cart.clear()
        self.target_checkout = None
        return items

    def has_completed_shopping(self) -> bool:
        """Check if all shopping list items have been checked out."""
        for item in self.shopping_list:
            if item not in self.checked_out_items:
                return False
        return True

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0)):
        """Draw the AI opponent."""
        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw path (A* visualization)
        if self.current_path and len(self.current_path) > 1:
            path_points = []
            for i, tile in enumerate(self.current_path):
                px = tile[0] * TILE_SIZE + TILE_SIZE // 2 - camera_offset[0]
                py = tile[1] * TILE_SIZE + TILE_SIZE // 2 - camera_offset[1]
                path_points.append((px, py))

            # Draw path line
            if len(path_points) >= 2:
                pygame.draw.lines(surface, (255, 100, 100, 128), False, path_points, 2)

            # Draw waypoint dots
            for i, point in enumerate(path_points):
                if i >= self.path_index:
                    pygame.draw.circle(surface, (255, 150, 150), point, 3)

        # Draw target indicator
        if self.target_item and not self.target_item.collected:
            target_x = int(self.target_item.x - camera_offset[0])
            target_y = int(self.target_item.y - camera_offset[1])
            # Draw crosshair on target
            pygame.draw.circle(surface, (255, 100, 100), (target_x, target_y), 12, 2)
            pygame.draw.line(surface, (255, 100, 100), (target_x - 8, target_y), (target_x + 8, target_y), 2)
            pygame.draw.line(surface, (255, 100, 100), (target_x, target_y - 8), (target_x, target_y + 8), 2)

        # Draw AI body
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius)
        pygame.draw.circle(surface, (150, 20, 20), (draw_x, draw_y), self.radius, 3)

        # Draw "AI" label
        font = pygame.font.Font(None, 18)
        text = font.render("AI", True, (255, 255, 255))
        text_rect = text.get_rect(center=(draw_x, draw_y))
        surface.blit(text, text_rect)

        # Draw cart indicator
        cart_count = len(self.cart)
        if cart_count > 0:
            font = pygame.font.Font(None, 20)
            text = font.render(str(cart_count), True, (255, 255, 255))
            text_rect = text.get_rect(center=(draw_x, draw_y - self.radius - 10))
            pygame.draw.rect(surface, (150, 50, 50), text_rect.inflate(6, 4))
            surface.blit(text, text_rect)
