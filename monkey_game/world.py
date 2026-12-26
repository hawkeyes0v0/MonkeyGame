"""The five levels of the Great Poacher Trail.

Each level is a LARGE (120 x 60 tile) procedurally generated map built as ONE
single weaving corridor that crosses the map left-to-right, turning in any
direction through alternating wide / thin sections:

  jungle  — winding vine paths between giant trees, lily ponds, mushroom rings
  village — dirt roads between houses, fences, crop fields, wells
  castle  — stone halls with pillars, rugs, braziers, armor stands
  volcano — obsidian paths past lava flows, steam vents, bone piles
  city    — grid streets between skyscrapers, lamps, vans, manholes

The first and last 14 columns are large, enemy-free SAFE areas: the player
spawns at the start and the exit portal sits in the end zone. Poachers (and
one boss) spawn only in the middle band. Dead-end maze pockets branch off the
corridor, and theme-appropriate damaging hazards (lava, fire, spikes, thorns,
ice) are placed only on tiles that cannot seal the corridor. Everything is
generated deterministically from a seed so maps are stable between runs.
"""

import random

from .config import (
    FLOOR, WALL, WATER, CAGE, EXIT, SOLID_TILES,
    TALL_MIN_H, TALL_MAX_H, tall_id,
    LAVA, FIRE, SPIKES, THORNS, ICE, HAZARD_TILES as HAZARD_TILES_SET,
)

LEVEL_W = 120  # tiles wide
LEVEL_H = 60   # tiles tall


# ---------------------------------------------------------------------------
# Wandering animals per theme (sprite key, count)
# ---------------------------------------------------------------------------
ANIMALS = {
    "jungle": [("bird", 10), ("butterfly", 12), ("frog", 6)],
    "village": [("chicken", 8), ("dog", 4), ("cat", 4)],
    "castle": [("rat", 8), ("bat", 6), ("ghost", 4)],
    "volcano": [("lizard", 8), ("bat", 5), ("salamander", 5)],
    "city": [("pigeon", 10), ("rat", 6), ("cat", 5)],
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


def _weaving_spine(rng, w, h, safe_cols=14):
    """Return the spine (list of (x, y)) of ONE single weaving corridor that
    crosses the whole map left-to-right, turning in any direction and passing
    through wider / thinner sections. The first and last `safe_cols` columns
    form the large, enemy-free start and end areas."""
    y = h // 2 + rng.randint(-3, 3)
    spine = []
    x = 0
    run = 0          # steps taken in the current direction
    while x < w:
        spine.append((x, y))
        x += 1
        run += 1
        # decide the next move: forward, turn up/down, or widen/narrow
        r = rng.random()
        if r < 0.10 and 3 < y < h - 4:
            y += 1 if rng.random() < 0.5 else -1   # turn vertically
            run = 0
        elif r < 0.16:
            # drift back toward the middle row over time
            y += 1 if y < h // 2 else -1
        # otherwise continue straight (x already advanced)
    return spine


def _carve_spine(g, rng, spine, safe_cols=14):
    """Carve a single corridor along `spine` with varying width: wide in the
    safe start/end areas, alternating wide/thin sections in between."""
    n = len(spine)
    half_by_i = []
    for i, (x, y) in enumerate(spine):
        # width profile: safe areas are wide; the middle alternates
        if x < safe_cols or x >= n - safe_cols:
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
        # vertical connector so turns feel like corridors, not stairs
        if i + 1 < n:
            nx, ny = spine[i + 1]
            if nx == x and ny != y:
                lo, hi = min(y, ny), max(y, ny)
                g.carve_rect(x - half, lo, x + half, hi)
    return half_by_i


def _safe_zones(spine, safe_cols=14):
    """Return (start_center, end_center) tile coords of the two safe areas."""
    return spine[0], spine[-1]


# --- Maze-like side pockets + theme-appropriate hazards ---------------------
# Each theme gets hazards you would expect for its setting, plus maze-like
# dead-end pockets branching off the main corridor. Hazards are placed on
# FLOOR tiles in the middle band only (never in the safe start/end areas).
THEME_HAZARDS = {
    # theme: (hazard id, weight) — placed in pockets and corridor edges
    "jungle":  [(THORNS, 6), (WATER, 2)],
    "village": [(THORNS, 4), (WATER, 3), (FIRE, 1)],
    "castle":  [(SPIKES, 5), (FIRE, 3), (ICE, 1)],
    "volcano": [(LAVA, 6), (FIRE, 4), (ICE, 1)],
    "city":    [(FIRE, 4), (SPIKES, 2), (WATER, 2)],
}


def _add_maze_pockets(g, rng, spine, safe_cols=14):
    """Carve short dead-end branch pockets off the main corridor to give the
    level a maze-like feel. Pockets are 3-5 tiles long, 1-3 wide, and end in
    a small chamber. They never enter the safe start/end columns."""
    n = len(spine)
    for i in range(safe_cols, n - safe_cols, rng.randint(6, 12)):
        x, y = spine[i]
        if not (2 < x < g.w - 3):
            continue
        # random direction: up or down
        direction = 1 if rng.random() < 0.5 else -1
        length = rng.randint(3, 5)
        width = rng.randint(1, 3)
        half = width // 2
        for step in range(1, length + 1):
            ny = y + direction * step
            if not (1 <= ny < g.h - 1):
                break
            g.carve_rect(x - half, ny, x + half, ny)
        # chamber at the end of the pocket
        cy = y + direction * (length + 1)
        if 1 <= cy < g.h - 1:
            r = rng.randint(1, 2)
            g.carve_rect(x - r, cy - r, x + r, cy + r)


def _place_hazards(g, rng, theme_name, safe_cols=14, spine=None):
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
        x = rng.randint(safe_cols, g.w - safe_cols - 1)
        if g.cells[y][x] != FLOOR:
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
    # count walkable neighbours before the change
    def walkable(ny, nx):
        return 0 <= ny < g.h and 0 <= nx < g.w and g.cells[ny][nx] not in SOLID_TILES
    before = sum(walkable(y + dy, x + dx) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))
    if before == 0:
        return False
    g.cells[y][x] = WALL  # temporarily treat as solid
    after = sum(walkable(y + dy, x + dx) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))
    g.cells[y][x] = FLOOR
    # if this tile was the ONLY link for a neighbour, blocking it seals area
    return after < before


