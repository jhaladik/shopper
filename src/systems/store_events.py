"""
Dynamic Store Events System
===========================

This module implements realistic store events that create dynamic challenges
for AI agents navigating the grocery shopping environment.

RESEARCH BASIS:
--------------
1. **Environmental Uncertainty** (Thrun et al., 2005)
   - Real-world environments have dynamic obstacles
   - Agents must adapt plans in real-time
   - Robustness requires handling unexpected events

2. **Retail Operations** (Fisher et al., 2006)
   - Store restocking occurs during business hours
   - Spills and cleanup are common occurrences
   - Promotional displays change frequently

3. **Queue Dynamics** (Larson, 1987)
   - Checkout queues vary in length
   - Queue selection is a real-time decision
   - Wait times affect shopping experience

EVENT TYPES:
-----------
1. SPILL: Temporary aisle blockage requiring cleanup
2. RESTOCKING: Worker blocking aisle with cart/pallet
3. OUT_OF_STOCK: Item temporarily unavailable
4. PRICE_CHANGE: Dynamic pricing (for budget scenarios)
5. PROMOTIONAL_CROWD: Crowd around promotional display
6. CHECKOUT_QUEUE: Dynamic queue formation
7. ANNOUNCEMENT: Store announcement (audio event simulation)
8. CLOSING_SOON: Time pressure scenario

EDUCATIONAL PURPOSE:
-------------------
Each event type tests specific AI capabilities:
- Replanning ability (SPILL, RESTOCKING)
- Substitution logic (OUT_OF_STOCK)
- Optimization under constraints (PRICE_CHANGE)
- Crowd navigation (PROMOTIONAL_CROWD)
- Decision making under uncertainty (CHECKOUT_QUEUE)
- Time management (CLOSING_SOON)
"""

import pygame
import random
import math
from typing import Dict, List, Optional, Tuple, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod


class EventType(Enum):
    """
    Types of dynamic store events.

    Each event creates specific challenges for AI navigation and decision-making.
    """
    SPILL = "spill"                     # Temporary aisle blockage
    RESTOCKING = "restocking"           # Worker with cart/pallet
    OUT_OF_STOCK = "out_of_stock"       # Item unavailable
    PRICE_CHANGE = "price_change"       # Dynamic pricing
    PROMOTIONAL_CROWD = "promo_crowd"   # Crowd at promotion
    CHECKOUT_QUEUE = "checkout_queue"   # Queue length change
    ANNOUNCEMENT = "announcement"       # Store PA announcement
    CLOSING_SOON = "closing_soon"       # Time pressure
    SAMPLE_STATION = "sample_station"   # Free samples crowd


class EventSeverity(Enum):
    """Severity levels affecting event impact."""
    LOW = "low"         # Minor inconvenience
    MEDIUM = "medium"   # Requires adaptation
    HIGH = "high"       # Major obstruction


@dataclass
class EventInfo:
    """
    Educational information about an event type.

    Attributes:
        event_type: Type of event
        description: What happens during this event
        research_note: Academic basis for this event
        ai_challenge: What capability this tests
        typical_duration: How long event usually lasts
        occurrence_rate: How often this happens per hour (real-world)
    """
    event_type: EventType
    description: str
    research_note: str
    ai_challenge: str
    typical_duration: Tuple[float, float]  # (min, max) seconds
    occurrence_rate: float  # Events per hour in real store


