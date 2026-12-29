"""Main game orchestration: title, story screens, exploration, combat, victory."""

import collections
import math as _math
import random as _random

import pygame

from . import story
from .config import (SCREEN_W, SCREEN_H, FPS, HUD_ROWS, FLOOR,
                     FAMILY_PER_LEVEL, FOLLOW_GAP, THEMES)
from .sprites import SpriteBank, tile_surface, draw_text_px, text_width_px
from . import world
from .world import level_dims
from .config import (tall_height, tall_type, tall_width, SOLID_TILES,
                     region_material, REGION_DECOR_BASE, REGIONS,
                     WATER as _WATER_ID, LAVA as _LAVA_ID, FIRE as _FIRE_ID)

# tiles whose art animates between two frames (redrawn per-frame on top of
# the static pre-rendered ground layer)
ANIMATED_TILES = frozenset({_WATER_ID, _LAVA_ID, _FIRE_ID})
from .entities import Monkey, Poacher, Pickup, Animal, Coconut, SPRITE_SIZE, tile_rect
from .config import MELEE_ATTACK_WINDOW

# Only poachers within this many pixels of the hero are updated per frame.
# The rest keep their last pose until the hero approaches them. Distant
# enemies can't affect the hero anyway — even the widest sightline (9
# tiles) plus their attack reach stay well inside this radius — so freezing
# their AI off screen costs nothing and keeps the per-frame update cost
# flat as levels grow. A frozen enemy never drifts, so it cannot sneak up
# on the hero while asleep.
ACTIVE_ENEMY_RANGE = 12 * SPRITE_SIZE

# melee strike reach: the distance at which a machete poacher's swing lands
# (center-to-center). It is the SAME radius the foe's AI uses to enter its
# attack pose (MELEE_ATTACK_WINDOW), so a foe that has stopped to swing can
# always connect — no more foes wedged at chase distance without attacking.
MELEE_STRIKE_REACH = MELEE_ATTACK_WINDOW

# follower-trail sampling: a new trail point is only appended once the hero
# has walked this many pixels, and the deque keeps a bounded number of them.
# Only the last handful of segments matter (each follower trails at most a
# few FOLLOW_GAPs behind), so sampling by distance instead of per frame cuts
# the per-frame trail scan in update_followers down to a handful of short
# iterations regardless of frame rate.
TRAIL_SAMPLE_PX = 6
TRAIL_SAMPLES = 100


# ---------------------------------------------------------------------------
# Shared presentation constants for the title and story screens.
GOLD = (226, 182, 66)          # primary accent (titles, prompts)
GOLD_SHADOW = (70, 46, 12)     # drop shadow behind gold text
CREAM = (235, 235, 220)        # body text
PANEL_BG = (11, 15, 22, 216)   # translucent panel behind story text
PANEL_BORDER = GOLD_SHADOW


_FONT_CACHE: dict[int, pygame.font.Font] = {}


def _get_font(size: int) -> pygame.font.Font:
    """Cached pygame font lookup (constructing fonts is comparatively slow)."""
    font = _FONT_CACHE.get(size)
    if font is None:
        font = pygame.font.Font(None, size)
        _FONT_CACHE[size] = font
    return font


def _gradient_surface(w: int, h: int, top, bottom, step: int = 4) -> pygame.Surface:
    """Vertical gradient painted once into a surface (menus reuse it)."""
    surf = pygame.Surface((w, h))
    for y in range(0, h, step):
        f = y / h
        col = tuple(int(a + (b - a) * f) for a, b in zip(top, bottom))
        pygame.draw.rect(surf, col, (0, y, w, step))
    return surf


