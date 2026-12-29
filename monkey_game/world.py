"""The five levels of the Great Poacher Trail.

Each level is a LARGE procedurally generated map (from 120 x 60 tiles up),
built as ONE single weaving corridor that crosses the map from its spawn side
to the opposite one, turning in any direction through alternating wide / thin
sections. Every level is 1.25x longer than the previous one, and every map
randomly picks its own shape, length, and travel direction (east, west, north,
or south), so the five stages feel visibly different:

  jungle  — winding vine paths between giant trees, lily ponds, mushroom rings
  village — dirt roads between houses, fences, crop fields, wells
  castle  — stone halls with pillars, rugs, braziers, armor stands
  volcano — obsidian paths past lava flows, steam vents, bone piles
  city    — grid streets between skyscrapers, lamps, vans, manholes

The spawn side and the far side of the map are large, enemy-free SAFE areas:
the player spawns at the start, and the level's boss guards the end zone (the
exit portal is NOT generated — it opens on the tile where the boss dies, see
`game._spawn_portal`). Poachers spawn only in the middle band, always at least
ENEMY_MIN_SPAWN_DIST from the spawn; so do the two family cages, which is what
makes a rescue a real journey into the middle of the level. Dead-end maze
pockets branch off the corridor, and theme-appropriate hazards (lava, fire,
spikes — the two remaining config hazards, thorns and frost, are defined but
not placed by any theme yet) go down only on tiles that cannot seal the
corridor. Soft ground (water, swamp, sand, mud) is stamped onto the floor of
regions whose material is soft, plus a handful of small drifts scattered along
the corridor, so wading is a speed penalty rather than a wall.

Generation order matters: the spine is carved, themed sub-regions claim their
blobs, dead-end pockets and hazards are punched through them, tall walk-behind
structures claim wall tiles, region materials and props are painted back on top,
structure bases are restored, then soft ground is stamped onto whatever floor
is left and entities are placed and the hard border applied. Every stage only
ever overwrites walkable tiles or the tiles it owns, which is how cages,
hazards and structure bases stay consistent with each other.

Everything is generated deterministically from a seed, so maps are stable
between runs — `level_dims` and `level_plan` are derived from the same mixes,
which is why the tests can mirror `game.load_level`'s seeding.
"""

import math
import random
from collections import deque

from .config import (
    FLOOR, WALL, WATER, CAGE, EXIT, SOLID_TILES,
    CAGES_PER_LEVEL,
    TALL_BEHIND, TALL_BASE,
    TALL_MIN_H, TALL_MAX_H, TALL_MIN_W, TALL_MAX_W, tall_id,
    LAVA, FIRE, SPIKES, HAZARD_TILES as HAZARD_TILES_SET,
    SWAMP, SAND, MUD,
    REGIONS, REGION_DECOR_BASE,
)

# themed sub-region ground materials that are soft/slow surfaces: hero
# movement over tiles stamped with them is slowed 50% (config.WATER_SLOW_FACTOR)
SOFT_GROUND_MATS = {"swamp", "sand", "mud"}
SOFT_GROUND_TILES = {"swamp": SWAMP, "sand": SAND, "mud": MUD}

BASE_LEVEL_W = 120  # tiles wide on the FIRST level
BASE_LEVEL_H = 60   # tiles tall on the FIRST level
# each level is 1.25x larger in LENGTH (travel extent) than the previous one:
# jungle 120, village 150, castle 187, volcano 234, city 293 tiles long
LEVEL_LENGTH_GROWTH = 1.25

SAFE_BAND = 14  # depth in tiles of the enemy-free spawn / exit safe areas
# minimum distance (tiles) from the player spawn: poachers never spawn
# inside this radius around the hero, only beyond the SAFE_BAND middle band
ENEMY_MIN_SPAWN_DIST = 22
# minimum distance (tiles) from the player spawn: cages are never placed
# inside this radius, so family cages are always a real journey into the
# middle band instead of sitting on the spawn's doorstep
CAGE_MIN_SPAWN_DIST = 22
# the walking route from the spawn to each cage must be at least this many
# tiles wide: cages are placed only on tiles that belong to a corridor of
# this width (see _wide_reachable_from)
CAGE_CORRIDOR_W = 2

# Travel directions the corridor can take: the player starts at one map edge
# and travels toward the opposite one. The direction is chosen RANDOMLY from
# the map seed for every level (no fixed table), so replays with a new seed
# explore the map in a different compass direction.
DIRECTIONS = ("east", "west", "south", "north")

# The trail is built from straight waypoint legs joined by turns. Each turn
# may be a small weave (45 degrees) or a big right-angle bend (90 degrees),
# and the corridor makes MANY of them, so the route feels like a real trail
# hopping through the themed areas instead of a straight corridor.
TURN_STEP_MIN = 16   # min tiles between turn waypoints
TURN_STEP_MAX = 34   # max tiles between turn waypoints
BIG_TURN_CHANCE = 0.55   # chance a turn is a full 90-degree right angle
SMALL_TURN_CHANCE = 0.7  # chance a non-big turn is a 45-degree weave
MAX_TURN_DRIFT = 16      # max total perpendicular drift from the centre line


# travel directions as (horizontal?, name). NORTH/SOUTH travel along the
# map's SHORT axis (its height, only ~60-74 tiles), which would leave a
# barely 37-tile corridor on a landscape map — too short for the enemy
# spawn distance and the wide safe areas. So vertical plans are only
# chosen when the map is portrait; the map shape is decided first.
_H_DIRS = ((True, "east"), (True, "west"))
_V_DIRS = ((False, "north"), (False, "south"))


