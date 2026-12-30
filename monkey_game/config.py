"""Global configuration: display, per-theme palettes and tile constants.

Everything the tuning of the game lives in one place so the numbers stay in
proportion:

- Display: 25x17 tiles of 16 px scaled 3x = a 1200x816 window at 60 FPS, with
  a 2-row HUD band drawn over the top.
- Movement: one BASE_SPEED drives every speed. The hero is 1.125x it; melee
  foes wander at 1/3 and charge at 1/2; ranged foes advance at 3/4 even while
  firing; chasing is computed RELATIVE to the hero's current speed
  (CHASE_SPEED_FRACTION) so he always outruns a foe even while wading on soft
  ground.
- Awareness: MELEE_SIGHT_RANGE for machete foes, RANGED_SIGHT_RANGE (twice as
  far) for rifle foes, which advance at RANGED_CHASE_SPEED while they shoot.
- Tiles: ids for floor/wall/water, hazards (with per-tile HP damage) and soft
  ground (walkable at 50% speed). Walls are the only SOLID tiles, so cages
  and water are walkable by design. Soft ground slows EVERYTHING standing on
  it, poachers included, so the hero's penalty always applies to the chase
  as well as to him.
- Walk-behind structures are encoded in a decor id as height + kind + width
  (see tall_id/tall_height/tall_type/tall_width); only the base tile is solid
  and the art covers walkable TALL_BEHIND tiles.
- Win rules: a level is cleared once the boss is defeated AND at least
  FAMILY_PER_LEVEL (2) family members are freed; the exit portal only appears
  then, opening on the tile where the boss died.
- Difficulty: the title screen's options screen scales the poacher AI and the
  hero's starting lives. The presets live in monkey_game.options; the notes
  here explain which numbers each lever moves.
"""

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
# the hero is FASTER than even a chasing enemy (4.5 tiles/sec vs 3.0), so a
# determined player can always outrun the poachers; PLAYER_MIN_SPEED below
# keeps that true even while he wades or trudges through soft ground
PLAYER_SPEED = 1.125 * BASE_SPEED * TILE * SCALE  # px/sec (4.5 tiles/sec)
# melee foes are slower than ranged ones on foot: a 1/3-pace wander and a
# 1/2-pace charge, so a machete poacher is never quicker than a rifle foe
ENEMY_PATROL_SPEED = (1 / 3) * BASE_SPEED * TILE * SCALE  # wandering pace
MELEE_CHASE_SPEED = 0.5 * BASE_SPEED * TILE * SCALE       # charge-in pace
# Ranged foes (rifles, and the rifle half of every boss) do NOT plant their
# feet: they keep moving while they shoot, so they can reposition and back
# away mid-fight. They step at this pace — between the machete charge and
# the hero's pace, so a hero still outruns a shooting foe.
RANGED_CHASE_SPEED = 0.75 * BASE_SPEED * TILE * SCALE     # advance-while-shooting pace
ENEMY_CHASE_SPEED = RANGED_CHASE_SPEED                    # reference (ranged)
ANIMAL_SPEED = 0.25 * BASE_SPEED * TILE * SCALE        # slow, harmless critters
# chasing is computed RELATIVE to the hero's CURRENT speed (see Poacher
# .update): a chasing poacher always moves at this fraction of wherever the
# hero is right now, so he is slower even while the hero wades or trudges
# through soft ground. The constant above is the open-ground value used for
# patrol pacing and as a fallback.
CHASE_SPEED_FRACTION = 0.75

# --- Enemy awareness radii (px, center-to-center) ---
# Melee poachers only lunge when the hero is CLOSE: they swing from just
# outside his body, so a short sightline is all they need. Ranged poachers
# SEE from TWICE as far (rifle-scope range) and keep moving under fire:
# within their sightline they advance at RANGED_CHASE_SPEED while firing (a
# boss matches the hero's current pace, see Poacher.update), and outside it
# they simply keep patrolling.
MELEE_SIGHT_RANGE = 4.5 * TILE * SCALE      # machete lunge radius
RANGED_SIGHT_RANGE = 2 * MELEE_SIGHT_RANGE  # rifle poachers: twice as far
BULLET_RANGE_TILES = 6.5   # bullets fall short of the rifle sightline

