"""
Environments Package
====================

Provides Gymnasium-compatible environment wrappers for AI research.
"""

from src.environments.gym_env import (
    GroceryShoppingEnv,
    EnvConfig,
    make_env,
    make_vec_env,
    GYMNASIUM_AVAILABLE,
)

__all__ = [
    "GroceryShoppingEnv",
    "EnvConfig",
    "make_env",
    "make_vec_env",
    "GYMNASIUM_AVAILABLE",
]