# Research-backed event information
EVENT_RESEARCH = {
    EventType.SPILL: EventInfo(
        event_type=EventType.SPILL,
        description="Liquid or product spill creating temporary hazard zone requiring cleanup",
        research_note="Retail safety studies show 2-5 spill incidents per store per day requiring "
                     "average 5-15 minute cleanup (OSHA retail guidelines)",
        ai_challenge="Tests path replanning when direct route becomes blocked. Agent must find "
                    "alternate path or wait for cleanup.",
        typical_duration=(30.0, 90.0),
        occurrence_rate=0.3  # Per hour
    ),

    EventType.RESTOCKING: EventInfo(
        event_type=EventType.RESTOCKING,
        description="Store employee restocking shelves with cart or pallet blocking aisle",
        research_note="Restocking typically occurs during business hours in US stores. "
                     "Average restocking block lasts 2-10 minutes per aisle section.",
        ai_challenge="Tests navigation around large, semi-permanent obstacles. May require "
                    "significant detour or waiting.",
        typical_duration=(20.0, 60.0),
        occurrence_rate=0.5
    ),

    EventType.OUT_OF_STOCK: EventInfo(
        event_type=EventType.OUT_OF_STOCK,
        description="Requested item temporarily unavailable on shelf",
        research_note="Out-of-stock rates average 8% in US grocery stores (Gruen et al., 2002). "
                     "Customer response: 31% buy substitute, 26% delay purchase, 19% don't buy.",
        ai_challenge="Tests substitution logic. Agent must decide: wait, find substitute, "
                    "or skip item. Affects shopping list completion.",
        typical_duration=(0.0, 0.0),  # Permanent for episode
        occurrence_rate=0.8
    ),

    EventType.PRICE_CHANGE: EventInfo(
        event_type=EventType.PRICE_CHANGE,
        description="Dynamic price change (sale or price increase)",
        research_note="Dynamic pricing is increasingly common in retail (Sahay, 2007). "
                     "Electronic shelf labels enable real-time price changes.",
        ai_challenge="Tests budget optimization. Agent must recalculate if price change "
                    "affects budget constraints.",
        typical_duration=(0.0, 0.0),  # Permanent change
        occurrence_rate=0.2
    ),

    EventType.PROMOTIONAL_CROWD: EventInfo(
        event_type=EventType.PROMOTIONAL_CROWD,
        description="Crowd gathered around promotional display or sale items",
        research_note="Promotional displays attract 3-5x normal traffic (Sorensen, 2009). "
                     "Crowding affects navigation and item access.",
        ai_challenge="Tests crowd navigation. Agent must navigate through dense area or "
                    "wait for crowd to disperse.",
        typical_duration=(60.0, 180.0),
        occurrence_rate=0.4
    ),

    EventType.CHECKOUT_QUEUE: EventInfo(
        event_type=EventType.CHECKOUT_QUEUE,
        description="Checkout queue length changes dynamically",
        research_note="Queue selection significantly impacts total shopping time. "
                     "Customers often misestimate queue wait times (Larson, 1987).",
        ai_challenge="Tests queue selection strategy. Agent must evaluate which line "
                    "minimizes total wait time.",
        typical_duration=(10.0, 60.0),
        occurrence_rate=1.0
    ),

    EventType.SAMPLE_STATION: EventInfo(
        event_type=EventType.SAMPLE_STATION,
        description="Free sample station attracting crowd",
        research_note="Product sampling increases purchase probability by 30-60% "
                     "(Heilman et al., 2011). Creates localized congestion.",
        ai_challenge="Tests resistance to distractions and crowd navigation. "
                    "Agent should stay focused unless samples are relevant.",
        typical_duration=(120.0, 300.0),
        occurrence_rate=0.2
    ),

    EventType.CLOSING_SOON: EventInfo(
        event_type=EventType.CLOSING_SOON,
        description="Store closing announcement creating time pressure",
        research_note="Time pressure affects shopping behavior, increasing speed but "
                     "potentially reducing decision quality (Dhar & Nowlis, 1999).",
        ai_challenge="Tests performance under time pressure. Agent must prioritize "
                    "essential items and optimize remaining time.",
        typical_duration=(300.0, 600.0),
        occurrence_rate=0.1
    ),
}


@dataclass
class StoreEvent(ABC):
    """
    Abstract base class for store events.

    All events have:
    - Position and area of effect
    - Duration (or permanent)
    - Visual representation
    - Effect on navigation/gameplay
    """
    event_type: EventType
    x: float
    y: float
    width: float
    height: float
    severity: EventSeverity
    duration: float  # 0 = permanent for this episode
    elapsed: float = 0.0
    active: bool = True

    @property
    def rect(self) -> pygame.Rect:
        """Get affected area as rectangle."""
        return pygame.Rect(int(self.x), int(self.y), int(self.width), int(self.height))

    @property
    def center(self) -> Tuple[float, float]:
        return (self.x + self.width / 2, self.y + self.height / 2)

    @abstractmethod
    def update(self, dt: float) -> bool:
        """
        Update event state.

        Args:
            dt: Delta time in seconds

        Returns:
            True if event is still active, False if ended
        """
        pass

    @abstractmethod
    def affects_navigation(self) -> bool:
        """Whether this event blocks or affects navigation."""
        pass

    @abstractmethod
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)):
        """Draw event visualization."""
        pass

    def get_educational_info(self) -> Dict[str, Any]:
        """Get educational information about this event."""
        info = EVENT_RESEARCH.get(self.event_type)
        return {
            "type": self.event_type.value,
            "severity": self.severity.value,
            "description": info.description if info else "",
            "ai_challenge": info.ai_challenge if info else "",
            "time_remaining": self.duration - self.elapsed if self.duration > 0 else "permanent",
        }


