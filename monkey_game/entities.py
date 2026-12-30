"""Game entities: the monkey hero, poachers, projectiles, pickups.

- `Monkey`: the hero. 8-way movement (holding two movement keys records an
  8-way `move_dir`, which is what makes diagonal coconut throws possible),
  wall-sliding collision, soft-ground slowing, and `hurt`/`heal` with a
  1-second invulnerability blink. He carries 20 max HP and the Banana Power
  meter, which `Game.coconut_damage` turns into stronger coconuts.
- `Poacher`: one class for all three threat levels, split by `weapon`.
  Melee foes patrol slowly and chase at MELEE_CHASE_SPEED, swinging from a
  standoff (MELEE_ATTACK_WINDOW, shared with the game's strike check) and
  walking to the nearest open tile beside the hero when they cannot reach him
  — that is what keeps a foe from wedging diagonally forever. Ranged foes see
  twice as far and KEEP MOVING while they shoot: they advance at
  RANGED_CHASE_SPEED (every boss moves on foot while shooting, at a fraction
  of the hero's current pace so he can always escape), hold at melee reach
  instead of walking into him, and resume patrolling once he leaves the
  sightline. The boss wields both. Every poacher is also slowed by SOFT
  GROUND — its own tile's `terrain_speed_scale` caps each step — so a hero
  wading a river or trudging sand is never outsprinted by the foes closing on
  him. Their HP is fixed per weapon class; their bullet DAMAGE is what scales
  with the level (`Game.load_level` overwrites `Poacher.attack`).
- `Coconut` / `Bullet`: straight-line projectiles with a tile-based range cap
  (diagonals capped slightly shorter than cardinals), consumed by walls or by
  the first target they hit.
- `Animal`: harmless themed critters that amble around; off-screen ones idle.

`blocks_tile` is the single walkability test used by everything here.
"""

import math
import random

import pygame

from .config import (SOLID_TILES, TILE, SCALE, PLAYER_SPEED,
                     ENEMY_PATROL_SPEED, ENEMY_CHASE_SPEED, MELEE_CHASE_SPEED,
                     RANGED_CHASE_SPEED,
                     ANIMAL_SPEED,
                     MELEE_MAX_HP, RANGED_MAX_HP, BOSS_MAX_HP,
                     WATER, SLOW_TILES, WATER_SLOW_FACTOR,
                     ENEMY_ATTACK_REACH, MELEE_ATTACK_WINDOW,
                     CHASE_SPEED_FRACTION,
                     MELEE_SIGHT_RANGE, RANGED_SIGHT_RANGE, BULLET_RANGE_TILES)

SPRITE_SIZE = TILE * SCALE  # on-screen tile size (96 px with SCALE=6)

# melee attack range: the hero's half-width plus the standoff margin, so a
# chasing machete poacher stops just outside the hero's body
MELEE_ATTACK_RANGE = ENEMY_ATTACK_REACH + SPRITE_SIZE // 2

# Diagonal throws fly sqrt(2) x further in each axis for the same flight
# distance, so the range gate uses Euclidean distance from the launch point.
COCONUT_DIAG_RANGE = 0.95

DIR_VECTORS = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}

# Diagonal (8-way) throw directions: unit vectors, used when the hero moves
# diagonally so his coconuts fly along the actual movement direction.
DIAG_DIR_VECTORS = {
    "up-left": (-0.7071, -0.7071),
    "up-right": (0.7071, -0.7071),
    "down-left": (-0.7071, 0.7071),
    "down-right": (0.7071, 0.7071),
}


def tile_rect(y, x):
    # pygame.Rect takes (left, top, width, height): x is the column, y the row
    return pygame.Rect(x * SPRITE_SIZE, y * SPRITE_SIZE, SPRITE_SIZE, SPRITE_SIZE)


def blocks_tile(rect, grid):
    """True if rect overlaps a solid tile or leaves the map bounds."""
    if rect.left < 0 or rect.top < 0 or rect.right > len(grid[0]) * SPRITE_SIZE \
            or rect.bottom > len(grid) * SPRITE_SIZE:
        return True
    ty0, ty1 = rect.top // SPRITE_SIZE, (rect.bottom - 1) // SPRITE_SIZE
    tx0, tx1 = rect.left // SPRITE_SIZE, (rect.right - 1) // SPRITE_SIZE
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            if grid[ty][tx] in SOLID_TILES:
                return True
    return False