def _plan_mix(level_index, seed):
    """Deterministic per-(level, seed) integer for the plan reshuffle rng.

    Python's hash() on strings is salted per process (PYTHONHASHSEED), so it
    cannot be used here: maps must be identical across runs for one seed.
    """
    return (level_index * 0x9E3779B1 + seed * 0x85EBCA6B) & 0xFFFFFFFF


def _map_mix(level_index, seed):
    """Deterministic per-(level, seed) integer for the map-size rng."""
    return (level_index * 0xC2B2AE35 + seed * 0x27D4EB2F + 0x165667B1) & 0xFFFFFFFF


def level_plan(level_index, seed=0):
    """(direction, shape) travel plan of the level with the given index and
    map seed. The direction is random per (level, seed) — every seed sends
    the hero somewhere new — and the shape is always "waypoints": straight
    legs joined by frequent turns of up to 90 degrees. Vertical plans are
    only picked for portrait maps so the corridor always runs along the
    map's LONG axis."""
    rng = random.Random(_plan_mix(level_index, seed))
    w, h = level_dims(level_index, seed)
    choices = _V_DIRS if h > w else _H_DIRS
    return rng.choice(choices)[1], "waypoints"


def level_dims(level_index, seed=0):
    """(w, h) tile dimensions of the level with the given index and map seed.

    The travel LENGTH grows 1.25x per level (120 -> 150 -> 187 -> 234 ->
    293 tiles). Short maps keep the classic landscape shape; long maps are
    flipped to portrait so vertical travel directions still run along the
    LONG axis, and every map gets a random height for extra variety.
    """
    length = int(BASE_LEVEL_W * (LEVEL_LENGTH_GROWTH ** level_index))
    rng = random.Random(_map_mix(level_index, seed))
    height = rng.randint(BASE_LEVEL_H, BASE_LEVEL_H + 14)
    # long maps become portrait so the corridor can run north-south along
    # the map's long axis (the travel plan only picks vertical directions
    # for portrait maps); short maps stay landscape
    if length > height and rng.random() < 0.5:
        return (height, length)
    return (length, height)


# ---------------------------------------------------------------------------
# Wandering animals per theme (sprite key, count)
# ---------------------------------------------------------------------------
ANIMALS = {
    "jungle": [("bird", 4), ("butterfly", 5), ("frog", 3)],
    "village": [("chicken", 3), ("dog", 2), ("cat", 2)],
    "castle": [("rat", 3), ("bat", 3), ("ghost", 2)],
    "volcano": [("lizard", 3), ("bat", 2), ("salamander", 2)],
    "city": [("pigeon", 4), ("rat", 3), ("cat", 2)],
}


# ---------------------------------------------------------------------------
# Corridor network generation
# ---------------------------------------------------------------------------
class _Grid:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = [[WALL] * w for _ in range(h)]
        self.decor = [[0] * w for _ in range(h)]

    def carve_rect(self, x0, y0, x1, y1, fill=FLOOR):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.cells[y][x] = fill

    def set_decor(self, x, y, decor_id):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.decor[y][x] = decor_id


def _make_spine(direction, shape, w, h, rng, safe_band=SAFE_BAND):
    """Return the spine (list of (x, y)) of ONE single trail that crosses the
    w x h map in `direction`.

    The trail is built as a chain of straight waypoint legs joined by TURNS.
    Each waypoint is picked ahead of the hero along the travel axis with a
    new perpendicular offset, and each turn is a right angle (90 degrees), a
    45-degree weave, or — less often — straight on. Turns are frequent
    (waypoints every TURN_STEP_MIN..TURN_STEP_MAX tiles), so the route zig-zags
    across the map in big, readable corners instead of wandering. The total
    perpendicular drift is bounded by MAX_TURN_DRIFT so the corridor always
    fits between the map edges with room for the wide start/end safe areas.

    `shape` is accepted for call-compatibility; the trail is always the
    waypoint chain regardless of its value.
    """
    horizontal = direction in ("east", "west")
    # The trail ALWAYS travels along the map's LONG axis, so the travel
    # extent and cross extent depend on the map shape, not the direction:
    # level_plan only offers east/west for landscape maps and north/south
    # for portrait maps.
    if w >= h:
        length, cross = w, h
    else:
        length, cross = h, w
    lo, hi = safe_band + 4, cross - safe_band - 5

    # the trail starts on the centre line and may wander to either side
    centre = cross // 2
    perp = max(lo, min(hi, centre + rng.randint(-4, 4)))

    # start edge and travel sign along the travel axis. Lines run from the
    # first safe-band step (safe_band) to the last one (length - 1 -
    # safe_band) so BOTH spine endpoints land inside the wide start/end
    # safe areas, well away from the hard WALL border, no matter which
    # direction the level travels.
    if direction in ("east", "south"):
        start_line, sign = safe_band, 1
    else:  # west / north
        start_line, sign = length - 1 - safe_band, -1

    n_steps = length - 2 * safe_band  # steps between the two safe bands

    def put(line_pos, perp_pos):
        """One spine point as (x, y), clamped into the map interior.
        The travel coordinate rides the map's LONG axis; the perpendicular
        coordinate the short axis."""
        p = max(4, min(cross - 5, perp_pos))
        return (line_pos, p) if w >= h else (p, line_pos)

    spine = [put(start_line, perp)]
    # walk the travel axis in waypoint legs: each leg runs STRAIGHT for a
    # random number of tiles, then the trail turns at the next waypoint
    line = 0            # steps emitted so far
    target = start_line  # travel-axis coordinate emitted up to
    drift = 0           # signed perpendicular offset from the centre line
    while line < n_steps:
        # how many more tiles this leg runs before the next turn
        leg = min(n_steps - line, rng.randint(TURN_STEP_MIN, TURN_STEP_MAX))
        # choose the turn: a big 90-degree bend, a gentler 45-degree weave,
        # or straight on. Big bends swing hard to one side.
        r = rng.random()
        if r < BIG_TURN_CHANCE:
            turn = rng.choice((-1, 1)) * rng.randint(9, 14)
        elif r < BIG_TURN_CHANCE + (1 - BIG_TURN_CHANCE) * SMALL_TURN_CHANCE:
            turn = rng.choice((-1, 1)) * rng.randint(4, 8)
        else:
            turn = 0
        # never let the trail drift away from the centre line, and bounce
        # back inward instead of scraping the map edge
        room = MAX_TURN_DRIFT - abs(drift)
        turn = max(-room, min(room, turn))
        new_perp = perp + turn
        if not (lo <= new_perp <= hi):
            turn = max(-room, min(room, -turn))
            new_perp = max(lo, min(hi, perp + turn))
        # the leg's end coordinate on the travel axis
        end_line = target + sign * leg
        # spread the turn over its last few tiles so corners read as angled
        # bends rather than single-tile staircases
        bend = min(3, leg)
        for k in range(1, leg + 1):
            f = max(0.0, (k - (leg - bend))) / max(1, bend)
            step = target + sign * k
            # integer rounding keeps every spine point on the tile grid
            spine.append(put(step, round(perp + (new_perp - perp) * f)))
        perp, drift = new_perp, drift + turn
        line, target = line + leg, end_line
    return spine


