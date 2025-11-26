import pygame
from src.settings import (
    SCREEN_WIDTH, COLOR_UI_BG, COLOR_UI_TEXT, COLOR_PLAYER, COLOR_AI_OPPONENT
)


class HUD:
    """Heads-up display showing game information."""

    def __init__(self):
        self.font_large = None
        self.font_medium = None
        self.font_small = None
        self._initialized = False

    def _init_fonts(self):
        """Initialize fonts (must be called after pygame.init)."""
        if not self._initialized:
            self.font_large = pygame.font.Font(None, 48)
            self.font_medium = pygame.font.Font(None, 32)
            self.font_small = pygame.font.Font(None, 24)
            self._initialized = True

    def draw(self, surface: pygame.Surface, player, ai, time_elapsed: float,
             shopping_list: list[str], game_state: str = 'playing',
             level_name: str = ""):
        """Draw the HUD."""
        self._init_fonts()

        # Top bar background
        bar_height = 80
        pygame.draw.rect(surface, COLOR_UI_BG, (0, 0, SCREEN_WIDTH, bar_height))

        # Player info (left side)
        self._draw_player_info(surface, player, 20, 10, "YOU", COLOR_PLAYER)

        # AI info (right side)
        self._draw_player_info(surface, ai, SCREEN_WIDTH - 200, 10, "AI", COLOR_AI_OPPONENT)

        # Timer (center)
        time_text = f"Time: {time_elapsed:.1f}s"
        text_surface = self.font_medium.render(time_text, True, COLOR_UI_TEXT)
        text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, 20))
        surface.blit(text_surface, text_rect)

        # Who's leading
        player_collected = len(player.checked_out_items)
        ai_collected = len(ai.checked_out_items)

        if player_collected > ai_collected:
            lead_text = "You're winning!"
            lead_color = COLOR_PLAYER
        elif ai_collected > player_collected:
            lead_text = "AI is winning!"
            lead_color = COLOR_AI_OPPONENT
        else:
            lead_text = "Tied!"
            lead_color = (200, 200, 200)

        text_surface = self.font_small.render(lead_text, True, lead_color)
        text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, 45))
        surface.blit(text_surface, text_rect)

        # Level name and goal
        if level_name:
            level_text = self.font_small.render(level_name, True, (180, 180, 100))
            level_rect = level_text.get_rect(center=(SCREEN_WIDTH // 2, 65))
            surface.blit(level_text, level_rect)

        # Game state messages
        if game_state == 'countdown':
            self._draw_center_message(surface, "Get Ready!", (255, 255, 100))
        elif game_state == 'finished':
            self._draw_center_message(surface, "Race Complete!", (100, 255, 100))

    def _draw_player_info(self, surface: pygame.Surface, entity, x: int, y: int,
                          label: str, color: tuple):
        """Draw info for a player/AI."""
        # Label
        text = self.font_medium.render(label, True, color)
        surface.blit(text, (x, y))

        # Items collected (checked out)
        collected = len(entity.checked_out_items)
        total = len(entity.shopping_list)
        collected_text = f"Collected: {collected}/{total}"
        text = self.font_small.render(collected_text, True, COLOR_UI_TEXT)
        surface.blit(text, (x, y + 25))

        # Progress bar
        bar_width = 100
        bar_height = 10
        bar_x = x
        bar_y = y + 43
        progress = collected / total if total > 0 else 0

        # Background
        pygame.draw.rect(surface, (60, 60, 60), (bar_x, bar_y, bar_width, bar_height))
        # Progress fill
        pygame.draw.rect(surface, color, (bar_x, bar_y, int(bar_width * progress), bar_height))
        # Border
        pygame.draw.rect(surface, (100, 100, 100), (bar_x, bar_y, bar_width, bar_height), 1)

        # Cart status
        cart_text = f"Cart: {len(entity.cart)}"
        text = self.font_small.render(cart_text, True, COLOR_UI_TEXT)
        surface.blit(text, (x + bar_width + 10, y + 40))

    def _draw_center_message(self, surface: pygame.Surface, message: str, color: tuple):
        """Draw a centered message."""
        text = self.font_large.render(message, True, color)
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, surface.get_height() // 2))

        # Background
        bg_rect = text_rect.inflate(40, 20)
        pygame.draw.rect(surface, COLOR_UI_BG, bg_rect)
        pygame.draw.rect(surface, color, bg_rect, 3)

        surface.blit(text, text_rect)

    def draw_shopping_list(self, surface: pygame.Surface, shopping_list: list[str],
                           player_cart: list[str], checked_out: list[str]):
        """Draw the shopping list on the side."""
        self._init_fonts()

        # Panel position
        panel_x = 10
        panel_y = 90
        panel_width = 150
        item_height = 22

        # Background
        panel_height = 30 + len(shopping_list) * item_height
        pygame.draw.rect(surface, (40, 40, 40, 200),
                         (panel_x, panel_y, panel_width, panel_height))
        pygame.draw.rect(surface, (100, 100, 100),
                         (panel_x, panel_y, panel_width, panel_height), 2)

        # Title
        title = self.font_small.render("Shopping List", True, COLOR_UI_TEXT)
        surface.blit(title, (panel_x + 10, panel_y + 5))

        # Items
        for i, item in enumerate(shopping_list):
            y = panel_y + 28 + i * item_height

            # Determine status
            if item in checked_out:
                color = (100, 200, 100)  # Green - completed
                prefix = "[x] "
            elif item in player_cart:
                color = (255, 255, 100)  # Yellow - in cart
                prefix = "[o] "
            else:
                color = (200, 200, 200)  # White - pending
                prefix = "[ ] "

            text = self.font_small.render(f"{prefix}{item}", True, color)
            surface.blit(text, (panel_x + 10, y))

    def draw_game_over(self, surface: pygame.Surface, winner: str,
                       player_score: dict, ai_score: dict,
                       current_level: int = 1, max_level: int = 1):
        """Draw game over screen."""
        self._init_fonts()

        # Overlay
        overlay = pygame.Surface((SCREEN_WIDTH, surface.get_height()))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(220)
        surface.blit(overlay, (0, 0))

        center_x = SCREEN_WIDTH // 2
        center_y = surface.get_height() // 2

        # Winner text with bigger emphasis
        if winner == 'player':
            win_text = "YOU WIN!"
            win_color = COLOR_PLAYER
            sub_text = "Congratulations!"
        elif winner == 'ai':
            win_text = "AI WINS!"
            win_color = COLOR_AI_OPPONENT
            sub_text = "Better luck next time!"
        else:
            win_text = "IT'S A TIE!"
            win_color = (200, 200, 200)
            sub_text = "Evenly matched!"

        # Main winner text
        text = self.font_large.render(win_text, True, win_color)
        text_rect = text.get_rect(center=(center_x, center_y - 120))
        # Glow effect
        pygame.draw.rect(surface, win_color, text_rect.inflate(20, 10), 3, border_radius=5)
        surface.blit(text, text_rect)

        # Sub text
        text = self.font_medium.render(sub_text, True, (180, 180, 180))
        text_rect = text.get_rect(center=(center_x, center_y - 80))
        surface.blit(text, text_rect)

        # Score comparison
        self._draw_score_column(surface, center_x - 180, center_y - 40,
                                "YOUR RESULT", player_score, COLOR_PLAYER)
        self._draw_score_column(surface, center_x + 30, center_y - 40,
                                "AI RESULT", ai_score, COLOR_AI_OPPONENT)

        # VS indicator
        vs_text = self.font_medium.render("VS", True, (100, 100, 100))
        vs_rect = vs_text.get_rect(center=(center_x, center_y + 10))
        surface.blit(vs_text, vs_rect)

        # Restart hint
        hint = self.font_medium.render("Press R to Restart", True, (100, 255, 100))
        hint_rect = hint.get_rect(center=(center_x, center_y + 120))
        surface.blit(hint, hint_rect)

        # Next level hint (only if player won and there's a next level)
        if winner == 'player' and current_level < max_level:
            next_hint = self.font_medium.render("Press N for Next Level", True, (100, 200, 255))
            next_rect = next_hint.get_rect(center=(center_x, center_y + 150))
            surface.blit(next_hint, next_rect)
            quit_y = center_y + 180
        else:
            quit_y = center_y + 150

        hint2 = self.font_small.render("ESC for Menu", True, (150, 150, 150))
        hint2_rect = hint2.get_rect(center=(center_x, quit_y))
        surface.blit(hint2, hint2_rect)

    def _draw_score_column(self, surface: pygame.Surface, x: int, y: int,
                           title: str, score: dict, color: tuple):
        """Draw a score column."""
        # Title
        text = self.font_medium.render(title, True, color)
        surface.blit(text, (x, y))

        # Score details
        completed_text = "COMPLETED" if score['completed'] else "INCOMPLETE"
        completed_color = (100, 255, 100) if score['completed'] else (255, 100, 100)

        details = [
            (f"Items: {score['items_collected']}", COLOR_UI_TEXT),
            (f"Time: {score['time_elapsed']}s", COLOR_UI_TEXT),
            (f"Score: {score['total']}", color),
            (completed_text, completed_color),
        ]

        for i, (detail, detail_color) in enumerate(details):
            text = self.font_small.render(detail, True, detail_color)
            surface.blit(text, (x, y + 28 + i * 24))
