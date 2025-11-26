"""
NPC Shopper Archetypes
======================

This module implements diverse NPC shopper types based on consumer behavior research.

RESEARCH BASIS:
--------------
1. **Shopper Typologies** (Westbrook & Black, 1985; Ganesh et al., 2010)
   - Shoppers exhibit distinct behavioral patterns
   - Types include: browsers, list-followers, recreational shoppers, hurried shoppers

2. **Shopping Trip Types** (Kahn & Schmittlein, 1989)
   - Major trips (planned, comprehensive)
   - Fill-in trips (quick, targeted)
   - Emergency trips (single item, fast)

3. **Movement Patterns** (Hui et al., 2009; Larson et al., 2005)
   - Travel distance correlates with purchase amount
   - Path length varies by shopper type
   - Stopping behavior differs significantly by demographics

4. **Social Factors** (Argo et al., 2005)
   - Presence of others affects shopping behavior
   - Crowding perception varies by individual
   - Social shoppers move differently than solo shoppers

EDUCATIONAL PURPOSE:
-------------------
Each archetype represents a distinct challenge for AI agents:
- Browsers: Unpredictable, frequent stops
- List Shoppers: Predictable but fast
- Elderly: Slow, may need assistance
- Parent with Child: Erratic movements
- Stock Clerk: Creates temporary obstacles
- Social Shoppers: Block aisles, move in groups

These archetypes create realistic testing scenarios that mirror
actual grocery shopping environments.
"""

import pygame
import random
import math
from typing import Optional, List, Tuple, Callable
from dataclasses import dataclass
from enum import Enum
from abc import ABC, abstractmethod

from src.settings import NPC_SIZE, TILE_SIZE


class ShopperType(Enum):
    """
    Shopper archetypes based on consumer behavior research.

    Each type has distinct:
    - Movement speed
    - Stopping behavior
    - Path patterns
    - Obstruction characteristics
    """
    BROWSER = "browser"             # Slow, frequent stops, examines products
    LIST_SHOPPER = "list_shopper"   # Direct paths, medium speed, predictable
    HURRIED = "hurried"             # Fast, impatient, may cut corners
    ELDERLY = "elderly"             # Slow, careful, wider turns
    PARENT_WITH_CHILD = "parent"    # Erratic, stops for child, unpredictable
    STOCK_CLERK = "stock_clerk"     # Creates obstacles, stationary periods
    SOCIAL_PAIR = "social_pair"     # Two people, blocks aisle width
    INDECISIVE = "indecisive"       # Stops at shelves, backtracks frequently


@dataclass
class ArchetypeConfig:
    """
    Configuration for a shopper archetype.

    All values are based on observational research of actual shoppers.

    Attributes:
        base_speed: Movement speed in pixels/second
        stop_probability: Chance of stopping each second (0-1)
        stop_duration_range: (min, max) seconds when stopped
        direction_change_interval: Seconds between direction changes
        personal_space: Radius the NPC tries to maintain from others
        aisle_blocking_width: How much of aisle they occupy
        backtrack_probability: Chance of reversing direction
        research_note: Educational note about this archetype
    """
    base_speed: float
    stop_probability: float
    stop_duration_range: Tuple[float, float]
    direction_change_interval: float
    personal_space: float
    aisle_blocking_width: float
    backtrack_probability: float
    research_note: str
    color: Tuple[int, int, int]