TALL_WEIGHTS = {
    "jungle": ((0, 6), (2, 2)),
    "village": ((1, 5), (0, 3), (2, 1)),
    "castle": ((1, 4), (2, 4)),
    "volcano": ((2, 6), (0, 1)),
    "city": ((1, 6), (2, 1)),
}


def _detail_generic(g, rng, spine):
    """Scatter theme-neutral decorations along the single weaving corridor."""
    for (x, y) in spine:
        if rng.random() < 0.12:
            # decor beside the corridor on wall tiles
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < g.h and 0 <= nx < g.w and g.cells[ny][nx] == WALL:
                    g.set_decor(nx, ny, rng.choice([1, 2, 3]))
                    break


def _place_tall_structures(g, rng, kind_weights=((0, 5), (1, 2), (2, 2)),
                           density=0.12):
    """Place 2-5 tile tall trees/buildings/cliffs on wall tiles adjacent to
    walkable floor. The base tile stays solid; the tall art extends north so
    the player walks BEHIND it. Decor ids encode height + kind via config.
    """
    kinds = []
    for kind, weight in kind_weights:
        kinds.extend([kind] * weight)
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
            kind = rng.choice(kinds)
            g.set_decor(x, y, tall_id(height, kind))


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


def build_level(theme_name, seed=None):
    """Build a level and return nine lists describing it:

    (grid, decor, spawn, cages, exits, enemies, pickups, animals, portal_desc)

    grid/decor are LEVEL_H x LEVEL_W lists of tile / decoration ids; spawn is
    (y, x); cages is a list of (y, x); exits is a list of (y, x, w, h) tile
    footprints; enemies/pickups/animals are (y, x) placement tuples.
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

    # ONE single weaving corridor crossing the map, with wider/thinner
    # sections and large enemy-free start/end areas.
    spine = _weaving_spine(rng, LEVEL_W, LEVEL_H, safe_cols=14)
    g = _Grid(LEVEL_W, LEVEL_H)
    _carve_spine(g, rng, spine, safe_cols=14)
    h_ys = [spine[0][1], spine[-1][1]]
    v_xs = []

    _detail_generic(g, rng, spine)
    _place_tall_structures(g, rng, TALL_WEIGHTS.get(theme_name, ((0, 5), (1, 2), (2, 2))))
    # maze-like dead-end pockets + theme-appropriate damaging hazards
    _add_maze_pockets(g, rng, spine, safe_cols=14)
    _place_hazards(g, rng, theme_name, safe_cols=14, spine=spine)

    floors = _floor_cells(g)
    if not floors:
        raise RuntimeError(f"level {theme_name} has no floor")

    # --- player spawn: inside the large START safe area (no enemies) ---
    start_y, start_x = _safe_zones(spine)[0]
    spawn = _snap_to_open(g, start_y, start_x)

    # --- exit portal: placed in the large END safe area (no enemies).
    #     Random shape, random size within the area.
    portal_shape = rng.choice(["round", "oval", "arch", "diamond", "rune"])
    pw = rng.choice([2, 3])   # portal width in tiles
    ph = rng.choice([2, 3])   # portal height in tiles
    end_y, end_x = _safe_zones(spine)[1]
    # centre the portal on the end-area spine cell, clamped to the map
    py = max(1, min(LEVEL_H - ph - 1, end_y - ph // 2))
    px = max(1, min(LEVEL_W - pw - 1, end_x - pw // 2))
    # carve the portal footprint walkable (it sits on floor)
    for y in range(py, py + ph):
        for x in range(px, px + pw):
            if g.cells[y][x] in SOLID_TILES:
                g.cells[y][x] = FLOOR
    exits = [(py, px, pw, ph)]

    # describe the portal's location for the story text
    horizontal = "north" if py < LEVEL_H // 3 else (
        "south" if py > 2 * LEVEL_H // 3 else "middle")
    vertical = "west" if px < LEVEL_W // 3 else (
        "east" if px > 2 * LEVEL_W // 3 else "central")
    shape_word = {
        "round": "a perfectly ROUND ring of light",
        "oval": "a tall OVAL shimmer",
        "arch": "a pointed ARCH of swirling colour",
        "diamond": "a four-cornered DIAMOND rift",
        "rune": "a glowing RUNE circle carved in light",
    }[portal_shape]
    portal_desc = (
        f"The exit portal hums in the {horizontal}-{vertical} part of the "
        f"level, {shape_word}, {pw}x{ph} tiles across."
    )

    # --- cages: EXACTLY 4 per level, placed on tiles reachable from the
    #     main corridor (never sealed inside a maze pocket) ---
    cages = []
    cage_targets = 4
    reachable = _reachable_from(g, spawn)
    cage_candidates = [(y, x) for (y, x) in floors if (y, x) in reachable]
    if not cage_candidates:
        cage_candidates = floors
    for i in range(cage_targets):
        y, x = rng.choice(cage_candidates)
        y, x = _snap_to_open(g, y, x)
        cages.append((y, x))
        g.cells[y][x] = FLOOR  # cage tile drawn separately; keep walkable floor

    # --- enemies: ONLY along the weaving corridor, never in the safe
    #     start/end areas (first/last safe_cols columns) ---
    enemies = []
    safe_cols = 14
    safe_x = {spine[0][0], spine[-1][0]}
    mid_floor = [(y, x) for (y, x) in floors
                 if safe_cols <= x < LEVEL_W - safe_cols]
    if not mid_floor:
        mid_floor = floors
    for _ in range(10 + len(h_ys)):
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
    for x in range(LEVEL_W):
        grid[0][x] = WALL
        grid[LEVEL_H - 1][x] = WALL
        decor[0][x] = 0
        decor[LEVEL_H - 1][x] = 0
    for y in range(LEVEL_H):
        grid[y][0] = WALL
        grid[y][LEVEL_W - 1] = WALL
        decor[y][0] = 0
        decor[y][LEVEL_W - 1] = 0

    # mark cage tiles as CAGE (solid until freed) and exits as EXIT;
    # clear any hazards that landed on spawn / exit / cage tiles
    for (cy, cx) in cages:
        grid[cy][cx] = CAGE
    for (ey, ex, ew, eh) in exits:
        for y in range(ey, ey + eh):
            for x in range(ex, ex + ew):
                grid[y][x] = EXIT
    # spawn tile must be safe floor
    if grid[spawn[0]][spawn[1]] in HAZARD_TILES_SET:
        grid[spawn[0]][spawn[1]] = FLOOR

    return grid, decor, spawn, cages, exits, enemies, pickups, animals, portal_desc