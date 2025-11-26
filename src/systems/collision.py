import pygame


class CollisionSystem:
    """Handles collision detection between entities and obstacles."""

    def __init__(self, store_grid):
        self.store_grid = store_grid
        self.entities = []  # List of all moving entities for entity-entity collision

    def register_entity(self, entity):
        """Register an entity for collision checking."""
        if entity not in self.entities:
            self.entities.append(entity)

    def unregister_entity(self, entity):
        """Remove an entity from collision checking."""
        if entity in self.entities:
            self.entities.remove(entity)

    def can_move_to(self, x: float, y: float, radius: float, exclude_entity=None) -> bool:
        """Check if a position is valid (no collisions)."""
        # Check store obstacles
        if not self.store_grid.is_position_walkable(x, y, radius):
            return False

        # Check entity-entity collision (with buffer to prevent overlap)
        for entity in self.entities:
            if entity == exclude_entity:
                continue

            dx = x - entity.x
            dy = y - entity.y
            dist = (dx**2 + dy**2) ** 0.5
            min_dist = radius + entity.radius + 4  # 4 pixel buffer

            if dist < min_dist:
                return False

        return True

    def create_collision_check(self, exclude_entity=None):
        """Create a collision check function for a specific entity."""
        def check(x: float, y: float, radius: float) -> bool:
            return self.can_move_to(x, y, radius, exclude_entity)
        return check

    def get_entities_in_radius(self, x: float, y: float, radius: float,
                                exclude_entity=None) -> list:
        """Get all entities within a radius."""
        result = []
        for entity in self.entities:
            if entity == exclude_entity:
                continue

            dx = x - entity.x
            dy = y - entity.y
            dist = (dx**2 + dy**2) ** 0.5

            if dist <= radius:
                result.append(entity)

        return result

    def check_checkout_interaction(self, entity) -> 'Checkout | None':
        """Check if entity is at a checkout."""
        for checkout in self.store_grid.checkouts:
            if checkout.interaction_rect.collidepoint(entity.x, entity.y):
                return checkout
        return None

    def resolve_entity_collisions(self, dt: float, bounce_factor: float = 0.8):
        """Handle collisions between entities with bouncy physics.

        When entities collide, they bounce off each other realistically,
        exchanging momentum and getting pushed apart.
        """
        import random
        import math

        for i, entity_a in enumerate(self.entities):
            for entity_b in self.entities[i + 1:]:
                # Calculate distance between entities
                dx = entity_b.x - entity_a.x
                dy = entity_b.y - entity_a.y
                dist = (dx**2 + dy**2) ** 0.5

                # Minimum distance before collision (with small buffer to prevent overlap)
                min_dist = entity_a.radius + entity_b.radius + 4  # 4 pixel buffer

                # Check if overlapping
                if dist < min_dist and dist > 0.1:
                    # Calculate overlap amount
                    overlap = min_dist - dist

                    # Normalize collision normal
                    nx = dx / dist
                    ny = dy / dist

                    # Separate entities first (push apart) - strong separation
                    separation = overlap * 0.8 + 2.0  # Minimum 2 pixel push
                    half_sep = separation * 0.5

                    # Move entities apart
                    new_ax = entity_a.x - nx * half_sep
                    new_ay = entity_a.y - ny * half_sep
                    new_bx = entity_b.x + nx * half_sep
                    new_by = entity_b.y + ny * half_sep

                    if self.store_grid.is_position_walkable(new_ax, new_ay, entity_a.radius):
                        entity_a.x = new_ax
                        entity_a.y = new_ay

                    if self.store_grid.is_position_walkable(new_bx, new_by, entity_b.radius):
                        entity_b.x = new_bx
                        entity_b.y = new_by

                    # Apply bounce velocity using bump_vx/bump_vy if available
                    if hasattr(entity_a, 'bump_vx') and hasattr(entity_b, 'bump_vx'):
                        # Calculate bounce impulse - strong bump to ensure separation
                        bump_strength = 250.0 + overlap * 15

                        # Apply bump velocity in opposite directions
                        entity_a.bump_vx -= nx * bump_strength
                        entity_a.bump_vy -= ny * bump_strength
                        entity_b.bump_vx += nx * bump_strength
                        entity_b.bump_vy += ny * bump_strength

                        # Add random sideways deflection for unpredictable bounces
                        deflection = (random.random() - 0.5) * 150
                        entity_a.bump_vx += -ny * deflection
                        entity_a.bump_vy += nx * deflection
                        entity_b.bump_vx += ny * deflection
                        entity_b.bump_vy += -nx * deflection

                elif dist <= 0.1:
                    # Entities exactly on top of each other - push in random direction
                    angle = random.random() * 6.28
                    push = min_dist * 0.6

                    new_ax = entity_a.x - math.cos(angle) * push
                    new_ay = entity_a.y - math.sin(angle) * push
                    new_bx = entity_b.x + math.cos(angle) * push
                    new_by = entity_b.y + math.sin(angle) * push

                    if self.store_grid.is_position_walkable(new_ax, new_ay, entity_a.radius):
                        entity_a.x = new_ax
                        entity_a.y = new_ay
                    if self.store_grid.is_position_walkable(new_bx, new_by, entity_b.radius):
                        entity_b.x = new_bx
                        entity_b.y = new_by

                    # Give both entities bump velocity to get unstuck
                    if hasattr(entity_a, 'bump_vx'):
                        entity_a.bump_vx = math.cos(angle + math.pi) * 300
                        entity_a.bump_vy = math.sin(angle + math.pi) * 300
                    if hasattr(entity_b, 'bump_vx'):
                        entity_b.bump_vx = math.cos(angle) * 300
                        entity_b.bump_vy = math.sin(angle) * 300