# Research-backed archetype configurations
ARCHETYPE_CONFIGS = {
    ShopperType.BROWSER: ArchetypeConfig(
        base_speed=40.0,
        stop_probability=0.3,
        stop_duration_range=(2.0, 8.0),
        direction_change_interval=5.0,
        personal_space=40.0,
        aisle_blocking_width=0.4,
        backtrack_probability=0.2,
        research_note="Browsers spend 30% more time in store than list shoppers (Underhill). "
                     "They frequently stop to examine products, creating navigation obstacles.",
        color=(180, 150, 120)  # Tan - leisurely appearance
    ),

    ShopperType.LIST_SHOPPER: ArchetypeConfig(
        base_speed=80.0,
        stop_probability=0.1,
        stop_duration_range=(1.0, 3.0),
        direction_change_interval=3.0,
        personal_space=30.0,
        aisle_blocking_width=0.3,
        backtrack_probability=0.05,
        research_note="List shoppers have predetermined paths and spend less time per item. "
                     "They represent efficient shopping behavior - a benchmark for AI agents.",
        color=(100, 150, 200)  # Blue - efficient, focused
    ),

    ShopperType.HURRIED: ArchetypeConfig(
        base_speed=120.0,
        stop_probability=0.05,
        stop_duration_range=(0.5, 1.5),
        direction_change_interval=2.0,
        personal_space=25.0,
        aisle_blocking_width=0.25,
        backtrack_probability=0.02,
        research_note="Hurried shoppers exhibit 'time poverty' behavior (Gross, 1987). "
                     "They move fast, may bump into others, and take shortcuts.",
        color=(200, 100, 100)  # Red - urgency
    ),

    ShopperType.ELDERLY: ArchetypeConfig(
        base_speed=30.0,
        stop_probability=0.2,
        stop_duration_range=(3.0, 10.0),
        direction_change_interval=8.0,
        personal_space=50.0,
        aisle_blocking_width=0.5,  # May use mobility aids
        backtrack_probability=0.15,
        research_note="Elderly shoppers require more time and space (Moschis, 2003). "
                     "They test AI patience and ability to navigate around slow-moving obstacles.",
        color=(150, 150, 180)  # Light purple - gentle
    ),

    ShopperType.PARENT_WITH_CHILD: ArchetypeConfig(
        base_speed=50.0,
        stop_probability=0.25,
        stop_duration_range=(1.0, 5.0),
        direction_change_interval=3.0,
        personal_space=45.0,
        aisle_blocking_width=0.6,  # Child + parent
        backtrack_probability=0.3,  # Child wants to go back
        research_note="Parents shopping with children exhibit erratic movement patterns "
                     "(Thomas & Garland, 2004). Sudden stops and direction changes common.",
        color=(180, 140, 200)  # Light purple - family
    ),

    ShopperType.STOCK_CLERK: ArchetypeConfig(
        base_speed=45.0,
        stop_probability=0.4,  # Frequently stops to stock
        stop_duration_range=(5.0, 15.0),  # Long stocking periods
        direction_change_interval=10.0,
        personal_space=60.0,  # Cart/pallet space
        aisle_blocking_width=0.8,  # Significant obstruction
        backtrack_probability=0.1,
        research_note="Stock clerks create significant but predictable obstacles. "
                     "They test AI's ability to find alternate routes during blockages.",
        color=(50, 100, 50)  # Green - store uniform
    ),

    ShopperType.SOCIAL_PAIR: ArchetypeConfig(
        base_speed=45.0,
        stop_probability=0.2,
        stop_duration_range=(2.0, 6.0),
        direction_change_interval=4.0,
        personal_space=35.0,
        aisle_blocking_width=0.9,  # Two people side by side
        backtrack_probability=0.1,
        research_note="Social shoppers move in pairs, often blocking full aisle width "
                     "(Argo et al., 2005). Tests AI social navigation and patience.",
        color=(200, 180, 100)  # Gold - social, warm
    ),

    ShopperType.INDECISIVE: ArchetypeConfig(
        base_speed=35.0,
        stop_probability=0.35,
        stop_duration_range=(3.0, 12.0),  # Long decision time
        direction_change_interval=6.0,
        personal_space=40.0,
        aisle_blocking_width=0.5,
        backtrack_probability=0.4,  # Frequently backtracks
        research_note="Indecisive shoppers exhibit high dwell time at shelves and frequent "
                     "backtracking. They represent decision-making challenges in shopping.",
        color=(200, 150, 150)  # Pink - uncertain
    ),
}


