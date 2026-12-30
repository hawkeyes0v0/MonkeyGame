"""Monkey Family United: The Moon Banana Quest — EarthBound-style RPG entry point.

Run with:  python main.py [--level N] [--seed N] [--difficulty easy|normal|hard]

  --level N       start the run on level N (1-based; clamped to the last level)
  --seed N        world map seed (defaults to 12345)
  --difficulty    apply a difficulty preset for this launch only: it beats the
                  saved profile but does NOT rewrite what the options screen
                  saved (see monkey_game/options.py). Omit it and the game
                  starts on whatever difficulty was last chosen.
"""

import argparse
import os
import sys

# allow running both as a script and as a module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

from monkey_game import options as OPTIONS
from monkey_game.config import SCREEN_W, SCREEN_H
from monkey_game.game import Game


def parse_args(argv=None):
    """Parse launch parameters. --level is 1-based for humans; Game clamps
    it to the valid range internally."""
    parser = argparse.ArgumentParser(description="Launch Monkey Family United")
    parser.add_argument("--level", type=int, default=1,
                        help="start level, 1-based (default: 1)")
    parser.add_argument("--seed", type=int, default=12345,
                        help="world map seed")
    parser.add_argument("--difficulty", choices=sorted(OPTIONS.difficulty_names()),
                        default=None,
                        help="start on a difficulty preset (default: whatever "
                             "the saved options profile says, else normal)")
    args = parser.parse_args(argv)
    return max(1, args.level), args.seed, args.difficulty


def main():
    pygame.init()
    pygame.display.set_caption("Monkey Family United: The Moon Banana Quest")
    # high-definition window: render at the native resolution and let the
    # window manager scale it (falls back to the native size on small screens)
    flags = pygame.SCALED | pygame.RESIZABLE
    try:
        screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
    except pygame.error:
        screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    start_level, seed, difficulty = parse_args()
    game = Game(screen, map_seed=seed, start_level=start_level - 1)
    if difficulty:
        # an explicit --difficulty beats the saved profile for this launch:
        # apply the preset, then hand it to the run without rewriting what
        # the options menu saved
        game.options.apply_preset(difficulty)
        game.set_options(game.options, save=False)
        game.lives = game.options_lives
    game.run()


if __name__ == "__main__":
    main()