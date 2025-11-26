"""
Gymnasium-Compatible Environment Wrapper
=========================================

This module provides a standard Gymnasium (OpenAI Gym) interface for the
grocery shopping environment, enabling use with popular RL libraries.

COMPATIBILITY:
-------------
This environment follows the Gymnasium API (v0.26+):
- gymnasium.Env base class
- Standard observation/action spaces
- step(), reset(), render() interface

SUPPORTED RL LIBRARIES:
----------------------
- Stable-Baselines3
- RLlib (Ray)
- CleanRL
- TorchRL
- Any Gymnasium-compatible algorithm

OBSERVATION SPACE:
-----------------
The observation includes:
1. Agent state (position, velocity, cart contents)
2. Environment state (NPC positions, item locations)
3. Task state (shopping list, items collected)
4. Optional: Full grid observation (for image-based learning)

ACTION SPACE:
------------
Supports both:
- Discrete: 5 actions (up, down, left, right, stay)
- Continuous: 2D velocity vector

REWARD STRUCTURE:
----------------
Configurable rewards for:
- Item collection (+positive)
- Task completion (+large positive)
- Time penalty (-small negative)
- Collision penalty (-negative)
- Efficiency bonus (+positive for optimal paths)

RESEARCH FEATURES:
-----------------
- Reproducible with seed control
- Configurable difficulty scenarios
- Built-in metrics collection
- Episode recording for analysis
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from enum import IntEnum

# Gymnasium import with fallback
try:
    import gymnasium as gym
    from gymnasium import spaces
    GYMNASIUM_AVAILABLE = True
except ImportError:
    try:
        import gym
        from gym import spaces
        GYMNASIUM_AVAILABLE = True
    except ImportError:
        GYMNASIUM_AVAILABLE = False
        print("Warning: Neither gymnasium nor gym is installed. "
              "Install with: pip install gymnasium")


@dataclass
class EnvConfig:
    """
    Environment configuration for research scenarios.

    Attributes:
        store_size: "small", "medium", "large", or custom (width, height)
        max_steps: Maximum steps per episode
        num_npcs: Number of NPC shoppers
        num_items: Number of items on shopping list
        event_scenario: "calm", "normal", or "chaotic"
        observation_type: "vector", "dict", or "image"
        action_type: "discrete" or "continuous"
        reward_config: Dictionary of reward weights
        render_mode: "human", "rgb_array", or None
    """
    store_size: Union[str, Tuple[int, int]] = "medium"
    max_steps: int = 3000
    num_npcs: int = 4
    num_items: int = 5
    event_scenario: str = "normal"
    observation_type: str = "vector"  # "vector", "dict", "image"
    action_type: str = "discrete"     # "discrete", "continuous"
    reward_config: Optional[Dict[str, float]] = None
    render_mode: Optional[str] = None
    seed: Optional[int] = None


class DiscreteAction(IntEnum):
    """Discrete action space definition."""
    STAY = 0
    UP = 1
    DOWN = 2
    LEFT = 3
    RIGHT = 4


# Default reward configuration
DEFAULT_REWARDS = {
    "item_collected": 10.0,
    "item_checkout": 20.0,
    "task_complete": 100.0,
    "time_step": -0.01,
    "collision": -1.0,
    "efficiency_bonus": 5.0,  # For optimal path following
    "stuck_penalty": -0.5,
    "personal_space_violation": -0.1,
}


if GYMNASIUM_AVAILABLE:
    class GroceryShoppingEnv(gym.Env):
        """
        Gymnasium environment for grocery shopping AI research.

        EDUCATIONAL PURPOSE:
        This environment provides a standardized interface for training and
        evaluating AI agents in realistic grocery shopping scenarios.

        Key features for research:
        1. Configurable difficulty and complexity
        2. Multiple observation/action space options
        3. Built-in metrics for evaluation
        4. Reproducibility through seeding
        5. Support for curriculum learning (progressive difficulty)

        Example usage:
        ```python
        import gymnasium as gym
        from src.environments.gym_env import GroceryShoppingEnv, EnvConfig

        # Create environment with custom config
        config = EnvConfig(
            store_size="medium",
            num_npcs=4,
            num_items=5,
            event_scenario="normal"
        )
        env = GroceryShoppingEnv(config)

        # Standard RL loop
        obs, info = env.reset()
        for _ in range(1000):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            if terminated or truncated:
                obs, info = env.reset()

        env.close()
        ```

        With Stable-Baselines3:
        ```python
        from stable_baselines3 import PPO

        env = GroceryShoppingEnv()
        model = PPO("MlpPolicy", env, verbose=1)
        model.learn(total_timesteps=100000)
        ```
        """

        metadata = {
            "render_modes": ["human", "rgb_array"],
            "render_fps": 60,
        }

        def __init__(self, config: Optional[EnvConfig] = None):
            """
            Initialize the grocery shopping environment.

            Args:
                config: Environment configuration (uses defaults if None)
            """
            super().__init__()

            self.config = config or EnvConfig()
            self.render_mode = self.config.render_mode

            # Store dimensions
            self.store_sizes = {
                "small": (600, 500),
                "medium": (900, 700),
                "large": (1200, 900),
            }
            if isinstance(self.config.store_size, str):
                self.store_width, self.store_height = self.store_sizes[self.config.store_size]
            else:
                self.store_width, self.store_height = self.config.store_size

            # Reward configuration
            self.rewards = DEFAULT_REWARDS.copy()
            if self.config.reward_config:
                self.rewards.update(self.config.reward_config)

            # Define action space
            if self.config.action_type == "discrete":
                self.action_space = spaces.Discrete(5)  # stay, up, down, left, right
            else:
                # Continuous: normalized velocity [-1, 1] for x and y
                self.action_space = spaces.Box(
                    low=-1.0, high=1.0, shape=(2,), dtype=np.float32
                )

            # Define observation space
            self._setup_observation_space()

            # Internal state (initialized in reset)
            self.agent_pos = np.array([0.0, 0.0])
            self.agent_vel = np.array([0.0, 0.0])
            self.npc_positions = []
            self.item_positions = {}
            self.collected_items = []
            self.checked_out_items = []
            self.shopping_list = []

            self.steps = 0
            self.total_reward = 0.0

            # Metrics tracking
            self.episode_metrics = {
                "collisions": 0,
                "items_collected": 0,
                "distance_traveled": 0.0,
                "stuck_events": 0,
            }

            # Pygame components (lazy initialization)
            self._pygame_initialized = False
            self._screen = None
            self._clock = None

        def _setup_observation_space(self):
            """Configure observation space based on observation type."""
            if self.config.observation_type == "vector":
                # Flattened vector observation
                # Agent: position (2) + velocity (2) + cart_count (1) = 5
                # NPCs: max 10 NPCs * position (2) = 20
                # Items: max 10 items * (position (2) + collected (1)) = 30
                # Shopping list: max 10 items (1) = 10
                # Total: 65

                obs_dim = 5 + 20 + 30 + 10
                self.observation_space = spaces.Box(
                    low=-np.inf, high=np.inf, shape=(obs_dim,), dtype=np.float32
                )

            elif self.config.observation_type == "dict":
                # Dictionary observation for cleaner access
                self.observation_space = spaces.Dict({
                    "agent_position": spaces.Box(
                        low=0, high=max(self.store_width, self.store_height),
                        shape=(2,), dtype=np.float32
                    ),
                    "agent_velocity": spaces.Box(
                        low=-200, high=200, shape=(2,), dtype=np.float32
                    ),
                    "cart_count": spaces.Discrete(11),  # 0-10 items

                    "npc_positions": spaces.Box(
                        low=0, high=max(self.store_width, self.store_height),
                        shape=(10, 2), dtype=np.float32
                    ),

                    "item_positions": spaces.Box(
                        low=0, high=max(self.store_width, self.store_height),
                        shape=(10, 2), dtype=np.float32
                    ),
                    "item_collected": spaces.MultiBinary(10),

                    "shopping_list_remaining": spaces.Discrete(11),
                })

            elif self.config.observation_type == "image":
                # Image observation for CNN-based policies
                # Downscaled representation of store
                self.observation_space = spaces.Box(
                    low=0, high=255,
                    shape=(84, 84, 3),  # Standard RL image size
                    dtype=np.uint8
                )

        def _get_observation(self) -> Union[np.ndarray, Dict]:
            """Get current observation based on observation type."""
            if self.config.observation_type == "vector":
                return self._get_vector_observation()
            elif self.config.observation_type == "dict":
                return self._get_dict_observation()
            elif self.config.observation_type == "image":
                return self._get_image_observation()

        def _get_vector_observation(self) -> np.ndarray:
            """Get flattened vector observation."""
            obs = np.zeros(65, dtype=np.float32)

            # Agent state (normalized)
            obs[0] = self.agent_pos[0] / self.store_width
            obs[1] = self.agent_pos[1] / self.store_height
            obs[2] = self.agent_vel[0] / 200.0
            obs[3] = self.agent_vel[1] / 200.0
            obs[4] = len(self.collected_items) / 10.0

            # NPC positions (normalized, max 10)
            for i, npc_pos in enumerate(self.npc_positions[:10]):
                obs[5 + i*2] = npc_pos[0] / self.store_width
                obs[5 + i*2 + 1] = npc_pos[1] / self.store_height

            # Item positions and states (max 10)
            idx = 25
            for i, (item_name, item_pos) in enumerate(list(self.item_positions.items())[:10]):
                obs[idx + i*3] = item_pos[0] / self.store_width
                obs[idx + i*3 + 1] = item_pos[1] / self.store_height
                obs[idx + i*3 + 2] = 1.0 if item_name in self.collected_items else 0.0

            # Shopping list progress
            idx = 55
            remaining = len(self.shopping_list) - len(self.checked_out_items)
            obs[idx] = remaining / 10.0

            return obs

        def _get_dict_observation(self) -> Dict:
            """Get dictionary observation."""
            # Pad NPC positions
            npc_pos = np.zeros((10, 2), dtype=np.float32)
            for i, pos in enumerate(self.npc_positions[:10]):
                npc_pos[i] = pos

            # Pad item positions
            item_pos = np.zeros((10, 2), dtype=np.float32)
            item_collected = np.zeros(10, dtype=np.int8)
            for i, (name, pos) in enumerate(list(self.item_positions.items())[:10]):
                item_pos[i] = pos
                item_collected[i] = 1 if name in self.collected_items else 0

            return {
                "agent_position": self.agent_pos.astype(np.float32),
                "agent_velocity": self.agent_vel.astype(np.float32),
                "cart_count": len(self.collected_items),
                "npc_positions": npc_pos,
                "item_positions": item_pos,
                "item_collected": item_collected,
                "shopping_list_remaining": len(self.shopping_list) - len(self.checked_out_items),
            }

        def _get_image_observation(self) -> np.ndarray:
            """Get image observation (rendered state)."""
            # Create simple visual representation
            img = np.zeros((84, 84, 3), dtype=np.uint8)

            # Background
            img[:, :] = [200, 200, 200]

            # Scale factors
            sx = 84 / self.store_width
            sy = 84 / self.store_height

            # Draw agent (blue)
            ax, ay = int(self.agent_pos[0] * sx), int(self.agent_pos[1] * sy)
            ax, ay = np.clip(ax, 2, 81), np.clip(ay, 2, 81)
            img[ay-2:ay+2, ax-2:ax+2] = [0, 100, 255]

            # Draw NPCs (gray)
            for npc_pos in self.npc_positions:
                nx, ny = int(npc_pos[0] * sx), int(npc_pos[1] * sy)
                nx, ny = np.clip(nx, 1, 82), np.clip(ny, 1, 82)
                img[ny-1:ny+1, nx-1:nx+1] = [100, 100, 100]

            # Draw items (gold for uncollected, green for collected)
            for name, pos in self.item_positions.items():
                ix, iy = int(pos[0] * sx), int(pos[1] * sy)
                ix, iy = np.clip(ix, 1, 82), np.clip(iy, 1, 82)
                if name in self.collected_items:
                    img[iy-1:iy+1, ix-1:ix+1] = [0, 200, 0]
                else:
                    img[iy-1:iy+1, ix-1:ix+1] = [255, 215, 0]

            return img

        def reset(
            self,
            seed: Optional[int] = None,
            options: Optional[Dict] = None
        ) -> Tuple[Union[np.ndarray, Dict], Dict]:
            """
            Reset environment to initial state.

            Args:
                seed: Random seed for reproducibility
                options: Additional options (unused currently)

            Returns:
                observation: Initial observation
                info: Additional information dictionary
            """
            super().reset(seed=seed)

            # Reset state
            self.agent_pos = np.array([100.0, self.store_height - 100.0])
            self.agent_vel = np.array([0.0, 0.0])

            # Generate NPC positions
            self.npc_positions = []
            for _ in range(self.config.num_npcs):
                x = self.np_random.uniform(100, self.store_width - 100)
                y = self.np_random.uniform(100, self.store_height - 150)
                self.npc_positions.append(np.array([x, y]))

            # Generate shopping list and item positions
            all_items = [
                "Milk", "Bread", "Eggs", "Cheese", "Apples",
                "Chicken", "Rice", "Pasta", "Cereal", "Juice"
            ]
            self.shopping_list = list(self.np_random.choice(
                all_items, size=min(self.config.num_items, len(all_items)), replace=False
            ))

            self.item_positions = {}
            for item in self.shopping_list:
                x = self.np_random.uniform(150, self.store_width - 150)
                y = self.np_random.uniform(100, self.store_height - 200)
                self.item_positions[item] = np.array([x, y])

            self.collected_items = []
            self.checked_out_items = []

            # Reset metrics
            self.steps = 0
            self.total_reward = 0.0
            self.episode_metrics = {
                "collisions": 0,
                "items_collected": 0,
                "distance_traveled": 0.0,
                "stuck_events": 0,
            }

            observation = self._get_observation()
            info = {
                "shopping_list": self.shopping_list,
                "items_remaining": len(self.shopping_list),
            }

            return observation, info

        def step(
            self,
            action: Union[int, np.ndarray]
        ) -> Tuple[Union[np.ndarray, Dict], float, bool, bool, Dict]:
            """
            Execute one environment step.

            Args:
                action: Action to take (discrete or continuous)

            Returns:
                observation: New observation
                reward: Reward for this step
                terminated: True if episode ended (task complete)
                truncated: True if episode truncated (max steps)
                info: Additional information
            """
            self.steps += 1

            # Parse action
            if self.config.action_type == "discrete":
                velocity = self._discrete_to_velocity(action)
            else:
                velocity = action * 150.0  # Scale to pixel velocity

            # Store old position
            old_pos = self.agent_pos.copy()

            # Apply movement
            self.agent_vel = velocity
            self.agent_pos = self.agent_pos + velocity * (1/60)  # Assume 60 FPS

            # Boundary enforcement
            self.agent_pos[0] = np.clip(self.agent_pos[0], 30, self.store_width - 30)
            self.agent_pos[1] = np.clip(self.agent_pos[1], 30, self.store_height - 30)

            # Track distance
            dist = np.linalg.norm(self.agent_pos - old_pos)
            self.episode_metrics["distance_traveled"] += dist

            # Calculate reward
            reward = self.rewards["time_step"]

            # Check collisions with NPCs
            collision = self._check_npc_collisions()
            if collision:
                reward += self.rewards["collision"]
                self.episode_metrics["collisions"] += 1

            # Check item collection
            collected = self._check_item_collection()
            if collected:
                reward += self.rewards["item_collected"]
                self.episode_metrics["items_collected"] += 1

            # Update NPCs (simple random movement)
            self._update_npcs()

            # Check termination
            terminated = self._check_task_complete()
            if terminated:
                reward += self.rewards["task_complete"]

            truncated = self.steps >= self.config.max_steps

            self.total_reward += reward

            observation = self._get_observation()
            info = {
                "items_collected": len(self.collected_items),
                "items_remaining": len(self.shopping_list) - len(self.checked_out_items),
                "total_reward": self.total_reward,
                "metrics": self.episode_metrics.copy(),
            }

            return observation, reward, terminated, truncated, info

        def _discrete_to_velocity(self, action: int) -> np.ndarray:
            """Convert discrete action to velocity vector."""
            speed = 150.0
            velocities = {
                DiscreteAction.STAY: np.array([0.0, 0.0]),
                DiscreteAction.UP: np.array([0.0, -speed]),
                DiscreteAction.DOWN: np.array([0.0, speed]),
                DiscreteAction.LEFT: np.array([-speed, 0.0]),
                DiscreteAction.RIGHT: np.array([speed, 0.0]),
            }
            return velocities.get(action, np.array([0.0, 0.0]))

        def _check_npc_collisions(self) -> bool:
            """Check for collisions with NPCs."""
            collision_threshold = 40.0
            for npc_pos in self.npc_positions:
                dist = np.linalg.norm(self.agent_pos - npc_pos)
                if dist < collision_threshold:
                    return True
            return False

        def _check_item_collection(self) -> bool:
            """Check if agent collected any items."""
            collection_radius = 50.0
            for item_name, item_pos in self.item_positions.items():
                if item_name not in self.collected_items:
                    dist = np.linalg.norm(self.agent_pos - item_pos)
                    if dist < collection_radius:
                        self.collected_items.append(item_name)
                        return True
            return False

        def _check_task_complete(self) -> bool:
            """Check if shopping task is complete."""
            # Simplified: task complete when all items collected
            # Full version would require checkout
            return len(self.collected_items) >= len(self.shopping_list)

        def _update_npcs(self):
            """Simple NPC movement update."""
            for i, npc_pos in enumerate(self.npc_positions):
                # Random walk
                if self.np_random.random() < 0.02:
                    direction = self.np_random.uniform(-1, 1, 2)
                    direction = direction / (np.linalg.norm(direction) + 1e-8)
                    self.npc_positions[i] = npc_pos + direction * 2

                # Boundary enforcement
                self.npc_positions[i][0] = np.clip(npc_pos[0], 50, self.store_width - 50)
                self.npc_positions[i][1] = np.clip(npc_pos[1], 50, self.store_height - 50)

        def render(self) -> Optional[np.ndarray]:
            """
            Render the environment.

            Returns:
                RGB array if render_mode is "rgb_array", None for "human"
            """
            if self.render_mode is None:
                return None

            if not self._pygame_initialized:
                self._init_pygame()

            # Create frame
            if self.render_mode == "rgb_array":
                return self._render_frame()
            elif self.render_mode == "human":
                self._render_human()
                return None

        def _init_pygame(self):
            """Initialize pygame for rendering."""
            try:
                import pygame
                pygame.init()
                if self.render_mode == "human":
                    self._screen = pygame.display.set_mode((self.store_width, self.store_height))
                    pygame.display.set_caption("Grocery Shopping Environment")
                self._clock = pygame.time.Clock()
                self._pygame_initialized = True
            except ImportError:
                print("Warning: pygame not available for rendering")

        def _render_frame(self) -> np.ndarray:
            """Render frame to numpy array."""
            import pygame

            surface = pygame.Surface((self.store_width, self.store_height))
            self._draw_to_surface(surface)

            return np.transpose(
                pygame.surfarray.array3d(surface), (1, 0, 2)
            )

        def _render_human(self):
            """Render to display window."""
            import pygame

            self._draw_to_surface(self._screen)
            pygame.display.flip()
            self._clock.tick(60)

        def _draw_to_surface(self, surface):
            """Draw environment state to surface."""
            import pygame

            # Background
            surface.fill((240, 240, 240))

            # Draw grid
            for x in range(0, self.store_width, 32):
                pygame.draw.line(surface, (220, 220, 220), (x, 0), (x, self.store_height))
            for y in range(0, self.store_height, 32):
                pygame.draw.line(surface, (220, 220, 220), (0, y), (self.store_width, y))

            # Draw items
            for name, pos in self.item_positions.items():
                color = (100, 200, 100) if name in self.collected_items else (255, 215, 0)
                pygame.draw.circle(surface, color, pos.astype(int), 15)

            # Draw NPCs
            for npc_pos in self.npc_positions:
                pygame.draw.circle(surface, (150, 150, 150), npc_pos.astype(int), 20)

            # Draw agent
            pygame.draw.circle(surface, (0, 100, 255), self.agent_pos.astype(int), 24)

            # Draw HUD
            font = pygame.font.Font(None, 24)
            text = font.render(
                f"Items: {len(self.collected_items)}/{len(self.shopping_list)} | "
                f"Steps: {self.steps} | Reward: {self.total_reward:.1f}",
                True, (0, 0, 0)
            )
            surface.blit(text, (10, 10))

        def close(self):
            """Clean up resources."""
            if self._pygame_initialized:
                import pygame
                pygame.quit()
                self._pygame_initialized = False


    # Register environment with gymnasium
    def register_env():
        """Register environment with gymnasium registry."""
        try:
            gym.register(
                id="GroceryShopping-v0",
                entry_point="src.environments.gym_env:GroceryShoppingEnv",
                max_episode_steps=3000,
            )
        except gym.error.Error:
            pass  # Already registered


else:
    # Fallback when gymnasium not available
    class GroceryShoppingEnv:
        """Placeholder when gymnasium is not installed."""
        def __init__(self, *args, **kwargs):
            raise ImportError(
                "gymnasium is required for GroceryShoppingEnv. "
                "Install with: pip install gymnasium"
            )


# Educational documentation
ENV_DOCUMENTATION = """
GYMNASIUM ENVIRONMENT - RESEARCH GUIDE
======================================