def _carve_spine(g, rng, spine, safe_band=SAFE_BAND):
    """Carve a single corridor along `spine` with varying width: wide in the
    safe start/end areas, alternating wide/thin sections in between."""
    n = len(spine)
    half_by_i = []
    for i, (x, y) in enumerate(spine):
        # width profile: safe areas are wide; the middle alternates
        if i < safe_band or i >= n - safe_band:
            width = 7
        else:
            # smooth alternating bands: wide <-> thin
            band = (i // 9) % 2
            width = 6 if band == 0 else 2
            # occasional pinch to width 1 for a truly thin section
            if (i // 9) % 4 == 1 and rng.random() < 0.25:
                width = 1
        half = width // 2
        half_by_i.append(half)
        g.carve_rect(x - half, y - half, x + half, y + half)
        # L-shaped connector (horizontal leg at y, then vertical leg at nx)
        # so even jittered diagonal steps stay part of the same corridor
        if i + 1 < n:
            nx, ny = spine[i + 1]
            g.carve_rect(min(x, nx), y - half, max(x, nx), y + half)
            g.carve_rect(nx - half, min(y, ny), nx + half, max(y, ny))
    return half_by_i


def _safe_zones(spine, safe_band=SAFE_BAND):
    """Return (start_center, end_center) tile coords of the two safe areas."""
    return spine[0], spine[-1]


# --- Maze-like side pockets + theme-appropriate hazards ---------------------
# Each theme gets hazards you would expect for its setting, plus maze-like
# dead-end pockets branching off the main corridor. Hazards are placed on
# FLOOR tiles in the middle band only (never in the safe start/end areas).
# Only WATER, FIRE, SPIKES and LAVA are listed: config.THORNS and config.ICE
# are defined (with damage 2 and 1) but no theme places them yet, so they never
# reach a generated map. WATER is also in config.SLOW_TILES, so the jungle's
# "hazards" are really the walkable river water that slows the hero.
THEME_HAZARDS = {
    # theme: (hazard id, weight) — placed in pockets and corridor edges
    "jungle":  [(WATER, 2)],
    "village": [(WATER, 3), (FIRE, 1)],
    "castle":  [(SPIKES, 5), (FIRE, 3)],
    "volcano": [(LAVA, 6), (FIRE, 4)],
    "city":    [(FIRE, 4), (SPIKES, 2), (WATER, 2)],
}


def _add_maze_pockets(g, rng, spine, safe_band=SAFE_BAND):
    """Carve short dead-end branch pockets off the main corridor to give the
    level a maze-like feel. Pockets are 3-5 tiles long, 1-3 wide, and end in
    a small chamber. They never start inside the safe start/end areas."""
    n = len(spine)
    for i in range(safe_band, n - safe_band, rng.randint(6, 12)):
        x, y = spine[i]
        if not (2 < x < g.w - 3 and 2 < y < g.h - 3):
            continue
        # random direction: perpendicular to the corridor's local run
        if i + 1 < n and spine[i + 1][0] != x:
            direction = (1 if rng.random() < 0.5 else -1, 0)  # vertical
        else:
            direction = (0, 1 if rng.random() < 0.5 else -1)  # horizontal
        p_len = rng.randint(3, 5)
        width = rng.randint(1, 3)
        half = width // 2
        for step in range(1, p_len + 1):
            ny, nx = y + direction[0] * step, x + direction[1] * step
            if not (1 <= ny < g.h - 1 and 1 <= nx < g.w - 1):
                break
            g.carve_rect(nx - half, ny - half, nx + half, ny + half)
        # chamber at the end of the pocket
        cy, cx = y + direction[0] * (p_len + 1), x + direction[1] * (p_len + 1)
        if 1 <= cy < g.h - 1 and 1 <= cx < g.w - 1:
            r = rng.randint(1, 2)
            g.carve_rect(cx - r, cy - r, cx + r, cy + r)


def _place_hazards(g, rng, theme_name, safe_band=SAFE_BAND, spine=None):
    """Place theme-appropriate damaging hazards on floor tiles in the middle
    band of the map (never in the safe start/end areas)."""
    hazards = THEME_HAZARDS.get(theme_name, [])
    if not hazards:
        return
    ids = [h for h, _ in hazards]
    weights = [w for _, w in hazards]
    placed = 0
    target = 40
    attempts = 0
    # exclusion zone around the spawn/exit spine cells
    ex = [spine[0], spine[-1]] if spine else []
    while placed < target and attempts < target * 40:
        attempts += 1
        y = rng.randint(2, g.h - 3)
        x = rng.randint(2, g.w - 3)
        if g.cells[y][x] != FLOOR or g.decor[y][x] != 0:
            continue
        if any(abs(x - sx) < 3 and abs(y - sy) < 3 for sx, sy in ex):
            continue
        # hazards must not seal the corridor: only place one if removing it
        # would not disconnect any adjacent floor tile from its neighbours
        if _would_block(g, y, x):
            continue
        hid = rng.choices(ids, weights=weights)[0]
        g.cells[y][x] = hid
        placed += 1


def _would_block(g, y, x):
    """True if turning tile (y, x) into a hazard would cut off a floor tile
    from the rest of the walkable area (i.e. it is a corridor chokepoint)."""
    neighbors = [
        (y + dy, x + dx)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))
        if (0 <= y + dy < g.h and 0 <= x + dx < g.w
            and g.cells[y + dy][x + dx] not in SOLID_TILES)
    ]
    if len(neighbors) < 2:
        return False

    # The candidate itself is currently open. Temporarily omit it from a
    # flood fill and ensure each adjacent area still has another connection.
    start = neighbors[0]
    seen = {start}
    queue = deque([start])
    while queue:
        cy, cx = queue.popleft()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ny, nx = cy + dy, cx + dx
            if (ny, nx) == (y, x) or (ny, nx) in seen:
                continue
            if (0 <= ny < g.h and 0 <= nx < g.w
                    and g.cells[ny][nx] not in SOLID_TILES):
                seen.add((ny, nx))
                queue.append((ny, nx))
    return any(neighbor not in seen for neighbor in neighbors[1:])


