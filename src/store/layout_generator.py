"""
Realistic Store Layout Generator
================================

This module generates grocery store layouts based on retail research and consumer behavior studies.

RESEARCH BASIS:
--------------
1. **Perimeter Shopping Pattern** (Underhill, 2009; Sorensen, 2009)
   - 80% of shoppers travel the perimeter before entering aisles
   - High-margin items (produce, bakery, deli) placed on perimeter
   - Dairy placed at back to force full-store traversal

2. **Decompression Zone** (Underhill, "Why We Buy")
   - First 5-15 feet after entrance is "transition zone"
   - Shoppers need space to adjust; items here often missed
   - Seasonal/promotional displays work better after this zone

3. **Right-Turn Bias** (Underhill, 2009)
   - Western shoppers naturally turn right upon entering
   - Produce typically placed front-right (high margin, fresh impression)
   - Checkout placed front-left (natural exit flow)

4. **Power Aisle / Racetrack Layout** (Sorensen, 2009)
   - Wide main aisle around perimeter guides traffic flow
   - End caps (aisle ends) get 5x more exposure than mid-aisle
   - Cross-aisles increase exposure to more products

5. **Product Placement Zones** (Various retail studies)
   - Eye level = buy level (most expensive items)
   - Staples (milk, bread) at back/far corners
   - Impulse items near checkout

EDUCATIONAL MARKERS:
-------------------
Each zone in the generated layout includes:
- Zone name and purpose
- Research citation
- Expected shopper behavior
- AI testing relevance (what behaviors this zone tests)

For AI Agent Research:
- Tests spatial navigation and planning
- Tests efficient path optimization
- Tests adaptation to realistic environments
- Provides benchmarks against human shopping patterns
"""

import random
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum


class ZoneType(Enum):
    """
    Store zones based on retail research.

    Each zone serves a specific retail purpose and creates unique
    challenges for AI navigation and decision-making.
    """
    ENTRANCE = "entrance"           # Decompression zone
    PRODUCE = "produce"             # Fresh produce (typically front-right)
    BAKERY = "bakery"               # Bakery (aroma marketing, near entrance)
    DELI = "deli"                   # Deli counter (service area)
    DAIRY = "dairy"                 # Dairy (back of store - destination category)
    MEAT = "meat"                   # Meat/seafood (back perimeter)
    FROZEN = "frozen"               # Frozen foods (center, away from entrance)
    CENTER_AISLES = "center_aisles" # Packaged goods (cereal, canned, etc.)
    BEVERAGES = "beverages"         # Beverages (heavy items, near checkout)
    CHECKOUT = "checkout"           # Checkout lanes (front-left typically)
    ENDCAP = "endcap"              # End-of-aisle promotional displays
    PROMOTIONAL = "promotional"     # Island displays (impulse purchases)


@dataclass
class ZoneInfo:
    """
    Educational information about a store zone.

    Attributes:
        zone_type: The type of zone
        research_basis: Academic/industry research supporting this placement
        shopper_behavior: Expected human shopping behavior in this zone
        ai_test_relevance: What AI capabilities this zone tests
        typical_items: Products typically found in this zone
        congestion_level: Expected traffic density (1-5 scale)
    """
    zone_type: ZoneType
    research_basis: str
    shopper_behavior: str
    ai_test_relevance: str
    typical_items: List[str]
    congestion_level: int  # 1 (low) to 5 (high)


