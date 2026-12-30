#!/usr/bin/env python3
"""Capture the gameplay screenshots used by README.md.

Run from the repository root:

    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python3 tools/capture_screenshots.py

Every image comes from the game's OWN draw path (Game.draw_title,
draw_story, draw_playing, draw_victory) on a real 1200x816 surface, so the
screenshots are genuine game frames rather than mock-ups; only the staging
differs from a human session. The hero, the family line and the projectiles
are placed on chosen tiles carrying exactly the attributes the game gives
them, and the camera is derived from the hero the same way
Game.camera_offset derives it, so the framed window is the window a player
would really see.

A view window is chosen by scoring every candidate camera position for the
features that make a land read as itself (walls and tall walk-behind
structures, themed hazards, soft ground, cages, pickups, animals and
poachers), which keeps the shots interesting without hand-picking tiles.
"""

import os
import shutil
import sys
import tempfile

# allow running the script from anywhere inside (or outside) the repo
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import pygame

from monkey_game import story
from monkey_game.config import (SCREEN_W, SCREEN_H, SOLID_TILES, HAZARD_TILES,
                               SLOW_TILES, WATER, SWAMP, MUD, SAND, LAVA, FIRE,
                               SPIKES, FOLLOW_GAP, HUD_ROWS, TALL_BASE,
                               REGION_DECOR_BASE)
from monkey_game.entities import SPRITE_SIZE, Coconut, Bullet, Poacher
from monkey_game.game import Game

# Captures must never write to (or read from) the developer's real options
# profile: point HOME at a throwaway directory for the whole run.
_TMP_HOME = tempfile.mkdtemp(prefix="monkey_capture_")
_REAL_HOME = os.environ.get("HOME")
os.environ["HOME"] = _TMP_HOME

MAP_SEED = 4242              # the same deterministic seed the tests use
TS = SPRITE_SIZE             # on-screen tile size (48 px)
VIEW_COLS = SCREEN_W // TS   # tiles across one screen (25)
VIEW_ROWS = SCREEN_H // TS   # tiles down one screen (17)


# --------------------------------------------------------------------------
# choosing a photogenic view window
# --------------------------------------------------------------------------
def scan_weights(g, theme, want):
    """Per-tile interest score. Walls frame the shot (more when a tall
    walk-behind structure grows out of them); hazards, soft ground and tall
    structures add features; the hazard a land is known for (lava in the
    volcano, fire in the city and castle) weighs most."""
    w = [[0] * g.level_w for _ in range(g.level_h)]
    for ty in range(g.level_h):
        grow, decor = g.grid[ty], g.decor[ty]
        for tx in range(g.level_w):
            tile, d = grow[tx], decor[tx]
            v = 0
            if tile in SOLID_TILES:
                v = 2 + (4 if TALL_BASE <= d < REGION_DECOR_BASE else 0)
            elif tile in HAZARD_TILES:
                v = 3 + (4 if (want is not None and want(tile)) else 0)
            elif tile in SLOW_TILES:
                v = 2
            if TALL_BASE <= d < REGION_DECOR_BASE:
                v += 3
            w[ty][tx] = v
    return w


def score_window(g, weights, y0, x0):
    """Feature score for the view window whose top-left tile is (y0, x0).
    Terrain gets a base score; actors standing inside the window count far
    more, since a shot of empty floor is a boring shot."""
    total = 0
    for ty in range(max(0, y0), min(g.level_h, y0 + VIEW_ROWS)):
        row = weights[ty]
        for tx in range(max(0, x0), min(g.level_w, x0 + VIEW_COLS)):
            total += row[tx]

    def inside(rect, weight):
        ty, tx = rect.centery // TS, rect.centerx // TS
        return weight if (y0 <= ty < y0 + VIEW_ROWS
                          and x0 <= tx < x0 + VIEW_COLS) else 0

    for a in g.animals:
        total += inside(a.rect, 40)
    for p in g.poachers:
        total += inside(p.rect, 55 if p.is_boss else 25)
    for c in g.cages:
        total += inside(c["rect"], 120)
    for pk in g.pickups:
        total += inside(pk.rect, 18)
    return total