# --- Difficulty options (see monkey_game/options.py) ---
# The title screen's main menu exposes a difficulty row (Easy / Normal / Hard)
# plus individual toggles. Its presets are the source of truth for the values
# (monkey_game/options.DIFFICULTY_PRESETS); "normal" is deliberately the
# classic tuning, so an untouched game plays exactly as it always did. Each
# multiplier scales one part of the poacher AI and is read live from
# Game.options_*, so changing an option takes effect on the next frame:
#   options.enemy_speed    every poacher pace (patrol, charge, advance-while-shooting)
#   options.enemy_sight    how far a poacher notices the hero before reacting
#   options.enemy_contact  damage a poacher's swing, bullet or body-check deals
#   options.lives          lives the run starts with
#   options.hazard_damage  whether standing on a hazard tile costs HP
#   options.passive_sprites whether the level's critters are present at all

# --- Enemy attack standoff (px) ---
# Melee poachers attack from just OUTSIDE the hero's body: they hold at
# least REACH px between their centers and swing, instead of walking into
# his tile and overlapping his sprite.
ENEMY_ATTACK_REACH = TILE * SCALE + 8      # one tile + a hair of margin
# Swing window (center-to-center px) a melee foe holds a hero inside while
# attacking. It is a little wider than the chase standoff
# (MELEE_ATTACK_RANGE = ENEMY_ATTACK_REACH + half a sprite = 80px), so a
# foe that has closed to the standoff distance still counts as attacking
# and lands a blow instead of hovering forever at chase distance without
# ever striking (the old strike reach was smaller than the standoff, which
# is exactly how foes got "stuck" without attacking). The game's melee
# strike check uses this SAME radius (see MELEE_STRIKE_REACH).
MELEE_ATTACK_WINDOW = ENEMY_ATTACK_REACH + TILE * SCALE // 2 + 4  # 84px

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
# realistic monkey palette: warm grey-brown fur with a lighter peach face
# patch, muzzle, chest and hands/feet
FUR         = (128, 92, 56)
FUR_DARK    = (84, 58, 36)
FUR_LIGHT   = (178, 138, 96)
FACE        = (224, 186, 138)   # face/muzzle patch (light tan-pink)
GREEN       = (96, 138, 74)
GREEN_DARK  = (46, 82, 50)
GREY        = (94, 94, 104)
GREY_LIGHT  = (140, 140, 150)
PURPLE      = (110, 74, 140)
ORANGE      = (222, 120, 50)
LAVA        = (232, 92, 40)
LAVA_DARK   = (150, 44, 26)
CYAN        = (90, 200, 230)

# --- Shared sprite/material palette ----------------------------------------
# Used by sprites.py for the procedurally drawn props, characters and
# walk-behind structures (tree trunks, fences, masonry, stone props...).
OUTLINE      = (16, 18, 24)     # near-black pixel-art outline
BROWN        = (122, 82, 48)    # wood / trunks / crates
BROWN_DARK   = (82, 54, 32)     # shaded wood
BROWN_LIGHT  = (164, 120, 74)   # lit wood
STONE        = (116, 116, 128)  # castle masonry / rock faces
STONE_LIGHT  = (168, 168, 180)  # lit masonry
LEAF_LIGHT   = (128, 172, 86)   # sunlit foliage
LEAF_DARK    = (56, 96, 58)     # shaded foliage