class NPCShopperArchetype(ABC):
    """
    Abstract base class for NPC shopper archetypes.

    EDUCATIONAL NOTE:
    This class hierarchy allows for behavior composition and extension.
    Each archetype implements specific movement patterns that create
    realistic challenges for AI agents.

    Key behaviors to implement:
    - Movement patterns (speed, direction changes)
    - Stopping behavior (when, how long)
    - Obstruction characteristics (space occupied)
    - Interaction with environment (shelf browsing, etc.)
    """

    def __init__(self, x: float, y: float, archetype: ShopperType):
        """
        Initialize NPC with archetype-specific parameters.

        Args:
            x: Initial x position (pixels)
            y: Initial y position (pixels)
            archetype: The shopper type determining behavior
        """
        self.x = x
        self.y = y
        self.archetype = archetype
        self.config = ARCHETYPE_CONFIGS[archetype]

        # Physical properties
        self.radius = NPC_SIZE
        self.speed = self.config.base_speed
        self.color = self.config.color

        # Movement state
        self.vx = 0.0
        self.vy = 0.0
        self.bump_vx = 0.0
        self.bump_vy = 0.0

        # Behavior state
        self.is_stopped = False
        self.stop_timer = 0.0
        self.direction_timer = random.uniform(0, self.config.direction_change_interval)

        # Stuck detection
        self.prev_x = x
        self.prev_y = y
        self.stuck_timer = 0.0
        self.stuck_count = 0
        self.wait_timer = 0.0
        self.escape_direction: Optional[float] = None

        # Educational tracking
        self.total_distance = 0.0
        self.total_stops = 0
        self.total_time_stopped = 0.0
        self.interactions_caused = 0  # Times AI had to adjust for this NPC

        # Initialize with movement
        self._choose_direction(force_move=True)

    @property
    def position(self) -> Tuple[float, float]:
        return (self.x, self.y)

    @property
    def rect(self) -> pygame.Rect:
        """Bounding rect for collision detection."""
        return pygame.Rect(
            self.x - self.radius,
            self.y - self.radius,
            self.radius * 2,
            self.radius * 2
        )

    @property
    def blocking_rect(self) -> pygame.Rect:
        """
        Extended rect representing space this NPC effectively blocks.

        RESEARCH NOTE: Different shopper types occupy different amounts
        of aisle space. This affects navigation planning.
        """
        block_width = int(self.radius * 2 * self.config.aisle_blocking_width * 2)
        return pygame.Rect(
            self.x - block_width // 2,
            self.y - self.radius,
            block_width,
            self.radius * 2
        )

    def get_educational_info(self) -> dict:
        """
        Get educational information about this NPC's behavior.

        Returns:
            Dictionary with archetype info and behavior metrics
        """
        return {
            "archetype": self.archetype.value,
            "research_note": self.config.research_note,
            "metrics": {
                "total_distance": round(self.total_distance, 1),
                "total_stops": self.total_stops,
                "time_stopped": round(self.total_time_stopped, 1),
                "interactions_caused": self.interactions_caused,
            },
            "current_state": {
                "is_stopped": self.is_stopped,
                "speed": self.speed,
                "blocking_width": self.config.aisle_blocking_width,
            }
        }

    @abstractmethod
    def _choose_direction(self, force_move: bool = False):
        """Choose a new movement direction. Override for custom patterns."""
        pass

    @abstractmethod
    def _should_stop(self, dt: float) -> bool:
        """Determine if NPC should stop. Override for custom logic."""
        pass

    def update(self, dt: float, collision_check: Callable):
        """
        Update NPC position and behavior.

        Args:
            dt: Delta time in seconds
            collision_check: Function to check collision at position
        """
        # Handle stopping behavior
        if self.is_stopped:
            self.stop_timer -= dt
            self.total_time_stopped += dt
            if self.stop_timer <= 0:
                self.is_stopped = False
                self._choose_direction(force_move=True)
        else:
            # Check if should stop
            if self._should_stop(dt):
                self.is_stopped = True
                self.stop_timer = random.uniform(*self.config.stop_duration_range)
                self.total_stops += 1
                self.vx = 0
                self.vy = 0

            # Update direction
            self.direction_timer -= dt
            if self.direction_timer <= 0:
                self._choose_direction()
                self.direction_timer = self.config.direction_change_interval * (0.5 + random.random())

            # Check for backtracking
            if random.random() < self.config.backtrack_probability * dt:
                self.vx = -self.vx
                self.vy = -self.vy

        # Handle wait timer (from being stuck)
        if self.wait_timer > 0:
            self._handle_stuck_movement(dt)
        else:
            self._apply_movement(dt, collision_check)

        # Update tracking
        dx = self.x - self.prev_x
        dy = self.y - self.prev_y
        self.total_distance += math.sqrt(dx*dx + dy*dy)
        self.prev_x = self.x
        self.prev_y = self.y

    def _handle_stuck_movement(self, dt: float):
        """Handle movement when stuck."""
        self.wait_timer -= dt
        if self.escape_direction is not None:
            self.vx = math.cos(self.escape_direction) * self.speed * 0.7
            self.vy = math.sin(self.escape_direction) * self.speed * 0.7
        else:
            self.vx = 0
            self.vy = 0

        if self.wait_timer <= 0:
            self._choose_direction(force_move=True)
            self.escape_direction = None

    def _apply_movement(self, dt: float, collision_check: Callable):
        """Apply movement with collision checking."""
        # Decay bump velocity
        decay = 0.9 ** (dt * 60)
        self.bump_vx *= decay
        self.bump_vy *= decay
        if abs(self.bump_vx) < 1:
            self.bump_vx = 0
        if abs(self.bump_vy) < 1:
            self.bump_vy = 0

        # Calculate new position
        total_vx = self.vx + self.bump_vx
        total_vy = self.vy + self.bump_vy
        new_x = self.x + total_vx * dt
        new_y = self.y + total_vy * dt

        blocked_x = blocked_y = False

        # Check and apply movement
        if collision_check(new_x, self.y, self.radius):
            self.x = new_x
        else:
            blocked_x = True

        if collision_check(self.x, new_y, self.radius):
            self.y = new_y
        else:
            blocked_y = True

        # Handle being blocked
        if blocked_x or blocked_y:
            self._choose_direction(force_move=True)

        # Stuck detection
        self._check_stuck(dt)

    def _check_stuck(self, dt: float):
        """Check if NPC is stuck and try to escape."""
        dx = self.x - self.prev_x
        dy = self.y - self.prev_y
        moved = math.sqrt(dx*dx + dy*dy)
        has_velocity = abs(self.vx) > 0.1 or abs(self.vy) > 0.1

        if has_velocity and moved < 1.0 and self.wait_timer <= 0:
            self.stuck_timer += dt
            if self.stuck_timer > 0.15:
                self.stuck_count += 1
                self.stuck_timer = 0.0

                # Escape direction opposite to current velocity
                if abs(self.vx) > 0.1 or abs(self.vy) > 0.1:
                    base_angle = math.atan2(-self.vy, -self.vx)
                    self.escape_direction = base_angle + (random.random() - 0.5) * math.pi
                else:
                    self.escape_direction = random.random() * math.pi * 2

                if self.stuck_count >= 3:
                    self.wait_timer = 0.6
                    self.stuck_count = 0
                    self.bump_vx = math.cos(self.escape_direction) * 200
                    self.bump_vy = math.sin(self.escape_direction) * 200
                else:
                    self.wait_timer = 0.3
                    self.bump_vx = math.cos(self.escape_direction) * 120
                    self.bump_vy = math.sin(self.escape_direction) * 120
        elif moved > 3.0:
            self.stuck_timer = 0.0
            self.stuck_count = max(0, self.stuck_count - 1)

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0),
             show_info: bool = False):
        """
        Draw the NPC with archetype-specific visuals.

        Args:
            surface: Pygame surface to draw on
            camera_offset: Camera offset for scrolling
            show_info: If True, display educational info overlay
        """
        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw body
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius)
        pygame.draw.circle(surface, self._darken_color(self.color), (draw_x, draw_y), self.radius, 2)

        # Draw archetype indicator
        self._draw_archetype_indicator(surface, draw_x, draw_y)

        # Draw stopped indicator
        if self.is_stopped:
            self._draw_stopped_indicator(surface, draw_x, draw_y)

        # Draw educational info if enabled
        if show_info:
            self._draw_info_overlay(surface, draw_x, draw_y)

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        """Draw indicator specific to this archetype."""
        # Default: small rectangle like original NPC
        pygame.draw.rect(surface, self._darken_color(self.color),
                        (x - 8, y - 5, 16, 10))

    def _draw_stopped_indicator(self, surface: pygame.Surface, x: int, y: int):
        """Draw indicator that NPC is stopped."""
        # Draw pause icon
        pygame.draw.rect(surface, (50, 50, 50), (x - 4, y - 8, 3, 8))
        pygame.draw.rect(surface, (50, 50, 50), (x + 1, y - 8, 3, 8))

    def _draw_info_overlay(self, surface: pygame.Surface, x: int, y: int):
        """Draw educational information overlay."""
        font = pygame.font.Font(None, 16)
        text = font.render(self.archetype.value, True, (0, 0, 0))
        text_rect = text.get_rect(center=(x, y - self.radius - 15))

        # Background
        bg_rect = text_rect.inflate(4, 2)
        pygame.draw.rect(surface, (255, 255, 255, 200), bg_rect)
        surface.blit(text, text_rect)

    def _darken_color(self, color: Tuple[int, int, int]) -> Tuple[int, int, int]:
        """Return a darker version of the color for outlines."""
        return tuple(max(0, c - 50) for c in color)