def max_cam(g):
    """Largest camera offset that keeps the view inside the level."""
    return (max(0, g.level_w * TS - SCREEN_W),
            max(0, g.level_h * TS - SCREEN_H))


def best_spot(g, theme, want=None, avoid=()):
    """(hero pixel centre, hero tile) of the best-looking camera position.

    The camera is derived from the hero exactly as Game.camera_offset does,
    so the scored window is the window the player will really see. A coarse
    scan picks the region, a fine scan refines it; the hero must stand on
    walkable ground and clear of every rect in `avoid`."""
    weights = scan_weights(g, theme, want)
    mx, my = max_cam(g)

    def evaluate(cx, cy):
        ty, tx = cy // TS, cx // TS
        # the camera centres on the hero and only clamps at the map edges,
        # so a candidate that would leave the view must be rejected here
        if not (VIEW_COLS // 2 - 1 <= tx < g.level_w - VIEW_COLS // 2 + 1
                and VIEW_ROWS // 2 - 1 <= ty < g.level_h - VIEW_ROWS // 2 + 1):
            return (-1, ty, tx)
        cam_x = max(0, min(cx - SCREEN_W // 2, mx))
        cam_y = max(0, min(cy - SCREEN_H // 2, my))
        x0, y0 = cam_x // TS, cam_y // TS
        if g.grid[ty][tx] in SOLID_TILES or g.grid[ty][tx] in HAZARD_TILES:
            return (-1, ty, tx)
        probe = pygame.Rect(cx - TS // 2, cy - TS // 2, TS, TS)
        if any(probe.colliderect(rect) for rect in avoid):
            return (-1, ty, tx)
        return (score_window(g, weights, y0, x0), ty, tx)

    best = (-1, 0, 0)
    for ty in range(HUD_ROWS + 1, g.level_h - 1, 3):
        for tx in range(1, g.level_w - 1, 3):
            s = evaluate(tx * TS + TS // 2, ty * TS + TS // 2)
            if s[0] > best[0]:
                best = s
    _, by, bx = best
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            s = evaluate((bx + dx) * TS + TS // 2, (by + dy) * TS + TS // 2)
            if s[0] > best[0]:
                best = s
    _, fy, fx = best
    return (fx * TS + TS // 2, fy * TS + TS // 2), (fy, fx)


def place_hero(g, center, nudge=6 * TS):
    """Put the hero on a pixel centre, sliding live actors aside so nothing
    overlaps him (the game would never draw two actors on one tile)."""
    g.player.rect.center = center
    for other in list(g.poachers) + list(g.animals):
        if other.rect.colliderect(g.player.rect):
            other.rect.center = (other.rect.centerx + nudge,
                                 other.rect.centery + 2 * TS)


def clear_banner(g):
    """Drop any pending HUD message so no banner overlays the shot."""
    g.message = ""
    g.message_until = 0


# --------------------------------------------------------------------------
# scene helpers
# --------------------------------------------------------------------------
def new_game_at(level_index, screen):
    """A Game already standing on `level_index`, in the playing state."""
    g = Game(screen, map_seed=MAP_SEED)
    g.new_game()
    g.level_index = level_index
    g.load_level(level_index)
    g.state = "playing"
    clear_banner(g)
    return g


def draw_until(draw, visible, tries=40, pause=60):
    """Draw until a blinking prompt is on its visible half-cycle. The prompt
    is gated on pygame.time.get_ticks(), so the only honest way to get it
    into a still is to draw across the blink period. The returned draw call
    is the frame to save."""
    for _ in range(tries):
        draw()
        if visible():
            return
        pygame.time.wait(pause)
    draw()


def seed_conga(g, count=2):
    """Give the hero a family conga line: a trail behind him plus each member
    one FOLLOW_GAP further back, exactly as update_followers leaves it."""
    hx, hy = g.player.rect.center
    for i, member in enumerate(["mother", "father", "sister", "brother",
                                "baby"][:count]):
        g.followers.append(member)
        if member not in g.player.freed:
            g.player.freed.append(member)
        g.trail.append((hx, hy))
        g.follower_positions[member] = pygame.math.Vector2(
            hx - (i + 1) * FOLLOW_GAP, hy)
        g.follower_dirs[member] = "right"
        g.follower_anim[member] = i % 4


def seed_projectiles(g, direction, n=3, step=4):
    """Place coconuts mid-flight from the hero along `direction`."""
    ty, tx = g.player.tile_pos
    for i in range(n):
        c = Coconut(g, ty, tx, direction)
        for _ in range(step * (i + 1)):
            if c.update(1 / 60, g.grid):
                break
        g.coconuts.append(c)


def seed_bullets(g, shooter, target_center, n=3):
    """Place rifle bullets in flight from a ranged foe toward the hero."""
    sx, sy = shooter.rect.center
    dx, dy = target_center[0] - sx, target_center[1] - sy
    length = max(1.0, (dx * dx + dy * dy) ** 0.5)
    for i in range(n):
        f = (i + 1) / (n + 1)
        g.bullets.append(Bullet(g, sx + dx * f, sy + dy * f,
                                dx / length, dy / length, shooter.attack))


def walkable_x(g, ty, start_x, tries=9):
    """Nearest walkable tile centre from (ty, start_x), searching west."""
    for _ in range(tries):
        tx = start_x // TS
        if 0 <= ty < g.level_h and 0 <= tx < g.level_w and \
                g.grid[ty][tx] not in SOLID_TILES:
            return tx * TS + TS // 2
        start_x -= TS
    return start_x


COUNT = [0]          # how many images this run has written


def save(g, out_dir, name):
    path = os.path.join(out_dir, name)
    pygame.image.save(g.screen, path)
    COUNT[0] += 1
    print(f"  wrote {path}")


# --------------------------------------------------------------------------
def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        REPO_ROOT, "screenshots")
    os.makedirs(out_dir, exist_ok=True)
    pygame.init()
    pygame.display.set_caption("Monkey Family United: The Moon Banana Quest")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))

    # --- title screen -------------------------------------------------------
    g = Game(screen, map_seed=MAP_SEED)
    g.state = "title"
    draw_until(g.draw_title, lambda: (g.title_blink // 30) % 2 == 0)
    save(g, out_dir, "title.png")

    # --- options screen (main menu) -----------------------------------------
    # opened exactly the way a player opens it: the O key from the title
    g = Game(screen, map_seed=MAP_SEED)
    g.open_options()
    g.draw_options()
    save(g, out_dir, "options.png")

    # --- chapter intro card (chapter 3, the castle) --------------------------
    g = Game(screen, map_seed=MAP_SEED)
    g.new_game()
    g.level_index = 2
    g.story_text = story.LEVELS[2]["intro"] + "\n\n" + g.portal_desc
    draw_until(g.draw_story,
               lambda: (pygame.time.get_ticks() // 500) % 2 == 0)
    save(g, out_dir, "chapter-card.png")

    # --- one gameplay shot per land -----------------------------------------
    # the terrain each land is actually built from, weighted highest in the
    # scan (jungle is water/swamp/mud — it has no lava, fire or ice at all)
    want_hazard = {
        "jungle": lambda t: t in (WATER, SWAMP, MUD),
        "village": lambda t: t in (FIRE, WATER, SAND),
        "castle": lambda t: t in (SPIKES, FIRE, MUD),
        "volcano": lambda t: t in (LAVA, FIRE, SAND),
        "city": lambda t: t in (FIRE, SPIKES, MUD),
    }
    for i, lvl in enumerate(story.LEVELS):
        theme = lvl["theme"]
        g = new_game_at(i, screen)
        avoid = ([c["rect"] for c in g.cages] +
                 [p.rect for p in g.poachers] +
                 [a.rect for a in g.animals])
        center, (ty, tx) = best_spot(g, theme, want_hazard[theme], avoid)
        place_hero(g, center)
        clear_banner(g)
        g.draw_playing()
        print(f"  {theme:8s} hero tile ({ty},{tx}) cam={g.camera_offset()}")
        save(g, out_dir, f"{theme}.png")

    # --- combat: coconuts in flight while a rifle foe shoots back ------------
    g = new_game_at(0, screen)
    rifle = next(p for p in g.poachers if p.weapon == Poacher.WEAPON_RIFLE)
    machete = next(p for p in g.poachers
                   if p.weapon == Poacher.WEAPON_MACHETE and p is not rifle)
    ty = rifle.rect.centery // TS
    hx = walkable_x(g, ty, rifle.rect.centerx - 5 * TS)
    place_hero(g, (hx, rifle.rect.centery))
    g.player.dir = "right"
    g.player.move_dir = "right"
    machete.rect.center = (hx + 7 * TS, rifle.rect.centery - TS)
    seed_projectiles(g, "right", n=3, step=4)
    seed_bullets(g, rifle, (hx, rifle.rect.centery), n=2)
    clear_banner(g)
    g.draw_playing()
    save(g, out_dir, "combat.png")

    # --- tail spin -----------------------------------------------------------
    g = new_game_at(0, screen)
    avoid = ([c["rect"] for c in g.cages] + [a.rect for a in g.animals])
    center, _ = best_spot(g, "jungle", avoid=avoid)
    place_hero(g, center)
    # a couple of foes inside the 3-tile spin radius, rings mid-expansion
    for k, p in enumerate(g.poachers[:3]):
        p.rect.center = (g.player.rect.centerx + (k - 1) * TS,
                         g.player.rect.centery + TS)
    g.tail_spin()
    g.last_spin = pygame.time.get_ticks() - 90
    clear_banner(g)
    g.draw_playing()
    save(g, out_dir, "tail-spin.png")

    # --- family conga line ----------------------------------------------------
    g = new_game_at(0, screen)
    center, _ = best_spot(g, "jungle", avoid=avoid)
    place_hero(g, center)
    g.player.dir = "right"
    seed_conga(g, count=2)
    clear_banner(g)
    g.draw_playing()
    save(g, out_dir, "family.png")

    # --- the boss at the far end of the trail ----------------------------------
    g = new_game_at(0, screen)
    boss = g.boss
    bx, by = boss.rect.center
    # the boss sits in a small arena near the level edge, so the hero has to
    # be approached from below rather than from the side (a 6-tile walk west
    # of the boss runs off the map and clamps the camera away from him)
    hy = by + 5 * TS
    if hy >= g.level_h * TS or g.grid[hy // TS][bx // TS] in SOLID_TILES:
        hy = by - 5 * TS
    hx = bx
    place_hero(g, (hx, hy))
    g.player.dir = "right"
    g.player.move_dir = "right"
    g.player.dir = "up"
    g.player.move_dir = "up"
    seed_bullets(g, boss, (hx, hy), n=3)
    seed_projectiles(g, "up", n=2, step=3)
    clear_banner(g)
    g.draw_playing()
    save(g, out_dir, "boss.png")

    # --- victory cutscene: the family reunites ----------------------------------
    g = new_game_at(0, screen)
    g.state = "victory"
    # freeze the scene at ~1 s into the reunion so the family is mid-dance,
    # and keep drawing until the prompt is on its visible half-cycle
    def victory_prompt_up():
        return int(pygame.time.get_ticks() / 500.0) % 2 == 0

    def victory_frame():
        g.cutscene_start = pygame.time.get_ticks() / 1000.0 - 1.0
        g.draw_victory()

    draw_until(victory_frame, victory_prompt_up)
    save(g, out_dir, "victory.png")

    pygame.quit()
    print(f"captured {COUNT[0]} screenshots")
    if _REAL_HOME is None:
        os.environ.pop("HOME", None)
    else:
        os.environ["HOME"] = _REAL_HOME
    shutil.rmtree(_TMP_HOME, ignore_errors=True)


if __name__ == "__main__":
    main()