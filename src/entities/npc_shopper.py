import pygame
import random
from src.settings import NPC_SPEED, NPC_CHANGE_DIR_TIME, COLOR_NPC, PLAYER_SIZE


class NPCShopper:
    """NPC shopper that moves around the store as an obstacle."""

    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.radius = PLAYER_SIZE
        self.speed = NPC_SPEED
        self.color = COLOR_NPC

        # Movement
        self.vx = 0.0
        self.vy = 0.0
        self.direction_timer = 0.0

        # Bump velocity (from collisions, decays over time)
        self.bump_vx = 0.0
        self.bump_vy = 0.0

        # Track previous position to detect being pushed/stuck
        self.prev_x = x
        self.prev_y = y
        self.stuck_timer = 0.0
        self.stuck_count = 0  # Track repeated stuck events
        self.wait_timer = 0.0  # Wait before retrying when stuck
        self.escape_direction = None  # Direction to try when escaping

        # Choose initial direction (force movement at start)
        self._choose_direction(force_move=True)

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

    def _choose_direction(self, force_move: bool = False):
        """Choose a random direction to move."""
        if force_move:
            # Only moving directions, no stopping
            directions = [
                (1, 0), (-1, 0), (0, 1), (0, -1),  # Cardinal
                (0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707),  # Diagonal
            ]
        else:
            directions = [
                (1, 0), (-1, 0), (0, 1), (0, -1),  # Cardinal
                (0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707),  # Diagonal
                (0, 0),  # Stop (rare)
            ]
        direction = random.choice(directions)
        self.vx = direction[0] * self.speed
        self.vy = direction[1] * self.speed
        self.direction_timer = NPC_CHANGE_DIR_TIME * (0.5 + random.random())

    def update(self, dt: float, collision_check):
        """Update NPC position."""
        import math

        # Handle wait timer (backing off after being stuck)
        if self.wait_timer > 0:
            self.wait_timer -= dt
            # During wait, try to move in escape direction
            if self.escape_direction:
                angle = self.escape_direction
                self.vx = math.cos(angle) * self.speed * 0.7
                self.vy = math.sin(angle) * self.speed * 0.7
            else:
                self.vx = 0
                self.vy = 0

            if self.wait_timer <= 0:
                # Wait complete, pick new direction
                self._choose_direction(force_move=True)
                self.escape_direction = None
        else:
            # Normal direction timer
            self.direction_timer -= dt
            if self.direction_timer <= 0:
                self._choose_direction()

        # Apply bump velocity decay
        decay = 0.9 ** (dt * 60)
        self.bump_vx *= decay
        self.bump_vy *= decay

        if abs(self.bump_vx) < 1:
            self.bump_vx = 0
        if abs(self.bump_vy) < 1:
            self.bump_vy = 0

        # Calculate new position (normal velocity + bump velocity)
        total_vx = self.vx + self.bump_vx
        total_vy = self.vy + self.bump_vy
        new_x = self.x + total_vx * dt
        new_y = self.y + total_vy * dt

        # Track if movement was blocked
        blocked_x = False
        blocked_y = False

        # Check collision and move
        can_move_x = collision_check(new_x, self.y, self.radius)
        can_move_y = collision_check(self.x, new_y, self.radius)

        if can_move_x:
            self.x = new_x
        else:
            blocked_x = True

        if can_move_y:
            self.y = new_y
        else:
            blocked_y = True

        # If blocked in any direction, try to pick a better direction
        if blocked_x or blocked_y:
            self._choose_direction(force_move=True)

        # Check if stuck (not moving much despite trying)
        dx = self.x - self.prev_x
        dy = self.y - self.prev_y
        moved = (dx**2 + dy**2) ** 0.5

        has_velocity = abs(self.vx) > 0.1 or abs(self.vy) > 0.1 or abs(self.bump_vx) > 5 or abs(self.bump_vy) > 5

        if has_velocity and moved < 1.0 and self.wait_timer <= 0:
            self.stuck_timer += dt
            if self.stuck_timer > 0.15:  # Stuck for 0.15 seconds
                self.stuck_count += 1
                self.stuck_timer = 0.0

                # Pick escape direction opposite to current velocity
                if abs(self.vx) > 0.1 or abs(self.vy) > 0.1:
                    # Try opposite + random offset
                    base_angle = math.atan2(-self.vy, -self.vx)
                    self.escape_direction = base_angle + (random.random() - 0.5) * math.pi
                else:
                    self.escape_direction = random.random() * math.pi * 2

                # Set wait timer based on how often stuck
                if self.stuck_count >= 3:
                    self.wait_timer = 0.6
                    self.stuck_count = 0
                    # Strong bump to escape
                    self.bump_vx = math.cos(self.escape_direction) * 200
                    self.bump_vy = math.sin(self.escape_direction) * 200
                else:
                    self.wait_timer = 0.3
                    # Moderate bump
                    self.bump_vx = math.cos(self.escape_direction) * 120
                    self.bump_vy = math.sin(self.escape_direction) * 120

        elif moved > 3.0:
            # Moving well, reduce stuck count
            self.stuck_timer = 0.0
            if self.stuck_count > 0:
                self.stuck_count -= 1

        # Update previous position for next frame
        self.prev_x = self.x
        self.prev_y = self.y

    def draw(self, surface: pygame.Surface, camera_offset: tuple[int, int] = (0, 0)):
        """Draw the NPC."""
        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw NPC body (slightly different shape to distinguish)
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius)
        pygame.draw.circle(surface, (100, 100, 100), (draw_x, draw_y), self.radius, 2)

        # Draw a small "shopping" indicator
        pygame.draw.rect(
            surface, (120, 120, 120),
            (draw_x - 8, draw_y - 5, 16, 10)
        )