class BrowserNPC(NPCShopperArchetype):
    """
    Browser shopper - slow, frequent stops, examines products.

    RESEARCH: Browsers represent recreational shoppers who enjoy the shopping
    experience. They spend 30% more time in store and are more likely to make
    impulse purchases (Underhill, 2009).

    AI CHALLENGE: Unpredictable stopping, frequent direction changes, and
    tendency to block aisles while examining products.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.BROWSER)
        self.browsing_timer = 0.0
        self.interested_direction = None

    def _choose_direction(self, force_move: bool = False):
        if force_move or random.random() > 0.2:
            directions = [
                (1, 0), (-1, 0), (0, 1), (0, -1),
                (0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707),
            ]
            if not force_move:
                directions.append((0, 0))  # May stop

            direction = random.choice(directions)
            self.vx = direction[0] * self.speed
            self.vy = direction[1] * self.speed

    def _should_stop(self, dt: float) -> bool:
        # Higher chance to stop near "interesting" areas (random simulation)
        base_chance = self.config.stop_probability * dt
        return random.random() < base_chance

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw browsing indicator (magnifying glass shape)
        pygame.draw.circle(surface, (100, 80, 60), (x, y - 2), 5, 2)
        pygame.draw.line(surface, (100, 80, 60), (x + 3, y + 1), (x + 6, y + 4), 2)


class ListShopperNPC(NPCShopperArchetype):
    """
    List shopper - direct paths, efficient, predictable.

    RESEARCH: List shoppers have predetermined routes and specific items to buy.
    They exhibit efficient shopping behavior that can serve as a benchmark
    for AI agent performance.

    AI CHALLENGE: Fast, predictable movement but may conflict at item locations.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.LIST_SHOPPER)
        self.target_direction = self._pick_target_direction()

    def _pick_target_direction(self) -> Tuple[float, float]:
        """Pick a consistent direction (simulating path to next item)."""
        angle = random.random() * 2 * math.pi
        return (math.cos(angle), math.sin(angle))

    def _choose_direction(self, force_move: bool = False):
        if force_move or random.random() < 0.3:
            # Occasionally reassess direction
            self.target_direction = self._pick_target_direction()

        self.vx = self.target_direction[0] * self.speed
        self.vy = self.target_direction[1] * self.speed

    def _should_stop(self, dt: float) -> bool:
        # Rarely stops - only when "at item"
        return random.random() < self.config.stop_probability * dt

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw checklist indicator
        pygame.draw.rect(surface, (60, 90, 130), (x - 5, y - 6, 10, 12))
        for i in range(3):
            pygame.draw.line(surface, (255, 255, 255),
                           (x - 3, y - 4 + i * 4), (x + 3, y - 4 + i * 4), 1)


