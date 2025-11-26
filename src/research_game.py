"""
Research Mode Game
==================

Extended game implementation with research features for AI agent testing.

This module integrates all research components:
- Research-based store layouts
- Diverse NPC archetypes
- Dynamic store events
- Comprehensive metrics collection
- Educational overlays

USAGE:
------
```python
from src.research_game import ResearchGame, ResearchConfig

config = ResearchConfig(
    scenario="comp_benchmark",
    enable_metrics=True,
    show_educational_overlay=True
)

game = ResearchGame(config)
game.run()
```

For headless operation (AI training):
```python
game = ResearchGame(config, headless=True)
state = game.reset()
while not done:
    state, reward, done, info = game.step(action)
```
"""

import pygame
import random
from typing import Optional, Dict, List, Tuple, Any
from dataclasses import dataclass, field

from src.settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, TILE_SIZE,
    COLOR_BACKGROUND, DEFAULT_CART_CAPACITY, PLAYER_SIZE
)
from src.store.grid import StoreGrid
from src.store.layout_generator import RealisticStoreLayoutGenerator, ZoneType, ZONE_RESEARCH
from src.entities.player import Player
from src.entities.ai_opponent import AIOpponent
from src.entities.npc_archetypes import (
    create_npc, create_realistic_npc_mix, ShopperType,
    NPCShopperArchetype, ARCHETYPE_CONFIGS
)
from src.systems.collision import CollisionSystem
from src.systems.shopping_list import ShoppingListManager
from src.systems.scoring import ScoringSystem
from src.systems.store_events import StoreEventManager, EventType
from src.systems.research_metrics import ResearchMetricsCollector
from src.scenarios.research_scenarios import (
    ScenarioManager, ScenarioType, ScenarioConfig, get_scenario
)
from src.levels.level_loader import LevelLoader
from src.ui.hud import HUD


@dataclass
class ResearchConfig:
    """
    Configuration for research mode game.

    Attributes:
        scenario: Scenario name or ScenarioType
        enable_metrics: Whether to collect research metrics
        show_educational_overlay: Display research annotations
        seed: Random seed for reproducibility
        event_scenario: "calm", "normal", or "chaotic"
        npc_archetype_mode: "random", "realistic_mix", or "specific"
        specific_archetypes: List of specific archetypes if mode is "specific"
        headless: Run without graphics
        metrics_output_dir: Directory for metrics output
    """
    scenario: str = "comp_benchmark"
    enable_metrics: bool = True
    show_educational_overlay: bool = True
    seed: Optional[int] = 42
    event_scenario: str = "normal"
    npc_archetype_mode: str = "realistic_mix"
    specific_archetypes: List[str] = field(default_factory=list)
    headless: bool = False
    metrics_output_dir: str = "research_results"