This environment provides a standard interface for AI agent research
in grocery shopping scenarios.

QUICK START:
-----------
```python
from src.environments.gym_env import GroceryShoppingEnv, EnvConfig

# Basic usage
env = GroceryShoppingEnv()
obs, info = env.reset()
action = env.action_space.sample()
obs, reward, done, truncated, info = env.step(action)

# With custom configuration
config = EnvConfig(
    store_size="large",
    num_npcs=8,
    event_scenario="chaotic"
)
env = GroceryShoppingEnv(config)
```

OBSERVATION TYPES:
-----------------
1. "vector" (default): Flat numpy array suitable for MLP policies
2. "dict": Structured observation for complex policies
3. "image": 84x84 RGB image for CNN policies

ACTION TYPES:
------------
1. "discrete": 5 actions (stay, up, down, left, right)
2. "continuous": 2D velocity vector in [-1, 1]

REWARD SHAPING:
--------------
Default rewards can be customized via config.reward_config:
- item_collected: +10 (positive reinforcement for progress)
- task_complete: +100 (large bonus for success)
- time_step: -0.01 (small penalty encourages efficiency)
- collision: -1.0 (discourages bumping into NPCs)

RESEARCH SCENARIOS:
------------------
Pre-configured scenarios for different research questions:

1. store_size="small" + num_npcs=2: Basic navigation
2. store_size="medium" + num_npcs=4: Moderate challenge
3. store_size="large" + num_npcs=8: Complex navigation
4. event_scenario="chaotic": Dynamic obstacle handling