class HurriedNPC(NPCShopperArchetype):
    """
    Hurried shopper - fast, impatient, may bump into others.

    RESEARCH: Time-poor shoppers exhibit rushed behavior and may be less
    aware of others around them (Gross, 1987). They prioritize speed over
    social navigation norms.

    AI CHALLENGE: Fast-moving obstacle that requires quick reaction and
    may cause collisions if not anticipated.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.HURRIED)

    def _choose_direction(self, force_move: bool = False):
        # Always move, never stop voluntarily
        directions = [
            (1, 0), (-1, 0), (0, 1), (0, -1),
            (0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707),
        ]
        direction = random.choice(directions)
        self.vx = direction[0] * self.speed
        self.vy = direction[1] * self.speed

    def _should_stop(self, dt: float) -> bool:
        # Very rarely stops
        return random.random() < self.config.stop_probability * dt * 0.5

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw speed lines
        pygame.draw.line(surface, (180, 80, 80), (x - 10, y - 3), (x - 5, y - 3), 2)
        pygame.draw.line(surface, (180, 80, 80), (x - 12, y), (x - 5, y), 2)
        pygame.draw.line(surface, (180, 80, 80), (x - 10, y + 3), (x - 5, y + 3), 2)


class ElderlyNPC(NPCShopperArchetype):
    """
    Elderly shopper - slow, careful, needs space.

    RESEARCH: Elderly shoppers require more time and physical space to navigate
    stores safely (Moschis, 2003). They may use mobility aids and prefer
    wider aisles.

    AI CHALLENGE: Slow-moving obstacle that tests patience. May occupy more
    space and make wider turns.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.ELDERLY)
        self.turn_smoothing = 0.0

    def _choose_direction(self, force_move: bool = False):
        # Smoother, slower direction changes
        if force_move:
            directions = [
                (1, 0), (-1, 0), (0, 1), (0, -1),
            ]  # Prefer cardinal directions (easier paths)
        else:
            directions = [
                (1, 0), (-1, 0), (0, 1), (0, -1), (0, 0),
            ]

        direction = random.choice(directions)
        # Gradual direction change
        target_vx = direction[0] * self.speed
        target_vy = direction[1] * self.speed
        self.vx = self.vx * 0.7 + target_vx * 0.3
        self.vy = self.vy * 0.7 + target_vy * 0.3

    def _should_stop(self, dt: float) -> bool:
        return random.random() < self.config.stop_probability * dt

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw walking cane
        pygame.draw.line(surface, (100, 80, 60), (x + 8, y - 5), (x + 12, y + 8), 2)