class SpillEvent(StoreEvent):
    """
    Spill event creating temporary aisle blockage.

    VISUALIZATION: Yellow hazard zone with "WET FLOOR" indicator
    EFFECT: Blocks navigation through affected area
    DURATION: 30-90 seconds (cleanup time)
    """

    def __init__(self, x: float, y: float, severity: EventSeverity = EventSeverity.MEDIUM):
        # Size based on severity
        size_multiplier = {EventSeverity.LOW: 1.0, EventSeverity.MEDIUM: 1.5, EventSeverity.HIGH: 2.0}
        size = 64 * size_multiplier[severity]

        # Duration based on severity
        duration_range = EVENT_RESEARCH[EventType.SPILL].typical_duration
        duration = random.uniform(duration_range[0], duration_range[1])
        duration *= size_multiplier[severity]

        super().__init__(
            event_type=EventType.SPILL,
            x=x - size/2,
            y=y - size/2,
            width=size,
            height=size,
            severity=severity,
            duration=duration
        )

        self.cleanup_progress = 0.0

    def update(self, dt: float) -> bool:
        if not self.active:
            return False

        self.elapsed += dt
        self.cleanup_progress = min(1.0, self.elapsed / self.duration)

        if self.elapsed >= self.duration:
            self.active = False
            return False

        return True

    def affects_navigation(self) -> bool:
        return self.active

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)):
        if not self.active:
            return

        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw spill area (yellow hazard)
        spill_color = (255, 255, 100, 150)
        spill_rect = pygame.Rect(draw_x, draw_y, int(self.width), int(self.height))
        pygame.draw.ellipse(surface, (255, 255, 100), spill_rect)
        pygame.draw.ellipse(surface, (200, 200, 0), spill_rect, 3)

        # Draw hazard stripes
        for i in range(0, int(self.width), 20):
            pygame.draw.line(
                surface, (200, 200, 0),
                (draw_x + i, draw_y),
                (draw_x + i + 10, draw_y + int(self.height)),
                2
            )

        # Draw cleanup progress bar
        bar_width = int(self.width)
        bar_height = 8
        bar_x = draw_x
        bar_y = draw_y - 15
        pygame.draw.rect(surface, (100, 100, 100), (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(surface, (100, 200, 100),
                        (bar_x, bar_y, int(bar_width * self.cleanup_progress), bar_height))

        # Draw warning icon
        font = pygame.font.Font(None, 20)
        text = font.render("SPILL", True, (100, 100, 0))
        text_rect = text.get_rect(center=(draw_x + self.width//2, draw_y + self.height//2))
        surface.blit(text, text_rect)


class RestockingEvent(StoreEvent):
    """
    Restocking event with worker and cart blocking aisle.

    VISUALIZATION: Worker figure with cart
    EFFECT: Blocks significant aisle width
    DURATION: 20-60 seconds per section
    """

    def __init__(self, x: float, y: float, orientation: str = "vertical",
                 severity: EventSeverity = EventSeverity.MEDIUM):
        # Cart dimensions based on orientation
        if orientation == "vertical":
            width, height = 48, 96
        else:
            width, height = 96, 48

        duration_range = EVENT_RESEARCH[EventType.RESTOCKING].typical_duration
        duration = random.uniform(duration_range[0], duration_range[1])

        super().__init__(
            event_type=EventType.RESTOCKING,
            x=x,
            y=y,
            width=width,
            height=height,
            severity=severity,
            duration=duration
        )

        self.orientation = orientation
        self.worker_animation = 0.0

    def update(self, dt: float) -> bool:
        if not self.active:
            return False

        self.elapsed += dt
        self.worker_animation = (self.worker_animation + dt * 2) % 2

        if self.elapsed >= self.duration:
            self.active = False
            return False

        return True

    def affects_navigation(self) -> bool:
        return self.active

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)):
        if not self.active:
            return

        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw cart/pallet
        pygame.draw.rect(surface, (80, 60, 40),
                        (draw_x, draw_y, int(self.width), int(self.height)))
        pygame.draw.rect(surface, (60, 40, 20),
                        (draw_x, draw_y, int(self.width), int(self.height)), 2)

        # Draw boxes on cart
        box_size = 16
        for i in range(3):
            for j in range(2):
                bx = draw_x + 8 + i * (box_size + 4)
                by = draw_y + 8 + j * (box_size + 4)
                if bx + box_size < draw_x + self.width and by + box_size < draw_y + self.height:
                    pygame.draw.rect(surface, (139, 90, 43), (bx, by, box_size, box_size))

        # Draw worker (simple representation)
        worker_x = draw_x - 20 if self.orientation == "vertical" else draw_x + self.width // 2
        worker_y = draw_y + self.height // 2 if self.orientation == "vertical" else draw_y - 20

        # Worker body
        pygame.draw.circle(surface, (50, 100, 50), (worker_x, worker_y), 12)

        # Animated arm
        arm_offset = math.sin(self.worker_animation * math.pi) * 5
        pygame.draw.line(surface, (50, 100, 50),
                        (worker_x, worker_y),
                        (worker_x + 15, worker_y + arm_offset), 3)

        # Label
        font = pygame.font.Font(None, 16)
        text = font.render("RESTOCKING", True, (50, 100, 50))
        surface.blit(text, (draw_x, draw_y - 20))


class OutOfStockEvent(StoreEvent):
    """
    Out of stock event - item unavailable.

    VISUALIZATION: Empty shelf section with "OUT OF STOCK" sign
    EFFECT: Item cannot be collected from this location
    DURATION: Permanent for episode (simulates real-world stock issues)
    """

    def __init__(self, x: float, y: float, item_name: str):
        super().__init__(
            event_type=EventType.OUT_OF_STOCK,
            x=x,
            y=y,
            width=32,
            height=32,
            severity=EventSeverity.MEDIUM,
            duration=0  # Permanent
        )
        self.item_name = item_name

    def update(self, dt: float) -> bool:
        return self.active  # Always active

    def affects_navigation(self) -> bool:
        return False  # Doesn't block navigation

    def get_affected_item(self) -> str:
        return self.item_name

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)):
        if not self.active:
            return

        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw empty shelf area
        pygame.draw.rect(surface, (200, 200, 200),
                        (draw_x, draw_y, int(self.width), int(self.height)))

        # Draw "X" mark
        pygame.draw.line(surface, (200, 50, 50),
                        (draw_x + 5, draw_y + 5),
                        (draw_x + self.width - 5, draw_y + self.height - 5), 3)
        pygame.draw.line(surface, (200, 50, 50),
                        (draw_x + self.width - 5, draw_y + 5),
                        (draw_x + 5, draw_y + self.height - 5), 3)

        # Draw label
        font = pygame.font.Font(None, 14)
        text = font.render("OUT", True, (200, 50, 50))
        text_rect = text.get_rect(center=(draw_x + self.width//2, draw_y + self.height + 10))
        surface.blit(text, text_rect)


class PromotionalCrowdEvent(StoreEvent):
    """
    Crowd gathered around promotional display.

    VISUALIZATION: Cluster of NPC-like figures
    EFFECT: Slows movement, may block access to items
    DURATION: 1-3 minutes
    """

    def __init__(self, x: float, y: float, severity: EventSeverity = EventSeverity.MEDIUM):
        size = 80 + (severity.value == "high") * 40
        duration_range = EVENT_RESEARCH[EventType.PROMOTIONAL_CROWD].typical_duration

        super().__init__(
            event_type=EventType.PROMOTIONAL_CROWD,
            x=x - size/2,
            y=y - size/2,
            width=size,
            height=size,
            severity=severity,
            duration=random.uniform(duration_range[0], duration_range[1])
        )

        # Generate crowd positions
        self.crowd_positions = []
        num_people = {EventSeverity.LOW: 3, EventSeverity.MEDIUM: 5, EventSeverity.HIGH: 8}[severity]
        for _ in range(num_people):
            angle = random.random() * 2 * math.pi
            dist = random.random() * size / 3
            px = self.x + size/2 + math.cos(angle) * dist
            py = self.y + size/2 + math.sin(angle) * dist
            self.crowd_positions.append((px, py))

    def update(self, dt: float) -> bool:
        if not self.active:
            return False

        self.elapsed += dt

        # Crowd slowly disperses
        if self.elapsed >= self.duration:
            self.active = False
            return False

        return True

    def affects_navigation(self) -> bool:
        return self.active

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)):
        if not self.active:
            return

        # Draw crowd members
        for px, py in self.crowd_positions:
            draw_x = int(px - camera_offset[0])
            draw_y = int(py - camera_offset[1])
            pygame.draw.circle(surface, (150, 150, 150), (draw_x, draw_y), 12)
            pygame.draw.circle(surface, (100, 100, 100), (draw_x, draw_y), 12, 2)

        # Draw promotional sign
        center_x = int(self.x + self.width/2 - camera_offset[0])
        center_y = int(self.y + self.height/2 - camera_offset[1])
        pygame.draw.rect(surface, (255, 100, 100),
                        (center_x - 20, center_y - 30, 40, 20))
        font = pygame.font.Font(None, 16)
        text = font.render("SALE!", True, (255, 255, 255))
        text_rect = text.get_rect(center=(center_x, center_y - 20))
        surface.blit(text, text_rect)