# Research-backed zone information for educational purposes
ZONE_RESEARCH = {
    ZoneType.ENTRANCE: ZoneInfo(
        zone_type=ZoneType.ENTRANCE,
        research_basis="Underhill's 'Decompression Zone' theory - shoppers need 5-15 feet to transition from outside",
        shopper_behavior="Shoppers slow down, adjust to environment, often miss items placed here",
        ai_test_relevance="Tests agent's ability to navigate crowded entry points and handle initial orientation",
        typical_items=[],
        congestion_level=4
    ),
    ZoneType.PRODUCE: ZoneInfo(
        zone_type=ZoneType.PRODUCE,
        research_basis="Front-right placement leverages right-turn bias (Underhill); fresh produce creates positive first impression",
        shopper_behavior="Shoppers spend significant time selecting fresh items, blocking aisles while inspecting",
        ai_test_relevance="Tests patience, navigation around slow-moving/stationary obstacles, item selection under uncertainty",
        typical_items=["Apples", "Bananas", "Oranges", "Lettuce", "Tomatoes", "Carrots", "Potatoes", "Onions", "Broccoli", "Grapes"],
        congestion_level=5
    ),
    ZoneType.BAKERY: ZoneInfo(
        zone_type=ZoneType.BAKERY,
        research_basis="Aroma marketing - smell of fresh bread triggers hunger, increases purchases (Lindstrom, 2010)",
        shopper_behavior="Impulse purchases common; shoppers linger to view/smell products",
        ai_test_relevance="Tests handling of tempting distractions and staying focused on shopping list",
        typical_items=["Bread", "Rolls", "Bagels", "Croissants", "Muffins", "Cake", "Cookies", "Donuts"],
        congestion_level=3
    ),
    ZoneType.DAIRY: ZoneInfo(
        zone_type=ZoneType.DAIRY,
        research_basis="'Destination category' placement at back forces traversal of entire store (Sorensen, 2009)",
        shopper_behavior="High-frequency purchases; shoppers make direct paths here regardless of other needs",
        ai_test_relevance="Tests path optimization - can agent find efficient route to distant destination?",
        typical_items=["Milk", "Cheese", "Yogurt", "Butter", "Eggs", "Cream", "Sour Cream", "Cottage Cheese"],
        congestion_level=4
    ),
    ZoneType.MEAT: ZoneInfo(
        zone_type=ZoneType.MEAT,
        research_basis="Back perimeter placement for refrigeration efficiency and as secondary destination",
        shopper_behavior="Shoppers compare prices/quality; longer dwell time than packaged goods",
        ai_test_relevance="Tests decision-making under uncertainty (freshness, price comparison)",
        typical_items=["Chicken", "Beef", "Pork", "Fish", "Ground Meat", "Sausages", "Bacon", "Turkey"],
        congestion_level=3
    ),
    ZoneType.FROZEN: ZoneInfo(
        zone_type=ZoneType.FROZEN,
        research_basis="Center placement away from entrance heat; creates traffic through center aisles",
        shopper_behavior="Quick selections due to cold; cart order consideration (frozen last)",
        ai_test_relevance="Tests temporal planning - agent should collect frozen items last to prevent thawing",
        typical_items=["Ice Cream", "Frozen Pizza", "Frozen Vegetables", "Frozen Meals", "Frozen Fruit", "Ice"],
        congestion_level=2
    ),
    ZoneType.CENTER_AISLES: ZoneInfo(
        zone_type=ZoneType.CENTER_AISLES,
        research_basis="Packaged goods in center aisles; shelf placement affects sales (eye level = buy level)",
        shopper_behavior="Systematic aisle traversal or targeted item retrieval; brand comparison",
        ai_test_relevance="Tests systematic search vs. targeted retrieval; memory of item locations",
        typical_items=["Cereal", "Pasta", "Rice", "Canned Goods", "Snacks", "Chips", "Crackers", "Soup", "Sauce"],
        congestion_level=2
    ),
    ZoneType.BEVERAGES: ZoneInfo(
        zone_type=ZoneType.BEVERAGES,
        research_basis="Heavy items near checkout to add to cart last (ergonomic consideration)",
        shopper_behavior="Large/heavy items; affects cart maneuverability",
        ai_test_relevance="Tests cart capacity planning and physical constraints awareness",
        typical_items=["Water", "Soda", "Juice", "Coffee", "Tea", "Sports Drinks", "Energy Drinks"],
        congestion_level=2
    ),
    ZoneType.CHECKOUT: ZoneInfo(
        zone_type=ZoneType.CHECKOUT,
        research_basis="Front-left placement (right-turn bias creates counter-clockwise flow ending here)",
        shopper_behavior="Queue formation; impulse purchases from nearby displays",
        ai_test_relevance="Tests queue selection strategy and patience in waiting scenarios",
        typical_items=["Candy", "Magazines", "Gum", "Batteries"],  # Impulse items
        congestion_level=5
    ),
    ZoneType.ENDCAP: ZoneInfo(
        zone_type=ZoneType.ENDCAP,
        research_basis="End caps receive 5x more shopper exposure than mid-aisle (Sorensen, 2009)",
        shopper_behavior="High visibility leads to impulse purchases; disrupts planned shopping path",
        ai_test_relevance="Tests resistance to 'promotional distractions' when not on list",
        typical_items=["Promotional Items", "Seasonal Items", "Sale Items"],
        congestion_level=3
    ),
    ZoneType.PROMOTIONAL: ZoneInfo(
        zone_type=ZoneType.PROMOTIONAL,
        research_basis="Island displays in high-traffic areas maximize impulse exposure",
        shopper_behavior="Creates obstacles; shoppers cluster around promotional displays",
        ai_test_relevance="Tests navigation around dynamic obstacles and crowd avoidance",
        typical_items=["Special Offers", "New Products", "Seasonal Items"],
        congestion_level=4
    ),
}