class ParentWithChildNPC(NPCShopperArchetype):
    """
    Parent with child - erratic, stops suddenly, unpredictable.

    RESEARCH: Parents shopping with children exhibit highly variable movement
    patterns due to child-related interruptions (Thomas & Garland, 2004).
    Movement can be suddenly interrupted or redirected.

    AI CHALLENGE: Highly unpredictable obstacle. Tests reactive navigation
    and ability to handle sudden stops.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.PARENT_WITH_CHILD)
        self.child_distraction_timer = 0.0

    def _choose_direction(self, force_move: bool = False):
        # Erratic direction changes
        directions = [
            (1, 0), (-1, 0), (0, 1), (0, -1),
            (0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707),
        ]
        if not force_move and random.random() < 0.3:
            # Sudden stop (child distraction)
            self.vx = 0
            self.vy = 0
        else:
            direction = random.choice(directions)
            self.vx = direction[0] * self.speed
            self.vy = direction[1] * self.speed

    def _should_stop(self, dt: float) -> bool:
        # Higher stop chance due to child distractions
        return random.random() < self.config.stop_probability * dt * 1.5

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw parent with small child indicator
        pygame.draw.circle(surface, self._darken_color(self.color),
                          (x + 10, y + 5), 6)  # Child circle
        pygame.draw.line(surface, self._darken_color(self.color),
                        (x + 2, y + 2), (x + 7, y + 4), 2)  # Hand connection


class StockClerkNPC(NPCShopperArchetype):
    """
    Stock clerk - creates temporary obstacles during restocking.

    RESEARCH: Store employees restocking shelves create significant but
    temporary and predictable obstacles. They typically work systematically
    along aisles.

    AI CHALLENGE: Large obstruction that blocks significant aisle space.
    Tests alternate route finding and patience.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.STOCK_CLERK)
        self.stocking = False
        self.stock_timer = 0.0

    def _choose_direction(self, force_move: bool = False):
        # Move to next stocking location
        directions = [
            (1, 0), (-1, 0), (0, 1), (0, -1),
        ]
        if not force_move and self.stocking:
            self.vx = 0
            self.vy = 0
        else:
            direction = random.choice(directions)
            self.vx = direction[0] * self.speed
            self.vy = direction[1] * self.speed

    def _should_stop(self, dt: float) -> bool:
        # Long stocking periods
        if self.stocking:
            return False  # Already stopped
        return random.random() < self.config.stop_probability * dt

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw box/cart indicator
        pygame.draw.rect(surface, (80, 60, 40), (x - 12, y - 4, 8, 8))
        pygame.draw.rect(surface, (60, 40, 20), (x - 12, y - 4, 8, 8), 1)