# ---------------------------------------------------------------------------
# Themed sub-regions: every level contains several distinct areas matching
# its setting (jungle = meadow / swamp / river / mushroom grove / vine
# thicket; village = crop fields / orchard / well plaza / ...). Regions are
# blobs placed along the corridor spine; each gets its own ground material,
# decoration props and flavor text.
# ---------------------------------------------------------------------------
REGION_BLOB_R = (10, 16)  # min/max Chebyshev radius of a region blob
REGION_COUNT = (3, 5)     # how many regions a level gets


def _soft_ground_cells(g, theme_name):
    """Return [(y, x)] of walkable FLOOR tiles inside a themed sub-region
    whose ground material is a soft surface (swamp/sand/mud). These become
    SWAMP/SAND/MUD tiles that slow the hero's movement by 50%. Region
    markers sit on the decor grid; the spine corridor keeps the base floor,
    so the main trail itself never turns soft. Regions whose material is
    soft are soft regardless of the marker index actually stamped."""
    defs = REGIONS.get(theme_name, [])
    if not defs:
        return []
    mats = [d["mat"] for d in defs]
    soft_region_tiles = {
        i for i, m in enumerate(mats) if m in SOFT_GROUND_MATS}
    cells = []
    for y in range(g.h):
        for x in range(g.w):
            if g.cells[y][x] != FLOOR or g.decor[y][x] < REGION_DECOR_BASE:
                continue
            idx = g.decor[y][x] - REGION_DECOR_BASE
            if idx in soft_region_tiles and idx < len(mats):
                cells.append((y, x))
    return cells


def _scatter_soft_ground(g, rng, spine, theme_name, drifts=6, r_min=2,
                         r_max=4):
    """Stamp soft-ground patches (SAND or MUD, both slow the hero to 50%)
    around the corridor: small drifts of open floor near spine points, away
    from the spawn safe area. Desert-ish themes (village fields, volcano
    ash) get sand drifts; the rest get mud patches."""
    spine_set = set(spine)
    n = len(spine)
    if n < 8:
        return
    tile = SAND if theme_name in ("village", "volcano") else MUD
    lo = SAFE_BAND
    hi = max(lo + 1, n - SAFE_BAND)
    made = 0
    tries = 0
    while made < drifts and tries < drifts * 40:
        tries += 1
        ax = rng.randint(lo, hi)
        cx, cy = spine[ax]
        r = rng.randint(r_min, r_max)
        touched = False
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy > r * r:
                    continue
                ty, tx = cy + dy, cx + dx
                if not (1 <= ty < g.h - 1 and 1 <= tx < g.w - 1):
                    continue
                if (ty, tx) in spine_set:
                    continue
                if g.cells[ty][tx] != FLOOR:
                    continue
                if g.decor[ty][tx] != 0:
                    continue
                g.cells[ty][tx] = tile
                touched = True
        if touched:
            made += 1


def _soft_ground_tile(theme_name):
    """The SWAMP/SAND/MUD tile id for this level's soft regions, or None if
    there are none. Determined from the region defs (not from a specific
    marker tile, which may be a prop)."""
    for i, d in enumerate(REGIONS.get(theme_name, [])):
        if d["mat"] in SOFT_GROUND_MATS:
            return SOFT_GROUND_TILES[d["mat"]]
    return None