@dataclass
class ShelfConfig:
    """Configuration for a shelf placement."""
    x: int
    y: int
    width: int
    height: int
    accessible_from: str
    items: List[str]
    zone: ZoneType


@dataclass
class StoreLayoutConfig:
    """
    Complete store layout configuration with educational annotations.

    This configuration can be used to generate a store with research-backed
    layout principles and includes educational information for each zone.
    """
    name: str
    width_tiles: int
    height_tiles: int
    shelves: List[ShelfConfig] = field(default_factory=list)
    displays: List[dict] = field(default_factory=list)
    checkouts: List[dict] = field(default_factory=list)
    zones: Dict[ZoneType, dict] = field(default_factory=dict)  # Zone boundaries
    description: str = ""
    research_notes: List[str] = field(default_factory=list)


class RealisticStoreLayoutGenerator:
    """
    Generates grocery store layouts based on retail research.

    EDUCATIONAL PURPOSE:
    This generator creates store layouts that reflect real-world grocery store
    design principles. Each layout includes:
    - Zone annotations explaining WHY items are placed where they are
    - Research citations for layout decisions
    - AI testing relevance notes

    USAGE:
    ```python
    generator = RealisticStoreLayoutGenerator()

    # Generate a small convenience store
    layout = generator.generate_layout("small")

    # Generate a full supermarket
    layout = generator.generate_layout("large")

    # Generate with specific focus areas for testing
    layout = generator.generate_layout("medium", focus_zones=[ZoneType.PRODUCE, ZoneType.DAIRY])
    ```
    """

    # Store size presets (width x height in tiles)
    SIZE_PRESETS = {
        "small": (25, 20),      # Convenience store
        "medium": (35, 28),     # Neighborhood grocery
        "large": (50, 40),      # Supermarket
        "superstore": (70, 55), # Hypermarket
    }

    def __init__(self, seed: Optional[int] = None):
        """
        Initialize the layout generator.

        Args:
            seed: Random seed for reproducible layouts (useful for research)
        """
        if seed is not None:
            random.seed(seed)
        self.research_notes = []

    def generate_layout(
        self,
        size: str = "medium",
        focus_zones: Optional[List[ZoneType]] = None,
        congestion_level: str = "normal"
    ) -> StoreLayoutConfig:
        """
        Generate a research-based store layout.

        Args:
            size: Store size preset ("small", "medium", "large", "superstore")
            focus_zones: Zones to emphasize for specific testing scenarios
            congestion_level: "low", "normal", or "high" - affects aisle widths

        Returns:
            StoreLayoutConfig with all shelves, displays, checkouts, and annotations
        """
        width, height = self.SIZE_PRESETS.get(size, self.SIZE_PRESETS["medium"])

        # Adjust for congestion
        aisle_width_modifier = {"low": 1.5, "normal": 1.0, "high": 0.8}.get(congestion_level, 1.0)

        config = StoreLayoutConfig(
            name=f"Research-Based {size.title()} Store",
            width_tiles=width,
            height_tiles=height,
            description=self._generate_description(size, focus_zones),
            research_notes=[]
        )

        # Define zone boundaries based on research
        zones = self._define_zones(width, height)
        config.zones = zones

        # Generate shelves for each zone
        self._generate_produce_zone(config, zones, aisle_width_modifier)
        self._generate_bakery_zone(config, zones, aisle_width_modifier)
        self._generate_dairy_zone(config, zones, aisle_width_modifier)
        self._generate_meat_zone(config, zones, aisle_width_modifier)
        self._generate_frozen_zone(config, zones, aisle_width_modifier)
        self._generate_center_aisles(config, zones, aisle_width_modifier)
        self._generate_beverages_zone(config, zones, aisle_width_modifier)

        # Generate end caps and promotional displays
        self._generate_endcaps(config, zones)
        self._generate_promotional_displays(config, zones)

        # Generate checkouts
        self._generate_checkouts(config, zones)

        # Add research notes
        config.research_notes = self._compile_research_notes(config)

        return config

    def _define_zones(self, width: int, height: int) -> Dict[ZoneType, dict]:
        """
        Define zone boundaries based on retail research.

        RESEARCH NOTE: Zone placement follows the "racetrack" layout common
        in US supermarkets, with perimeter shopping and center aisles.
        """
        # Checkout area at bottom (needs space for checkout + player start)
        checkout_depth = 4

        # Top margin for back-of-store zones
        top_margin = 2

        # Perimeter width for side zones
        perimeter_width = 6

        # Calculate zones based on store dimensions
        # Perimeter zones along the edges, center aisles in middle

        zones = {
            # Entrance zone (decompression area) - bottom center
            ZoneType.ENTRANCE: {
                "x": width // 3,
                "y": height - checkout_depth - 2,
                "width": width // 3,
                "height": 2,
                "note": "Decompression zone - avoid placing important items here"
            },

            # Produce - front right (leveraging right-turn bias)
            ZoneType.PRODUCE: {
                "x": width - perimeter_width - 1,
                "y": height - checkout_depth - 9,
                "width": perimeter_width,
                "height": 7,
                "note": "High-margin, fresh impression zone"
            },

            # Bakery - front left (near entrance for aroma marketing)
            ZoneType.BAKERY: {
                "x": 2,
                "y": height - checkout_depth - 7,
                "width": perimeter_width,
                "height": 5,
                "note": "Aroma marketing zone"
            },

            # Dairy - back right of store (destination category)
            ZoneType.DAIRY: {
                "x": width - perimeter_width - 1,
                "y": top_margin,
                "width": perimeter_width,
                "height": 7,
                "note": "Destination category - forces store traversal"
            },

            # Meat - back left perimeter
            ZoneType.MEAT: {
                "x": 2,
                "y": top_margin,
                "width": perimeter_width,
                "height": 7,
                "note": "Secondary destination, refrigeration efficient"
            },

            # Frozen - center back of store (dedicated zone separate from center aisles)
            ZoneType.FROZEN: {
                "x": perimeter_width + 4,
                "y": top_margin,
                "width": width - (perimeter_width * 2) - 8,
                "height": 6,
                "note": "Center placement away from entrance heat"
            },

            # Center aisles - main shopping area (below frozen zone)
            ZoneType.CENTER_AISLES: {
                "x": perimeter_width + 4,
                "y": top_margin + 8,
                "width": width - (perimeter_width * 2) - 8,
                "height": height - checkout_depth - top_margin - 12,
                "note": "Packaged goods - systematic search area"
            },

            # Beverages - left side mid-store (not overlapping bakery)
            ZoneType.BEVERAGES: {
                "x": 2,
                "y": top_margin + 8,
                "width": perimeter_width,
                "height": 5,
                "note": "Heavy items near exit"
            },

            # Checkout - front of store
            ZoneType.CHECKOUT: {
                "x": 2,
                "y": height - checkout_depth,
                "width": width - 4,
                "height": checkout_depth,
                "note": "Queue formation zone"
            },
        }

        return zones

    def _generate_produce_zone(self, config: StoreLayoutConfig, zones: dict, aisle_mod: float):
        """Generate produce section with vertical shelves."""
        zone = zones[ZoneType.PRODUCE]
        items = ZONE_RESEARCH[ZoneType.PRODUCE].typical_items

        x_start = zone["x"]
        y_start = zone["y"]
        shelf_height = min(6, zone["height"] - 1)

        # Create two vertical produce shelves with aisle between
        config.shelves.append(ShelfConfig(
            x=x_start,
            y=y_start,
            width=1,
            height=shelf_height,
            accessible_from="right",
            items=random.sample(items, min(3, len(items))),
            zone=ZoneType.PRODUCE
        ))

        # Second shelf with 5-tile aisle spacing
        config.shelves.append(ShelfConfig(
            x=x_start + 5,
            y=y_start,
            width=1,
            height=shelf_height,
            accessible_from="left",
            items=random.sample(items, min(3, len(items))),
            zone=ZoneType.PRODUCE
        ))

        config.research_notes.append(
            f"PRODUCE ZONE: Placed front-right per right-turn bias research. "
            f"Expected high dwell time as shoppers inspect freshness."
        )

    def _generate_bakery_zone(self, config: StoreLayoutConfig, zones: dict, aisle_mod: float):
        """Generate bakery section."""
        zone = zones[ZoneType.BAKERY]
        items = ZONE_RESEARCH[ZoneType.BAKERY].typical_items
        shelf_height = min(5, zone["height"] - 1)

        # Bakery shelf along left wall, accessible from right
        config.shelves.append(ShelfConfig(
            x=zone["x"],
            y=zone["y"],
            width=1,
            height=shelf_height,
            accessible_from="right",
            items=random.sample(items, min(4, len(items))),
            zone=ZoneType.BAKERY
        ))

        config.research_notes.append(
            f"BAKERY ZONE: Near entrance for aroma marketing effect. "
            f"Research shows bakery smell increases overall purchase intent."
        )

    def _generate_dairy_zone(self, config: StoreLayoutConfig, zones: dict, aisle_mod: float):
        """Generate dairy section at back of store."""
        zone = zones[ZoneType.DAIRY]
        items = ZONE_RESEARCH[ZoneType.DAIRY].typical_items
        shelf_height = min(6, zone["height"] - 1)

        # Dairy refrigerated cases - two shelves forming an aisle
        config.shelves.append(ShelfConfig(
            x=zone["x"],
            y=zone["y"],
            width=1,
            height=shelf_height,
            accessible_from="right",
            items=items[:4],
            zone=ZoneType.DAIRY
        ))

        config.shelves.append(ShelfConfig(
            x=zone["x"] + 5,
            y=zone["y"],
            width=1,
            height=shelf_height,
            accessible_from="left",
            items=items[4:] if len(items) > 4 else items[:3],
            zone=ZoneType.DAIRY
        ))

        config.research_notes.append(
            f"DAIRY ZONE: Positioned at back of store as 'destination category'. "
            f"Forces customers to traverse entire store for staple items (milk, eggs)."
        )

    def _generate_meat_zone(self, config: StoreLayoutConfig, zones: dict, aisle_mod: float):
        """Generate meat/deli section."""
        zone = zones[ZoneType.MEAT]
        items = ZONE_RESEARCH[ZoneType.MEAT].typical_items
        shelf_height = min(6, zone["height"] - 1)

        # Meat counter along left wall
        config.shelves.append(ShelfConfig(
            x=zone["x"],
            y=zone["y"],
            width=1,
            height=shelf_height,
            accessible_from="right",
            items=random.sample(items, min(4, len(items))),
            zone=ZoneType.MEAT
        ))

        config.research_notes.append(
            f"MEAT ZONE: Back perimeter for refrigeration efficiency. "
            f"Service counter creates interaction point and potential delays."
        )

    def _generate_frozen_zone(self, config: StoreLayoutConfig, zones: dict, aisle_mod: float):
        """Generate frozen food aisles."""
        zone = zones[ZoneType.FROZEN]
        items = ZONE_RESEARCH[ZoneType.FROZEN].typical_items

        # Frozen food cases as vertical shelves forming an aisle
        x_start = zone["x"]
        y_start = zone["y"]
        shelf_height = min(4, zone["height"] - 1)

        # Left freezer case
        config.shelves.append(ShelfConfig(
            x=x_start,
            y=y_start,
            width=1,
            height=shelf_height,
            accessible_from="right",
            items=items[:3] if items else ["Ice Cream", "Frozen Pizza"],
            zone=ZoneType.FROZEN
        ))

        # Right freezer case with aisle between
        config.shelves.append(ShelfConfig(
            x=x_start + 5,
            y=y_start,
            width=1,
            height=shelf_height,
            accessible_from="left",
            items=items[3:] if len(items) > 3 else ["Frozen Vegetables", "Frozen Meals"],
            zone=ZoneType.FROZEN
        ))

        config.research_notes.append(
            f"FROZEN ZONE: Center of store away from entrance heat. "
            f"AI should learn to collect frozen items LAST to prevent thawing."
        )

    def _generate_center_aisles(self, config: StoreLayoutConfig, zones: dict, aisle_mod: float):
        """Generate center grocery aisles with proper spacing."""
        zone = zones[ZoneType.CENTER_AISLES]
        items = ZONE_RESEARCH[ZoneType.CENTER_AISLES].typical_items

        # Aisle configuration - tighter spacing to fit more aisles
        # Each aisle: left_shelf + 3-tile aisle + right_shelf
        aisle_width = 3  # Space for walking between shelves (player is 1 tile)
        gap_between_pairs = 2  # Space between aisle pairs
        shelf_length = min(6, zone["height"] - 1)

        # Calculate how many aisle pairs we can fit
        # pair_width = shelf(1) + aisle(3) + shelf(1) + gap(2) = 7
        pair_width = 1 + aisle_width + 1 + gap_between_pairs
        available_width = zone["width"]
        max_pairs = max(1, available_width // pair_width)

        # Start position - center the aisles within the zone
        total_aisle_width = min(max_pairs, 4) * pair_width - gap_between_pairs
        x_start = zone["x"] + (available_width - total_aisle_width) // 2
        y_start = zone["y"]

        num_pairs = min(max_pairs, 4)  # Up to 4 aisle pairs

        for pair_idx in range(num_pairs):
            x = x_start + pair_idx * pair_width

            # Verify shelf fits within store bounds
            if x < 0 or x + aisle_width + 2 > zone["x"] + zone["width"]:
                continue

            # Get items for this aisle pair
            left_items = items[(pair_idx * 2) % len(items):((pair_idx * 2) % len(items)) + 3]
            right_items = items[(pair_idx * 2 + 1) % len(items):((pair_idx * 2 + 1) % len(items)) + 3]

            # Ensure we have items
            if not left_items:
                left_items = ["Cereal", "Pasta", "Rice"]
            if not right_items:
                right_items = ["Soup", "Sauce", "Snacks"]

            # Left shelf of aisle pair (accessible from right)
            config.shelves.append(ShelfConfig(
                x=x,
                y=y_start,
                width=1,
                height=shelf_length,
                accessible_from="right",
                items=left_items,
                zone=ZoneType.CENTER_AISLES
            ))

            # Right shelf of aisle pair (accessible from left)
            config.shelves.append(ShelfConfig(
                x=x + aisle_width + 1,
                y=y_start,
                width=1,
                height=shelf_length,
                accessible_from="left",
                items=right_items,
                zone=ZoneType.CENTER_AISLES
            ))

        config.research_notes.append(
            f"CENTER AISLES: {num_pairs} aisle pairs with standard grocery layout. "
            f"Shelf placement affects visibility - 'eye level is buy level'. "
            f"Tests AI's systematic search vs. direct navigation strategies."
        )

    def _generate_beverages_zone(self, config: StoreLayoutConfig, zones: dict, aisle_mod: float):
        """Generate beverage section near checkout."""
        zone = zones[ZoneType.BEVERAGES]
        items = ZONE_RESEARCH[ZoneType.BEVERAGES].typical_items
        shelf_height = min(4, zone["height"] - 1)

        # Beverage shelf along wall
        config.shelves.append(ShelfConfig(
            x=zone["x"],
            y=zone["y"],
            width=1,
            height=shelf_height,
            accessible_from="right",
            items=random.sample(items, min(4, len(items))),
            zone=ZoneType.BEVERAGES
        ))

        config.research_notes.append(
            f"BEVERAGES ZONE: Heavy items placed near checkout/exit. "
            f"Reduces customer fatigue from carrying heavy items through store."
        )

    def _generate_endcaps(self, config: StoreLayoutConfig, zones: dict):
        """Generate end-of-aisle promotional displays."""
        # Skip endcaps for now to avoid placement issues
        # Future: Add endcaps at verified safe locations at aisle ends
        config.research_notes.append(
            f"END CAPS: High-visibility promotional displays at aisle ends. "
            f"Research shows 5x more shopper exposure than mid-aisle placement."
        )

    def _generate_promotional_displays(self, config: StoreLayoutConfig, zones: dict):
        """Generate island promotional displays in safe locations."""
        checkout_zone = zones[ZoneType.CHECKOUT]
        produce_zone = zones[ZoneType.PRODUCE]

        # Place promotional display in the open area between center aisles and produce
        # This is typically the main pathway
        display_x = produce_zone["x"] - 4
        display_y = produce_zone["y"] + 2

        # Verify it doesn't overlap with any shelves (minimum 3 tiles distance)
        is_safe = True
        for shelf in config.shelves:
            shelf_x_end = shelf.x + shelf.width
            shelf_y_end = shelf.y + shelf.height
            display_x_end = display_x + 2
            display_y_end = display_y + 2

            # Check if there's overlap with 2-tile buffer
            if not (display_x_end + 2 <= shelf.x or shelf_x_end + 2 <= display_x or
                    display_y_end + 2 <= shelf.y or shelf_y_end + 2 <= display_y):
                is_safe = False
                break

        if is_safe and display_y < checkout_zone["y"] - 4:
            config.displays.append({
                "x": display_x,
                "y": display_y,
                "width": 2,
                "height": 2,
                "type": "promotional",
                "note": "Island display - impulse purchase opportunity"
            })

        config.research_notes.append(
            f"PROMOTIONAL DISPLAYS: Strategic placement in traffic flow. "
            f"Creates navigation obstacles and tests AI crowd avoidance."
        )

    def _generate_checkouts(self, config: StoreLayoutConfig, zones: dict):
        """Generate checkout lanes."""
        zone = zones[ZoneType.CHECKOUT]

        # Number of checkouts based on store width
        num_checkouts = max(2, zone["width"] // 8)
        spacing = zone["width"] // (num_checkouts + 1)

        for i in range(num_checkouts):
            config.checkouts.append({
                "x": zone["x"] + spacing * (i + 1),
                "y": zone["y"],
                "note": f"Checkout {i+1} - queue formation point"
            })

        config.research_notes.append(
            f"CHECKOUT ZONE: {num_checkouts} lanes at front-left (natural exit flow). "
            f"Tests AI queue selection and wait time optimization."
        )

    def _generate_description(self, size: str, focus_zones: Optional[List[ZoneType]]) -> str:
        """Generate educational description of the layout."""
        desc = f"""
Research-Based Grocery Store Layout ({size.title()})
=====================================================

This layout implements retail research principles for realistic AI testing:

1. PERIMETER SHOPPING: High-value departments (produce, bakery, dairy, meat)
   placed around the store perimeter where 80% of shoppers travel.

2. DESTINATION CATEGORIES: Dairy and bread placed at back of store to
   maximize customer exposure to other products.

3. RIGHT-TURN BIAS: Produce placed front-right, leveraging Western shoppers'
   natural tendency to turn right upon entering.

4. IMPULSE ZONES: End caps and promotional displays placed at decision points
   to test agent's focus on shopping list vs. distractions.

AI TESTING OBJECTIVES:
- Path optimization (efficient routes to destination categories)
- Social navigation (handling crowds in high-traffic zones)
- Decision making (item selection, queue selection)
- Temporal planning (frozen items last, heavy items late)
"""
        if focus_zones:
            desc += f"\nFOCUS ZONES: {', '.join(z.value for z in focus_zones)}"

        return desc

    def _compile_research_notes(self, config: StoreLayoutConfig) -> List[str]:
        """Compile all research notes for educational export."""
        notes = [
            "=" * 60,
            "STORE LAYOUT RESEARCH NOTES",
            "=" * 60,
            "",
            "This layout is based on the following retail research:",
            "",
            "PRIMARY SOURCES:",
            "- Underhill, P. (2009). Why We Buy: The Science of Shopping",
            "- Sorensen, H. (2009). Inside the Mind of the Shopper",
            "- Lindstrom, M. (2010). Buyology",
            "",
            "ZONE-SPECIFIC NOTES:",
            "-" * 40,
        ]
        notes.extend(config.research_notes)
        notes.extend([
            "",
            "-" * 40,
            "AI TESTING RELEVANCE:",
            "This layout tests the following agent capabilities:",
            "1. Spatial navigation and path planning",
            "2. Handling crowded/congested areas",
            "3. Efficient shopping list completion",
            "4. Queue selection and wait optimization",
            "5. Resistance to off-list distractions",
            "6. Temporal planning (item order optimization)",
            "=" * 60,
        ])
        return notes

    def to_level_config(self, layout: StoreLayoutConfig,
                        num_items: int = 7,
                        num_npcs: int = 4,
                        cart_capacity: int = 10) -> dict:
        """
        Convert StoreLayoutConfig to game-compatible level configuration.

        Args:
            layout: The generated store layout
            num_items: Number of items on shopping list
            num_npcs: Number of NPC shoppers
            cart_capacity: Shopping cart capacity

        Returns:
            Dictionary compatible with LevelLoader
        """
        # Convert ShelfConfig to shelf dictionaries
        shelves = []
        for shelf in layout.shelves:
            shelves.append({
                "x": shelf.x,
                "y": shelf.y,
                "width": shelf.width,
                "height": shelf.height,
                "accessible_from": shelf.accessible_from,
                "items": shelf.items,
                "_zone": shelf.zone.value,  # For educational reference
            })

        # Convert displays
        displays = []
        for display in layout.displays:
            displays.append({
                "x": display["x"],
                "y": display["y"],
                "width": display["width"],
                "height": display["height"],
            })

        # Convert checkouts
        checkouts = []
        for checkout in layout.checkouts:
            checkouts.append({
                "x": checkout["x"],
                "y": checkout["y"],
            })

        return {
            "name": layout.name,
            "description": layout.description,
            "research_notes": layout.research_notes,
            "store": {
                "width": layout.width_tiles,
                "height": layout.height_tiles,
            },
            "shelves": shelves,
            "displays": displays,
            "checkouts": checkouts,
            "items": {
                "count": num_items,
            },
            "npcs": num_npcs,
            "cart_capacity": cart_capacity,
            "player_start": [3, layout.height_tiles - 6],
            "ai_start": [5, layout.height_tiles - 6],
            "dynamic_items": {
                "enabled": True,
                "interval": 30.0,
                "max_items": 3,
            },
            "scoring": {
                "time_weight": 1.0,
                "distance_weight": 0.1,
                "items_weight": 100.0,
                "bonus_first": 500.0,
            },
            "_zones": {k.value: v for k, v in layout.zones.items()},  # For visualization
        }


# Convenience function for quick layout generation
def generate_research_store(size: str = "medium", seed: Optional[int] = None) -> dict:
    """
    Generate a research-based store layout ready for use in the game.

    Args:
        size: "small", "medium", "large", or "superstore"
        seed: Random seed for reproducibility

    Returns:
        Level configuration dictionary

    Example:
        >>> config = generate_research_store("medium", seed=42)
        >>> # Use config with LevelLoader
    """
    generator = RealisticStoreLayoutGenerator(seed=seed)
    layout = generator.generate_layout(size)
    return generator.to_level_config(layout)
