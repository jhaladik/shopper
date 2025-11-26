# Display settings
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Shopper - The Shopping Game"

# Grid settings
TILE_SIZE = 32  # pixels per tile

# Colors (RGB)
COLOR_BACKGROUND = (240, 240, 240)  # Light gray floor
COLOR_SHELF = (139, 90, 43)          # Brown shelves
COLOR_DISPLAY = (100, 100, 100)      # Gray displays
COLOR_CHECKOUT = (50, 150, 50)       # Green checkout
COLOR_PLAYER = (0, 100, 255)         # Blue player
COLOR_AI_OPPONENT = (255, 50, 50)    # Red AI
COLOR_NPC = (150, 150, 150)          # Gray NPCs
COLOR_ITEM = (255, 215, 0)           # Gold items
COLOR_CART = (100, 100, 200)         # Cart color
COLOR_WALL = (80, 80, 80)            # Dark walls
COLOR_AISLE = (200, 200, 200)        # Lighter aisle
COLOR_UI_BG = (50, 50, 50)           # UI background
COLOR_UI_TEXT = (255, 255, 255)      # UI text

# Player settings
PLAYER_SPEED = 150  # pixels per second
PLAYER_SIZE = 14    # player circle radius (14px radius = 28px diameter ≈ 0.875 tiles)
                    # This allows 2 entities to pass in a 3-tile (96px) aisle with ~40px clearance

# Cart settings
DEFAULT_CART_CAPACITY = 10

# AI settings
AI_SPEED = 140  # slightly slower than player by default

# NPC settings
NPC_SPEED = 60   # slow moving shoppers
NPC_SIZE = 14    # NPC circle radius (same as player for consistency)
NPC_CHANGE_DIR_TIME = 2.0  # seconds before NPC might change direction

# Item pickup
PICKUP_RADIUS = 50  # auto-collect radius in pixels (needs to reach shelf from center of 3-tile aisle)

# Checkout
CHECKOUT_TIME = 1.5  # seconds to process checkout