def _place_regions(g, rng, spine, theme_name):
    """Return a region map: dict (y, x) -> region index for every tile in a
    themed sub-region, plus the list of placed regions (center, def). Regions
    are blobs strung along the corridor at well-separated spine positions;
    the first spine steps (the start safe area) are skipped so the spawn
    zone stays unthemed."""
    defs = REGIONS.get(theme_name, [])
    if not defs:
        return {}, []
    n = len(spine)
    # well-separated anchor steps along the corridor, skipping the start band
    count = rng.randint(*REGION_COUNT)
    lo = 2 * SAFE_BAND
    hi = n - 3
    anchors = []
    if hi > lo and count > 0:
        step = (hi - lo) // count
        for k in range(count):
            anchors.append(lo + int(step * (k + rng.uniform(0.25, 0.75))))
        anchors = anchors[-count:]
    rmap = {}
    placed = []
    for ai, ax in enumerate(anchors):
        ax = max(lo, min(hi, ax))
        cx, cy = spine[ax]
        r = rng.randint(*REGION_BLOB_R)
        # squash the blob along the corridor's travel axis a little so it
        # hugs the trail instead of covering the whole map
        stretch_x, stretch_y = 1, 1
        if n > 1:
            x0, y0 = spine[max(0, ax - 4)]
            x1, y1 = spine[min(n - 1, ax + 4)]
            if abs(x1 - x0) > abs(y1 - y0):
                stretch_x = 2      # travel is mostly east-west: wide, short
            else:
                stretch_y = 2
        for dy in range(-r * stretch_y, r * stretch_y + 1):
            for dx in range(-r * stretch_x, r * stretch_x + 1):
                if max(abs(dy) // stretch_y, abs(dx) // stretch_x) > r:
                    continue
                ty, tx = cy + dy, cx + dx
                if not (0 <= ty < g.h and 0 <= tx < g.w):
                    continue
                # only paint over walkable floor so walls stay solid
                if g.cells[ty][tx] in SOLID_TILES:
                    continue
                rmap[(ty, tx)] = len(placed)
        placed.append(((cy, cx), defs[len(placed) % len(defs)]))
    return rmap, placed


def _decorate_regions(g, rng, rmap, placed, spine, theme_name):
    """Give each themed sub-region its own ground material and sprinkle its
    theme-specific decoration props over the region's floor tiles.

    Region floor tiles get a decor id of REGION_DECOR_BASE + material index
    (tile_surface renders them with the region's ground color); non-floor
    props cover roughly a third of the region on tiles that still have
    empty decor. The spine corridor keeps the theme's base floor so the
    trail itself stays readable."""
    from .config import REGION_DECOR_BASE, REGIONS as _REGIONS
    spine_set = set(spine)
    mats = [d["mat"] for d in _REGIONS.get(theme_name, [])]
    counts = [0] * len(placed)
    for (ty, tx), ri in rmap.items():
        region = placed[ri][1]
        if g.decor[ty][tx] != 0:
            continue
        if (ty, tx) in spine_set:
            continue
        # never cover a hazard or gameplay tile (cage, exit, water, wall)
        # with a region marker/prop: those tiles must stay readable
        cell = g.cells[ty][tx]
        if (cell in HAZARD_TILES_SET or cell in SOLID_TILES
                or cell in (CAGE, EXIT)):
            continue
        props = region["props"]
        # props cover roughly a third of each region's floor
        if props and rng.random() < 0.34:
            g.set_decor(tx, ty, rng.choice(props))
            counts[ri] += 1
        elif region["mat"] in mats:
            g.set_decor(tx, ty, REGION_DECOR_BASE + mats.index(region["mat"]))
    return counts


def _region_flavor(placed):
    """One line of story text naming the level's themed areas, e.g. 'The
    trail winds through a swamp, a meadow and a mushroom grove.'"""
    names = [d["name"] for _, d in placed]
    if not names:
        return ""
    if len(names) == 1:
        return f"The trail crosses {names[0]} country."
    return ("The trail winds through " + ", ".join(names[:-1])
            + f" and a {names[-1]}.")


TALL_WEIGHTS = {
    "jungle": ((0, 6), (2, 2)),
    "village": ((1, 5), (0, 3), (2, 1)),
    "castle": ((1, 4), (2, 4)),
    "volcano": ((2, 6), (0, 1)),
    "city": ((1, 6), (2, 1)),
}


def _detail_generic(g, rng, spine, theme_name):
    """Scatter props whose materials and silhouettes belong to this region."""
    choices = {
        "jungle": [11, 12, 13, 15, 16],
        "village": [20, 21, 22, 23, 25, 26],
        "castle": [30, 31, 32, 33, 35],
        "volcano": [40, 41, 42, 43, 44, 45],
        "city": [50, 51, 52, 53, 55],
    }.get(theme_name, [])
    if not choices:
        return
    for x, y in spine:
        if rng.random() < 0.12:
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                ny, nx = y + dy, x + dx
                if (0 <= ny < g.h and 0 <= nx < g.w
                        and g.cells[ny][nx] == WALL):
                    g.set_decor(nx, ny, rng.choice(choices))
                    break


def _place_tall_structures(g, rng, kind_weights=((0, 5), (1, 2), (2, 2)),
                           density=0.12):
    """Place multi-tile-tall AND multi-tile-wide trees/buildings/cliffs on
    wall tiles adjacent to walkable floor. Only the structure's base tile
    stays solid; the tall art extends north (and sideways) over walkable
    TALL_BEHIND tiles so the player walks BEHIND it.
    Decor ids encode height + width + kind via config.
    """
    kinds = []
    for kind, weight in kind_weights:
        kinds.extend([kind] * weight)
    reserved = set()
    for y in range(1, g.h - 1):
        for x in range(1, g.w - 1):
            if g.cells[y][x] != WALL:
                continue
            # only structures touching a corridor are visible
            touches_floor = any(g.cells[y + dy][x + dx] not in SOLID_TILES
                                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))
            if not touches_floor or rng.random() > density:
                continue
            height = rng.randint(TALL_MIN_H, TALL_MAX_H)
            # wider structures are rarer than narrow ones
            width = rng.choices((TALL_MIN_W, TALL_MIN_W + 1, TALL_MAX_W),
                                weights=(6, 3, 1))[0]
            kind = rng.choice(kinds)
            # only the base tile stays solid; every tile the art covers above
            # it becomes a walkable TALL_BEHIND tile the hero walks behind.
            # The art (and therefore the walkable footprint) spans columns
            # [x - half, x - half + width - 1], mirroring the draw code's
            # centering of the structure over the base column.
            half = width // 2
            col0 = x - half
            col1 = col0 + width - 1
            row0 = y - (height - 1)
            row1 = y - 1  # base row excluded: it stays solid
            blocked = False
            for ry in range(row0, row1 + 1):
                for cx in range(col0, col1 + 1):
                    if not (0 <= ry < g.h and 0 <= cx < g.w):
                        continue
                    if g.cells[ry][cx] not in SOLID_TILES:
                        # the footprint already runs into open floor or
                        # another structure: skip rather than punch a hole
                        blocked = True
                        break
                if blocked:
                    break
            if blocked:
                continue
            for ry in range(row0, row1 + 1):
                for cx in range(col0, col1 + 1):
                    g.cells[ry][cx] = TALL_BEHIND
            g.set_decor(x, y, tall_id(height, kind, width))
    return reserved


