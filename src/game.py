import pygame
import random
from src.settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, TILE_SIZE,
    COLOR_BACKGROUND, DEFAULT_CART_CAPACITY, PLAYER_SIZE
)
from src.store.grid import StoreGrid
from src.entities.player import Player
from src.entities.ai_opponent import AIOpponent
from src.entities.npc_shopper import NPCShopper
from src.systems.collision import CollisionSystem
from src.systems.shopping_list import ShoppingListManager
from src.systems.scoring import ScoringSystem
from src.levels.level_loader import LevelLoader
from src.ui.hud import HUD


class Game:
    """Main game class managing the game loop and state."""

    # Area reserved for HUD at top
    HUD_HEIGHT = 80

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        # Systems
        self.level_loader = LevelLoader()
        self.shopping_manager = ShoppingListManager()
        self.scoring = ScoringSystem()
        self.hud = HUD()

        # Game state
        self.current_level = 1
        self.max_level = 2  # Available levels
        self.game_state = 'menu'  # menu, countdown, playing, finished
        self.time_elapsed = 0.0
        self.countdown_timer = 3.0

        # Camera/View - will be calculated to fit store
        self.camera_offset = [0, 0]
        self.scale = 1.0
        self.game_surface = None  # Scaled surface for the game world

        # Game objects (initialized per level)
        self.store = None
        self.player = None
        self.ai = None
        self.npcs = []
        self.collision_system = None
        self.shopping_list = []
        self.level_name = ""

        # Results
        self.winner = None
        self.player_score = None
        self.ai_score = None

    def load_level(self, level_number: int):
        """Load and initialize a level."""
        # Load level config
        config = self.level_loader.load_level(level_number)

        # Store level name
        self.level_name = config.get('name', f'Level {level_number}')

        # Build store
        self.store = self.level_loader.build_store(config)

        # Calculate scale to fit store on screen (below HUD)
        available_height = SCREEN_HEIGHT - self.HUD_HEIGHT
        scale_x = SCREEN_WIDTH / self.store.width
        scale_y = available_height / self.store.height
        self.scale = min(scale_x, scale_y, 1.0)  # Don't scale up, only down

        # Create game surface at full resolution (we'll scale when drawing)
        self.game_surface = pygame.Surface((self.store.width, self.store.height))

        # Setup collision system
        self.collision_system = CollisionSystem(self.store)

        # Get cart capacity
        cart_capacity = config.get('cart_capacity', DEFAULT_CART_CAPACITY)

        # Create player
        player_start = config.get('player_start', [2, self.store.height_tiles - 4])
        self.player = Player(
            player_start[0] * TILE_SIZE + TILE_SIZE // 2,
            player_start[1] * TILE_SIZE + TILE_SIZE // 2,
            cart_capacity
        )
        self.collision_system.register_entity(self.player)

        # Create AI
        ai_start = config.get('ai_start', [4, self.store.height_tiles - 4])
        self.ai = AIOpponent(
            ai_start[0] * TILE_SIZE + TILE_SIZE // 2,
            ai_start[1] * TILE_SIZE + TILE_SIZE // 2,
            cart_capacity
        )
        self.collision_system.register_entity(self.ai)

        # Create NPCs
        self.npcs = []
        num_npcs = config.get('npcs', 2)
        player_start = config.get('player_start', [2, self.store.height_tiles - 4])
        ai_start_cfg = config.get('ai_start', [4, self.store.height_tiles - 4])

        for _ in range(num_npcs):
            # Find a random walkable position away from spawn points
            attempts = 0
            while attempts < 100:
                x = random.randint(3, self.store.width_tiles - 3)
                y = random.randint(3, self.store.height_tiles - 8)  # Keep NPCs away from bottom

                # Convert to pixel position (center of tile)
                px = x * TILE_SIZE + TILE_SIZE // 2
                py = y * TILE_SIZE + TILE_SIZE // 2

                # Check distance from player and AI spawn
                dist_to_player = ((x - player_start[0])**2 + (y - player_start[1])**2) ** 0.5
                dist_to_ai = ((x - ai_start_cfg[0])**2 + (y - ai_start_cfg[1])**2) ** 0.5

                # Also check distance from other NPCs
                too_close_to_npc = False
                for other_npc in self.npcs:
                    other_x = other_npc.x / TILE_SIZE
                    other_y = other_npc.y / TILE_SIZE
                    if ((x - other_x)**2 + (y - other_y)**2) ** 0.5 < 4:
                        too_close_to_npc = True
                        break

                # Use is_position_walkable to check if NPC body has clearance
                # Check with slightly larger radius to ensure NPC doesn't spawn too close to walls
                npc_radius = PLAYER_SIZE + 4  # Extra buffer
                has_clearance = self.store.is_position_walkable(px, py, npc_radius)

                # Also check neighboring tiles are walkable (extra safety)
                neighbors_walkable = (
                    self.store.is_walkable(x - 1, y) and
                    self.store.is_walkable(x + 1, y) and
                    self.store.is_walkable(x, y - 1) and
                    self.store.is_walkable(x, y + 1)
                )

                if (has_clearance and neighbors_walkable and
                    dist_to_player > 5 and dist_to_ai > 5 and not too_close_to_npc):
                    npc = NPCShopper(px, py)
                    self.npcs.append(npc)
                    self.collision_system.register_entity(npc)
                    break
                attempts += 1

        # Generate shopping list FROM ACTUAL ITEMS ON SHELVES
        all_shelf_items = []
        for item in self.store.get_all_items():
            if item.name not in all_shelf_items:
                all_shelf_items.append(item.name)

        # Pick random items from what's actually available
        items_cfg = config.get('items', {})
        count = min(items_cfg.get('count', 5), len(all_shelf_items))
        self.shopping_list = random.sample(all_shelf_items, count)

        # Assign shopping list to player and AI
        self.player.set_shopping_list(self.shopping_list)
        self.ai.set_shopping_list(self.shopping_list)

        # Configure dynamic items
        dynamic_cfg = config.get('dynamic_items', {})
        self.shopping_manager.configure_dynamic(
            dynamic_cfg.get('enabled', False),
            dynamic_cfg.get('interval', 30.0),
            dynamic_cfg.get('max_items', 3)
        )

        # Configure scoring
        scoring_cfg = config.get('scoring', {})
        self.scoring.configure(
            scoring_cfg.get('time_weight', 1.0),
            scoring_cfg.get('distance_weight', 0.1),
            scoring_cfg.get('items_weight', 100.0),
            scoring_cfg.get('bonus_first', 500.0)
        )

        # Reset state
        self.time_elapsed = 0.0
        self.countdown_timer = 3.0
        self.game_state = 'countdown'
        self.winner = None
        self.player_score = None
        self.ai_score = None

    def start_game(self):
        """Start a new game."""
        self.load_level(self.current_level)
        self.game_state = 'countdown'

    def handle_events(self):
        """Process input events."""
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
                    if self.game_state == 'finished':
                        self.start_game()
                elif event.key == pygame.K_n:
                    # Next level (if won)
                    if self.game_state == 'finished' and self.winner == 'player':
                        if self.current_level < self.max_level:
                            self.current_level += 1
                            self.start_game()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                    if self.game_state == 'menu':
                        self.start_game()
                elif event.key == pygame.K_1:
                    if self.game_state == 'menu':
                        self.current_level = 1
                        self.start_game()
                elif event.key == pygame.K_2:
                    if self.game_state == 'menu':
                        self.current_level = 2
                        self.start_game()

    def update(self, dt: float):
        """Update game state."""
        if self.game_state == 'countdown':
            self.countdown_timer -= dt
            if self.countdown_timer <= 0:
                self.game_state = 'playing'

        elif self.game_state == 'playing':
            self.time_elapsed += dt

            # Handle player input
            keys = pygame.key.get_pressed()
            self.player.handle_input(keys)

            # Update player
            collision_check = self.collision_system.create_collision_check(self.player)
            self.player.update(dt, collision_check)

            # Update AI
            ai_collision_check = self.collision_system.create_collision_check(self.ai)
            items = self.store.get_all_items()
            self.ai.update(dt, ai_collision_check, self.store, items)

            # Update NPCs
            for npc in self.npcs:
                npc_collision_check = self.collision_system.create_collision_check(npc)
                npc.update(dt, npc_collision_check)

            # Resolve entity-entity collisions (push apart overlapping entities)
            self.collision_system.resolve_entity_collisions(dt)

            # Check item pickups
            for item in items:
                self.player.try_pickup_item(item)
                self.ai.try_pickup_item(item)

            # Check checkouts
            self._handle_checkout(self.player, 'player')
            self._handle_checkout(self.ai, 'ai')

            # Update store (checkout timers)
            self.store.update(dt)

            # Check for dynamic items - only add items that exist on shelves
            if self.shopping_manager.update(dt):
                # Get items that exist on shelves but aren't in shopping list yet
                shelf_items = set()
                for item in self.store.get_all_items():
                    if item.name not in self.shopping_list:
                        shelf_items.add(item.name)

                if shelf_items:
                    new_item = random.choice(list(shelf_items))
                    self.shopping_list.append(new_item)
                    self.player.shopping_list.append(new_item)
                    self.ai.shopping_list.append(new_item)

            # Update camera to follow player
            self._update_camera()

            # Check win conditions
            self._check_win_conditions()

    def _handle_checkout(self, entity, entity_type: str):
        """Handle checkout interaction for an entity."""
        checkout = self.collision_system.check_checkout_interaction(entity)

        if checkout and not entity.cart.is_empty():
            if checkout.is_available():
                checkout.start_checkout(entity_type)
                entity.is_checking_out = True
            elif checkout.in_use_by == entity_type and checkout.checkout_complete:
                # Complete the checkout
                entity.checkout()
                entity.is_checking_out = False
                checkout.reset()

                # Check if finished shopping
                if entity.has_completed_shopping():
                    entity.finished = True

    def _update_camera(self):
        """Update camera - now shows whole store, no scrolling needed."""
        # Camera offset is 0,0 since we show the whole store
        self.camera_offset = [0, 0]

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

    def draw(self):
        """Render the game."""
        self.screen.fill(COLOR_BACKGROUND)

        if self.game_state == 'menu':
            self._draw_menu()
        else:
            # Draw game world to game surface
            self.game_surface.fill(COLOR_BACKGROUND)
            camera = (0, 0)  # No camera offset - show whole store

            # Draw store (with item labels for shopping list items)
            self.store.draw(self.game_surface, camera, self.shopping_list)

            # Draw NPCs
            for npc in self.npcs:
                npc.draw(self.game_surface, camera)

            # Draw AI
            self.ai.draw(self.game_surface, camera)

            # Draw player
            self.player.draw(self.game_surface, camera)

            # Scale and blit the game surface to screen (below HUD)
            scaled_width = int(self.store.width * self.scale)
            scaled_height = int(self.store.height * self.scale)
            scaled_surface = pygame.transform.scale(self.game_surface, (scaled_width, scaled_height))

            # Center the game view horizontally, place below HUD
            game_x = (SCREEN_WIDTH - scaled_width) // 2
            game_y = self.HUD_HEIGHT
            self.screen.blit(scaled_surface, (game_x, game_y))

            # Draw HUD (on top)
            self.hud.draw(self.screen, self.player, self.ai,
                          self.time_elapsed, self.shopping_list, self.game_state,
                          self.level_name)

            # Draw shopping list panel
            self.hud.draw_shopping_list(
                self.screen,
                self.shopping_list,
                self.player.cart.get_item_names(),
                self.player.checked_out_items
            )

            # Draw countdown
            if self.game_state == 'countdown':
                self._draw_countdown()

            # Draw game over
            if self.game_state == 'finished':
                self.hud.draw_game_over(
                    self.screen, self.winner,
                    self.player_score, self.ai_score,
                    self.current_level, self.max_level
                )

        pygame.display.flip()

    def _draw_menu(self):
        """Draw the main menu."""
        font_large = pygame.font.Font(None, 72)
        font_medium = pygame.font.Font(None, 36)
        font_small = pygame.font.Font(None, 28)

        # Title
        title = font_large.render("SHOPPER", True, (50, 50, 150))
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 5))
        self.screen.blit(title, title_rect)

        # Subtitle
        subtitle = font_medium.render("The Shopping Race Game", True, (100, 100, 100))
        sub_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 5 + 50))
        self.screen.blit(subtitle, sub_rect)

        # Level selection
        level_y = SCREEN_HEIGHT // 2 - 60
        level_title = font_medium.render("SELECT LEVEL", True, (150, 150, 150))
        level_title_rect = level_title.get_rect(center=(SCREEN_WIDTH // 2, level_y))
        self.screen.blit(level_title, level_title_rect)

        # Level buttons
        levels_info = [
            ("1 - Quick Start", "5 items, 2 NPCs, Small store"),
            ("2 - Busy Store", "7 items, 4 NPCs, Larger store, Dynamic items"),
        ]

        for i, (name, desc) in enumerate(levels_info):
            btn_y = level_y + 40 + i * 55
            # Highlight current level
            color = (100, 200, 100) if self.current_level == i + 1 else (200, 200, 200)

            name_text = font_medium.render(name, True, color)
            name_rect = name_text.get_rect(center=(SCREEN_WIDTH // 2, btn_y))
            self.screen.blit(name_text, name_rect)

            desc_text = font_small.render(desc, True, (120, 120, 120))
            desc_rect = desc_text.get_rect(center=(SCREEN_WIDTH // 2, btn_y + 22))
            self.screen.blit(desc_text, desc_rect)

        # Instructions
        instructions = [
            "WASD or Arrow Keys to move",
            "Collect items, then checkout to win!",
            "",
            "Press 1 or 2 to select level",
            "Press ENTER or SPACE to Start"
        ]

        start_y = SCREEN_HEIGHT // 2 + 100
        for i, line in enumerate(instructions):
            color = (80, 80, 80) if line else (80, 80, 80)
            if "1 or 2" in line or "ENTER" in line:
                color = (100, 150, 200)
            text = font_small.render(line, True, color)
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, start_y + i * 28))
            self.screen.blit(text, text_rect)

        # ESC hint
        esc_text = font_small.render("ESC to Quit", True, (80, 80, 80))
        esc_rect = esc_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40))
        self.screen.blit(esc_text, esc_rect)

    def _draw_countdown(self):
        """Draw countdown overlay."""
        font = pygame.font.Font(None, 120)
        count = max(1, int(self.countdown_timer) + 1)
        text = font.render(str(count), True, (255, 255, 100))
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))

        # Background
        bg_rect = text_rect.inflate(60, 40)
        pygame.draw.rect(self.screen, (50, 50, 50), bg_rect)
        pygame.draw.rect(self.screen, (255, 255, 100), bg_rect, 4)

        self.screen.blit(text, text_rect)

    def run(self):
        """Main game loop."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # Delta time in seconds

            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()