class SampleStationEvent(StoreEvent):
    """
    Free sample station with crowd.

    Similar to promotional crowd but with food service element.
    """

    def __init__(self, x: float, y: float):
        duration_range = EVENT_RESEARCH[EventType.SAMPLE_STATION].typical_duration

        super().__init__(
            event_type=EventType.SAMPLE_STATION,
            x=x - 40,
            y=y - 40,
            width=80,
            height=80,
            severity=EventSeverity.MEDIUM,
            duration=random.uniform(duration_range[0], duration_range[1])
        )

    def update(self, dt: float) -> bool:
        if not self.active:
            return False

        self.elapsed += dt
        if self.elapsed >= self.duration:
            self.active = False
            return False

        return True

    def affects_navigation(self) -> bool:
        return self.active

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)):
        if not self.active:
            return

        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])

        # Draw table
        pygame.draw.rect(surface, (139, 90, 43),
                        (draw_x + 20, draw_y + 20, 40, 40))

        # Draw crowd around table
        positions = [
            (draw_x + 10, draw_y + 40),
            (draw_x + 70, draw_y + 40),
            (draw_x + 40, draw_y + 10),
            (draw_x + 40, draw_y + 70),
        ]
        for px, py in positions:
            pygame.draw.circle(surface, (150, 150, 150), (px, py), 10)

        # Label
        font = pygame.font.Font(None, 14)
        text = font.render("SAMPLES", True, (100, 50, 50))
        surface.blit(text, (draw_x + 15, draw_y - 15))