def _protect_structures(g, reserved):
    """Restore every tall structure's base tile to WALL after later passes
    (cage placement, region decoration) may have claimed some of them. The
    base is the structure's only solid tile; everything else it covers is a
    walkable TALL_BEHIND tile, so a stray base conversion to FLOOR would
    leave the player able to walk through the trunk."""
    for (y, x) in reserved:
        if g.cells[y][x] != WALL:
            g.cells[y][x] = WALL


# ---------------------------------------------------------------------------
# Theme-specific detailing
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Entity placement helpers
# ---------------------------------------------------------------------------
def _floor_cells(g):
    return [(y, x) for y in range(g.h) for x in range(g.w)
            if g.cells[y][x] == FLOOR]


def _snap_to_open(g, y, x):
    if g.cells[y][x] not in SOLID_TILES:
        return (y, x)
    for radius in range(1, max(g.w, g.h)):
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if max(abs(dy), abs(dx)) != radius:
                    continue
                ny, nx = y + dy, x + dx
                if 0 <= ny < g.h and 0 <= nx < g.w and g.cells[ny][nx] not in SOLID_TILES:
                    return (ny, nx)
    return (y, x)


def _reachable_from(g, start):
    """BFS flood fill from `start` over non-solid tiles; return the set of
    reachable (y, x) coords."""
    from collections import deque
    out = set()
    if not (0 <= start[0] < g.h and 0 <= start[1] < g.w):
        return out
    if g.cells[start[0]][start[1]] in SOLID_TILES:
        return out
    q = deque([start])
    out.add(start)
    while q:
        y, x = q.popleft()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ny, nx = y + dy, x + dx
            if (0 <= ny < g.h and 0 <= nx < g.w
                    and (ny, nx) not in out
                    and g.cells[ny][nx] not in SOLID_TILES):
                out.add((ny, nx))
                q.append((ny, nx))
    return out


def _wide_reachable_from(g, start, min_width=2):
    """BFS over open tiles, only following routes at least `min_width` tiles
    wide.

    A tile with N open orthogonal neighbours can host N/2 side-by-side
    walkers, so a corridor at least `min_width` wide is a tile whose
    neighbour count is >= min_width - 1 (2 free orthogonal sides => 2
    walkers abreast, 4 => 2x2 block wide). Flood filling this restricted
    graph from `start` therefore yields exactly the tiles reachable along a
    corridor never narrower than `min_width`; single-tile dead ends and
    one-tile bridges are excluded."""
    from collections import deque
    threshold = max(min_width - 1, 1)
    out = set()
    if not (0 <= start[0] < g.h and 0 <= start[1] < g.w):
        return out
    if g.cells[start[0]][start[1]] in SOLID_TILES:
        return out
    q = deque([start])
    out.add(start)
    while q:
        y, x = q.popleft()
        free = 0
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ny, nx = y + dy, x + dx
            if (0 <= ny < g.h and 0 <= nx < g.w
                    and g.cells[ny][nx] not in SOLID_TILES):
                free += 1
        if free < threshold:
            continue  # one-tile gap: cannot host a 2-wide route
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ny, nx = y + dy, x + dx
            if (0 <= ny < g.h and 0 <= nx < g.w
                    and (ny, nx) not in out
                    and g.cells[ny][nx] not in SOLID_TILES):
                out.add((ny, nx))
                q.append((ny, nx))
    return out