class ResearchGame:
    """
    Research-enhanced game with all evaluation features.

    EDUCATIONAL FEATURES:
    - Zone annotations showing retail research basis
    - NPC archetype labels with behavior descriptions
    - Event indicators with AI challenge descriptions
    - Real-time metrics display

    This class extends the base Game with research capabilities
    while maintaining compatibility with the original gameplay.
    """

    HUD_HEIGHT = 100  # Extended for research info

    def __init__(self, config: Optional[ResearchConfig] = None, headless: bool = False):
        """
        Initialize research game.

        Args:
            config: Research configuration
            headless: If True, run without graphics (for AI training)
        """
        self.config = config or ResearchConfig()
        self.headless = headless or self.config.headless

        # Set random seed
        if self.config.seed is not None:
            random.seed(self.config.seed)

        # Initialize pygame only if not headless
        if not self.headless:
            pygame.init()
            pygame.display.set_caption(f"{TITLE} - Research Mode")
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
            self.clock = pygame.time.Clock()
        else:
            self.screen = None
            self.clock = None

        self.running = True

        # Load scenario
        self.scenario_manager = ScenarioManager()
        if isinstance(self.config.scenario, str):
            try:
                scenario_type = ScenarioType(self.config.scenario)
            except ValueError:
                scenario_type = ScenarioType.COMP_BENCHMARK
        else:
            scenario_type = self.config.scenario

        self.scenario = self.scenario_manager.get_scenario(scenario_type)

        # Systems
        self.layout_generator = RealisticStoreLayoutGenerator(self.config.seed)
        self.shopping_manager = ShoppingListManager()
        self.scoring = ScoringSystem()
        self.hud = HUD() if not self.headless else None

        # Metrics collection
        self.metrics_collector: Optional[ResearchMetricsCollector] = None
        if self.config.enable_metrics:
            self._init_metrics_collector()

        # Game state
        self.game_state = 'menu'
        self.time_elapsed = 0.0
        self.countdown_timer = 3.0

        # Camera/View
        self.camera_offset = [0, 0]
        self.scale = 1.0
        self.game_surface = None

        # Game objects
        self.store: Optional[StoreGrid] = None
        self.player: Optional[Player] = None
        self.ai: Optional[AIOpponent] = None
        self.npcs: List[NPCShopperArchetype] = []
        self.collision_system: Optional[CollisionSystem] = None
        self.event_manager: Optional[StoreEventManager] = None
        self.shopping_list: List[str] = []

        # Research display
        self.show_zones = self.config.show_educational_overlay
        self.show_npc_info = self.config.show_educational_overlay
        self.show_metrics = self.config.show_educational_overlay
        self.zone_boundaries: Dict[ZoneType, dict] = {}

        # Results
        self.winner = None
        self.player_score = None
        self.ai_score = None

    def _init_metrics_collector(self):
        """Initialize metrics collector for current scenario."""
        self.metrics_collector = ResearchMetricsCollector(
            scenario_name=self.scenario.name,
            shopping_list=[],  # Updated when level loads
            seed=self.config.seed
        )

    def load_research_level(self):
        """Load level using research-based layout generation."""
        # Generate research-based store layout
        store_config = self.scenario.store_config
        size = store_config.get("size", "medium")

        layout = self.layout_generator.generate_layout(size)
        level_config = self.layout_generator.to_level_config(
            layout,
            num_items=self.scenario.task_config.get("item_count", 7),
            num_npcs=self.scenario.npc_config.get("count", 6),
            cart_capacity=10
        )

        # Store zone boundaries for visualization
        self.zone_boundaries = layout.zones

        # Build store from generated config
        self._build_store_from_config(level_config)

        # Configure event manager
        self.event_manager = StoreEventManager(self.store.width, self.store.height)
        if self.scenario.event_config.get("enabled", True):
            self.event_manager.set_scenario(self.config.event_scenario)

        # Update metrics collector
        if self.metrics_collector:
            self.metrics_collector.shopping_list = self.shopping_list.copy()

        # Reset state
        self.time_elapsed = 0.0
        self.countdown_timer = 3.0
        self.game_state = 'countdown'
        self.winner = None

    def _build_store_from_config(self, config: dict):
        """Build store grid and entities from configuration."""
        # Create store grid
        store_cfg = config['store']
        self.store = StoreGrid(store_cfg['width'], store_cfg['height'])

        # Calculate view scale
        if not self.headless:
            available_height = SCREEN_HEIGHT - self.HUD_HEIGHT
            scale_x = SCREEN_WIDTH / self.store.width
            scale_y = available_height / self.store.height
            self.scale = min(scale_x, scale_y, 1.0)
            self.game_surface = pygame.Surface((self.store.width, self.store.height))

        # Add shelves
        for shelf_cfg in config.get('shelves', []):
            shelf = self.store.add_shelf(
                shelf_cfg['x'], shelf_cfg['y'],
                shelf_cfg['width'], shelf_cfg['height'],
                shelf_cfg.get('accessible_from', 'right')
            )
            for item_name in shelf_cfg.get('items', []):
                shelf.add_item(item_name)

        # Add displays
        for display_cfg in config.get('displays', []):
            self.store.add_display(
                display_cfg['x'], display_cfg['y'],
                display_cfg['width'], display_cfg['height']
            )

        # Add checkouts
        for checkout_cfg in config.get('checkouts', []):
            self.store.add_checkout(checkout_cfg['x'], checkout_cfg['y'])

        # Setup collision system
        self.collision_system = CollisionSystem(self.store)

        # Create player
        player_start = config.get('player_start', [3, self.store.height_tiles - 6])
        cart_capacity = config.get('cart_capacity', DEFAULT_CART_CAPACITY)
        self.player = Player(
            player_start[0] * TILE_SIZE + TILE_SIZE // 2,
            player_start[1] * TILE_SIZE + TILE_SIZE // 2,
            cart_capacity
        )
        self.collision_system.register_entity(self.player)

        # Create AI
        ai_start = config.get('ai_start', [5, self.store.height_tiles - 6])
        self.ai = AIOpponent(
            ai_start[0] * TILE_SIZE + TILE_SIZE // 2,
            ai_start[1] * TILE_SIZE + TILE_SIZE // 2,
            cart_capacity
        )
        self.collision_system.register_entity(self.ai)

        # Create NPCs using archetypes
        self._create_research_npcs(config)

        # Generate shopping list
        self._generate_shopping_list(config)

    def _create_research_npcs(self, config: dict):
        """Create NPCs using research-based archetypes."""
        self.npcs = []
        npc_config = self.scenario.npc_config
        count = npc_config.get("count", 6)

        if self.config.npc_archetype_mode == "realistic_mix":
            # Use research-based distribution
            x_range = (100, self.store.width - 100)
            y_range = (100, self.store.height - 200)
            self.npcs = create_realistic_npc_mix(count, x_range, y_range)

        elif self.config.npc_archetype_mode == "specific":
            # Use specific archetypes
            archetypes = npc_config.get("archetypes", [])
            for i, archetype_name in enumerate(archetypes[:count]):
                try:
                    archetype = ShopperType(archetype_name)
                except ValueError:
                    archetype = None

                x = random.randint(100, self.store.width - 100)
                y = random.randint(100, self.store.height - 200)
                npc = create_npc(x, y, archetype)
                self.npcs.append(npc)

        else:  # random
            for _ in range(count):
                x = random.randint(100, self.store.width - 100)
                y = random.randint(100, self.store.height - 200)
                npc = create_npc(x, y)  # Random archetype
                self.npcs.append(npc)

        # Register NPCs with collision system
        for npc in self.npcs:
            self.collision_system.register_entity(npc)

    def _generate_shopping_list(self, config: dict):
        """Generate shopping list from available items."""
        all_items = []
        for item in self.store.get_all_items():
            if item.name not in all_items:
                all_items.append(item.name)

        count = min(self.scenario.task_config.get("item_count", 7), len(all_items))
        self.shopping_list = random.sample(all_items, count)

        self.player.set_shopping_list(self.shopping_list)
        self.ai.set_shopping_list(self.shopping_list)

    def start_game(self):
        """Start a new research game."""
        self.load_research_level()

    def handle_events(self):
        """Process input events."""
        if self.headless:
            return

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.game_state == 'finished':
                        self.game_state = 'menu'
                    elif self.game_state == 'menu':
                        self.running = False
                    else:
                        self.game_state = 'menu'
                elif event.key == pygame.K_r:
                    if self.game_state in ['finished', 'menu']:
                        self.start_game()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                    if self.game_state == 'menu':
                        self.start_game()
                # Toggle educational overlays
                elif event.key == pygame.K_z:
                    self.show_zones = not self.show_zones
                elif event.key == pygame.K_n:
                    self.show_npc_info = not self.show_npc_info
                elif event.key == pygame.K_m:
                    self.show_metrics = not self.show_metrics

    def update(self, dt: float):
        """Update game state."""
        if self.game_state == 'countdown':
            self.countdown_timer -= dt
            if self.countdown_timer <= 0:
                self.game_state = 'playing'

        elif self.game_state == 'playing':
            self.time_elapsed += dt

            # Handle player input (if not headless)
            if not self.headless:
                keys = pygame.key.get_pressed()
                self.player.handle_input(keys)

            # Update player
            collision_check = self.collision_system.create_collision_check(self.player)
            self.player.update(dt, collision_check)

            # Update AI
            ai_collision_check = self.collision_system.create_collision_check(self.ai)
            items = self.store.get_all_items()
            self.ai.update(dt, ai_collision_check, self.store, items)

            # Update NPCs (using archetype behaviors)
            for npc in self.npcs:
                npc_collision_check = self.collision_system.create_collision_check(npc)
                npc.update(dt, npc_collision_check)

            # Resolve collisions
            self.collision_system.resolve_entity_collisions(dt)

            # Update store events
            if self.event_manager:
                new_events = self.event_manager.update(dt)
                for event in new_events:
                    if self.metrics_collector:
                        self.metrics_collector.record_event_adaptation(event.event_type.value)

            # Check item pickups
            for item in items:
                if self.player.try_pickup_item(item):
                    if self.metrics_collector:
                        self.metrics_collector.record_item_collected(item.name)
                self.ai.try_pickup_item(item)

            # Handle checkouts
            self._handle_checkout(self.player, 'player')
            self._handle_checkout(self.ai, 'ai')

            # Update store
            self.store.update(dt)

            # Update metrics
            if self.metrics_collector:
                npc_positions = [(npc.x, npc.y) for npc in self.npcs]
                self.metrics_collector.update(
                    agent_position=(self.player.x, self.player.y),
                    agent_velocity=(self.player.vx if hasattr(self.player, 'vx') else 0,
                                  self.player.vy if hasattr(self.player, 'vy') else 0),
                    npc_positions=npc_positions,
                    items_in_cart=len(self.player.cart),
                    dt=dt
                )

            # Check win conditions
            self._check_win_conditions()

    def _handle_checkout(self, entity, entity_type: str):
        """Handle checkout interaction."""
        checkout = self.collision_system.check_checkout_interaction(entity)

        if checkout and not entity.cart.is_empty():
            if checkout.is_available():
                checkout.start_checkout(entity_type)
                entity.is_checking_out = True
            elif checkout.in_use_by == entity_type and checkout.checkout_complete:
                item_count = len(entity.cart)
                entity.checkout()
                entity.is_checking_out = False
                checkout.reset()

                if entity_type == 'player' and self.metrics_collector:
                    self.metrics_collector.record_item_checkout(item_count)

                if entity.has_completed_shopping():
                    entity.finished = True

    def _check_win_conditions(self):
        """Check if game is over."""
        player_done = self.player.has_completed_shopping()
        ai_done = self.ai.has_completed_shopping()

        if player_done or ai_done:
            self.game_state = 'finished'

            # Calculate scores
            self.player_score = self.scoring.calculate_score(
                self.time_elapsed,
                self.player.distance_traveled,
                len(self.player.checked_out_items),
                player_done and not ai_done,
                player_done
            )

            self.ai_score = self.scoring.calculate_score(
                self.time_elapsed,
                self.ai.distance_traveled,
                len(self.ai.checked_out_items),
                ai_done and not player_done,
                ai_done
            )

            self.winner = self.scoring.compare_scores(self.player_score, self.ai_score)

            # Finalize metrics
            if self.metrics_collector:
                metrics = self.metrics_collector.finalize(
                    success=player_done,
                    final_score=self.player_score['total'],
                    winner=self.winner
                )
                self.metrics_collector.export_json(
                    f"{self.config.metrics_output_dir}/episode_{self.metrics_collector.episode.episode_id}.json"
                )
                self.metrics_collector.print_report()

    def draw(self):
        """Render the game."""
        if self.headless:
            return

        self.screen.fill(COLOR_BACKGROUND)

        if self.game_state == 'menu':
            self._draw_research_menu()
        else:
            # Draw game world
            self.game_surface.fill(COLOR_BACKGROUND)
            camera = (0, 0)

            # Draw store
            self.store.draw(self.game_surface, camera, self.shopping_list)

            # Draw zone overlays if enabled
            if self.show_zones:
                self._draw_zone_overlays()

            # Draw store events
            if self.event_manager:
                self.event_manager.draw(self.game_surface, camera)

            # Draw NPCs with info if enabled
            for npc in self.npcs:
                npc.draw(self.game_surface, camera, self.show_npc_info)

            # Draw AI
            self.ai.draw(self.game_surface, camera)

            # Draw player
            self.player.draw(self.game_surface, camera)

            # Scale and display
            scaled_width = int(self.store.width * self.scale)
            scaled_height = int(self.store.height * self.scale)
            scaled_surface = pygame.transform.scale(
                self.game_surface, (scaled_width, scaled_height)
            )

            game_x = (SCREEN_WIDTH - scaled_width) // 2
            game_y = self.HUD_HEIGHT
            self.screen.blit(scaled_surface, (game_x, game_y))

            # Draw HUD
            if self.hud:
                self.hud.draw(
                    self.screen, self.player, self.ai,
                    self.time_elapsed, self.shopping_list, self.game_state,
                    f"Research: {self.scenario.name}"
                )

                # Draw shopping list
                self.hud.draw_shopping_list(
                    self.screen,
                    self.shopping_list,
                    self.player.cart.get_item_names(),
                    self.player.checked_out_items
                )

            # Draw research info panel
            if self.show_metrics:
                self._draw_research_panel()

            # Draw countdown/game over
            if self.game_state == 'countdown':
                self._draw_countdown()
            elif self.game_state == 'finished':
                self._draw_results()

        pygame.display.flip()

    def _draw_zone_overlays(self):
        """Draw zone boundary indicators with research notes."""
        font = pygame.font.Font(None, 14)

        for zone_type, zone_info in self.zone_boundaries.items():
            if zone_type not in ZONE_RESEARCH:
                continue

            research = ZONE_RESEARCH[zone_type]
            x = zone_info.get("x", 0) * TILE_SIZE
            y = zone_info.get("y", 0) * TILE_SIZE
            w = zone_info.get("width", 0) * TILE_SIZE
            h = zone_info.get("height", 0) * TILE_SIZE

            # Draw zone boundary
            color = self._get_zone_color(zone_type)
            rect = pygame.Rect(x, y, w, h)
            pygame.draw.rect(self.game_surface, color, rect, 2)

            # Draw zone label
            label = font.render(zone_type.value.upper(), True, color)
            self.game_surface.blit(label, (x + 5, y + 5))

    def _get_zone_color(self, zone_type: ZoneType) -> Tuple[int, int, int]:
        """Get color for zone visualization."""
        colors = {
            ZoneType.ENTRANCE: (100, 100, 200),
            ZoneType.PRODUCE: (100, 200, 100),
            ZoneType.BAKERY: (200, 150, 100),
            ZoneType.DAIRY: (100, 150, 200),
            ZoneType.MEAT: (200, 100, 100),
            ZoneType.FROZEN: (150, 150, 255),
            ZoneType.CENTER_AISLES: (150, 150, 150),
            ZoneType.BEVERAGES: (100, 200, 200),
            ZoneType.CHECKOUT: (200, 200, 100),
        }
        return colors.get(zone_type, (128, 128, 128))

    def _draw_research_panel(self):
        """Draw research metrics panel."""
        panel_width = 200
        panel_x = SCREEN_WIDTH - panel_width - 10
        panel_y = self.HUD_HEIGHT + 10

        # Background
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, 200)
        pygame.draw.rect(self.screen, (40, 40, 40), panel_rect)
        pygame.draw.rect(self.screen, (100, 100, 100), panel_rect, 2)

        # Title
        font = pygame.font.Font(None, 20)
        title = font.render("RESEARCH METRICS", True, (200, 200, 200))
        self.screen.blit(title, (panel_x + 10, panel_y + 10))

        # Metrics
        if self.metrics_collector:
            metrics = self.metrics_collector.episode
            y = panel_y + 35
            small_font = pygame.font.Font(None, 16)

            info_lines = [
                f"Distance: {metrics.navigation.total_distance:.0f}px",
                f"Collisions: {metrics.social.collision_count}",
                f"Items: {metrics.task.items_collected}/{len(self.shopping_list)}",
                f"Stuck: {metrics.robustness.stuck_events}",
                f"NPCs: {len(self.npcs)} ({self._get_npc_summary()})",
            ]

            for line in info_lines:
                text = small_font.render(line, True, (180, 180, 180))
                self.screen.blit(text, (panel_x + 10, y))
                y += 18

        # Controls hint
        hint_y = panel_y + 150
        hints = ["[Z] Toggle zones", "[N] Toggle NPC info", "[M] Toggle metrics"]
        hint_font = pygame.font.Font(None, 14)
        for hint in hints:
            text = hint_font.render(hint, True, (100, 100, 100))
            self.screen.blit(text, (panel_x + 10, hint_y))
            hint_y += 14

    def _get_npc_summary(self) -> str:
        """Get summary of NPC archetypes."""
        if not self.npcs:
            return "none"
        archetype_counts = {}
        for npc in self.npcs:
            name = npc.archetype.value[:3]
            archetype_counts[name] = archetype_counts.get(name, 0) + 1
        return ", ".join(f"{k}:{v}" for k, v in list(archetype_counts.items())[:3])

    def _draw_research_menu(self):
        """Draw research mode menu."""
        font_large = pygame.font.Font(None, 48)
        font_medium = pygame.font.Font(None, 28)
        font_small = pygame.font.Font(None, 20)

        # Title
        title = font_large.render("RESEARCH MODE", True, (50, 100, 150))
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)

        # Scenario info
        scenario_text = font_medium.render(f"Scenario: {self.scenario.name}", True, (100, 150, 100))
        self.screen.blit(scenario_text, (50, 180))

        # Description
        desc_lines = self.scenario.description.strip().split('\n')[:6]
        y = 220
        for line in desc_lines:
            text = font_small.render(line.strip(), True, (150, 150, 150))
            self.screen.blit(text, (50, y))
            y += 20

        # Research question
        y += 20
        question_text = font_small.render(f"Research Question: {self.scenario.research_question}", True, (150, 150, 200))
        self.screen.blit(question_text, (50, y))

        # Controls
        y = SCREEN_HEIGHT - 150
        controls = [
            "ENTER/SPACE - Start scenario",
            "WASD/Arrows - Move player",
            "Z - Toggle zone overlays",
            "N - Toggle NPC info",
            "M - Toggle metrics panel",
            "ESC - Return to menu / Exit",
        ]
        for control in controls:
            text = font_small.render(control, True, (100, 100, 100))
            self.screen.blit(text, (50, y))
            y += 22

    def _draw_countdown(self):
        """Draw countdown overlay."""
        font = pygame.font.Font(None, 120)
        count = max(1, int(self.countdown_timer) + 1)
        text = font.render(str(count), True, (255, 255, 100))
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))

        bg_rect = text_rect.inflate(60, 40)
        pygame.draw.rect(self.screen, (50, 50, 50), bg_rect)
        pygame.draw.rect(self.screen, (255, 255, 100), bg_rect, 4)
        self.screen.blit(text, text_rect)

    def _draw_results(self):
        """Draw results with metrics."""
        if self.hud:
            self.hud.draw_game_over(
                self.screen, self.winner,
                self.player_score, self.ai_score,
                1, 1
            )

    def run(self):
        """Main game loop."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0 if self.clock else 1/60

            self.handle_events()
            self.update(dt)
            self.draw()

        if not self.headless:
            pygame.quit()

    # -------------------------------------------------------------------------
    # Headless API for AI training
    # -------------------------------------------------------------------------

    def reset(self) -> Dict[str, Any]:
        """Reset environment for new episode (headless mode)."""
        self.start_game()
        self.game_state = 'playing'
        return self.get_state()

    def step(self, action: int) -> Tuple[Dict, float, bool, Dict]:
        """
        Execute action in environment.

        Args:
            action: 0=stay, 1=up, 2=down, 3=left, 4=right

        Returns:
            state, reward, done, info
        """
        # Convert action to player input
        if hasattr(self.player, 'set_action'):
            self.player.set_action(action)
        else:
            # Manual velocity setting
            speed = 150.0
            velocities = {
                0: (0, 0),
                1: (0, -speed),
                2: (0, speed),
                3: (-speed, 0),
                4: (speed, 0),
            }
            vx, vy = velocities.get(action, (0, 0))
            self.player.vx = vx
            self.player.vy = vy

        # Update
        self.update(1/60)

        # Calculate reward
        reward = self._calculate_step_reward()

        # Check done
        done = self.game_state == 'finished'

        return self.get_state(), reward, done, self._get_info()

    def get_state(self) -> Dict[str, Any]:
        """Get current state observation."""
        return {
            "player_position": (self.player.x, self.player.y),
            "player_velocity": (
                self.player.vx if hasattr(self.player, 'vx') else 0,
                self.player.vy if hasattr(self.player, 'vy') else 0
            ),
            "cart_items": len(self.player.cart),
            "items_remaining": len(self.shopping_list) - len(self.player.checked_out_items),
            "npc_positions": [(npc.x, npc.y) for npc in self.npcs],
            "time_elapsed": self.time_elapsed,
        }

    def _calculate_step_reward(self) -> float:
        """Calculate reward for current step."""
        reward = -0.01  # Time penalty

        if self.player.has_completed_shopping():
            reward += 100.0

        return reward

    def _get_info(self) -> Dict[str, Any]:
        """Get additional info."""
        return {
            "scenario": self.scenario.name,
            "game_state": self.game_state,
            "winner": self.winner,
        }


def main():
    """Run research mode game."""
    config = ResearchConfig(
        scenario="comp_benchmark",
        enable_metrics=True,
        show_educational_overlay=True,
        seed=42
    )

    game = ResearchGame(config)
    game.run()


if __name__ == "__main__":
    main()