def _panel_surface(w: int, h: int, title: str = "") -> pygame.Surface:
    """A gold-bordered translucent panel, optionally with a centered header
    title rendered in the pixel font. Returns a new SRCALPHA surface."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill(PANEL_BG)
    pygame.draw.rect(surf, PANEL_BORDER, surf.get_rect(), 2)
    if title:
        px = 3
        tw = text_width_px(title, px)
        draw_text_px(surf, title, (w - tw) // 2, 14, px, GOLD)
    return surf


def _wrap_text(text: str, font: pygame.font.Font, max_w: int) -> list[str]:
    """Wrap `text` to fit `max_w` pixels per line, preserving explicit
    newline paragraph breaks. Long words are hard-split as a fallback."""
    max_chars = max(12, max_w // max(1, font.size("n")[0]))
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}".strip()
            if font.size(candidate)[0] <= max_w or not line:
                while font.size(candidate)[0] > max_w and len(candidate) > max_chars:
                    lines.append(candidate[:max_chars])
                    candidate = candidate[max_chars:]
                line = candidate
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


class Game:
    def __init__(self, screen, map_seed=12345):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.bank = SpriteBank()
        self.map_seed = map_seed
        self.state = "title"
        self.running = True
        self.cutscene_start = 0.0     # wall-clock time the victory cutscene began
        self.level_index = 0
        self.levels_cleared = 0
        self.player = None
        self.grid = None
        self.decor = None
        self.current_theme = "jungle"
        self.animals = []
        self.poachers = []
        self.boss = None
        self.bullets = []          # live rifle bullets from ranged enemies
        self.solid_objects = []   # live rects that block the player
        self.pickups = []
        self.cages = []            # dict: rect + member id
        self.exits = []
        self.followers = []        # list of rescued family member ids
        self.follower_positions = {}  # member id -> pygame.math.Vector2
        self.follower_dirs = {}    # member id -> facing direction string
        self.follower_anim = {}       # member id -> walk-cycle phase
        # Player position history sampled at a fixed distance apart (not
        # every frame). Only the last few segments matter — each follower
        # trails at most a handful of gaps (FOLLOW_GAP) behind the hero, so
        # 100 samples x 6px spans ~600px, far more than the conga line needs.
        self.trail = collections.deque(maxlen=TRAIL_SAMPLES)  # player positions
        self._trail_last = None  # last sampled trail position
        self.message = ""
        self.message_until = 0
        self.story_text = ""
        self.coconuts = []          # live thrown-coconut projectiles
        self.last_coconut = -10_000  # ms timestamp of last throw (cooldown)
        # Font stack (module-level caches mean re-instantiation is free):
        #   body_font  — general prose (level intros, messages)
        #   small_font — dense stats/HUD text, kept compact on purpose
        self.body_font = _get_font(26)
        self.small_font = _get_font(22)
        self.title_blink = 0

        # --- rendering caches (all deterministic, so they stay valid until
        #     the level/theme changes) ---
        self._ground = None          # pre-rendered whole-level ground layer
        self._ground_key = None
        self._hud_surf = None        # static HUD chrome (bar + fade)
        self._heart_big = None       # hearts scaled up (done once)
        self._backdrop_cache = {}    # theme name -> pre-rendered story backdrop
        self._title_layer = None      # pre-rendered static title-screen layers
        self._atmo = None            # atmosphere mote base positions (pre-seeded)
        self._party_bg = None        # pre-rendered party-screen background
        self._party_confetti = None  # pre-seeded confetti base positions
        self._end_stars = None       # pre-seeded THE END star positions
        self._home_bg = None         # pre-rendered homecoming sky/field
        self._big_yurt = None        # yurt scaled once for the cutscene
        self._story_panel = {}       # (story_text, level_index) -> panel surface
        # per-frame caches (invalidated when their input values change):
        #   animated tiles (water/lava/fire) are cached per shimmer frame
        #   instead of recomputing region material + edge blend every frame
        self._anim_surf_cache = {}
        self._anim_cache_frame = None
        # HUD text caches: re-rendered only when the text actually changes
        self._hud_stats_txt = None
        self._hud_stats_str = None
        self._hud_name_txt = None
        self._hud_name_lvl = None
        self._msg_txt = None
        self._msg_str = None
        # partial-heart caches: fill fraction -> scaled-down heart surface
        self._heart_part_cache = {}

    # ------------------------------------------------------------------
    def new_game(self):
        self.level_index = 0
        self.levels_cleared = 0
        self.player = Monkey(self, 0, 0)
        self.player.freed = []
        self.followers = []
        self.follower_positions = {}
        self.follower_dirs = {}
        self.follower_anim = {}
        self.trail.clear()
        self._trail_last = None
        self.load_level(0)
        self.state = "story"
        self.story_text = story.LEVELS[0]["intro"] + "\n\n" + self.portal_desc

    def load_level(self, index):
        # Banana Power carries over between levels: remember the old hero's
        # total and hand it to the fresh hero below (hearts/temporary max-HP
        # over-healing do NOT carry over — a new hero starts anew)
        carry_banana_power = getattr(self.player, "banana_power", 0)
        lvl = story.LEVELS[index]
        self.current_theme = lvl["theme"]
        # each level has its own size/shape/direction; keep w/h for the
        # camera, rendering and collision bounds
        self.level_w, self.level_h = level_dims(index, self.map_seed + index)
        (self.grid, self.decor, spawn, end_zone, cage_pos, exit_pos,
         enemy_pos, pickup_pos, animal_pos, portal_desc) = world.build_level(
            lvl["theme"], seed=self.map_seed + index, level_index=index)
        self.end_zone = end_zone
        self.portal_desc = portal_desc

        self.player = Monkey(self, spawn[0], spawn[1])
        self.player.banana_power = carry_banana_power
        self.player.freed = []

        self.animals = []
        for (sprite_key, ay, ax) in animal_pos:
            self.animals.append(Animal(self, ay, ax, sprite_key))
        self._refresh_solids()

        self.cages = []
        for (cy, cx) in cage_pos:
            self.cages.append({"rect": tile_rect(cy, cx).copy(), "used": False})

        # the exit portal is NOT placed by the map generator: it opens on
        # the tile where the level's boss dies (see _spawn_portal)
        self.exits = []

        self.poachers = []
        for i, (ey, ex) in enumerate(enemy_pos):
            # most enemies carry machetes; a few (roughly one in four) have
            # rifles. The level's end tile gets the boss, who wields both a
            # rifle AND a large sword. Durability is fixed per weapon class
            # (see Poacher.MAX_HP_BY_WEAPON): melee 2 hits, ranged 3.
            weapon = (Poacher.WEAPON_RIFLE if i % 4 == 3 else Poacher.WEAPON_MACHETE)
            p = Poacher(self, ey, ex, self.current_theme, weapon=weapon)
            p.attack = 2 + self.level_index
            self.poachers.append(p)
        self.bullets = []

        # --- boss guard at the level's end zone, in a walkable tile ---
        boss_ey, boss_ex = self._find_boss_spot()
        boss = Poacher(self, boss_ey, boss_ex, self.current_theme,
                       weapon=Poacher.WEAPON_BOSS)
        boss.attack = 3 + self.level_index
        self.poachers.append(boss)
        self.boss = boss
        self.show_message("A poacher boss blocks the way!", 2600)

        self.pickups = []
        for (kind, py, px) in pickup_pos:
            self.pickups.append(Pickup(self, py, px, kind))

        self.followers = []
        self.follower_positions = {}
        self.follower_dirs = {}
        self.follower_anim = {}
        self.trail.clear()
        self._trail_last = None
        self.message = ""
        self.bullets = []

    def _find_boss_spot(self):
        """Locate the boss's tile: the walkable tile nearest the level's END
        zone (the far end of the trail in the level's travel direction, which
        is random per seed). The generator hands us the end zone it carved
        for, so the boss always guards the level's real end. The exit portal
        later opens where the boss dies, so the boss guards the stage's end.
        Falls back to the walkable tile farthest from the player spawn."""
        end_y, end_x = self.end_zone
        # scan outward from the end-zone centre in rings of Chebyshev
        # distance and return the closest walkable tile
        for d in range(0, min(self.level_w, self.level_h)):
            for ty in range(max(1, end_y - d), min(self.level_h - 1, end_y + d + 1)):
                for tx in range(max(1, end_x - d), min(self.level_w - 1, end_x + d + 1)):
                    if max(abs(ty - end_y), abs(tx - end_x)) == d \
                            and self.grid[ty][tx] not in SOLID_TILES:
                        return ty, tx
        # unreachable in practice; last resort: any walkable tile
        spawn = self.player.tile_pos
        best, best_d = (1, 1), -1
        for ty in range(1, self.level_h - 1):
            for tx in range(1, self.level_w - 1):
                if self.grid[ty][tx] not in SOLID_TILES:
                    dd = abs(ty - spawn[0]) + abs(tx - spawn[1])
                    if dd > best_d:
                        best, best_d = (ty, tx), dd
        return best

    def _spawn_portal(self, boss):
        """Open the exit portal on the boss's death tile: a 2x2 footprint
        of walkable floor centred where the boss fell. The portal only
        APPEARS once the win condition is met (boss dead + 2 family
        members rescued); win_condition_met() gates drawing and use."""
        pw = ph = 2
        bx, by = boss.rect.centerx, boss.rect.centery
        left = max(0, min(self.level_w - pw, bx // SPRITE_SIZE))
        top = max(0, min(self.level_h - ph, by // SPRITE_SIZE))
        for y in range(top, top + ph):
            for x in range(left, left + pw):
                if self.grid[y][x] in SOLID_TILES:
                    self.grid[y][x] = FLOOR
        rect = pygame.Rect(left * SPRITE_SIZE, top * SPRITE_SIZE,
                           pw * SPRITE_SIZE, ph * SPRITE_SIZE)
        self.exits = [rect]

    # ------------------------------------------------------------------
    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            dt = min(dt, 0.05)
            self.handle_events()
            if self.state == "title":
                self.draw_title()
            elif self.state == "story":
                self.draw_story()
            elif self.state == "playing":
                self.update_playing(dt)
                self.draw_playing()
            elif self.state == "gameover":
                self.draw_endscreen("GAME OVER", (178, 54, 48),
                                    "The poachers won... press R to try again")
            elif self.state == "victory":
                self.draw_victory()
            pygame.display.flip()
        pygame.quit()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                key = event.key
                if key == pygame.K_ESCAPE:
                    self.running = False
                elif self.state == "title":
                    if key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.new_game()
                elif self.state == "story":
                    if key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.state = "playing"
                elif self.state in ("gameover", "victory"):
                    if self.state == "gameover":
                        if key == pygame.K_r:
                            self.state = "title"
                    else:
                        # victory cutscene: ENTER/SPACE skips ahead once the
                        # scene has settled, final ENTER quits the game
                        t = pygame.time.get_ticks() / 1000.0
                        elapsed = t - self.cutscene_start if self.cutscene_start else 99
                        if key in (pygame.K_RETURN, pygame.K_SPACE):
                            if elapsed >= 17.0:
                                self.running = False
                            else:
                                self.cutscene_start = t - 17.0
                elif self.state == "playing":
                    # Z / X / SPACE throws a coconut (Zelda-style attack)
                    if key in (pygame.K_z, pygame.K_x, pygame.K_SPACE):
                        self.throw_coconut()

    # ------------------------------------------------------------------
    def update_playing(self, dt):
        now = pygame.time.get_ticks()
        keys = pygame.key.get_pressed()
        self._refresh_solids()
        # cages and live poachers are solid: the player cannot walk through
        # them until the cage is freed / the poacher is beaten
        self.player.update(dt, keys, self.grid, self.solid_objects)

        # record trail for the family followers. Sampled every few pixels of
        # actual movement instead of every frame: the followers only ever
        # read back a few hundred pixels of trail, and the distance-sampled
        # trail keeps the per-frame walk-back cheap (and stable across frame
        # rates) without changing how the conga line bends.
        center = self.player.rect.center
        if (self._trail_last is None
                or abs(center[0] - self._trail_last[0])
                + abs(center[1] - self._trail_last[1]) >= TRAIL_SAMPLE_PX):
            self.trail.append(center)
            self._trail_last = center

        # family follows single-file behind the hero
        self.update_followers(dt)

        # cages: touch to rescue a family member (cages are solid until freed)
        for cage in self.cages:
            if not cage["used"] and self.player.rect.colliderect(cage["rect"].inflate(-4, -4)):
                cage["used"] = True
                member = self.pick_family_member()
                self.player.freed.append(member)
                self.followers.append(member)
                self.grid[cage["rect"].top // SPRITE_SIZE][cage["rect"].left // SPRITE_SIZE] = FLOOR
                self.show_message(f"{member.capitalize()} rescued! ({len(self.player.freed)} family free)", 2500)
                self.player.banana_power += 1
                if self.win_condition_met():
                    self.show_message("The exit portal has OPENED!", 3000)

        # pickups
        for pk in list(self.pickups):
            if self.player.rect.colliderect(pk.rect):
                self.pickups.remove(pk)
                if pk.kind == "banana":
                    self.player.bananas += 1
                    self.player.banana_power += 1
                    if self.player.bananas % 5 == 0:
                        self.player.heal(4)
                        self.show_message("Yum! Bananas restore 4 HP.", 1800)
                else:
                    # hearts always heal 8 — but when eaten at FULL health
                    # they push the hero above max HP for the rest of this
                    # level (each full-health heart adds one more heart's
                    # worth of headroom; the cap resets with the next
                    # level's fresh hero)
                    at_full = self.player.hp >= self.player.max_hp
                    if at_full:
                        # heal past the cap, then raise the cap to match
                        self.player.max_hp += 8
                    self.player.heal(8)
                    if at_full:
                        self.show_message(
                            "Full health! The heart pushes you past the max!",
                            1800)
                    else:
                        self.show_message("A heart restores 8 HP!", 1800)

        # enemy contact hurts the player (Zelda-style touch damage), then the
        # player is knocked back and given brief invulnerability.
        #
        # First, move every live poacher: melee foes patrol when the player
        # is far and CHASE within the short melee sightline, while ranged
        # foes see him from twice as far but plant their feet and shoot
        # instead of charging.
        # one selection shared by both passes: the same enemies move and
        # get checked for contact damage in this frame
        active = self._active_poachers()
        for p in active:
            p.update(dt, self.player.rect, self.grid, now, self.player)

        for p in active:
            if p.dead:
                continue
            # melee strikes (machete foes, and the boss's great sword) reach
            # from just outside the hero's body: they land when the hero is
            # within REACH of their center, not only on direct rect overlap
            # (which the standoff keeps apart)
            if p.weapon != Poacher.WEAPON_RIFLE:
                dx = self.player.rect.centerx - p.rect.centerx
                dy = self.player.rect.centery - p.rect.centery
                reach = MELEE_STRIKE_REACH
                in_reach = dx * dx + dy * dy <= reach * reach
            else:
                in_reach = self.player.rect.colliderect(p.rect)
            if in_reach:
                if self.player.hurt(p.attack, now):
                    self._knock_back_player(p.rect)
                    if self.player.hp <= 0:
                        self.state = "gameover"
                        return

        # rifle bullets fly toward the player; contact hurts him
        if self.bullets:
            survivors = []
            for b in self.bullets:
                gone = b.update(1 / 60, self.grid)
                if not gone and self.player.rect.colliderect(b.rect):
                    if self.player.hurt(b.damage, now):
                        self._knock_back_player(b.rect)
                    gone = True
                if gone:
                    continue
                survivors.append(b)
            self.bullets = survivors
        if self.player.hp <= 0:
            self.state = "gameover"
            return

        # hazard tiles (lava, fire, spikes) damage the player while standing
        # on them
        self._hazard_damage(now)
        if self.player.hp <= 0:
            self.state = "gameover"
            return

        # thrown coconuts: fly, hit poachers, die on walls
        self._update_coconuts(dt)

        # exit portal: win condition met (boss defeated + family rescued)?
        if self.win_condition_met():
            for door in self.exits:
                if self.player.rect.colliderect(door):
                    self.reach_exit()
                    return

    def _knock_back_player(self, from_rect):
        """Push the hero away from an enemy that touched him.

        The push is applied through the player's wall-sliding movement so it
        can never shove him into a wall: axes that would collide are simply
        dropped (the enemy rect is passed as an extra solid so the push also
        respects the attacker's body).
        """
        px, py = self.player.rect.center
        ex, ey = from_rect.center
        dx, dy = px - ex, py - ey
        if dx == 0 and dy == 0:
            dx, dy = 1, 0
        length = max(1, (dx * dx + dy * dy) ** 0.5)
        kb = SPRITE_SIZE  # one tile of knockback
        self.player.slide(dx / length * kb, dy / length * kb,
                          self.grid, (from_rect,))

    def _hazard_damage(self, now):
        """Apply damage-over-time while the hero stands on a hazard tile
        (lava, fire, spikes). Damage is throttled to once per
        second per hazard type via the player's invulnerability window."""
        from .config import HAZARD_TILES, HAZARD_DAMAGE
        if not HAZARD_TILES:
            return
        ty, tx = self.player.tile_pos
        if not (0 <= ty < self.level_h and 0 <= tx < self.level_w):
            return
        tile = self.grid[ty][tx]
        if tile in HAZARD_TILES:
            dmg = HAZARD_DAMAGE.get(tile, 1)
            if self.player.hurt(dmg, now):
                self.show_message("Ouch! Hazard damage!", 900)

    def throw_coconut(self):
        """Spawn a coconut projectile in the direction the hero is moving —
        diagonally when he holds two movement keys, otherwise along his
        facing direction. Rate-limited by a cooldown."""
        now = pygame.time.get_ticks()
        if now - self.last_coconut < 175:
            return
        self.last_coconut = now
        ty, tx = self.player.tile_pos
        c = Coconut(self, ty, tx, self.player.move_dir)
        self.coconuts.append(c)

    def coconut_damage(self):
        """Damage of one coconut throw: base 1, boosted 1.5x for every 10
        points of Banana Power (10-19 power -> 1.5 dmg, 20-29 -> 2.25, ...).
        Damage stays fractional — enemy health is float-based, so 10+ power
        shaves a partial pip off 2-hp foes while genuinely speeding up kills
        (rifle foes die in 2 boosted hits, the boss in 3)."""
        return 1.5 ** (self.player.banana_power // 10)

    def _update_coconuts(self, dt):
        """Move all live coconuts; each hit costs a poacher damage (its
        health bar shrinks). Enemies die only when their bar is empty. With
        Banana Power the coconut hit is boosted (see coconut_damage)."""
        if not self.coconuts:
            return
        survivors = []
        for c in self.coconuts:
            c.update(dt, self.grid)
            if c.dead:
                continue
            hit = False
            for p in self.poachers:
                if not p.dead and c.rect.colliderect(p.rect):
                    if p.hit(self.coconut_damage()):
                        self._kill_poacher(p)
                    hit = True
                    break
            if not hit:
                survivors.append(c)
        self.coconuts = survivors

    def _kill_poacher(self, poacher):
        """Remove a defeated poacher from the world and reward the player."""
        if poacher.dead:
            return
        poacher.dead = True
        if poacher in self.poachers:
            self.poachers.remove(poacher)
        self.player.banana_power += 1
        if poacher is self.boss:
            # the exit portal opens on the tile where the boss falls
            self._spawn_portal(poacher)
            if self.win_condition_met():
                self.show_message("Boss defeated! The exit portal appears!", 2600)
            else:
                self.show_message(
                    "Boss defeated! Rescue 2 family members to open the exit!", 2600)
        else:
            self.show_message("Poacher down! +1 Banana Power", 1200)

    def update_followers(self, dt):
        """Family members walk single-file behind the hero, EarthBound-style.

        Each member keeps a per-pixel position and steers to the point on
        the hero's recorded trail one `FOLLOW_GAP` px behind it — so the
        line bends around corners and obstacles exactly like the hero's own
        path, and every member trails at the hero's speed."""
        if not self.followers or not self.trail:
            return
        from .config import PLAYER_SPEED
        head = pygame.math.Vector2(self.trail[-1])
        # the hero's own heading (last real trail segment) — followers use
        # it when they are stationary at their spot in the line
        hero_heading = (pygame.math.Vector2(self.trail[-1])
                        - pygame.math.Vector2(self.trail[-2])
                        if len(self.trail) > 1 else None)
        step = PLAYER_SPEED * dt

        def point_behind(along):
            """Walk `along` px back through the trail from the newest
            sample; returns the interpolated position (head if trail is
            too short)."""
            acc = 0.0
            for j in range(len(self.trail) - 1, 0, -1):
                cur = pygame.math.Vector2(self.trail[j])
                prev = pygame.math.Vector2(self.trail[j - 1])
                seg = cur - prev
                seg_len = seg.length()
                if seg_len <= 0:
                    continue
                if acc + seg_len >= along:
                    t = (along - acc) / seg_len
                    return cur - seg * t
                acc += seg_len
            return head

        for i, member in enumerate(self.followers):
            # each member stands one gap further back in the conga line
            target = point_behind((i + 1) * FOLLOW_GAP)
            cur = self.follower_positions.get(
                member, pygame.math.Vector2(target))
            dist = target - cur
            # only step while the member still has ground to make up; a
            # settled member neither moves nor animates (no sub-pixel
            # jitter that would flip its facing back and forth)
            moving = dist.length() > 0.75
            if dist.length() > step:
                cur = cur + dist.normalize() * step
            else:
                cur = pygame.math.Vector2(target)
            self.follower_positions[member] = cur
            # members face the direction they are actually moving; when
            # they catch up to the line they face the way the hero goes
            if moving:
                self.follower_dirs[member] = self._dir_from_vector(dist)
            elif hero_heading is not None:
                self.follower_dirs[member] = self._dir_from_vector(hero_heading)
            # animate the walk cycle while the member is stepping
            anim = self.follower_anim.get(member, 0.0)
            self.follower_anim[member] = anim + dt * 10 if moving else 0.0

    @staticmethod
    def _dir_from_vector(vec):
        """Pick the dominant facing (down/up/left/right) for a movement
        vector, defaulting to down when the vector is ~zero."""
        if abs(vec.x) < 0.5 and abs(vec.y) < 0.5:
            return "down"
        if abs(vec.x) > abs(vec.y):
            return "right" if vec.x > 0 else "left"
        return "down" if vec.y > 0 else "up"

    def pick_family_member(self):
        """Choose which family member is in the next cage (story order)."""
        order = ["mother", "father", "sister", "brother", "baby"]
        for member in order:
            if member not in self.player.freed:
                return member
        return "baby"

    def win_condition_met(self):
        """Level is cleared once the boss is defeated AND FAMILY_PER_LEVEL
        (2) family members are rescued. The exit portal only APPEARS after
        both are true — and it opens on the tile where the boss died."""
        return (self.boss is not None and self.boss.dead
                and len(self.player.freed) >= FAMILY_PER_LEVEL)

    def _active_poachers(self):
        """The live poachers within ACTIVE_ENEMY_RANGE of the hero — the
        ones whose AI can actually affect the fight. Distant enemies are
        frozen this frame (off-camera they can't see the hero anyway, since
        their sightline barely reaches past the visible screen), which keeps
        the per-frame update cost flat as levels grow.

        The movement and contact-damage passes walk this SAME list so an
        enemy is never struck by a body that never moved."""
        hx, hy = self.player.rect.center
        rng_sq = ACTIVE_ENEMY_RANGE * ACTIVE_ENEMY_RANGE
        return [p for p in self.poachers
                if not p.dead
                and (p.rect.centerx - hx) ** 2
                + (p.rect.centery - hy) ** 2 <= rng_sq]

    def _refresh_solids(self):
        """Rebuild the list of solid rects (live poachers only).

        Walls are handled by the tile grid; water is walkable but slows the
        hero to 50% speed. Cages are walk-over: the player touches them to
        free family members. Poachers block movement until beaten.
        """
        solids = []
        for p in self.poachers:
            if not p.dead:
                solids.append(p.rect)
        self.solid_objects = solids

    def reach_exit(self):
        lvl = story.LEVELS[self.level_index]
        self.levels_cleared += 1
        self.level_index += 1
        if self.level_index >= len(story.LEVELS):
            self.cutscene_start = pygame.time.get_ticks() / 1000.0
            self.state = "victory"
            return
        self.load_level(self.level_index)
        self.state = "story"
        self.story_text = story.LEVELS[self.level_index]["intro"] + "\n\n" + self.portal_desc

    # ------------------------------------------------------------------
    def show_message(self, text, ms=2500):
        self.message = text
        self.message_until = pygame.time.get_ticks() + ms

    # ------------------------------------------------------------------
    def camera_offset(self):
        """Top-left corner of the view in world pixels; keeps the player centered."""
        cx = self.player.rect.centerx - SCREEN_W // 2
        cy = self.player.rect.centery - SCREEN_H // 2
        cx = max(0, min(cx, self.level_w * SPRITE_SIZE - SCREEN_W))
        cy = max(0, min(cy, self.level_h * SPRITE_SIZE - SCREEN_H))
        return cx, cy

    def _get_ground(self):
        """Pre-render the whole level's ground layer (tiles + small decor)
        once into a single surface. The level is static per load, so this
        turns ~470 cached tile blits + decor lookups per frame into one
        windowed blit. Rebuilt only when the level changes."""
        key = (self.level_index, self.map_seed, self.current_theme)
        if self._ground_key == key and self._ground is not None:
            return self._ground
        gw, gh = self.level_w * SPRITE_SIZE, self.level_h * SPRITE_SIZE
        ground = pygame.Surface((gw, gh))
        for ty in range(self.level_h):
            for tx in range(self.level_w):
                t = self.grid[ty][tx]
                d = self.decor[ty][tx]
                # themed sub-region ground material (meadow, swamp, bone
                # yard, ...) tints the floor tiles inside the region
                rmat = region_material(self.current_theme, d)
                surf = tile_surface(self.bank, t, self.current_theme, 0,
                                    tx, ty, region_mat=rmat,
                                    edge_grid=self.grid,
                                    edge_decor=self.decor)
                ground.blit(surf, (tx * SPRITE_SIZE, ty * SPRITE_SIZE))
                # region material markers are not sprite decorations
                if d and d < REGION_DECOR_BASE:
                    dsurf = self.bank.decor.get((self.current_theme, d))
                    if dsurf is not None:
                        ground.blit(dsurf, (tx * SPRITE_SIZE, ty * SPRITE_SIZE))
        self._ground, self._ground_key = ground, key
        return ground

    def draw_playing(self):
        screen = self.screen
        screen.fill((0, 0, 0))
        cam_x, cam_y = self.camera_offset()
        frame = (pygame.time.get_ticks() // 400) % 2

        # visible tile range only (the level scrolls past the player)
        ty0 = max(0, cam_y // SPRITE_SIZE)
        ty1 = min(self.level_h - 1, (cam_y + SCREEN_H) // SPRITE_SIZE)
        tx0 = max(0, cam_x // SPRITE_SIZE)
        tx1 = min(self.level_w - 1, (cam_x + SCREEN_W) // SPRITE_SIZE)

        # ground + decorations: blit the visible window of the pre-rendered
        # whole-level ground layer (one blit instead of ~470 tile blits).
        # Animated tiles (water/lava/fire) shimmer on top each frame.
        ground = self._get_ground()
        screen.blit(ground, (0, 0),
                    (cam_x, cam_y, min(SCREEN_W, ground.get_width() - cam_x),
                     min(SCREEN_H, ground.get_height() - cam_y)))
        # animated-tile surfaces are cached per animation frame (their
        # content only changes with the 2-frame shimmer cycle and the
        # tile's own region material), so the region-material + edge-blend
        # work is not recomputed for the same tile on every frame
        cache = self._anim_surf_cache
        if self._anim_cache_frame != frame:
            # the 2-frame shimmer cycle flipped: drop the previous frame's
            # surfaces so the water/lava/fire tiles redraw
            cache.clear()
            self._anim_cache_frame = frame
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                t = self.grid[ty][tx]
                if t in ANIMATED_TILES:
                    key = (t, tx, ty, self.current_theme)
                    surf = cache.get(key)
                    if surf is None:
                        surf = tile_surface(self.bank, t, self.current_theme,
                                            frame, tx, ty,
                                            region_mat=region_material(
                                                self.current_theme,
                                                self.decor[ty][tx]))
                        cache[key] = surf
                    screen.blit(surf, (tx * SPRITE_SIZE - cam_x,
                                       ty * SPRITE_SIZE - cam_y))

        # animals wander under the actors, but only when they are on (or
        # near) the visible screen: wandering off-camera critters can't be
        # seen, so they idle instead of burning collision checks each frame
        vis_l, vis_t = cam_x - SPRITE_SIZE, cam_y - SPRITE_SIZE
        vis_r, vis_b = cam_x + SCREEN_W + SPRITE_SIZE, cam_y + SCREEN_H + SPRITE_SIZE
        for animal in self.animals:
            if (vis_l < animal.rect.right and animal.rect.left < vis_r
                    and vis_t < animal.rect.bottom and animal.rect.top < vis_b):
                animal.update(1 / 60, self.grid)
                animal.draw(screen, self.bank, cam_x, cam_y)

        # poachers (enemies). Previously these were drawn at raw world
        # coordinates without the camera offset, which put them off-screen —
        # the "invisible enemies" bug.
        for p in self.poachers:
            p.draw(screen, self.bank, cam_x, cam_y)

        # rifle bullets fly above the actors
        for b in self.bullets:
            b.draw(screen, self.bank, cam_x, cam_y)

        # thrown coconuts fly above the actors
        for c in self.coconuts:
            c.draw(screen, self.bank, cam_x, cam_y)

        # cages
        for cage in self.cages:
            if not cage["used"]:
                screen.blit(self.bank.cage,
                            (cage["rect"].left - cam_x, cage["rect"].top - cam_y))

        # exit portal (opened where the boss died) appears once the win
        # condition is met: a large, animated swirling gateway
        if self.exits and self.win_condition_met():
            self._draw_portals(screen, cam_x, cam_y)

        # pickups
        for pk in self.pickups:
            pk.update(1 / 60)
            pk.draw(screen, self.bank, cam_x, cam_y)

        # followers (family) walk single-file behind the hero, then the hero.
        # Members face the direction they are moving and their feet animate
        # through the walk cycle while they step.
        for member in self.followers:
            pos = self.follower_positions.get(member)
            if pos is not None:
                d = self.follower_dirs.get(member, "down")
                f = int(self.follower_anim.get(member, 0.0)) % 4
                surf = self.bank.family[member]["frames"][(d, f)]
                # frame 1 reads as a stride: lift it 1px so the feet step
                lift = 1 if f == 1 else 0
                screen.blit(surf, (int(pos.x) - surf.get_width() // 2 - cam_x,
                                  int(pos.y) - surf.get_height() // 2 - lift - cam_y))
        self.player.draw(screen, self.bank, cam_x, cam_y)

        # walk-behind structures (2-5 tile tall trees/buildings/cliffs) are
        # drawn LAST so the hero passes BEHIND them. The player blinks out
        # while overlapping a structure's trunk so it reads as occlusion.
        self._draw_tall_structures(screen, cam_x, cam_y, tx0, tx1, ty0, ty1)

        self._draw_atmosphere()
        self.draw_hud()

    def _draw_atmosphere(self):
        """Layer a few slow, region-colored motes over the playfield.
        Mote base positions are seeded once per theme (they never change),
        so the per-frame cost is pure arithmetic + two draw calls each."""
        theme = self.current_theme
        if self._atmo is None or self._atmo[0] != theme:
            rng = _random.Random(20240607)
            motes = [(rng.randrange(SCREEN_W), rng.randrange(SCREEN_H),
                      7.0 + rng.random() * 13.0, 5 + i % 7)
                     for i in range(24)]
            self._atmo = (theme, motes)
        motes = self._atmo[1]
        # mote colors are derived from each theme's own palette: a soft,
        # brightened detail highlight as the primary mote with a hint of the
        # theme accent, so the ambient layer matches the tiles, walls and
        # props below it instead of clashing with them
        t = THEMES[theme]
        hi = t["detailHi"]
        soft_hi = tuple(min(255, c + 40) for c in hi)
        acc = t["accent"]
        soft_acc = (min(255, int(acc[0] * 0.6 + soft_hi[0] * 0.4)),
                    min(255, int(acc[1] * 0.6 + soft_hi[1] * 0.4)),
                    min(255, int(acc[2] * 0.6 + soft_hi[2] * 0.4)))
        colors = (soft_hi, soft_acc)
        time = pygame.time.get_ticks() / 1000.0
        streaky = theme in ("volcano", "city")
        sin = _math.sin
        for i, (x0, y0, drift, yfall) in enumerate(motes):
            x = int((x0 + time * drift * (1 if i % 2 else -1)) % SCREEN_W)
            y = int((y0 + time * yfall) % SCREEN_H)
            col = colors[i % len(colors)]
            pulse = 0.72 + 0.28 * sin(time * 2.4 + i)
            color = (int(col[0] * pulse), int(col[1] * pulse),
                     int(col[2] * pulse))
            if streaky:
                pygame.draw.line(self.screen, color, (x, y), (x - 2, y + 5), 2)
            else:
                pygame.draw.rect(self.screen, color, (x, y, 3, 3))

    def _draw_tall_structures(self, screen, cam_x, cam_y, tx0, tx1, ty0, ty1):
        """Blit tall walk-behind structures over the actors. A structure's
        base sits on its wall tile; its art extends upward (north) by the
        encoded height and sideways by the encoded width, hiding anything
        walking past. The base tile itself stays solid and visible."""
        p = self.player.rect
        hidden = False
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                d = self.decor[ty][tx]
                hgt = tall_height(d)
                if not hgt:
                    continue
                kind = tall_type(d)
                wid = tall_width(d) or 1
                surf = self.bank.tall.get((self.current_theme, kind, hgt, wid))
                if surf is None:
                    continue
                dx = tx * SPRITE_SIZE - cam_x
                dy = ty * SPRITE_SIZE - cam_y  # base row top
                # blit so the structure's bottom aligns with the base tile
                # and it is centred on the base column
                screen.blit(surf, (dx - (surf.get_width() - SPRITE_SIZE) // 2,
                                   dy - (surf.get_height() - SPRITE_SIZE)))
                # hide the hero when he stands on/behind this structure's
                # footprint (its full width, not just the base column)
                left = dx - (surf.get_width() - SPRITE_SIZE) // 2
                if (not hidden and p.right > left
                        and p.left < left + surf.get_width()
                        and p.bottom > dy - surf.get_height()
                        and p.top < dy + SPRITE_SIZE):
                    hidden = True
        # redraw the hero on top when NOT occluded
        if not hidden:
            self.player.draw(screen, self.bank, cam_x, cam_y)

    def _draw_portals(self, screen, cam_x, cam_y):
        """Draw the large, animated exit portal over its whole tile footprint.
        A swirling ring of light pulses and rotates; the hero can walk into it
        once the win condition is met. The portal opened where the boss died
        and only APPEARS after 2 family members have been rescued too."""
        import math as _math
        t = pygame.time.get_ticks() / 1000.0
        for rect in self.exits:
            # inflate slightly so the glow spills past the tiles
            cx = rect.centerx - cam_x
            cy = rect.centery - cam_y
            max_r = max(rect.w, rect.h) // 2 + 24
            # outer glow rings (additive-ish colours) drawn straight onto
            # the screen over a translucent fill (no per-frame surfaces)
            glow = pygame.Surface((max_r * 2 + 8, max_r * 2 + 8), pygame.SRCALPHA)
            for i, (r_frac, col) in enumerate((
                    (1.0, (60, 30, 90)), (0.8, (110, 74, 140)),
                    (0.6, (150, 110, 200)), (0.4, (200, 170, 240)))):
                radius = int(max_r * r_frac)
                if radius <= 0:
                    continue
                # pulse the radius
                pulse = int(4 * _math.sin(t * 3 + i))
                pygame.draw.circle(glow, col + (160,),
                                   (max_r + 4, max_r + 4), max(1, radius + pulse))
            screen.blit(glow, (cx - max_r - 4, cy - max_r - 4))
            # rotating sparkle ring
            n = 10
            for k in range(n):
                ang = t * 1.5 + k * (2 * _math.pi / n)
                rad = max_r * 0.7
                sx = int(cx + _math.cos(ang) * rad)
                sy = int(cy + _math.sin(ang) * rad * 0.8)
                pygame.draw.rect(screen, (240, 230, 255), (sx, sy, 6, 6))
            # bright core
            core = int(max_r * 0.35 + 4 * _math.sin(t * 5))
            pygame.draw.circle(screen, (255, 255, 255), (cx, cy), max(2, core))

    def _hud_chrome(self):
        """The static HUD chrome (translucent bar + soft fade + full hearts
        row positions), pre-rendered once. Only the variable parts — partial
        hearts, level name, stats and the message banner — are drawn per
        frame on top of it."""
        if self._hud_surf is None:
            hud_h = HUD_ROWS * SPRITE_SIZE
            hud = pygame.Surface((SCREEN_W, hud_h), pygame.SRCALPHA)
            hud.fill((11, 15, 22, 140))
            # soft fade from the bar into the playfield
            for i in range(hud_h // 4):
                alpha = int(110 * (1 - i / (hud_h / 4)))
                pygame.draw.rect(hud, (11, 15, 22, alpha), (0, hud_h - 2 - i * 4, SCREEN_W, 4))
            self._hud_surf = hud
        hud = self._hud_surf.copy()
        if self._heart_big is None:
            self._heart_big = (pygame.transform.scale_by(self.bank.heart_full, 2),
                               pygame.transform.scale_by(self.bank.heart_empty, 2))
        return hud

    def draw_hud(self):
        """Top HUD bar: hearts, level name, stats, message banner."""
        hud = self._hud_chrome()

        # --- hearts row (left side) ---
        # 1 heart = 4 HP, rendered as a packed group of heart slots so any
        # HP value shows exactly: full heart per 4 HP, half heart per 2 HP,
        # quarter heart per 1 HP, and dimmed empty slots for the remainder
        # (e.g. 6 HP -> full + half; 10 HP -> two fulls + half).
        hearts = self.player.hearts          # hp / 4.0
        fulls = int(hearts)                  # complete hearts
        rem4 = self.player.hp % 4            # leftover HP in the partial heart
        heart, heart_empty = self._heart_big
        hw = heart.get_width()
        hh = heart.get_height()
        heart_y = (HUD_ROWS * SPRITE_SIZE // 2) - (hh // 2)
        slots = []
        for _ in range(fulls):
            slots.append(1.0)
        if rem4 == 3:
            # 3 HP = half of the next heart + a quarter of the one after;
            # show the half heart first, then the quarter (left to right)
            slots += [0.5, 0.25]
        elif rem4 == 2:
            slots.append(0.5)       # half heart
        elif rem4 == 1:
            slots.append(0.25)      # quarter heart
        if not slots:
            slots.append(0.0)       # 0 HP: show one empty heart slot
        for s_i, frac in enumerate(slots):
            x = 12 + s_i * (hw + 8)
            if frac >= 1:
                hud.blit(heart, (x, heart_y))
            elif frac > 0:
                # partial hearts are cached per fill fraction (only 0.25 and
                # 0.5 ever occur), so each state builds its scaled surface
                # once instead of re-scaling for every heart every frame
                frac_key = round(frac, 2)
                partial = self._heart_part_cache.get(frac_key)
                if partial is None:
                    # a proportionally smaller heart: crop the full heart to
                    # its opaque bounding box, scale it down by the fill
                    # fraction, and centre it in the slot so a half heart
                    # reads as a visibly smaller heart (a left-column crop
                    # would instead look like a heart sliced in half)
                    bbox = heart.get_bounding_rect()
                    cropped = heart.subsurface(bbox)
                    cw = max(1, int(round(cropped.get_width() * frac)))
                    ch = max(1, int(round(cropped.get_height() * frac)))
                    scaled = pygame.transform.smoothscale(cropped, (cw, ch))
                    partial = pygame.Surface((hw, hh), pygame.SRCALPHA)
                    partial.blit(scaled, (bbox[0],
                                          bbox[1] + (bbox[3] - scaled.get_height()) // 2))
                    self._heart_part_cache[frac_key] = partial
                hud.blit(partial, (x, heart_y))
            else:
                hud.blit(heart_empty, (x, heart_y))

        # --- level name + stats (right of hearts) ---
        lvl = story.LEVELS[self.level_index]
        # the hearts row never draws more than 5 full hearts (healing caps
        # at the level's base max; over-heal headroom only appears after a
        # full-health heart, which fills to a whole number of hearts), and
        # empty partial slots are skipped, so the stats block sits after the
        # widest case
        stats_x = 12 + 5 * (hw + 8) + 16
        # level name in gold, small caps (re-rendered only when the level
        # changes instead of once per frame)
        if self._hud_name_txt is None or self._hud_name_lvl != lvl:
            self._hud_name_txt = self.small_font.render(
                lvl["name"].upper(), True, (226, 182, 66))
            self._hud_name_lvl = lvl
        hud.blit(self._hud_name_txt, (stats_x, 8))
        # stats line below (re-rendered only when one of its values changes)
        stats = (f"HP {self.player.hp}   Banana Power {self.player.banana_power}   "
                 f"Bananas {self.player.bananas}   "
                 f"Family {len(self.player.freed)}/5")
        if self._hud_stats_txt is None or self._hud_stats_str != stats:
            self._hud_stats_txt = self.small_font.render(stats, True, (235, 235, 220))
            self._hud_stats_str = stats
        hud.blit(self._hud_stats_txt, (stats_x, 8 + self._hud_name_txt.get_height() + 4))

        self.screen.blit(hud, (0, 0))

        now = pygame.time.get_ticks()
        if now < self.message_until and self.message:
            # the banner text only changes when a new message appears, so
            # the font render is cached across frames
            if self._msg_txt is None or self._msg_str != self.message:
                self._msg_txt = self.body_font.render(self.message, True, (235, 235, 220))
                self._msg_str = self.message
            msg = self._msg_txt
            bg = pygame.Surface((msg.get_width() + 16, msg.get_height() + 8))
            bg.fill((11, 15, 22))
            bg.set_alpha(210)
            self.screen.blit(bg, (SCREEN_W // 2 - bg.get_width() // 2,
                                 SCREEN_H - bg.get_height() - 10))
            self.screen.blit(msg, (SCREEN_W // 2 - msg.get_width() // 2,
                                  SCREEN_H - msg.get_height() - 6))

    def _title_static(self):
        """Pre-render everything on the title screen that never changes:
        gradient sky, title block, story panel and the scaled hero. Only
        the twinkling stars, swaying treeline and blinking prompt are
        drawn per frame on top."""
        if self._title_layer is not None:
            return self._title_layer
        layer = _gradient_surface(SCREEN_W, SCREEN_H, (10, 14, 26), (46, 74, 52))

        # --- title block: big gold pixel title, ornamental rule, tagline ---
        title = "MONKEY FAMILY UNITED"
        px = max(4, min(9, (SCREEN_W - 80) // (len(title) * 6)))
        title_h = 5 * px
        ty = max(40, SCREEN_H // 10)
        tw = text_width_px(title, px)
        draw_text_px(layer, title, SCREEN_W // 2 - tw // 2, ty, px, GOLD,
                     shadow=GOLD_SHADOW)

        sub = story.TITLE_TAGLINE.upper()
        spx = max(2, min(4, (SCREEN_W - 120) // (len(sub) * 6)))
        rule_y = ty + title_h + 16
        rule_w = min(tw, SCREEN_W - 160)
        mid = (GOLD[0] + GOLD_SHADOW[0]) // 2, (GOLD[1] + GOLD_SHADOW[1]) // 2, (GOLD[2] + GOLD_SHADOW[2]) // 2
        pygame.draw.rect(layer, GOLD_SHADOW,
                         (SCREEN_W // 2 - rule_w // 2, rule_y, rule_w, 2))
        pygame.draw.rect(layer, mid, (SCREEN_W // 2 - 3, rule_y - 2, 6, 6))
        sub_y = rule_y + 14
        subw = text_width_px(sub, spx)
        draw_text_px(layer, sub, SCREEN_W // 2 - subw // 2, sub_y, spx, CREAM,
                     shadow=(20, 26, 30))

        # --- story panel sits below the title block (never overlaps it) ---
        lines = story.TITLE_STORY.strip().split("\n")
        line_h = self.body_font.get_height() + 6
        panel_w = min(SCREEN_W - 160,
                      max(self.body_font.size(l)[0] for l in lines) + 56)
        panel_h = len(lines) * line_h + 28
        panel_y = sub_y + spx * 5 + 24
        layer.blit(_panel_surface(panel_w, panel_h),
                   (SCREEN_W // 2 - panel_w // 2, panel_y))
        y = panel_y + 14
        for line in lines:
            txt = self.body_font.render(line.strip(), True, CREAM)
            layer.blit(txt, txt.get_rect(center=(SCREEN_W // 2,
                                                 y + txt.get_height() // 2)))
            y += line_h

        # --- hero sprite standing on the bottom ground strip ---
        hero_src = self.bank.monkey_standing["right"]
        hero_scale = max(3, min(6, round(SCREEN_W / 240)))
        hero = pygame.transform.scale_by(hero_src, hero_scale)
        hero_cy = panel_y + panel_h + (SCREEN_H - 28 - (panel_y + panel_h)) // 2

        # star positions are fixed; the twinkle phase is computed per frame
        rng = _random.Random(7)
        stars = [(rng.randint(0, SCREEN_W - 4), rng.randint(0, SCREEN_H // 4),
                  rng.randint(0, 60)) for _ in range(80)]
        self._title_layer = (layer, hero, hero_cy, stars)
        return self._title_layer

    def draw_title(self):
        """Title screen, laid out top-to-bottom in fixed bands so elements
        never collide: starry sky, title block, hero on a ground strip,
        story panel, blinking prompt. The static layers are pre-rendered
        once; only stars, treeline sway and the prompt are drawn per frame."""
        screen = self.screen
        t = pygame.time.get_ticks() / 1000.0
        layer, hero, hero_cy, stars = self._title_static()
        screen.blit(layer, (0, 0))

        # --- starfield (deterministic, twinkles slightly; above the title
        #     block so stars never sit behind text) ---
        for sx, sy, tw in stars:
            if int(t * 2 + tw) % 7 == 0:
                pygame.draw.rect(screen, (240, 240, 255), (sx, sy, 3, 3))
            else:
                pygame.draw.rect(screen, (180, 195, 225), (sx, sy, 2, 2))

        # --- hero on a silhouette treeline at the bottom; the panel is
        #     already baked behind the trees so text stays legible ---
        for i in range(-20, SCREEN_W + 48, 56):
            h = 70 + int(18 * _math.sin(i * 0.04 + t))
            pygame.draw.rect(screen, (8, 16, 12), (i, SCREEN_H - h, 44, h))
            pygame.draw.polygon(screen, (8, 16, 12),
                                [(i - 8, SCREEN_H - h + 24), (i + 22, SCREEN_H - h - 34),
                                 (i + 52, SCREEN_H - h + 24)])
        pygame.draw.rect(screen, (6, 12, 9), (0, SCREEN_H - 28, SCREEN_W, 28))
        screen.blit(hero, hero.get_rect(center=(SCREEN_W // 2, hero_cy)))

        # --- blinking prompt on the ground strip ---
        self.title_blink += 1
        if (self.title_blink // 30) % 2 == 0:
            prompt = "PRESS ENTER TO BEGIN THE TRAIL"
            ppx = max(2, min(4, (SCREEN_W - 80) // (len(prompt) * 6)))
            pw = text_width_px(prompt, ppx)
            draw_text_px(screen, prompt, SCREEN_W // 2 - pw // 2, SCREEN_H - 40,
                         ppx, GOLD, shadow=(40, 28, 8))

    def draw_story(self):
        """Level intro card: chapter number badge, big gold title with an
        ornamental rule, and a bordered panel of wrapped body text sized so
        everything always fits above the prompt."""
        screen = self.screen
        lvl = story.LEVELS[self.level_index]
        self._draw_story_backdrop(lvl["theme"])  # cached per theme

        # --- chapter badge: small gold "CHAPTER n" label above the title ---
        chapter = f"CHAPTER {self.level_index + 1}"
        cpx = 2
        cw = text_width_px(chapter, cpx)
        chapter_y = max(36, SCREEN_H // 14)
        draw_text_px(screen, chapter, SCREEN_W // 2 - cw // 2, chapter_y,
                     cpx, CREAM, shadow=(20, 26, 30))

        # --- big gold title with a subtle shadow, in the pixel font so it
        #     matches the title-screen typography ---
        title_txt = lvl["name"].upper()
        tpx = max(3, min(7, (SCREEN_W - 120) // (len(title_txt) * 6)))
        title_h = 5 * tpx
        title_y = chapter_y + 5 * cpx + 14
        tw = text_width_px(title_txt, tpx)
        draw_text_px(screen, title_txt, SCREEN_W // 2 - tw // 2, title_y,
                     tpx, GOLD, shadow=GOLD_SHADOW)

        # --- ornamental rule under the title ---
        rule_y = title_y + title_h + 14
        rule_w = min(max(tw, 320), SCREEN_W - 200)
        mid = (GOLD[0] + GOLD_SHADOW[0]) // 2, (GOLD[1] + GOLD_SHADOW[1]) // 2, (GOLD[2] + GOLD_SHADOW[2]) // 2
        pygame.draw.rect(screen, GOLD_SHADOW,
                         (SCREEN_W // 2 - rule_w // 2, rule_y, rule_w, 2))
        pygame.draw.rect(screen, mid, (SCREEN_W // 2 - 3, rule_y - 2, 6, 6))

        # --- wrap body text into a centered column ---
        prompt_reserve = 72          # keep this band free for the prompt
        panel_x_margin = 120
        panel_w = min(SCREEN_W - 2 * panel_x_margin, 860)
        max_w = panel_w - 56         # panel padding
        avail_h = SCREEN_H - prompt_reserve - (rule_y + 24) - 24
        font = self.body_font

        # the wrapped, rendered panel only depends on the story text (and
        # the fixed layout above), so it is built once and re-blitted
        skey = (self.story_text, self.level_index)
        panel = self._story_panel.get(skey)
        if panel is None:
            lines = _wrap_text(self.story_text, font, max_w)
            line_h = font.get_height() + 6
            # if the intro is taller than the panel area, tighten the
            # leading; never exceed the available height (the panel is
            # clipped, not grown)
            if len(lines) * line_h + 32 > avail_h:
                line_h = max(14, (avail_h - 32) // max(1, len(lines)))
            panel_h = min(len(lines) * line_h + 32, avail_h)
            panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
            panel_surf.blit(_panel_surface(panel_w, panel_h), (0, 0))
            y = 16
            for ln in lines:
                if not ln:
                    y += line_h // 2
                    continue
                txt = font.render(ln, True, CREAM)
                panel_surf.blit(txt, (28, y))
                y += line_h
            self._story_panel[skey] = panel_surf
            panel = panel_surf
        panel_y = rule_y + 24
        screen.blit(panel, (SCREEN_W // 2 - panel_w // 2, panel_y))

        # --- blinking prompt ---
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            prompt = "PRESS ENTER TO CONTINUE"
            ppx = max(2, min(3, (SCREEN_W - 80) // (len(prompt) * 6)))
            pw = text_width_px(prompt, ppx)
            draw_text_px(screen, prompt, SCREEN_W // 2 - pw // 2,
                         SCREEN_H - 46, ppx, GOLD, shadow=(40, 28, 8))

    def _draw_story_backdrop(self, theme_name):
        """Blit the location-specific horizon behind the chapter card. The
        backdrop only depends on the theme, so it is painted once per theme
        into a cached surface and reused on every frame of the card."""
        cached = self._backdrop_cache.get(theme_name)
        if cached is None:
            cached = self._render_story_backdrop(theme_name)
            self._backdrop_cache[theme_name] = cached
        self.screen.blit(cached, (0, 0))

    def _render_story_backdrop(self, theme_name):
        """Paint the story backdrop for one theme into a fresh surface."""
        import random
        from .config import THEMES

        palette = THEMES[theme_name]
        sky = palette["sky"]
        ground = palette["wall"]
        screen = pygame.Surface((SCREEN_W, SCREEN_H))
        for y in range(0, SCREEN_H, 4):
            mix = y / SCREEN_H
            color = tuple(int(a + (b - a) * mix) for a, b in zip(sky, ground))
            pygame.draw.rect(screen, color, (0, y, SCREEN_W, 4))

        horizon = SCREEN_H * 2 // 3
        dark = tuple(channel // 2 for channel in ground)
        rng = random.Random(sum(ord(c) for c in theme_name) + 147)
        if theme_name == "jungle":
            for x in range(-30, SCREEN_W + 60, 76):
                height = rng.randint(120, 260)
                pygame.draw.rect(screen, (28, 44, 32),
                                 (x + 25, horizon - height // 2, 28, height // 2))
                pygame.draw.circle(screen, dark, (x + 40, horizon - height), 58)
                pygame.draw.circle(screen, palette["floor2"], (x + 16, horizon - height + 14), 34)
        elif theme_name == "village":
            for x in range(-10, SCREEN_W + 80, 112):
                width, height = 86, rng.randint(70, 130)
                pygame.draw.rect(screen, palette["floor"], (x, horizon - height, width, height))
                pygame.draw.polygon(screen, (116, 54, 46),
                                    [(x - 10, horizon - height), (x + width // 2, horizon - height - 54),
                                     (x + width + 10, horizon - height)])
                pygame.draw.rect(screen, (42, 34, 34),
                                 (x + width // 2 - 9, horizon - 36, 18, 36))
        elif theme_name == "castle":
            for x in range(-10, SCREEN_W + 90, 130):
                width, height = 88, rng.randint(130, 220)
                pygame.draw.rect(screen, dark, (x, horizon - height, width, height))
                pygame.draw.rect(screen, palette["wall2"], (x + 16, horizon - height + 26, 12, 24))
                for merlon in range(x, x + width, 28):
                    pygame.draw.rect(screen, dark, (merlon, horizon - height - 18, 16, 22))
        elif theme_name == "volcano":
            for x in range(-50, SCREEN_W + 100, 190):
                peak = horizon - rng.randint(150, 300)
                pygame.draw.polygon(screen, dark,
                                    [(x - 100, horizon), (x + 70, peak), (x + 230, horizon)])
                pygame.draw.line(screen, (204, 74, 42), (x + 70, peak + 30),
                                 (x + 90, horizon), 4)
        else:
            for x in range(0, SCREEN_W, 74):
                width, height = rng.randint(48, 70), rng.randint(130, 280)
                pygame.draw.rect(screen, dark, (x, horizon - height, width, height))
                for wx in range(x + 9, x + width - 6, 15):
                    for wy in range(horizon - height + 16, horizon - 18, 28):
                        if rng.random() < 0.62:
                            pygame.draw.rect(screen, (68, 142, 166), (wx, wy, 5, 8))

        pygame.draw.rect(screen, palette["floor"], (0, horizon, SCREEN_W, SCREEN_H - horizon))
        pygame.draw.line(screen, palette["floor2"], (0, horizon), (SCREEN_W, horizon), 5)
        haze = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        haze.fill((palette["sky"][0], palette["sky"][1], palette["sky"][2], 38))
        screen.blit(haze, (0, 0))
        return screen

    def draw_endscreen(self, title, color, hint):
        self.screen.fill((11, 15, 22))
        t = self.bank.font_big.render(title, True, color)
        h = self.bank.font_small.render(hint, True, (235, 235, 220))
        self.screen.blit(t, t.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 - 30)))
        self.screen.blit(h, h.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 + 20)))

    def draw_party(self):
        """Animated victory scene: the whole monkey family reunited, dancing
        in a ring under confetti, streamers and firework bursts."""
        import math as _math
        screen = self.screen
        t = pygame.time.get_ticks() / 1000.0

        # warm festive gradient background (pre-rendered once)
        if self._party_bg is None:
            bg = _gradient_surface(SCREEN_W, SCREEN_H, (40, 20, 60), (90, 60, 30))
            # ground band (party lawn)
            pygame.draw.rect(bg, (46, 82, 50), (0, SCREEN_H - 90, SCREEN_W, 90))
            pygame.draw.rect(bg, (58, 100, 60), (0, SCREEN_H - 90, SCREEN_W, 8))
            self._party_bg = bg
        screen.blit(self._party_bg, (0, 0))

        colors = [(226, 182, 66), (178, 54, 48), (90, 200, 230),
                  (110, 74, 140), (240, 228, 190)]

        # falling confetti (deterministic base positions, animated by time)
        if self._party_confetti is None:
            rng = _random.Random(99)
            self._party_confetti = [(rng.randint(0, SCREEN_W), rng.randint(0, SCREEN_H),
                                     rng.uniform(40, 120)) for _ in range(80)]
        for i, (cx0, cy0, speed) in enumerate(self._party_confetti):
            cy = (cy0 + int(t * speed)) % SCREEN_H
            col = colors[i % len(colors)]
            wob = int(6 * _math.sin(t * 3 + i))
            pygame.draw.rect(screen, col, (cx0 + wob, cy, 6, 6))

        # firework bursts (rings of dots expanding and fading; dots are
        # drawn straight onto the screen — no per-frame surface allocation)
        for f in range(3):
            period = 2.4
            phase = (t + f * 0.8) % period
            fx = SCREEN_W * (0.25 + 0.25 * f)
            fy = SCREEN_H * 0.28
            rad = int(phase * 120)
            alpha = max(0, 255 - int(phase * 120))
            col = colors[(f * 2) % len(colors)]
            for k in range(12):
                ang = k * (_math.pi / 6)
                px = int(fx + 4 + _math.cos(ang) * rad)
                py = int(fy + 4 + _math.sin(ang) * rad)
                pygame.draw.circle(screen, col + (min(255, alpha),), (px, py), 5)

        # bunting / streamers across the top
        for x in range(0, SCREEN_W, 40):
            sag = int(14 * _math.sin(x * 0.05 + t * 2))
            pygame.draw.rect(screen, colors[(x // 40) % len(colors)],
                             (x, 30 + sag, 20, 10))
        pygame.draw.line(screen, (240, 228, 190), (0, 30), (SCREEN_W, 30), 3)

        # the family dancing in a ring: hero + all five family members
        members = ["mother", "father", "sister", "brother", "baby"]
        ring_cx = SCREEN_W // 2
        ring_cy = SCREEN_H - 170
        # bounce each dancer on its own phase
        for i, member in enumerate(members):
            ang = t * 1.2 + i * (2 * _math.pi / len(members))
            mx = ring_cx + int(_math.cos(ang) * 130)
            my = ring_cy + int(_math.sin(ang) * 40)
            bounce = int(abs(_math.sin(t * 6 + i)) * 14)
            surf = self.bank.family[member]["down"]
            screen.blit(surf, (mx - surf.get_width() // 2,
                               my - surf.get_height() // 2 - bounce))
        # the hero dances in the middle, biggest bounce
        hero = self.bank.monkey_standing["down"]
        hb = int(abs(_math.sin(t * 7)) * 22)
        screen.blit(hero, (ring_cx - hero.get_width() // 2,
                           ring_cy - hero.get_height() // 2 - hb - 10))

        # title + hint
        title = "THE FAMILY IS REUNITED!"
        px = 6
        tw = text_width_px(title, px)
        draw_text_px(screen, title, SCREEN_W // 2 - tw // 2, 70, px,
                     (226, 182, 66), shadow=(70, 46, 12))
        sub = "THE MOON BANANA'S WISH WAS GRANTED"
        spx = 3
        sw = text_width_px(sub, spx)
        draw_text_px(screen, sub, SCREEN_W // 2 - sw // 2, 70 + 6 * px + 14,
                     spx, (235, 235, 220), shadow=(20, 26, 30))

        blink = int(t * 2) % 2 == 0
        if blink:
            prompt = "PRESS ENTER TO CONTINUE"
            ppx = 3
            pw = text_width_px(prompt, ppx)
            draw_text_px(screen, prompt, SCREEN_W // 2 - pw // 2, SCREEN_H - 40,
                         ppx, (226, 182, 66), shadow=(40, 28, 8))

    # ------------------------------------------------------------------
    # Victory cutscene: family reunion in a field -> walk home to the yurt
    # -> "THE END". Timeline (seconds):
    #   0-6   field reunion (party scene)
    #   6-12  the family walks home across the field
    #   12-17 at the yurt: everyone gathers, scene fades
    #   17+   "THE END" — press ENTER to exit the game
    # ------------------------------------------------------------------
    def draw_victory(self):
        t = pygame.time.get_ticks() / 1000.0
        elapsed = t - self.cutscene_start if self.cutscene_start else 0.0
        if elapsed < 6.0:
            self.draw_party()
        elif elapsed < 17.0:
            self.draw_homecoming(elapsed)
        else:
            self.draw_the_end()

    def draw_homecoming(self, elapsed):
        """The family treks across a sunny field toward their home yurt."""
        import math as _math
        screen = self.screen
        t = elapsed

        # sky, sun, field, path and yurt are static: pre-rendered once
        if self._home_bg is None:
            bg = _gradient_surface(SCREEN_W, SCREEN_H, (120, 170, 220), (240, 200, 130))
            # sun
            pygame.draw.circle(bg, (255, 230, 140), (SCREEN_W - 140, 120), 56)
            pygame.draw.circle(bg, (255, 245, 200), (SCREEN_W - 140, 120), 40)
            # rolling field
            ground_y = SCREEN_H - 150
            pygame.draw.rect(bg, (96, 138, 74), (0, ground_y, SCREEN_W, SCREEN_H - ground_y))
            pygame.draw.rect(bg, (120, 160, 88), (0, ground_y, SCREEN_W, 10))
            # dirt path leading to the yurt
            path_cx = SCREEN_W - 220
            for y in range(ground_y, SCREEN_H, 6):
                f = (y - ground_y) / max(1, SCREEN_H - ground_y)
                w = int(40 + 200 * f)
                pygame.draw.rect(bg, (168, 140, 90), (path_cx - w // 2, y, w, 6))
            # the family home: a yurt at the end of the path (scaled once)
            yurt = self.bank.yurt
            self._big_yurt = pygame.transform.scale(
                yurt, (yurt.get_width() * 4, yurt.get_height() * 4))
            bg.blit(self._big_yurt, (path_cx - self._big_yurt.get_width() // 2,
                                     ground_y - self._big_yurt.get_height() + 40))
            # grass tuft + flower base positions (deterministic; sway per frame)
            rng = _random.Random(7)
            self._home_tufts = [(rng.randint(0, SCREEN_W - 8),
                                 rng.randint(ground_y + 14, SCREEN_H - 14))
                                for _ in range(60)]
            self._home_bg = bg
        screen.blit(self._home_bg, (0, 0))
        ground_y = SCREEN_H - 150

        # swaying grass tufts + flowers on top of the pre-rendered field
        for i, (gx, gy) in enumerate(self._home_tufts):
            sway = int(3 * _math.sin(t * 2 + i))
            pygame.draw.rect(screen, (58, 100, 60), (gx + sway, gy, 4, 10))
            if i % 5 == 0:
                pygame.draw.circle(screen, (226, 182, 66), (gx + 2, gy - 4), 4)

        # the family walks home, single file, toward the yurt.
        # progress 0..1 over the 6 second walk phase
        prog = min(1.0, max(0.0, (t - 6.0) / 6.0))
        members = ["mother", "father", "sister", "brother", "baby"]
        start_x = 60                      # they enter from the left edge
        # once home everyone lines up in a row across the field, in front
        # of the yurt, spread evenly over the middle of the screen
        row_left = SCREEN_W // 2 - 5 * 110
        for i, member in enumerate(members):
            lead = i * 0.06                # stagger each family member
            mp = min(1.0, max(0.0, (prog - lead) / (1.0 - lead)))
            mx = int(start_x + (row_left + i * 110 - start_x) * mp)
            bounce = int(abs(_math.sin(t * 6 + i)) * 6) if mp < 1.0 else 0
            surf = self.bank.family[member]["right"]
            home_y = ground_y - surf.get_height() - bounce
            if mp >= 1.0:
                home_y = ground_y - surf.get_height() - 8
            screen.blit(surf, (mx, home_y))

        # the hero leads the way, facing home
        hero = self.bank.monkey_standing["right"]
        hprog = min(1.0, prog * 1.15)
        hx = int(start_x - 40 + (row_left - 120 - start_x + 40) * hprog)
        hb = int(abs(_math.sin(t * 7)) * 8) if hprog < 1.0 else 0
        hy = ground_y - hero.get_height() - hb - 6
        if hprog >= 1.0:
            hy = ground_y - hero.get_height() - 8
        screen.blit(hero, (hx, hy))

        # caption
        caption = "AT LAST, THE FAMILY IS HEADED HOME"
        cpx = 3
        cw = text_width_px(caption, cpx)
        draw_text_px(screen, caption, SCREEN_W // 2 - cw // 2, 60, cpx,
                     (235, 235, 220), shadow=(30, 40, 60))

    def draw_the_end(self):
        """Final screen: 'THE END' centered; ENTER exits the game."""
        screen = self.screen
        t = pygame.time.get_ticks() / 1000.0
        screen.fill((11, 15, 22))

        # gentle starfield (base positions seeded once; twinkle per frame)
        if self._end_stars is None:
            rng = _random.Random(5)
            self._end_stars = [(rng.randint(0, SCREEN_W), rng.randint(0, SCREEN_H))
                               for _ in range(70)]
        sin = _math.sin
        for i, (sx, sy) in enumerate(self._end_stars):
            tw = 0.5 + 0.5 * sin(t * 2 + i)
            col = (int(120 + 115 * tw),) * 3
            pygame.draw.rect(screen, col, (sx, sy, 3, 3))

        title = "THE END"
        px = 10
        tw = text_width_px(title, px)
        draw_text_px(screen, title, SCREEN_W // 2 - tw // 2, SCREEN_H // 2 - 5 * px,
                     px, (226, 182, 66), shadow=(70, 46, 12))

        sub = "THE MONKEY FAMILY IS SAFE AT HOME"
        spx = 3
        sw = text_width_px(sub, spx)
        draw_text_px(screen, sub, SCREEN_W // 2 - sw // 2,
                     SCREEN_H // 2 + 4 * px + 20, spx,
                     (235, 235, 220), shadow=(20, 26, 30))

        if int(t * 2) % 2 == 0:
            prompt = "PRESS ENTER TO EXIT"
            ppx = 3
            pw = text_width_px(prompt, ppx)
            draw_text_px(screen, prompt, SCREEN_W // 2 - pw // 2, SCREEN_H - 60,
                         ppx, (226, 182, 66), shadow=(40, 28, 8))