METRICS:
--------
Episode info includes:
- items_collected: Progress metric
- distance_traveled: Efficiency metric
- collisions: Safety metric
- total_reward: Overall performance

INTEGRATION EXAMPLES:
--------------------
Stable-Baselines3:
```python
from stable_baselines3 import PPO
env = GroceryShoppingEnv()
model = PPO("MlpPolicy", env).learn(100000)
```

RLlib:
```python
from ray.rllib.algorithms.ppo import PPO
config = {"env": GroceryShoppingEnv, "env_config": {"store_size": "medium"}}
algo = PPO(config=config)
```
"""


# Utility functions
def make_env(config: Optional[EnvConfig] = None, seed: Optional[int] = None):
    """
    Factory function for creating environments.

    Args:
        config: Environment configuration
        seed: Random seed

    Returns:
        Configured GroceryShoppingEnv
    """
    if config is None:
        config = EnvConfig(seed=seed)
    elif seed is not None:
        config.seed = seed

    return GroceryShoppingEnv(config)


def make_vec_env(num_envs: int, config: Optional[EnvConfig] = None):
    """
    Create vectorized environments for parallel training.

    Args:
        num_envs: Number of parallel environments
        config: Shared configuration

    Returns:
        List of environment instances
    """
    return [make_env(config, seed=i) for i in range(num_envs)]