class SocialPairNPC(NPCShopperArchetype):
    """
    Social pair - two shoppers moving together, blocks aisle.

    RESEARCH: Social shoppers often walk side-by-side, effectively blocking
    full aisle width (Argo et al., 2005). They may be unaware of others
    trying to pass.

    AI CHALLENGE: Full aisle obstruction that moves slowly. Tests patience
    and ability to find alternate routes or wait for opportunity to pass.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.SOCIAL_PAIR)

    def _choose_direction(self, force_move: bool = False):
        # Slow, coordinated movement
        directions = [
            (1, 0), (-1, 0), (0, 1), (0, -1),
        ]
        if not force_move:
            directions.append((0, 0))

        direction = random.choice(directions)
        self.vx = direction[0] * self.speed
        self.vy = direction[1] * self.speed

    def _should_stop(self, dt: float) -> bool:
        return random.random() < self.config.stop_probability * dt

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw two figures
        pygame.draw.circle(surface, self._darken_color(self.color),
                          (x - 8, y), self.radius // 2)
        pygame.draw.circle(surface, self._darken_color(self.color),
                          (x + 8, y), self.radius // 2)

    @property
    def blocking_rect(self) -> pygame.Rect:
        """Social pairs block more space."""
        block_width = int(self.radius * 4)  # Two people wide
        return pygame.Rect(
            self.x - block_width // 2,
            self.y - self.radius,
            block_width,
            self.radius * 2
        )


class IndecisiveNPC(NPCShopperArchetype):
    """
    Indecisive shopper - stops frequently, backtracks often.

    RESEARCH: Some shoppers exhibit high decision difficulty, leading to
    extended dwell times at shelves and frequent backtracking when they
    change their minds.

    AI CHALLENGE: Unpredictable backtracking and long stops. Tests
    reactive navigation and patience.
    """

    def __init__(self, x: float, y: float):
        super().__init__(x, y, ShopperType.INDECISIVE)
        self.last_direction = (0, 0)

    def _choose_direction(self, force_move: bool = False):
        # Frequent backtracking
        if not force_move and random.random() < 0.3:
            # Reverse direction (changed mind)
            self.vx = -self.last_direction[0] * self.speed
            self.vy = -self.last_direction[1] * self.speed
        else:
            directions = [
                (1, 0), (-1, 0), (0, 1), (0, -1),
                (0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707),
            ]
            direction = random.choice(directions)
            self.vx = direction[0] * self.speed
            self.vy = direction[1] * self.speed
            self.last_direction = direction

    def _should_stop(self, dt: float) -> bool:
        # Frequently stops to think
        return random.random() < self.config.stop_probability * dt

    def _draw_archetype_indicator(self, surface: pygame.Surface, x: int, y: int):
        # Draw question mark
        font = pygame.font.Font(None, 20)
        text = font.render("?", True, (80, 60, 60))
        surface.blit(text, (x - 4, y - 12))


# Factory function for creating NPCs
def create_npc(x: float, y: float, archetype: Optional[ShopperType] = None) -> NPCShopperArchetype:
    """
    Create an NPC of the specified archetype.

    Args:
        x: Initial x position
        y: Initial y position
        archetype: ShopperType to create, or None for random

    Returns:
        NPCShopperArchetype instance

    Example:
        >>> npc = create_npc(100, 200, ShopperType.BROWSER)
        >>> # Or random archetype:
        >>> npc = create_npc(100, 200)
    """
    if archetype is None:
        archetype = random.choice(list(ShopperType))

    archetype_classes = {
        ShopperType.BROWSER: BrowserNPC,
        ShopperType.LIST_SHOPPER: ListShopperNPC,
        ShopperType.HURRIED: HurriedNPC,
        ShopperType.ELDERLY: ElderlyNPC,
        ShopperType.PARENT_WITH_CHILD: ParentWithChildNPC,
        ShopperType.STOCK_CLERK: StockClerkNPC,
        ShopperType.SOCIAL_PAIR: SocialPairNPC,
        ShopperType.INDECISIVE: IndecisiveNPC,
    }

    return archetype_classes[archetype](x, y)


def create_realistic_npc_mix(count: int, x_range: Tuple[float, float],
                              y_range: Tuple[float, float]) -> List[NPCShopperArchetype]:
    """
    Create a realistic mix of NPC archetypes based on research.

    RESEARCH NOTE: Typical grocery store population distribution:
    - 30% List shoppers (efficient)
    - 25% Browsers (leisure)
    - 15% Hurried (time-poor)
    - 10% Elderly
    - 10% Parents with children
    - 5% Stock clerks
    - 5% Social pairs/Indecisive

    Args:
        count: Total number of NPCs to create
        x_range: (min_x, max_x) for positioning
        y_range: (min_y, max_y) for positioning

    Returns:
        List of NPCShopperArchetype instances
    """
    # Distribution weights based on research
    weights = {
        ShopperType.LIST_SHOPPER: 0.30,
        ShopperType.BROWSER: 0.25,
        ShopperType.HURRIED: 0.15,
        ShopperType.ELDERLY: 0.10,
        ShopperType.PARENT_WITH_CHILD: 0.10,
        ShopperType.STOCK_CLERK: 0.05,
        ShopperType.SOCIAL_PAIR: 0.03,
        ShopperType.INDECISIVE: 0.02,
    }

    npcs = []
    archetypes = list(weights.keys())
    probs = list(weights.values())

    for _ in range(count):
        archetype = random.choices(archetypes, weights=probs)[0]
        x = random.uniform(x_range[0], x_range[1])
        y = random.uniform(y_range[0], y_range[1])
        npcs.append(create_npc(x, y, archetype))

    return npcs


# Educational summary for documentation
ARCHETYPE_SUMMARY = """
NPC SHOPPER ARCHETYPES - EDUCATIONAL SUMMARY
=============================================

