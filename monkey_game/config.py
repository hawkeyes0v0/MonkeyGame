"""Global configuration: display, per-theme palettes and tile constants."""

import pygame

# --- Display ---
TILE = 16                 # logical tile size in pixels
SCALE = 3                 # screen scale factor (tiles are 48px on screen) — half size
MAP_COLS = 25
MAP_ROWS = 17             # playable rows below the HUD band
HUD_ROWS = 2
SCREEN_W = MAP_COLS * TILE * SCALE
SCREEN_H = MAP_ROWS * TILE * SCALE  # HUD band overlays the top rows
FPS = 60

# --- Movement speeds (derived from one consistent base so everything scales
#     together and stays in proportion: speeds are in TILES per second) ---
BASE_SPEED = 4.0            # tiles/sec: the monkey's walking speed
PLAYER_SPEED = BASE_SPEED * TILE * SCALE          # px/sec
ENEMY_PATROL_SPEED = 0.5 * BASE_SPEED * TILE * SCALE   # half speed while wandering
ENEMY_CHASE_SPEED = 0.75 * BASE_SPEED * TILE * SCALE    # 3/4 speed when chasing
ANIMAL_SPEED = 0.25 * BASE_SPEED * TILE * SCALE        # slow, harmless critters

# --- Base palette ---
BLACK       = (11, 15, 22)
WHITE       = (235, 235, 220)
CREAM       = (240, 228, 190)
RED         = (178, 54, 48)
RED_DARK    = (110, 30, 30)
GOLD        = (226, 182, 66)
GOLD_DARK   = (150, 112, 40)
BLUE        = (70, 100, 170)
BLUE_DARK   = (40, 56, 110)
SKIN        = (232, 200, 152)
FUR         = (146, 96, 48)
FUR_DARK    = (92, 58, 30)
FUR_LIGHT   = (196, 148, 92)
GREEN       = (96, 138, 74)
GREEN_DARK  = (46, 82, 50)
GREY        = (94, 94, 104)
GREY_LIGHT  = (140, 140, 150)
PURPLE      = (110, 74, 140)
ORANGE      = (222, 120, 50)
LAVA        = (232, 92, 40)
LAVA_DARK   = (150, 44, 26)
CYAN        = (90, 200, 230)

# --- Per-theme palettes ---
THEMES = {
    "jungle": dict(
        floor=GREEN_DARK, floor2=(58, 100, 60), wall=(18, 40, 30),
        wall2=GREEN, accent=GOLD, water=(58, 98, 140), sky=(24, 40, 34),
    ),
    "village": dict(
        floor=(168, 140, 90), floor2=(196, 168, 116), wall=(120, 84, 56),
        wall2=(150, 110, 70), accent=RED, water=(58, 98, 140), sky=(52, 66, 88),
    ),
    "castle": dict(
        floor=GREY, floor2=GREY_LIGHT, wall=(58, 58, 74), wall2=(84, 84, 104),
        accent=PURPLE, water=(58, 98, 140), sky=(20, 20, 34),
    ),
    "volcano": dict(
        floor=(60, 34, 34), floor2=(84, 44, 38), wall=LAVA_DARK, wall2=(110, 50, 40),
        accent=LAVA, water=LAVA, sky=(40, 16, 16),
    ),
    "city": dict(
        floor=(52, 56, 70), floor2=(70, 76, 94), wall=(36, 40, 54),
        wall2=(58, 64, 84), accent=CYAN, water=(40, 60, 110), sky=(16, 18, 34),
    ),
}

# --- Tile ids ---
EMPTY = 0
FLOOR = 1
WALL = 2
WATER = 3
CAGE = 4          # family cage: walk-over (touching it frees the family member)
EXIT = 5          # exit door: opens once the win condition is met
# Cages are intentionally NOT solid: the player walks over them to free family.
SOLID_TILES = {WALL, WATER}

# --- Hazard tiles (walk-over but DAMAGE the player) ---
LAVA = 6          # volcano: searing lava pools
FIRE = 7          # castle/city/volcano: flames
SPIKES = 8        # castle/dungeon: spike traps
THORNS = 9        # jungle/village: thorn patches
ICE = 10           # castle/volcano chill: slippery frost (slows, minor damage)
HAZARD_TILES = {LAVA, FIRE, SPIKES, THORNS, ICE}
# damage per second while standing on each hazard
HAZARD_DAMAGE = {LAVA: 6, FIRE: 4, SPIKES: 5, THORNS: 2, ICE: 1}

# --- Walk-behind structures ---
# Trees / buildings / cliffs are placed on wall tiles and drawn 2-5 tiles tall.
# The player can walk BEHIND them: the structure's art extends north over the
# corridor and hides the hero while he passes; the base tile stays solid.
# Encoding: decor id = TALL_BASE + height * 10 + type  (type 0..9 selects the
# sprite: 0 tree/foliage, 1 building/masonry, 2 cliff/rock).
TALL_BASE = 200
TALL_MIN_H = 2
TALL_MAX_H = 5


def tall_height(decor_id):
    """Height in tiles of a walk-behind structure decor id (0 if not tall)."""
    if decor_id >= TALL_BASE:
        return (decor_id - TALL_BASE) // 10
    return 0


def tall_type(decor_id):
    """Structure type (0 tree, 1 building, 2 cliff) or -1 if not tall."""
    if decor_id >= TALL_BASE:
        return (decor_id - TALL_BASE) % 10
    return -1


def tall_id(height, kind=0):
    """Encode a walk-behind structure decor id from height (2-5) and kind."""
    return TALL_BASE + height * 10 + kind

# --- Win condition ---
FAMILY_PER_LEVEL = 2   # rescue this many family members to open the exit
CAGES_PER_LEVEL = 4    # exactly this many cages on every level

# --- Decoration tile ids (non-solid, drawn on top of the floor) ---
# Each theme maps a letter to one of these ids in world.py.
DECOR_JUNGLE = {"t": 10, "f": 11, "m": 12, "r": 13, "g": 14, "l": 15, "v": 16}
DECOR_VILLAGE = {"h": 20, "w": 21, "s": 22, "c": 23, "g": 24, "r": 25, "k": 26}
DECOR_CASTLE = {"p": 30, "b": 31, "r": 32, "a": 33, "g": 34, "t": 35}
DECOR_VOLCANO = {"r": 40, "c": 41, "f": 42, "s": 43, "o": 44, "b": 45}
DECOR_CITY = {"l": 50, "s": 51, "v": 52, "m": 53, "g": 54, "d": 55}

DECOR_MAPS = {
    "jungle": DECOR_JUNGLE,
    "village": DECOR_VILLAGE,
    "castle": DECOR_CASTLE,
    "volcano": DECOR_VOLCANO,
    "city": DECOR_CITY,
}


def theme(name):
    return THEMES[name]