# --- Per-theme palettes ---
# floor / wall are the base tile colors; detailA/detailB are the mid-tone
# speckle colors and detailHi/detailLo the bright/dark accents that give each
# material its pixel-art texture (read by sprites.tile_surface).
THEMES = {
    "jungle": dict(
        floor=GREEN_DARK, floor2=(58, 100, 60), wall=(18, 40, 30),
        wall2=GREEN, accent=GOLD, water=(58, 98, 140), sky=(24, 40, 34),
        detailA=(66, 108, 64), detailB=(40, 74, 46),
        detailHi=(112, 158, 84), detailLo=(30, 56, 36),
    ),
    "village": dict(
        floor=(168, 140, 90), floor2=(196, 168, 116), wall=(120, 84, 56),
        wall2=(150, 110, 70), accent=RED, water=(58, 98, 140), sky=(52, 66, 88),
        detailA=(186, 158, 106), detailB=(146, 118, 74),
        detailHi=(214, 190, 140), detailLo=(124, 98, 62),
    ),
    "castle": dict(
        floor=GREY, floor2=GREY_LIGHT, wall=(58, 58, 74), wall2=(84, 84, 104),
        accent=PURPLE, water=(58, 98, 140), sky=(20, 20, 34),
        detailA=(104, 104, 116), detailB=(80, 80, 92),
        detailHi=(158, 158, 170), detailLo=(62, 62, 74),
    ),
    "volcano": dict(
        floor=(60, 34, 34), floor2=(84, 44, 38), wall=LAVA_DARK, wall2=(110, 50, 40),
        accent=LAVA, water=LAVA, sky=(40, 16, 16),
        detailA=(78, 44, 40), detailB=(48, 28, 28),
        detailHi=(206, 96, 44), detailLo=(34, 20, 22),
    ),
    "city": dict(
        floor=(52, 56, 70), floor2=(70, 76, 94), wall=(36, 40, 54),
        wall2=(58, 64, 84), accent=CYAN, water=(40, 60, 110), sky=(16, 18, 34),
        detailA=(66, 70, 86), detailB=(44, 48, 62),
        detailHi=(104, 112, 132), detailLo=(32, 36, 48),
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
# Water is not solid either — the hero wades/swims across it, at half speed
# (see WATER_SLOW_FACTOR / SLOW_TILES below), so rivers are soft barriers
# rather than impassable walls.
SOLID_TILES = {WALL}

# --- Hazard tiles (walk-over but DAMAGE the player) ---
LAVA = 6          # volcano: searing lava pools
FIRE = 7          # castle/city/volcano: flames
SPIKES = 8        # castle/dungeon: spike traps
THORNS = 9        # jungle/village: thorn patches
ICE = 10           # castle/volcano chill: slippery frost (slows, minor damage)
# NOTE: THORNS and ICE are defined here and priced in HAZARD_DAMAGE below, but
# world.THEME_HAZARDS never places them, so no generated level currently
# contains either. Adding a theme entry is all it takes to switch them on.
HAZARD_TILES = {LAVA, FIRE, SPIKES, THORNS, ICE}
# damage per second while standing on each hazard
HAZARD_DAMAGE = {LAVA: 6, FIRE: 4, SPIKES: 5, THORNS: 2, ICE: 1}

# --- Soft ground tiles (walkable, but whatever stands on them moves at half
#     speed: the hero and the poachers alike) ---
# Stamped by the level builder onto the floor of themed sub-regions whose
# ground material is soft (swamp, desert sand, mud) plus a handful of small
# drifts scattered along the corridor. They never damage you — they just make
# you wade, and they slow the chase too.
SWAMP = 11         # murky bog
SAND = 12          # loose sand / ash
MUD = 13           # trodden mud
# Water counts too: wading a river costs the same 50% speed penalty.
SLOW_TILES = {WATER, SWAMP, SAND, MUD}
WATER_SLOW_FACTOR = 0.5   # speed multiplier while on any soft/slow tile
# The 50% penalty is terrain, not a hero perk: a poacher standing on the same
# soft ground moves at this fraction of its pace too (see Entity.slide's
# speed_scale / Poacher.terrain_speed_scale), so wading or trudging slows the
# chase down with you instead of letting foes close the gap.

# --- Walk-behind structures ---
# Trees / buildings / cliffs are placed on wall tiles and drawn 2-5 tiles tall.
# The player can walk BEHIND them: the structure's art extends north over the
# corridor and hides the hero while he passes; the base tile stays solid.
# Encoding: decor id = TALL_BASE + height * TALL_KIND_STEP + kind * TALL_WIDTH_STEP + width
# (kind 0..9 selects the sprite: 0 tree/foliage, 1 building/masonry,
# 2 cliff/rock; width is TALL_MIN_W..TALL_MAX_W tiles). The steps leave gaps
# between fields so no two (height, kind, width) combinations collide and
# every field decodes independently.
TALL_BASE = 200
TALL_KIND_STEP = 200     # one step per structure kind
TALL_WIDTH_STEP = 10     # one step per structure width
TALL_MIN_H = 2
TALL_MAX_H = 5
TALL_MIN_W = 1
TALL_MAX_W = 3
# Tiles under a structure's art (everything above its solid base tile): the
# hero walks BEHIND the trunk/building/cliff while standing on them, so they
# are walkable and deliberately NOT part of SOLID_TILES.
TALL_BEHIND = 14

# First decor id reserved for themed sub-region ground markers. Everything
# below it that is >= TALL_BASE is a walk-behind structure; everything at or
# above it decodes as a region material (see REGIONS). The value leaves the
# whole tall band free: tall ids top out at
# TALL_BASE + TALL_MAX_H * TALL_KIND_STEP + 9 * TALL_WIDTH_STEP + TALL_MAX_W.
REGION_DECOR_BASE = 2000


def tall_height(decor_id):
    """Height in tiles of a walk-behind structure decor id (0 if not tall)."""
    if decor_id >= TALL_BASE and decor_id < REGION_DECOR_BASE:
        return (decor_id - TALL_BASE) // TALL_KIND_STEP
    return 0


def tall_width(decor_id):
    """Width in tiles of a walk-behind structure decor id (0 if not tall)."""
    if decor_id >= TALL_BASE and decor_id < REGION_DECOR_BASE:
        return ((decor_id - TALL_BASE) % TALL_KIND_STEP) // TALL_WIDTH_STEP
    return 0


def tall_type(decor_id):
    """Structure kind (0 tree, 1 building, 2 cliff) or -1 if not tall."""
    if decor_id >= TALL_BASE and decor_id < REGION_DECOR_BASE:
        return ((decor_id - TALL_BASE) % TALL_KIND_STEP) % TALL_WIDTH_STEP
    return -1


def tall_id(height, kind=0, width=1):
    """Encode a walk-behind structure decor id from height, kind and width."""
    return (TALL_BASE + height * TALL_KIND_STEP
            + kind * TALL_WIDTH_STEP + width)


# Pre-computed lookup table for the tall-structure decoders. The per-frame
# structure passes call tall_height()/tall_type() thousands of times per
# frame (once per visible tile), and function calls dominate that cost; the
# tables make every decode a single indexed C-level lookup instead.
_TALL_HEIGHT_TABLE = [0] * REGION_DECOR_BASE
_TALL_WIDTH_TABLE = [0] * REGION_DECOR_BASE
_TALL_TYPE_TABLE = [-1] * REGION_DECOR_BASE
for _tid in range(TALL_BASE, REGION_DECOR_BASE):
    _h = (_tid - TALL_BASE) // TALL_KIND_STEP
    _TALL_HEIGHT_TABLE[_tid] = _h
    _TALL_WIDTH_TABLE[_tid] = ((_tid - TALL_BASE) % TALL_KIND_STEP) // TALL_WIDTH_STEP
    _TALL_TYPE_TABLE[_tid] = ((_tid - TALL_BASE) % TALL_KIND_STEP) % TALL_WIDTH_STEP


def tall_height(decor_id):
    """Height in tiles of a walk-behind structure decor id (0 if not tall).
    Ids above the reserved tall band decode to 0 via the table."""
    if decor_id < REGION_DECOR_BASE:
        return _TALL_HEIGHT_TABLE[decor_id]
    return 0


def tall_width(decor_id):
    """Width in tiles of a walk-behind structure decor id (0 if not tall)."""
    if decor_id < REGION_DECOR_BASE:
        return _TALL_WIDTH_TABLE[decor_id]
    return 0


def tall_type(decor_id):
    """Structure kind (0 tree, 1 building, 2 cliff) or -1 if not tall."""
    if decor_id < REGION_DECOR_BASE:
        return _TALL_TYPE_TABLE[decor_id]
    return -1

# --- Tail spin attack ---
# The hero's melee spin: press B and he whips his tail in a full circle,
# knocking every poacher inside the radius back. Radius is measured in tiles
# from the hero's center; the cooldown keeps it from being spammed.
TAIL_SPIN_RADIUS = 3       # tiles (3 blocks in every direction)
TAIL_SPIN_COOLDOWN = 900   # ms between spins
TAIL_SPIN_DURATION = 300   # ms of spin animation

# --- Lives ---
# Lives the hero starts a new game with. Each death (HP reaching 0) costs
# one life and revives him in place; running out on a death ends the run
# (e.g. 3 lives => two revivals, the third death is GAME OVER).
STARTING_LIVES = 3

# --- Enemy durability (coconut hits to defeat) ---
MELEE_MAX_HP = 2    # machete poacher
RANGED_MAX_HP = 3   # rifle poacher
BOSS_MAX_HP = 4     # the level's poacher boss

# --- Follow-the-leader spacing ---
# Conga-line spacing, in pixels, between the hero and each rescued family
# member trailing behind him (member i stands (i + 1) * FOLLOW_GAP back).
FOLLOW_GAP = 28

# --- Win condition ---
# Every level holds exactly CAGES_PER_LEVEL family cages; walking over one
# frees that family member, and rescuing FAMILY_PER_LEVEL of them (plus
# defeating the level's boss) opens the exit portal.
CAGES_PER_LEVEL = 2    # exactly this many cages on every level
FAMILY_PER_LEVEL = 2   # rescue this many family members to open the exit

# --- Victory cutscene ---
# Timeline of the ending that plays once the last level's portal is entered
# (see Game.draw_victory). CUTSCENE_END is when "THE END" appears and ENTER
# exits the game; ENTER pressed before it skips ahead to that point.
CUTSCENE_PARTY_END = 6.0    # s - the reunion gives way to the walk home
CUTSCENE_END = 17.0         # s - "THE END" appears
CUTSCENE_FADE = 0.8         # s - fade through black between beats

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


# ---------------------------------------------------------------------------
# Themed sub-regions
# ---------------------------------------------------------------------------
# Every level is split into several named areas of its own setting (the jungle
# has a meadow, a swamp, a river crossing, ...). Each region has:
#   name : how the story/portal text calls this area
#   mat  : ground material key — its color (from the MAT colors below) tints
#          the region's floor tiles, and a soft material (swamp/sand/mud)
#          slows the hero while he crosses it
#   props: decoration ids (from DECOR_MAPS) scattered over the region floor
# The list order is stable: the map generator paints region i with defs[i], so
# every level visibly contains several distinct areas.

_MATS = {
    # jungle
    "grass":   (74, 118, 62),
    "swamp":   (64, 88, 56),
    "sand":    (196, 176, 118),
    "mud":     (92, 70, 48),
    "riverbed": (72, 108, 140),
    "loam":    (96, 78, 52),
    "vine":    (58, 96, 60),
    # village
    "wheat":   (198, 168, 96),
    "orchard": (96, 128, 70),
    "pumpkin": (196, 118, 48),
    "cobble":  (140, 136, 128),
    "market":  (176, 140, 108),
    # castle
    "tile":    (128, 128, 142),
    "armory":  (104, 108, 124),
    "dungeon": (74, 74, 88),
    "frost":   (150, 176, 196),
    "kitchen": (150, 138, 116),
    # volcano
    "basalt":  (72, 42, 40),
    "ash":     (150, 140, 128),
    "obsidian": (58, 44, 62),
    "bone":    (188, 178, 152),
    "ember":   (120, 52, 36),
    # city
    "asphalt": (60, 64, 78),
    "concrete": (122, 124, 132),
    "park":    (76, 112, 70),
    "alley":   (88, 84, 96),
    "avenue":  (96, 100, 116),
}

REGIONS = {
    "jungle": [
        {"name": "meadow", "mat": "grass",
         "props": [11, 14, 16]},
        {"name": "swamp", "mat": "swamp",
         "props": [13, 15]},
        {"name": "river crossing", "mat": "riverbed",
         "props": [13]},
        {"name": "mushroom grove", "mat": "loam",
         "props": [12, 15]},
        {"name": "vine thicket", "mat": "vine",
         "props": [16, 11]},
    ],
    "village": [
        {"name": "crop fields", "mat": "wheat",
         "props": [23, 22]},
        {"name": "orchard", "mat": "orchard",
         "props": [24, 20]},
        {"name": "pumpkin patch", "mat": "pumpkin",
         "props": [23, 26]},
        {"name": "well plaza", "mat": "cobble",
         "props": [21, 20]},
        {"name": "market lane", "mat": "market",
         "props": [22, 26, 25]},
    ],
    "castle": [
        {"name": "throne hall", "mat": "tile",
         "props": [30, 34]},
        {"name": "armory", "mat": "armory",
         "props": [33, 31]},
        {"name": "dungeon vault", "mat": "dungeon",
         "props": [31, 35]},
        {"name": "frozen cellar", "mat": "frost",
         "props": [35, 31]},
        {"name": "great kitchen", "mat": "kitchen",
         "props": [31, 32]},
    ],
    "volcano": [
        {"name": "lava field", "mat": "basalt",
         "props": [40, 42]},
        {"name": "ash slope", "mat": "ash",
         "props": [43, 41]},
        {"name": "steam vents", "mat": "obsidian",
         "props": [43, 45]},
        {"name": "bone yard", "mat": "bone",
         "props": [44, 41]},
        {"name": "obsidian shelf", "mat": "ember",
         "props": [45, 42]},
    ],
    "city": [
        {"name": "town square", "mat": "concrete",
         "props": [51, 50]},
        {"name": "construction site", "mat": "alley",
         "props": [55, 53]},
        {"name": "riverfront park", "mat": "park",
         "props": [54, 52]},
        {"name": "market alley", "mat": "asphalt",
         "props": [53, 55]},
        {"name": "avenue", "mat": "avenue",
         "props": [50, 51]},
    ],
}


def _blend(c1, c2, k):
    """Mix two RGB colors; k=0 keeps c1, k=1 keeps c2."""
    return tuple(int(a + (b - a) * k) for a, b in zip(c1, c2))


def region_material(theme_name, decor_id):
    """Ground fill color for a themed sub-region decor marker, or None.

    The generator stamps `REGION_DECOR_BASE + i` on the floor tiles of a
    region whose material is defs[i]["mat"]; tile_surface paints FLOOR tiles
    drawn with that color so each area reads as its own place. The material
    is TINTED toward the theme's base floor so every region sits inside the
    level's own palette instead of floating next to it.
    """
    if decor_id < REGION_DECOR_BASE:
        return None
    defs = REGIONS.get(theme_name, [])
    i = decor_id - REGION_DECOR_BASE
    if not (0 <= i < len(defs)):
        return None
    mat = _MATS.get(defs[i]["mat"])
    if mat is None:
        return None
    # Pull the region material halfway toward the theme's base floor: the
    # area still reads as swamp/sand/bone, but every region lives inside the
    # level's palette so the whole screen stays visually cohesive.
    base = THEMES[theme_name]["floor"]
    return _blend(mat, base, 0.5)


def theme(name):
    return THEMES[name]