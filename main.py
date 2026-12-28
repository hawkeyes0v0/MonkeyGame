"""Monkey Family Rescue: The Great Poacher Trail — EarthBound-style RPG entry point.

Run with:  python main.py
"""

import os
import sys

# allow running both as a script and as a module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

from monkey_game.config import SCREEN_W, SCREEN_H
from monkey_game.game import Game


def main():
    pygame.init()
    pygame.display.set_caption("Monkey Family Rescue: The Great Poacher Trail")
    # high-definition window: render at the native resolution and let the
    # window manager scale it (falls back to the native size on small screens)
    flags = pygame.SCALED | pygame.RESIZABLE
    try:
        screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
    except pygame.error:
        screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    game = Game(screen)
    game.run()


if __name__ == "__main__":
    main()