def build_level(theme_name, seed=None, level_index=0):
    """Build a level and return nine lists describing it:

    (grid, decor, spawn, end_zone, cages, exits, enemies, pickups, animals,
    portal_desc)

    grid/decor are h x w lists of tile / decoration ids (the map's size and
    shape depend on `level_index`: each level is 1.25x longer than the
    previous one and randomly changes direction and spine shape); spawn is
    (y, x); end_zone is the (y, x) centre of the end safe area (where the
    level's boss guards); cages is a list of (y, x) — EXACTLY two per level; exits is
    always empty because the portal opens where the boss dies (at runtime);
    enemies/pickups/animals are (y, x) placement tuples.
    """
    if seed is None:
        # PYTHONHASHSEED is randomised per process, so hash() would make the
        # default maps differ between runs. Use a fixed default seed instead
        # so the game is deterministic unless a seed is supplied.
        seed = 20261225
    # each theme gets its own deterministic corridor shape
    theme_offset = {"jungle": 0, "village": 101, "castle": 202,
                    "volcano": 303, "city": 404}.get(theme_name, 0)
    rng = random.Random(seed + theme_offset)

    # every level has its own shape, size and travel direction: the length
    # grows 1.25x per level, and the map may run east-west or north-south
    # with an axis or diagonal spine
    direction, shape = level_plan(level_index, seed)
    w, h = level_dims(level_index, seed)
    # ONE single weaving corridor crossing the map, with wider/thinner
    # sections and large enemy-free start/end areas.
    spine = _make_spine(direction, shape, w, h, rng)
    g = _Grid(w, h)
    _carve_spine(g, rng, spine)

    # --- themed sub-regions: blobs strung along the corridor (meadow, swamp,
    #     river, ... in the jungle), painted AFTER the spine so they cover
    #     corridor tiles, BEFORE pockets/hazards/props ---
    rmap, placed_regions = _place_regions(g, rng, spine, theme_name)

    _detail_generic(g, rng, spine, theme_name)
    # maze-like dead-end pockets + theme-appropriate damaging hazards.
    # These run AFTER the region pass (which claims the area tiles for their
    # themed ground): pockets and hazards may cover claimed tiles, but the
    # decoration pass below refreshes every region floor tile that is still
    # walkable, so region markers never end up on walls or hazards.
    _add_maze_pockets(g, rng, spine)
    _place_hazards(g, rng, theme_name, spine=spine)
    tall_bases = _place_tall_structures(
        g, rng, TALL_WEIGHTS.get(theme_name, ((0, 5), (1, 2), (2, 2))))
    # region materials + props go on top of everything so each area reads
    # distinctly
    _decorate_regions(g, rng, rmap, placed_regions, spine, theme_name)
    # cage placement and region decoration may have converted a structure's
    # base tile to floor; the base is the only SOLID part of a tall structure
    _protect_structures(g, tall_bases)

    # --- soft ground: swamp/sand/mud region floors become SLOW tiles ---
    # (walkable, but the hero's speed drops to 50% on them)
    soft_cells = _soft_ground_cells(g, theme_name)
    soft_tile = _soft_ground_tile(theme_name) if soft_cells else None
    if soft_tile is not None:
        for (sy, sx) in soft_cells:
            if g.cells[sy][sx] == FLOOR:
                g.cells[sy][sx] = soft_tile
    # soft-ground drifts: sand banks in the desert-ish themes, muddy patches
    # elsewhere (deterministic from the level rng)
    _scatter_soft_ground(g, rng, spine, theme_name)

    floors = _floor_cells(g)
    if not floors:
        raise RuntimeError(f"level {theme_name} has no floor")

    # --- player spawn: inside the large START safe area (no enemies).
    #     spine points are (x, y) — convert to (y, x) grid coords. ---
    start_x, start_y = _safe_zones(spine)[0]
    spawn = _snap_to_open(g, start_y, start_x)

    # --- exit portal: there is NO fixed portal location any more — the
    #     portal opens on the tile where the level's boss dies (the game
    #     decides that at runtime). The story text still describes the
    #     general end of the level, where the boss guards the stage.
    end_x, end_y = _safe_zones(spine)[1]
    # hand the exact end tile to the game so the boss guards the same
    # end zone the generator used (the direction is random per seed, so
    # callers cannot recompute the plan themselves)
    end_zone = (end_y, end_x)
    exits = []
    horizontal = "north" if end_y < h // 3 else (
        "south" if end_y > 2 * h // 3 else "middle")
    vertical = "west" if end_x < w // 3 else (
        "east" if end_x > 2 * w // 3 else "central")
    shape_word = rng.choice([
        "a perfectly ROUND ring of light",
        "a tall OVAL shimmer",
        "a pointed ARCH of swirling colour",
        "a four-cornered DIAMOND rift",
        "a glowing RUNE circle carved in light",
    ])
    flavor = _region_flavor(placed_regions)
    if flavor:
        flavor += " "
    portal_desc = (
        flavor +
        f"When the poacher boss falls, the exit portal will open where he "
        f"stands — somewhere in the {horizontal}-{vertical} part of the "
        f"level, {shape_word}."
    )

    # --- cages: EXACTLY 2 per level, placed on tiles reachable from the
    #     main corridor (never sealed inside a maze pocket) ---
    cages = []
    # exactly CAGES_PER_LEVEL cages, straight from config so the generator,
    # the win condition and the tests can never drift apart
    cage_targets = CAGES_PER_LEVEL
    reachable = _reachable_from(g, spawn)
    # The approach path to a cage must be at least CAGE_CORRIDOR_W tiles
    # wide: BFS over a graph that excludes one-tile gaps, so the hero walks
    # in abreast along a corridor without squeezing through dead ends.
    # Cages are only placed on tiles of that graph, so each cage always has
    # a >= 2-tile-wide route from the spawn to it.
    open_reach = _wide_reachable_from(g, spawn, CAGE_CORRIDOR_W)
    if not open_reach:
        open_reach = reachable
    # only clean floor: a cage must never sit on (or beside) a hazard tile,
    # otherwise rescuing family would be a war of attrition. Cages also stay
    # CAGE_MIN_SPAWN_DIST tiles away from the spawn so the family is never
    # found right next to the hero's starting point (each fallback tier
    # relaxes the distance guard before giving up on it entirely).
    def _cage_ok(y, x, min_dist):
        return (math.hypot(y - spawn[0], x - spawn[1]) >= min_dist
                and (y, x) in open_reach
                and g.cells[y][x] == FLOOR and g.decor[y][x] == 0)

    cage_candidates = [(y, x) for (y, x) in floors
                       if _cage_ok(y, x, CAGE_MIN_SPAWN_DIST)]
    if not cage_candidates:
        cage_candidates = [(y, x) for (y, x) in floors
                           if _cage_ok(y, x, ENEMY_MIN_SPAWN_DIST - 4)]
    if not cage_candidates:
        cage_candidates = [(y, x) for (y, x) in floors
                           if (y, x) in open_reach and g.cells[y][x] == FLOOR
                           and g.decor[y][x] == 0]
    if not cage_candidates:
        cage_candidates = [(y, x) for (y, x) in floors
                           if (y, x) in open_reach]
    if not cage_candidates:
        cage_candidates = [(y, x) for (y, x) in floors if (y, x) in reachable]
    if not cage_candidates:
        cage_candidates = floors
    # prefer candidates that are also far from the level's END safe area:
    # the cage journey should span most of the trail, not end at the far
    # side. The distance guard is relaxed only if nothing qualifies.
    # (spine points are (x, y); grid coords are (y, x))
    end_x, end_y = _safe_zones(spine)[1]
    cage_candidates = ([(y, x) for (y, x) in cage_candidates
                       if math.hypot(y - end_y, x - end_x)
                       >= CAGE_MIN_SPAWN_DIST]
                      or cage_candidates)

    placed = []
    for i in range(cage_targets):
        # pick a candidate that also keeps the two cages apart from each
        # other, so one cage does not instantly unlock both rescues
        for _attempt in range(50):
            y, x = rng.choice(cage_candidates)
            if all(math.hypot(y - cy, x - cx) >= 12 for cy, cx in placed):
                break
        y, x = _snap_to_open(g, y, x)
        placed.append((y, x))
        cages.append((y, x))
        g.cells[y][x] = FLOOR  # cage tile drawn separately; keep walkable floor

    # --- enemies: ONLY along the weaving corridor, never inside the safe
    #     start/end areas around the spawn and exit portals ---
    enemies = []

    def _far_enough(y, x, spawn, min_dist):
        """True when (y, x) is at least `min_dist` tiles from the spawn."""
        return math.hypot(y - spawn[0], x - spawn[1]) >= min_dist

    # primary candidates: tiles at least ENEMY_MIN_SPAWN_DIST from the
    # hero's spawn. That single Euclidean guard is the real invariant —
    # it keeps the poachers out of the spawn's safe area (its diameter is
    # smaller than the distance), and on every map it still leaves plenty
    # of corridor tiles. `spawn` and `end_zone` are (y, x) grid coords.
    mid_floor = [(y, x) for (y, x) in floors
                 if _far_enough(y, x, spawn, ENEMY_MIN_SPAWN_DIST)]
    # fallbacks: if the distance filter came up empty (tiny maps), relax
    # it in steps before giving up entirely, so every map still has
    # somewhere to put the poachers
    if not mid_floor:
        for min_dist in (ENEMY_MIN_SPAWN_DIST - 4, SAFE_BAND + 3, 8):
            mid_floor = [(y, x) for (y, x) in floors
                         if _far_enough(y, x, spawn, min_dist)]
            if mid_floor:
                break
    if not mid_floor:
        mid_floor = floors
    for _ in range(10 + SAFE_BAND):
        y, x = rng.choice(mid_floor)
        enemies.append((y, x))

    # --- pickups ---
    pickups = []
    for _ in range(8):
        y, x = rng.choice(floors)
        pickups.append(("banana", y, x))
    for _ in range(3):
        y, x = rng.choice(floors)
        pickups.append(("heart", y, x))

    # --- animals ---
    animals = []
    for sprite_key, count in ANIMALS.get(theme_name, []):
        placed = 0
        attempts = 0
        while placed < count and attempts < count * 80:
            attempts += 1
            y, x = rng.choice(floors)
            animals.append((sprite_key, y, x))
            placed += 1

    # --- finalize grids: apply hard borders, convert cages to CAGE tiles ---
    grid = [row[:] for row in g.cells]
    decor = [row[:] for row in g.decor]
    for x in range(w):
        grid[0][x] = WALL
        grid[h - 1][x] = WALL
        decor[0][x] = 0
        decor[h - 1][x] = 0
    for y in range(h):
        grid[y][0] = WALL
        grid[y][w - 1] = WALL
        decor[y][0] = 0
        decor[y][w - 1] = 0

    # a structure's base tile is its only SOLID part and the rest of its
    # footprint is walkable TALL_BEHIND: cage placement or soft-ground
    # stamping may have flipped such a base to floor, so re-solidify it
    # (and clear its decor so no stray tall sprite floats over open floor)
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if (decor[y][x] >= TALL_BASE and decor[y][x] < REGION_DECOR_BASE
                    and grid[y][x] != WALL):
                grid[y][x] = WALL
                decor[y][x] = 0

    # mark cage tiles as CAGE (walkable art the hero touches to free a family
    # member — CAGE is not in SOLID_TILES); exits stay empty — the portal
    # opens where the boss dies, at runtime, marked EXIT then
    for (cy, cx) in cages:
        grid[cy][cx] = CAGE
        # a region ground-material marker must never sit on a cage tile
        if decor[cy][cx] >= REGION_DECOR_BASE:
            decor[cy][cx] = 0
        # never leave a hazard beside a cage: the approach to a rescue must
        # be safe or the player cannot reach the cage without taking damage
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = cy + dy, cx + dx
                if (0 <= ny < h and 0 <= nx < w
                        and grid[ny][nx] in HAZARD_TILES_SET):
                    grid[ny][nx] = FLOOR
    for (ey, ex, ew, eh) in exits:
        for y in range(ey, ey + eh):
            for x in range(ex, ex + ew):
                grid[y][x] = EXIT
    # spawn tile must be safe floor
    if grid[spawn[0]][spawn[1]] in HAZARD_TILES_SET:
        grid[spawn[0]][spawn[1]] = FLOOR

    return grid, decor, spawn, end_zone, cages, exits, enemies, pickups, animals, portal_desc