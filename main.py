#!/usr/bin/env python3
"""
Shopper - The Shopping Race Game

A competitive shopping game where you race against AI to complete your shopping list
in the most efficient way possible.

Controls:
    WASD or Arrow Keys - Move
    ENTER/SPACE - Start game
    R - Restart (after game over)
    ESC - Quit
"""

from src.game import Game


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