class Entity(pygame.sprite.Sprite):
    """Base entity with float-accumulated, wall-sliding movement."""

    def __init__(self, game, ty, tx):
        super().__init__()
        self.game = game
        self.rect = tile_rect(ty, tx).copy()
        self.dir = "down"
        self._fx = 0.0
        self._fy = 0.0

    def slide(self, dx, dy, grid, extra_solids=(), speed_scale=1.0):
        """Move with wall sliding. `extra_solids` is an iterable of rects
        (cages, enemies) that also block movement.

        `speed_scale` is the fraction of the requested delta actually spent on
        movement (1.0 = all of it). It lets an AI slow a step down for the
        ground it is standing on WITHOUT changing the step's direction: the
        leftover of each axis is kept in the sub-tile remainder (`_fx`/`_fy`)
        and picked up on later frames, so the entity still travels exactly
        along the intended heading. Wall blocks spend their whole axis step
        and clear the remainder for that axis."""
        self._fx += dx * speed_scale
        self._fy += dy * speed_scale
        ix = int(self._fx)
        iy = int(self._fy)
        self._fx -= ix
        self._fy -= iy

        def blocked(rect):
            if blocks_tile(rect, grid):
                return True
            for solid in extra_solids:
                if rect.colliderect(solid):
                    return True
            return False

        if ix:
            new = self.rect.move(ix, 0)
            if not blocked(new):
                self.rect.left = new.left
                self.rect.right = new.right
            else:
                self._fx = 0.0
        if iy:
            new = self.rect.move(0, iy)
            if not blocked(new):
                self.rect.top = new.top
                self.rect.bottom = new.bottom
            else:
                self._fy = 0.0

    def terrain_speed_scale(self, grid):
        """Fraction of full speed this entity's CURRENT tile allows:
        `WATER_SLOW_FACTOR` while standing on soft ground (water, swamp, sand,
        mud), 1.0 on solid footing. Used to slow a chasing foe down to the
        pace the terrain allows."""
        return WATER_SLOW_FACTOR if self.on_slow_tile(grid) else 1.0

    @property
    def tile_pos(self):
        return (self.rect.centery // SPRITE_SIZE, self.rect.centerx // SPRITE_SIZE)

    def on_water(self, grid):
        """True if the entity's rect overlaps any WATER tile — the hero wades
        or swims over water (slowly), so it is not solid."""
        ty0, ty1 = self.rect.top // SPRITE_SIZE, (self.rect.bottom - 1) // SPRITE_SIZE
        tx0, tx1 = self.rect.left // SPRITE_SIZE, (self.rect.right - 1) // SPRITE_SIZE
        return any(grid[ty][tx] == WATER
                   for ty in range(ty0, ty1 + 1)
                   for tx in range(tx0, tx1 + 1))

    def on_slow_tile(self, grid):
        """True if this entity's rect overlaps any soft/slow ground tile:
        water plus the swamp, sand and mud surfaces stamped by the level
        builder. Movement over any of them is slowed by WATER_SLOW_FACTOR
        (50%) — for the hero and for the poachers closing on him alike."""
        ty0, ty1 = self.rect.top // SPRITE_SIZE, (self.rect.bottom - 1) // SPRITE_SIZE
        tx0, tx1 = self.rect.left // SPRITE_SIZE, (self.rect.right - 1) // SPRITE_SIZE
        return any(grid[ty][tx] in SLOW_TILES
                   for ty in range(ty0, ty1 + 1)
                   for tx in range(tx0, tx1 + 1))


class Monkey(Entity):
    """The hero: a young monkey with a light peach face and a slim body."""

    def __init__(self, game, ty, tx):
        super().__init__(game, ty, tx)
        self.max_hp = 20
        self.hp = 20
        # "Banana Power": grows with every banana and every poacher beaten.
        # Every 10 points make coconut throws hit 1.5x harder (see
        # Game.coconut_damage). It carries over between levels — the game
        # copies it onto the new hero in Game.load_level.
        self.banana_power = 0
        self.bananas = 0
        self.freed = []          # list of family member ids rescued so far
        self.inv_until = 0
        self.walk_anim = 0.0
        self.anim_frame = 0      # walk animation frame (0..3)
        # The direction the hero is actually MOVING this frame, one of the 4
        # cardinals or the 4 diagonals ("up-left", ...). Updated by update();
        # Game.throw_coconut reads it so diagonal movement throws diagonal
        # coconuts. Defaults to the facing direction ("down") when standing.
        self.move_dir = "down"

    @property
    def hearts(self):
        """Hearts for the HUD: each heart = 4 HP."""
        return self.hp / 4.0

    def hurt(self, amount, now=0):
        if now < self.inv_until:
            return False
        self.hp = max(0, self.hp - amount)
        self.inv_until = now + 1000
        return True

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + amount)

    def update(self, dt, keys, grid, extra_solids=()):
        # wading/swimming over water or trudging swamp/sand/mud slows the
        # hero to a fraction of full speed
        speed = PLAYER_SPEED
        if self.on_slow_tile(grid):
            speed *= WATER_SLOW_FACTOR
        vx = vy = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            vx = -speed
            self.dir = "left"
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            vx = speed
            self.dir = "right"
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            vy = -speed
            self.dir = "up"
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            vy = speed
            self.dir = "down"

        moved = False
        if vx or vy:
            before = self.rect.topleft
            self.slide(vx * dt, vy * dt, grid, extra_solids)
            moved = self.rect.topleft != before
            # 8-way movement direction for diagonal coconut throws: both
            # axes held -> diagonal, one axis -> cardinal
            if vx and vy:
                vert = "up" if vy < 0 else "down"
                horiz = "left" if vx < 0 else "right"
                self.move_dir = vert + "-" + horiz
            elif vx:
                self.move_dir = "left" if vx < 0 else "right"
            else:
                self.move_dir = "up" if vy < 0 else "down"
        if moved:
            self.walk_anim += dt * 10
            self.anim_frame = int(self.walk_anim) % 4
        else:
            self.anim_frame = 0
            # standing still: keep facing, throw along the facing direction
            self.move_dir = self.dir

    def draw(self, surface, bank, cam_x=0, cam_y=0):
        now = pygame.time.get_ticks()
        if now < self.inv_until and (now // 80) % 2 == 0:
            return  # blink while invulnerable
        surf = bank.monkey[(self.dir, self.anim_frame)]
        # 4x-pixel sprites are larger than the tile: centre on the entity.
        # Frames 1-3 read as stride/bob/tail-flick: the bob frames are
        # already taller (shifted down), the stride frame is lifted so the
        # feet visibly step.
        lift = 1 if self.anim_frame == 1 else 0
        screen_rect = surf.get_rect(center=self.rect.center)
        surface.blit(surf, (screen_rect.x - cam_x,
                            screen_rect.y - lift - cam_y))


class Poacher(Entity):
    """Enemy: wanders its tile neighbourhood, chases the monkey when close.

    Weapon types:
      0 = machete (melee; the majority of enemies) — contact damage
      1 = rifle (ranged; a few enemies) — fires bullets at the player
      2 = boss (both): rifle AND a large sword; spawns at the level's end
    """

    WEAPON_MACHETE = 0
    WEAPON_RIFLE = 1
    WEAPON_BOSS = 2

    # HP per weapon class: a base-damage hero hit costs 1, so at base damage
    # melee falls in 2 hits, ranged in 3 and bosses soak 4. Enemy HP is
    # float-based, so a Banana-Power-boosted hit (see Game.coconut_damage)
    # takes a partial pip instead of a whole one.
    MAX_HP_BY_WEAPON = {WEAPON_MACHETE: MELEE_MAX_HP,
                        WEAPON_RIFLE: RANGED_MAX_HP,
                        WEAPON_BOSS: BOSS_MAX_HP}

    def __init__(self, game, ty, tx, theme_name="jungle", weapon=WEAPON_MACHETE):
        super().__init__(game, ty, tx)
        self.theme_name = theme_name
        self.weapon = weapon
        self.is_boss = weapon == self.WEAPON_BOSS
        self.max_hp = self.MAX_HP_BY_WEAPON[weapon]
        self.hp = self.max_hp
        # raw bullet damage; Game.load_level overwrites this with a
        # level-scaled value (2 + level_index, 3 + level_index for a boss)
        # and Game.enemy_damage then scales it by the contact-damage option
        self.attack = 3
        self.dead = False
        self.state = "patrol"
        # deterministic per-enemy RNG so behaviour is reproducible (the global
        # random module is seeded differently in every process)
        self._rng = random.Random((ty * 7919 + tx * 104729) & 0xFFFFFFFF)
        self.wander_dir = self._rng.choice(list(DIR_VECTORS))
        self.wander_until = 0
        self.anim = self._rng.random() * 10
        self.anim_frame = 0        # walk-cycle frame (0..2), 0 when still
        # ranged attack bookkeeping
        self.next_shot = 0
        self.shot_cooldown = 1400 if not self.is_boss else 900  # ms between shots

    def hit(self, damage=1):
        """Apply damage; return True if this blow was fatal."""
        self.hp = max(0, self.hp - damage)
        return self.hp <= 0

    def fire_bullet(self, player_rect, now):
        """Spawn a bullet heading toward the player (ranged weapons only)."""
        if self.weapon == self.WEAPON_MACHETE:
            return
        mx, my = self.rect.center
        px, py = player_rect.center
        dx, dy = px - mx, py - my
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        bullet = Bullet(self.game, mx, my, dx / length, dy / length, self.attack)
        self.game.bullets.append(bullet)
        # face the player after shooting
        if abs(dx) > abs(dy):
            self.dir = "right" if dx > 0 else "left"
        else:
            self.dir = "down" if dy > 0 else "up"

    def update(self, dt, player_rect, grid, now, player=None):
        if self.dead:
            return
        # the caller (the game loop) keeps the poachers' rects out of the
        # hero's body; direct callers that don't need that (tests, cutscenes)
        # can opt out
        avoid_hero = player is not None

        mx, my = self.rect.center
        px, py = player_rect.center
        dist = math.hypot(px - mx, py - my)
        # Ranged poachers (rifles, and the rifle half of the boss) SEE the
        # hero from twice as far as melee foes — and they KEEP MOVING while
        # they shoot: they advance on him at the ranged pace, backing off the
        # moment he closes to melee reach (so a shooting foe never ends up
        # standing inside the hero's body trading blows). Melee foes lunge
        # within the short melee radius.
        ranged = self.weapon != self.WEAPON_MACHETE
        sight = self._sight_range(ranged)
        spotted = dist < sight
        self.state = ("patrol" if not spotted else
                      ("shoot" if ranged else "chase"))

        if ranged and spotted:
            # shoot ON THE MOVE: face the hero, step at the ranged chase
            # pace, and fire on cooldown. Advancing is gated at melee reach
            # (the same standoff a melee foe holds at) so a rifle foe stays
            # out of the hero's body while it keeps shooting.
            if abs(px - mx) >= abs(py - my):
                self.dir = "right" if px > mx else "left"
            else:
                self.dir = "down" if py > my else "up"
            if now >= self.next_shot:
                self.next_shot = now + self.shot_cooldown
                self.fire_bullet(player_rect, now)
            # advance while shooting, unless the hero is already inside the
            # standoff — then hold position and keep firing
            if dist > MELEE_ATTACK_RANGE:
                if self.is_boss:
                    # every boss (all five levels) moves under fire at the
                    # hero-relative pace so it can never be pinned in place
                    speed = (self._hero_speed(player)
                             * CHASE_SPEED_FRACTION
                             * self.game.enemy_speed_scale)
                else:
                    speed = RANGED_CHASE_SPEED * self.game.enemy_speed_scale
                gx, gy = px - mx, py - my
                length = max(1.0, math.hypot(gx, gy))
                vx = gx / length * speed
                vy = gy / length * speed
            else:
                vx = vy = 0.0
            before = self.rect.topleft
            self.slide(vx * dt, vy * dt, grid,
                       (player_rect,) if avoid_hero else (),
                       speed_scale=self.terrain_speed_scale(grid))
            if self.rect.topleft != before:
                self.anim += dt * 8
                self.anim_frame = int(self.anim) % 3  # walk cycle
            else:
                self.anim_frame = 0
            return

        # chasing is computed relative to the hero's ACTUAL pace (terrain
        # penalties included), so a chasing poacher is always a little
        # slower than the hero — even while he wades or trudges. The pace
        # itself carries the difficulty's ENEMY SPEED option (1.0 on Normal).
        melee = self.weapon != self.WEAPON_RIFLE
        speed_scale = self.game.enemy_speed_scale
        if spotted:
            if melee:
                # melee foes charge at half the hero's walking pace — slower
                # than the ranged rifle foes they escort — so a determined
                # hero always outpaces a machete charge
                speed = MELEE_CHASE_SPEED * speed_scale
                # The attack window is wider than the chase standoff: a foe
                # hovering at the standoff distance still attacks (instead of
                # getting stuck just out of range), and once the hero drifts
                # inside the window the foe plants and swings instead of
                # circling him.
                if dist < MELEE_ATTACK_WINDOW:
                    self.state = "attack"
                    if abs(px - mx) >= abs(py - my):
                        self.dir = "right" if px > mx else "left"
                    else:
                        self.dir = "down" if py > my else "up"
                    self.anim += dt * 8
                    self.anim_frame = int(self.anim) % 3  # swing cycle
                    return
                # Outside the swing window a melee foe steers to the nearest
                # OPEN tile beside the hero instead of straight at his
                # center: the direct approach gets wedged against the hero's
                # body rect (an extra solid below), which is how a foe could
                # hover diagonally from him forever without ever closing into
                # the window. Snapping to a tile center adjacent to the hero's
                # tile gives a clear path that actually lands inside the swing
                # window.
                hx_tile = px // SPRITE_SIZE
                hy_tile = py // SPRITE_SIZE
                best = None
                for oy in (-1, 0, 1):
                    for ox in (-1, 0, 1):
                        if ox == 0 and oy == 0:
                            continue
                        nty, ntx = hy_tile + oy, hx_tile + ox
                        n = tile_rect(nty, ntx)
                        if blocks_tile(n, grid):
                            continue
                        cx = n.centerx
                        cy = n.centery
                        d2 = (cx - mx) ** 2 + (cy - my) ** 2
                        if best is None or d2 < best[0]:
                            best = (d2, cx, cy)
                if best is not None:
                    tx, ty = best[1], best[2]
            else:
                speed = (self._hero_speed(player) * CHASE_SPEED_FRACTION
                         * speed_scale)
                tx, ty = px, py
        else:
            speed = ENEMY_PATROL_SPEED * speed_scale
            if now > self.wander_until:
                self.wander_dir = self._rng.choice(list(DIR_VECTORS))
                self.wander_until = now + self._rng.randint(600, 1800)
            vx, vy = DIR_VECTORS[self.wander_dir]
            tx = mx + vx * SPRITE_SIZE
            ty = my + vy * SPRITE_SIZE

        dx, dy = tx - mx, ty - my
        length = max(1.0, math.hypot(dx, dy))
        vx = dx / length * speed
        vy = dy / length * speed

        if abs(vx) > abs(vy):
            self.dir = "right" if vx > 0 else "left"
        elif vy:
            self.dir = "down" if vy > 0 else "up"

        before = self.rect.topleft
        # chase steps never walk into the hero's tile: the hero's body acts
        # as a solid while closing in, so a poacher slides around him (or
        # stops at melee reach) instead of overlapping his sprite
        solids = (player_rect,) if (avoid_hero and spotted) else ()
        self.slide(vx * dt, vy * dt, grid, solids,
                   speed_scale=self.terrain_speed_scale(grid))
        if avoid_hero and spotted and \
                self.rect.colliderect(player_rect.inflate(2, 2)):
            # already inside the hero's body (knockback, spawn, or the hero
            # walking into the poacher): hold the overlap out instead of
            # letting the chase shove the poacher through him
            gap_x = mx - px
            gap_y = my - py
            gap = max(1.0, math.hypot(gap_x, gap_y))
            push = ENEMY_ATTACK_REACH - gap
            if push > 0:
                mx = self.rect.centerx + gap_x / gap * push
                my = self.rect.centery + gap_y / gap * push
                self.rect.center = (mx, my)
        # only advance the gait while the poacher actually moves
        if self.rect.topleft != before:
            self.anim += dt * 8
            self.anim_frame = int(self.anim) % 3
        else:
            self.anim_frame = 0

    def _sight_range(self, ranged=False):
        """Distance at which this foe notices the hero, in pixels.

        Ranged foes see from twice as far as melee ones (a rifle scope), and
        the difficulty options scale BOTH radii together so the ratio the AI
        is tuned around never changes: only how far down the trail a poacher
        spots you does."""
        base = RANGED_SIGHT_RANGE if ranged else MELEE_SIGHT_RANGE
        return base * self.game.enemy_sight_scale

    def _hero_speed(self, player):
        """The hero's CURRENT movement speed in px/s, including the terrain
        penalty (wading/trudging halves it) — the baseline a chasing poacher
        is compared against so the hero always stays slightly faster. `player`
        is the hero Monkey driving the frame (None -> plain walk speed)."""
        if player is None:
            return PLAYER_SPEED / CHASE_SPEED_FRACTION
        slowed = player.on_slow_tile(self.game.grid)
        return max(1.0, PLAYER_SPEED * (WATER_SLOW_FACTOR if slowed else 1.0))

    def draw(self, surface, bank, cam_x=0, cam_y=0):
        if self.dead:
            return
        if self.is_boss:
            surf = bank.boss[(self.dir, self.anim_frame % 3)]
        else:
            surf = bank.poacher[self.theme_name][(self.weapon, self.dir,
                                                  self.anim_frame % 3)]
        lift = 1 if self.anim_frame in (1, 2) else 0
        screen_rect = surf.get_rect(center=self.rect.center)
        surface.blit(surf, (screen_rect.x - cam_x,
                            screen_rect.y - lift - cam_y))
        self.draw_health_bar(surface, cam_x, cam_y, screen_rect)

    def draw_health_bar(self, surface, cam_x, cam_y, screen_rect):
        """Small health bar floating above the enemy's head: one pip per
        hit the hero still has to land (dark = remaining damage)."""
        if self.dead or self.hp <= 0 or self.hp >= self.max_hp:
            return  # pristine enemies stay clean; bar shows after first hit
        bar_w = 34 if self.is_boss else 24
        bar_h = 4
        bx = screen_rect.centerx - bar_w // 2 - cam_x
        by = screen_rect.top - 8 - cam_y
        if by < 0 or bx + bar_w < 0 or bx > surface.get_width():
            return
        pygame.draw.rect(surface, (20, 12, 12), (bx, by, bar_w, bar_h))
        fill_w = int(round(bar_w * self.hp / self.max_hp))
        if fill_w > 0:
            frac = self.hp / self.max_hp
            color = ((60, 200, 60) if frac > 0.5
                     else (220, 190, 40) if frac > 0.25
                     else (220, 60, 40))
            pygame.draw.rect(surface, color, (bx, by, fill_w, bar_h))
        pygame.draw.rect(surface, (0, 0, 0), (bx, by, bar_w, bar_h), 1)


class Bullet(pygame.sprite.Sprite):
    """A rifle bullet fired by a ranged poacher (or the boss). Flies in a
    straight line; damages the hero on contact and dies on walls."""

    SPEED = 8.0  # tiles per second
    # bullets die after this many tiles of flight: a rifle-scope shot that
    # never finds its mark just drops, keeping the fight within the shooter's
    # sightline instead of sniping across the whole level
    RANGE_TILES = BULLET_RANGE_TILES

    def __init__(self, game, cx, cy, dx, dy, damage):
        super().__init__()
        self.game = game
        self.damage = damage
        self.dead = False
        self.rect = pygame.Rect(0, 0, max(6, SPRITE_SIZE // 4), max(6, SPRITE_SIZE // 4))
        self.rect.center = (cx, cy)
        self._start_x, self._start_y = cx, cy
        self._vx = dx * self.SPEED * SPRITE_SIZE
        self._vy = dy * self.SPEED * SPRITE_SIZE
        self._max_dist = self.RANGE_TILES * SPRITE_SIZE

    def update(self, dt, grid):
        """Move; True when it leaves the board, hits a wall, or runs out
        of range (measured exactly from the muzzle, like the coconut)."""
        if self.dead:
            return True
        steps = max(1, int(abs(self._vx * dt) + abs(self._vy * dt)))
        sx = self._vx * dt / steps
        sy = self._vy * dt / steps
        for _ in range(steps):
            new = self.rect.move(int(round(sx)), int(round(sy)))
            if blocks_tile(new, grid):
                self.dead = True
                return True
            self.rect = new
        dx = self.rect.centerx - self._start_x
        dy = self.rect.centery - self._start_y
        if dx * dx + dy * dy >= self._max_dist * self._max_dist:
            self.dead = True
            return True
        return False

    def draw(self, surface, bank, cam_x=0, cam_y=0):
        if self.dead:
            return
        surf = bank.bullet
        screen_rect = surf.get_rect(center=self.rect.center)
        surface.blit(surf, (screen_rect.x - cam_x, screen_rect.y - cam_y))


class Coconut(pygame.sprite.Sprite):
    """A thrown coconut projectile (Zelda-style attack). Flies straight in
    the direction the hero is throwing — one of the 4 cardinal directions,
    or a diagonal (up-left/up-right/down-left/down-right) when he moves
    diagonally; damages the first poacher it hits and is consumed by walls or
    when its range runs out."""

    SPEED = 18.0  # tiles per second (3x the original 6)
    RANGE_TILES = 15  # maximum flight distance in tiles

    def __init__(self, game, ty, tx, direction):
        super().__init__()
        self.game = game
        self.direction = direction
        self.rect = tile_rect(ty, tx).copy()
        # projectile is smaller than a tile
        self.rect.inflate_ip(-SPRITE_SIZE // 2, -SPRITE_SIZE // 2)
        # launch from the center of the throwing player's sprite (the tile
        # rect is only the fallback before the first update wires it up)
        player = getattr(game, "player", None)
        if player is not None:
            self.rect.center = player.rect.center
        self.dead = False
        # launch origin, so the range gate measures exact flight distance
        self._start_x, self._start_y = self.rect.center
        # sub-tile offset left over from integer pixel stepping
        self._rem_x = 0.0
        self._rem_y = 0.0
        if direction in DIAG_DIR_VECTORS:
            vx, vy = DIAG_DIR_VECTORS[direction]
        else:
            vx, vy = DIR_VECTORS[direction]
        self._vx = vx * self.SPEED * SPRITE_SIZE
        self._vy = vy * self.SPEED * SPRITE_SIZE
        self.spin = 0.0

    def update(self, dt, grid):
        """Move; return True when it hits a poacher (caller removes it)."""
        if self.dead:
            return False
        self.spin += dt * 12
        # move in whole-pixel steps with wall sliding
        steps = max(1, int(abs(self._vx * dt) + abs(self._vy * dt)))
        sx = self._vx * dt / steps
        sy = self._vy * dt / steps
        for _ in range(steps):
            self._rem_x += sx
            self._rem_y += sy
            ix = int(round(self._rem_x))
            iy = int(round(self._rem_y))
            self._rem_x -= ix
            self._rem_y -= iy
            new = self.rect.move(ix, iy)
            if blocks_tile(new, grid):
                self.dead = True
                return False
            self.rect = new
            # track exact flight distance from the rect's real position
            # (sub-pixel remainders included) against the launch origin.
            # Cardinal throws use the taxicab distance (unchanged); diagonal
            # throws use Euclidean distance, capped slightly short of the
            # cardinals so the throw stays balanced across all 8 directions.
            ox = self.rect.centerx - self._start_x
            oy = self.rect.centery - self._start_y
            if self.direction in DIAG_DIR_VECTORS:
                travelled = math.sqrt(ox * ox + oy * oy) / SPRITE_SIZE
                limit = self.RANGE_TILES * COCONUT_DIAG_RANGE
            else:
                travelled = (abs(ox) + abs(oy)) / SPRITE_SIZE
                limit = self.RANGE_TILES
            if travelled >= limit:
                # ran out of range: the coconut falls out of the air
                self.dead = True
                return False
        return False

    def draw(self, surface, bank, cam_x=0, cam_y=0):
        if self.dead:
            return
        surf = bank.coconut
        screen_rect = surf.get_rect(center=self.rect.center)
        surface.blit(surf, (screen_rect.x - cam_x, screen_rect.y - cam_y))


class Pickup(pygame.sprite.Sprite):
    """Banana (collectible) or heart (heal) on the ground."""

    def __init__(self, game, ty, tx, kind="banana"):
        super().__init__()
        self.game = game
        self.kind = kind
        self.rect = tile_rect(ty, tx).copy()
        self.rect.inflate_ip(-10, -10)
        self.bob = random.random() * 6

    def update(self, dt):
        self.bob += dt * 3

    def draw(self, surface, bank, cam_x=0, cam_y=0):
        off = math.sin(self.bob) * 1.5
        if self.kind == "banana":
            surface.blit(bank.banana, (self.rect.left - cam_x, self.rect.top - cam_y - int(off)))
        else:
            surface.blit(bank.heart_full, (self.rect.left - cam_x, self.rect.top - cam_y - int(off)))


class Animal(pygame.sprite.Sprite):
    """A harmless themed critter that wanders its level (birds, rats, pigeons...).

    Critters are the game's "passive sprites": they never attack and cannot be
    attacked, and the difficulty option of the same name decides both whether
    the level spawns any at all (see Game.load_level) and what they do while
    one is on screen.

    ON  (the easy preset): the critter is ALERT — it notices the monkey from
        a short radius and scampers away, so it never blocks a lane or hides
        a poacher behind it.
    OFF (the normal/hard presets): the critter simply ambles past, which is
        the classic behaviour this game shipped with.
    """

    def __init__(self, game, ty, tx, sprite_key):
        super().__init__()
        self.game = game
        self.sprite_key = sprite_key
        self.rect = tile_rect(ty, tx).copy()
        self.rect.inflate_ip(-8, -8)
        self._fx = 0.0
        self._fy = 0.0
        self.dir = random.choice(list(DIR_VECTORS))
        self.move_until = 0
        self.speed = ANIMAL_SPEED * random.uniform(0.6, 1.4)  # px/sec
        self.hop = random.random() * 6
        self.walk_frame = 0       # 2-frame walk cycle, 0 while idle
        # radius (px) within which an ALERT critter flees the monkey
        self.flee_range = ANIMAL_SPEED * 260

    @property
    def alert(self):
        """True while the difficulty options want critters to run from the
        hero. Defaults to the classic ambling behaviour if a caller built an
        Animal without a game that knows about the options."""
        return bool(getattr(self.game, "options_passive_sprites", False))

    def _flee_dir(self, player):
        """The cardinal direction straight away from the hero (the critter
        only ever walks on the four directions), used solely while the
        passive-sprite option is ON. Standing exactly on top of it counts as
        "flee right" rather than dividing by zero."""
        dx = self.rect.centerx - player.rect.centerx
        dy = self.rect.centery - player.rect.centery
        if abs(dx) >= abs(dy):
            return "right" if dx >= 0 else "left"
        return "down" if dy >= 0 else "up"

    def update(self, dt, grid, player=None):
        now = pygame.time.get_ticks()
        if player is not None and self.alert and \
                math.dist(self.rect.center, player.rect.center) <= self.flee_range:
            # ALERT: the monkey is close enough to see, so cut the idle
            # timer short and head for open ground instead of ambling on
            self.dir = self._flee_dir(player)
            self.move_until = now + 300
        if now > self.move_until:
            # idle now and then, then pick a new direction
            if random.random() < 0.3:
                self.dir = random.choice(list(DIR_VECTORS))
            self.move_until = now + random.randint(400, 2200)
        self.hop += dt * 6

        vx, vy = DIR_VECTORS[self.dir]
        self._fx += vx * self.speed * dt
        self._fy += vy * self.speed * dt
        ix, iy = int(self._fx), int(self._fy)
        self._fx -= ix
        self._fy -= iy
        moved = False

        # wall-sliding movement, independent per axis
        if ix:
            new = self.rect.move(ix, 0)
            if not blocks_tile(new, grid):
                self.rect.left = new.left
                self.rect.right = new.right
                moved = True
            else:
                self._fx = 0.0
                self.dir = "left" if self.dir == "right" else "right" if self.dir == "left" else self.dir
        if iy:
            new = self.rect.move(0, iy)
            if not blocks_tile(new, grid):
                self.rect.top = new.top
                self.rect.bottom = new.bottom
                moved = True
            else:
                self._fy = 0.0
                self.dir = "up" if self.dir == "down" else "down" if self.dir == "up" else self.dir
        # 2-frame walk cycle advances only while actually stepping
        self.walk_frame = (self.walk_frame + 1) % 2 if moved else 0

    def draw(self, surface, bank, cam_x=0, cam_y=0):
        frames = bank.animals.get(self.sprite_key)
        if isinstance(frames, dict):
            surf = frames.get(self.walk_frame, frames.get(0))
        else:
            surf = frames
        if surf is None:
            return
        # small hopping bounce for ground critters
        bounce = abs(math.sin(self.hop)) * 2 if self.sprite_key in ("butterfly", "bird", "pigeon") else 0
        surface.blit(surf, (self.rect.left - cam_x,
                            self.rect.top - cam_y - int(bounce)))