class StoreEventManager:
    """
    Manages dynamic store events throughout gameplay.

    USAGE:
    ------
    ```python
    manager = StoreEventManager(store_grid)

    # Configure event frequency
    manager.set_event_frequency(EventType.SPILL, 0.1)  # 10% chance per interval

    # In game loop
    manager.update(dt)
    new_events = manager.get_new_events()  # Events that just started
    blocking_rects = manager.get_blocking_areas()  # For collision

    # Draw events
    manager.draw(surface, camera_offset)
    ```

    RESEARCH SCENARIOS:
    ------------------
    Different scenarios can configure different event profiles:
    - "calm": Low event frequency for baseline testing
    - "normal": Realistic event frequency
    - "chaotic": High event frequency for stress testing
    """

    def __init__(self, store_width: int, store_height: int):
        """
        Initialize event manager.

        Args:
            store_width: Store width in pixels
            store_height: Store height in pixels
        """
        self.store_width = store_width
        self.store_height = store_height

        # Active events
        self.events: List[StoreEvent] = []

        # Event generation settings
        self.event_frequencies: Dict[EventType, float] = {
            EventType.SPILL: 0.02,
            EventType.RESTOCKING: 0.03,
            EventType.PROMOTIONAL_CROWD: 0.02,
            EventType.SAMPLE_STATION: 0.01,
        }

        # Timing
        self.event_check_interval = 5.0  # Check for new events every 5 seconds
        self.time_since_check = 0.0

        # Event history for research
        self.event_history: List[Dict] = []

        # Callbacks
        self.on_event_start: Optional[Callable[[StoreEvent], None]] = None
        self.on_event_end: Optional[Callable[[StoreEvent], None]] = None

        # Areas where events shouldn't spawn
        self.exclusion_zones: List[pygame.Rect] = []

    def set_event_frequency(self, event_type: EventType, frequency: float):
        """
        Set spawn frequency for an event type.

        Args:
            event_type: Type of event
            frequency: Probability per check interval (0-1)
        """
        self.event_frequencies[event_type] = frequency

    def set_scenario(self, scenario: str):
        """
        Configure for predefined scenario.

        Args:
            scenario: "calm", "normal", or "chaotic"
        """
        profiles = {
            "calm": {
                EventType.SPILL: 0.005,
                EventType.RESTOCKING: 0.01,
                EventType.PROMOTIONAL_CROWD: 0.005,
                EventType.SAMPLE_STATION: 0.002,
            },
            "normal": {
                EventType.SPILL: 0.02,
                EventType.RESTOCKING: 0.03,
                EventType.PROMOTIONAL_CROWD: 0.02,
                EventType.SAMPLE_STATION: 0.01,
            },
            "chaotic": {
                EventType.SPILL: 0.08,
                EventType.RESTOCKING: 0.1,
                EventType.PROMOTIONAL_CROWD: 0.08,
                EventType.SAMPLE_STATION: 0.05,
            },
        }
        self.event_frequencies = profiles.get(scenario, profiles["normal"])

    def add_exclusion_zone(self, rect: pygame.Rect):
        """Add zone where events shouldn't spawn."""
        self.exclusion_zones.append(rect)

    def _is_valid_spawn_location(self, x: float, y: float, width: float, height: float) -> bool:
        """Check if location is valid for event spawn."""
        event_rect = pygame.Rect(x, y, width, height)

        # Check boundaries
        if x < 50 or x + width > self.store_width - 50:
            return False
        if y < 50 or y + height > self.store_height - 50:
            return False

        # Check exclusion zones
        for zone in self.exclusion_zones:
            if event_rect.colliderect(zone):
                return False

        # Check existing events
        for event in self.events:
            if event_rect.colliderect(event.rect):
                return False

        return True

    def _spawn_random_event(self, event_type: EventType) -> Optional[StoreEvent]:
        """Spawn a random event of the given type."""
        # Find valid spawn location
        for _ in range(10):  # Max attempts
            x = random.randint(100, self.store_width - 100)
            y = random.randint(100, self.store_height - 150)

            if self._is_valid_spawn_location(x, y, 80, 80):
                if event_type == EventType.SPILL:
                    severity = random.choice(list(EventSeverity))
                    return SpillEvent(x, y, severity)
                elif event_type == EventType.RESTOCKING:
                    orientation = random.choice(["vertical", "horizontal"])
                    return RestockingEvent(x, y, orientation)
                elif event_type == EventType.PROMOTIONAL_CROWD:
                    severity = random.choice(list(EventSeverity))
                    return PromotionalCrowdEvent(x, y, severity)
                elif event_type == EventType.SAMPLE_STATION:
                    return SampleStationEvent(x, y)

        return None

    def spawn_event(self, event: StoreEvent):
        """Manually spawn a specific event."""
        self.events.append(event)
        self.event_history.append({
            "type": event.event_type.value,
            "position": (event.x, event.y),
            "time": len(self.event_history),
            "severity": event.severity.value,
        })
        if self.on_event_start:
            self.on_event_start(event)

    def update(self, dt: float) -> List[StoreEvent]:
        """
        Update all events and potentially spawn new ones.

        Args:
            dt: Delta time in seconds

        Returns:
            List of newly spawned events
        """
        new_events = []

        # Update existing events
        for event in self.events[:]:
            still_active = event.update(dt)
            if not still_active:
                if self.on_event_end:
                    self.on_event_end(event)
                self.events.remove(event)

        # Check for new event spawns
        self.time_since_check += dt
        if self.time_since_check >= self.event_check_interval:
            self.time_since_check = 0.0

            for event_type, frequency in self.event_frequencies.items():
                if random.random() < frequency:
                    event = self._spawn_random_event(event_type)
                    if event:
                        self.spawn_event(event)
                        new_events.append(event)

        return new_events

    def get_blocking_areas(self) -> List[pygame.Rect]:
        """Get all areas blocked by active events."""
        return [event.rect for event in self.events if event.affects_navigation()]

    def get_active_events(self) -> List[StoreEvent]:
        """Get all currently active events."""
        return self.events.copy()

    def is_position_affected(self, x: float, y: float, radius: float = 0) -> Optional[StoreEvent]:
        """
        Check if a position is affected by any event.

        Args:
            x, y: Position to check
            radius: Optional radius around position

        Returns:
            Event affecting the position, or None
        """
        check_rect = pygame.Rect(x - radius, y - radius, radius * 2, radius * 2)
        for event in self.events:
            if event.affects_navigation() and event.rect.colliderect(check_rect):
                return event
        return None

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)):
        """Draw all active events."""
        for event in self.events:
            event.draw(surface, camera_offset)

    def get_statistics(self) -> Dict[str, Any]:
        """Get event statistics for research."""
        stats = {
            "active_events": len(self.events),
            "total_events_spawned": len(self.event_history),
            "events_by_type": {},
            "current_blocked_area": sum(e.rect.width * e.rect.height
                                        for e in self.events if e.affects_navigation()),
        }

        for event_type in EventType:
            stats["events_by_type"][event_type.value] = sum(
                1 for e in self.event_history if e["type"] == event_type.value
            )

        return stats

    def get_educational_summary(self) -> str:
        """Get educational summary of active events."""
        if not self.events:
            return "No active store events."

        summary = ["ACTIVE STORE EVENTS:"]
        summary.append("=" * 40)

        for event in self.events:
            info = event.get_educational_info()
            summary.append(f"\n{info['type'].upper()} ({info['severity']})")
            summary.append(f"  Challenge: {info['ai_challenge']}")
            if isinstance(info['time_remaining'], float):
                summary.append(f"  Time remaining: {info['time_remaining']:.1f}s")

        return "\n".join(summary)