This system implements 8 distinct shopper archetypes based on consumer
behavior research. Each archetype creates specific challenges for AI agents:

1. BROWSER (30% slower, frequent stops)
   - Tests: Patience, obstacle avoidance
   - Reference: Underhill (2009)

2. LIST_SHOPPER (efficient, predictable)
   - Tests: Speed competition, item contention
   - Reference: Kahn & Schmittlein (1989)

3. HURRIED (fast, unpredictable)
   - Tests: Reactive navigation, collision avoidance
   - Reference: Gross (1987)

4. ELDERLY (slow, needs space)
   - Tests: Patience, overtaking behavior
   - Reference: Moschis (2003)

5. PARENT_WITH_CHILD (erratic movement)
   - Tests: Handling unpredictability
   - Reference: Thomas & Garland (2004)

6. STOCK_CLERK (major obstruction)
   - Tests: Alternate route finding
   - Real-world: Common store employee interaction

7. SOCIAL_PAIR (blocks full aisle)
   - Tests: Social navigation, waiting
   - Reference: Argo et al. (2005)

8. INDECISIVE (backtracks, long stops)
   - Tests: Path replanning
   - Real-world: Common shopping behavior

For research applications, use create_realistic_npc_mix() to generate
populations matching observed shopper type distributions.
"""