# Convenience function
def create_event_manager(store_width: int, store_height: int,
                         scenario: str = "normal") -> StoreEventManager:
    """
    Create configured event manager.

    Args:
        store_width: Store width in pixels
        store_height: Store height in pixels
        scenario: "calm", "normal", or "chaotic"

    Returns:
        Configured StoreEventManager
    """
    manager = StoreEventManager(store_width, store_height)
    manager.set_scenario(scenario)
    return manager


# Educational documentation
EVENT_SYSTEM_DOCUMENTATION = """
DYNAMIC STORE EVENTS - EDUCATIONAL SUMMARY
==========================================

This system creates realistic dynamic challenges for AI agents:

1. SPILL EVENT
   - Creates temporary navigation blockage
   - Tests: Path replanning, patience
   - Duration: 30-90 seconds

2. RESTOCKING EVENT
   - Worker with cart blocks aisle
   - Tests: Alternate route finding
   - Duration: 20-60 seconds

3. OUT OF STOCK EVENT
   - Item unavailable
   - Tests: Substitution logic, plan adaptation
   - Duration: Permanent for episode

4. PROMOTIONAL CROWD
   - Cluster of shoppers at sale
   - Tests: Crowd navigation
   - Duration: 1-3 minutes

5. SAMPLE STATION
   - Free samples attract crowd
   - Tests: Distraction resistance
   - Duration: 2-5 minutes

SCENARIO PROFILES:
- Calm: 5% event rate (baseline testing)
- Normal: 20% event rate (realistic)
- Chaotic: 80% event rate (stress testing)

For research, track:
- Number of events encountered
- Adaptation success rate
- Time lost to events
- Path deviation metrics
"""
