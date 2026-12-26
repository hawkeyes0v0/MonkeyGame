"""Main game orchestration: title, story screens, exploration, combat, victory."""

import collections
import pygame

from . import story
from .config import SCREEN_W, SCREEN_H, FPS, HUD_ROWS, FLOOR, FAMILY_PER_LEVEL
from .sprites import SpriteBank, tile_surface, draw_text_px, text_width_px
from . import world
from .world import LEVEL_W, LEVEL_H
from .config import tall_height, tall_type, SOLID_TILES
from .entities import Monkey, Poacher, Pickup, Animal, Coconut, SPRITE_SIZE, tile_rect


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
        self.trail = collections.deque(maxlen=400)  # player position history
        self.message = ""
        self.message_until = 0
        self.story_text = ""
        self.coconuts = []          # live thrown-coconut projectiles
        self.last_coconut = -10_000  # ms timestamp of last throw (cooldown)
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 22)
        self.title_blink = 0

    # ------------------------------------------------------------------
    def new_game(self):
        self.level_index = 0
        self.levels_cleared = 0
        self.player = Monkey(self, 0, 0)
        self.player.freed = []
        self.followers = []
        self.follower_positions = {}
        self.trail.clear()
        self.load_level(0)
        self.state = "story"
        self.story_text = story.LEVELS[0]["intro"] + "\n\n" + self.portal_desc

    def load_level(self, index):
        lvl = story.LEVELS[index]
        self.current_theme = lvl["theme"]
        (self.grid, self.decor, spawn, cage_pos, exit_pos,
         enemy_pos, pickup_pos, animal_pos, portal_desc) = world.build_level(
            lvl["theme"], seed=self.map_seed + index)
        self.portal_desc = portal_desc

        self.player = Monkey(self, spawn[0], spawn[1])
        self.player.freed = []

        self.animals = []
        for (sprite_key, ay, ax) in animal_pos:
            self.animals.append(Animal(self, ay, ax, sprite_key))
        self._refresh_solids()

        self.cages = []
        for (cy, cx) in cage_pos:
            self.cages.append({"rect": tile_rect(cy, cx).copy(), "used": False})

        # exits are multi-tile footprints: one rect per portal
        self.exits = [pygame.Rect(ex * SPRITE_SIZE, ey * SPRITE_SIZE,
                                  ew * SPRITE_SIZE, eh * SPRITE_SIZE)
                      for (ey, ex, ew, eh) in exit_pos]

        self.poachers = []
        for i, (ey, ex) in enumerate(enemy_pos):
            # most enemies carry machetes; a few (roughly one in four) have
            # rifles. The level's end tile gets the boss, who wields both a
            # rifle AND a large sword.
            weapon = (Poacher.WEAPON_RIFLE if i % 4 == 3 else Poacher.WEAPON_MACHETE)
            p = Poacher(self, ey, ex, self.current_theme, weapon=weapon)
            p.hp = 4 + self.level_index + (2 if weapon == Poacher.WEAPON_RIFLE else 0)
            p.attack = 2 + self.level_index
            self.poachers.append(p)
        self.bullets = []

        # --- boss guard at the level's far (east) edge, in a walkable tile ---
        boss_ey, boss_ex = self._find_boss_spot()
        boss = Poacher(self, boss_ey, boss_ex, self.current_theme,
                       weapon=Poacher.WEAPON_BOSS)
        boss.hp = 12 + 4 * self.level_index
        boss.attack = 3 + self.level_index
        self.poachers.append(boss)
        self.boss = boss
        self.show_message("A poacher boss blocks the way!", 2600)

        self.pickups = []
        for (kind, py, px) in pickup_pos:
            self.pickups.append(Pickup(self, py, px, kind))

        self.followers = []
        self.follower_positions = {}
        self.trail.clear()
        self.message = ""
        self.bullets = []

    def _find_boss_spot(self):
        """Locate a walkable tile near the far EAST edge of the level — the
        boss guards the end of the stage. Falls back to the rightmost walkable
        tile found anywhere."""
        best = None
        for tx in range(LEVEL_W - 2, 0, -1):
            for ty in range(1, LEVEL_H - 1):
                if self.grid[ty][tx] not in SOLID_TILES:
                    return ty, tx
            if best is None:
                for ty in range(1, LEVEL_H - 1):
                    if self.grid[ty][tx] not in SOLID_TILES:
                        best = (ty, tx)
                        break
        if best is None:
            # last resort: any walkable tile
            for ty in range(1, LEVEL_H - 1):
                for tx in range(1, LEVEL_W - 1):
                    if self.grid[ty][tx] not in SOLID_TILES:
                        return ty, tx
            return 1, 1
        return best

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

        # record trail for the family followers
        self.trail.append(self.player.rect.center)

        # followers line up behind the hero
        self.update_followers()

        # cages: touch to rescue a family member (cages are solid until freed)
        for cage in self.cages:
            if not cage["used"] and self.player.rect.colliderect(cage["rect"].inflate(-4, -4)):
                cage["used"] = True
                member = self.pick_family_member()
                self.player.freed.append(member)
                self.followers.append(member)
                self.grid[cage["rect"].top // SPRITE_SIZE][cage["rect"].left // SPRITE_SIZE] = FLOOR
                self.show_message(f"{member.capitalize()} rescued! ({len(self.player.freed)} family free)", 2500)
                self.player.psi_points += 1
                if self.win_condition_met():
                    self.show_message("The exit door has OPENED!", 3000)

        # pickups
        for pk in list(self.pickups):
            if self.player.rect.colliderect(pk.rect):
                self.pickups.remove(pk)
                if pk.kind == "banana":
                    self.player.bananas += 1
                    if self.player.bananas % 5 == 0:
                        self.player.heal(4)
                        self.show_message("Yum! Bananas restore 4 HP.", 1800)
                else:
                    self.player.heal(8)
                    self.show_message("A heart restores 8 HP!", 1800)

        # enemy contact hurts the player (Zelda-style touch damage), then the
        # player is knocked back and given brief invulnerability.
        #
        # First, move every live poacher: they patrol when the player is far
        # and CHASE when the player is close enough.
        for p in self.poachers:
            p.update(dt, self.player.rect, self.grid, now)

        for p in self.poachers:
            if not p.dead and self.player.rect.colliderect(p.rect):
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

        # hazard tiles (lava, fire, spikes, thorns, ice) damage the player
        # while standing on them
        self._hazard_damage(now)
        if self.player.hp <= 0:
            self.state = "gameover"
            return

        # thrown coconuts: fly, hit poachers, die on walls
        self._update_coconuts(dt)

        # exit portal: win condition met (2 family members rescued)?
        if self.win_condition_met():
            for door in self.exits:
                if self.player.rect.colliderect(door):
                    self.reach_exit()
                    return

    def _knock_back_player(self, from_rect):
        """Push the hero away from an enemy that touched him."""
        px, py = self.player.rect.center
        ex, ey = from_rect.center
        dx, dy = px - ex, py - ey
        if dx == 0 and dy == 0:
            dx, dy = 1, 0
        length = max(1, (dx * dx + dy * dy) ** 0.5)
        kb = SPRITE_SIZE  # one tile of knockback
        self.player.rect.center = (
            int(px + dx / length * kb), int(py + dy / length * kb))

    def _hazard_damage(self, now):
        """Apply damage-over-time while the hero stands on a hazard tile
        (lava, fire, spikes, thorns, ice). Damage is throttled to once per
        second per hazard type via the player's invulnerability window."""
        from .config import HAZARD_TILES, HAZARD_DAMAGE
        if not HAZARD_TILES:
            return
        ty, tx = self.player.tile_pos
        if not (0 <= ty < LEVEL_H and 0 <= tx < LEVEL_W):
            return
        tile = self.grid[ty][tx]
        if tile in HAZARD_TILES:
            dmg = HAZARD_DAMAGE.get(tile, 1)
            if self.player.hurt(dmg, now):
                self.show_message("Ouch! Hazard damage!", 900)

    def throw_coconut(self):
        """Spawn a coconut projectile in the direction the hero faces.
        Rate-limited by a cooldown."""
        now = pygame.time.get_ticks()
        if now - self.last_coconut < 350:
            return
        self.last_coconut = now
        ty, tx = self.player.tile_pos
        c = Coconut(self, ty, tx, self.player.dir)
        self.coconuts.append(c)

    def _update_coconuts(self, dt):
        """Move all live coconuts; remove those that hit a poacher or a wall."""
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
        self.player.psi_points += 1
        self.show_message("Poacher down! +1 PSI", 1200)

    def update_followers(self):
        """Family members follow the hero snake-style: each one tracks the
        trail position of the entity ahead of it, moving at exactly the
        player's speed (PLAYER_SPEED px/sec)."""
        if not self.followers or not self.trail:
            return
        from .config import PLAYER_SPEED
        # distance between followers, in trail samples (frames at 60 fps)
        gap = max(1, int(round(PLAYER_SPEED / 60)))
        head = pygame.math.Vector2(self.trail[-1])
        prev = head
        for i, member in enumerate(self.followers):
            idx = len(self.trail) - 1 - (i + 1) * gap
            target = pygame.math.Vector2(self.trail[idx]) if idx >= 0 else head
            cur = self.follower_positions.get(member, pygame.math.Vector2(target))
            # step toward the target at the player's speed (snake follow)
            dist = target - cur
            step = PLAYER_SPEED / 60.0
            if dist.length() > step:
                cur = cur + dist.normalize() * step
            else:
                cur = pygame.math.Vector2(target)
            self.follower_positions[member] = cur
            prev = cur

    def pick_family_member(self):
        """Choose which family member is in the next cage (story order)."""
        order = ["mother", "father", "sister", "brother", "baby"]
        for member in order:
            if member not in self.player.freed:
                return member
        return "baby"

    def win_condition_met(self):
        """Level is cleared once FAMILY_PER_LEVEL family members are rescued."""
        return len(self.player.freed) >= FAMILY_PER_LEVEL

    def _refresh_solids(self):
        """Rebuild the list of solid rects (live poachers only).

        Walls/water are handled by the tile grid. Cages are walk-over: the
        player touches them to free family members. Poachers block movement
        until beaten.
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
        cx = max(0, min(cx, LEVEL_W * SPRITE_SIZE - SCREEN_W))
        cy = max(0, min(cy, LEVEL_H * SPRITE_SIZE - SCREEN_H))
        return cx, cy

    def draw_playing(self):
        screen = self.screen
        screen.fill((0, 0, 0))
        cam_x, cam_y = self.camera_offset()
        frame = (pygame.time.get_ticks() // 400) % 2

        # visible tile range only (the level scrolls past the player)
        ty0 = max(0, cam_y // SPRITE_SIZE)
        ty1 = min(LEVEL_H - 1, (cam_y + SCREEN_H) // SPRITE_SIZE)
        tx0 = max(0, cam_x // SPRITE_SIZE)
        tx1 = min(LEVEL_W - 1, (cam_x + SCREEN_W) // SPRITE_SIZE)

        # tiles + decorations
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                t = self.grid[ty][tx]
                surf = tile_surface(self.bank, t, self.current_theme, frame)
                screen.blit(surf, (tx * SPRITE_SIZE - cam_x, ty * SPRITE_SIZE - cam_y))
                d = self.decor[ty][tx]
                if d:
                    dsurf = self.bank.decor.get((self.current_theme, d))
                    if dsurf is not None:
                        screen.blit(dsurf, (tx * SPRITE_SIZE - cam_x,
                                            ty * SPRITE_SIZE - cam_y))

        # animals wander under the actors
        for animal in self.animals:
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

        # exit portal appears once the win condition is met: a large,
        # animated swirling gateway spanning the portal's tile footprint
        if self.win_condition_met():
            self._draw_portals(screen, cam_x, cam_y)

        # pickups
        for pk in self.pickups:
            pk.update(1 / 60)
            pk.draw(screen, self.bank, cam_x, cam_y)

        # followers (family) then the hero on top
        for member in self.followers:
            pos = self.follower_positions.get(member)
            if pos is not None:
                surf = self.bank.family[member]["down"]
                screen.blit(surf, (int(pos.x) - surf.get_width() // 2 - cam_x,
                                  int(pos.y) - surf.get_height() // 2 - cam_y))
        self.player.draw(screen, self.bank, cam_x, cam_y)

        # walk-behind structures (2-5 tile tall trees/buildings/cliffs) are
        # drawn LAST so the hero passes BEHIND them. The player blinks out
        # while overlapping a structure's trunk so it reads as occlusion.
        self._draw_tall_structures(screen, cam_x, cam_y, tx0, tx1, ty0, ty1)

        self.draw_hud()

    def _draw_tall_structures(self, screen, cam_x, cam_y, tx0, tx1, ty0, ty1):
        """Blit tall walk-behind structures over the actors. A structure's
        base sits on its wall tile; its art extends upward (north) by the
        encoded height, hiding anything walking past."""
        from .config import SOLID_TILES
        p = self.player.rect
        hidden = False
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                d = self.decor[ty][tx]
                hgt = tall_height(d)
                if not hgt:
                    continue
                kind = tall_type(d)
                surf = self.bank.tall.get((kind, hgt))
                if surf is None:
                    continue
                dx = tx * SPRITE_SIZE - cam_x
                dy = ty * SPRITE_SIZE - cam_y  # base row top
                # blit so the structure's bottom aligns with the base tile
                screen.blit(surf, (dx - (surf.get_width() - SPRITE_SIZE) // 2,
                                   dy - (surf.get_height() - SPRITE_SIZE)))
                # hide the hero when he stands on/behind this column
                if (not hidden and p.right > dx and p.left < dx + SPRITE_SIZE
                        and p.bottom > dy - surf.get_height() and p.top < dy + SPRITE_SIZE):
                    hidden = True
        # redraw the hero on top when NOT occluded
        if not hidden:
            self.player.draw(screen, self.bank, cam_x, cam_y)

    def _draw_portals(self, screen, cam_x, cam_y):
        """Draw the large, animated exit portal over its whole tile footprint.
        A swirling ring of light pulses and rotates; the hero can walk into it
        once the win condition is met."""
        import math as _math
        t = pygame.time.get_ticks() / 1000.0
        for rect in self.exits:
            # inflate slightly so the glow spills past the tiles
            cx = rect.centerx - cam_x
            cy = rect.centery - cam_y
            max_r = max(rect.w, rect.h) // 2 + 24
            # outer glow rings (additive-ish colours)
            for i, (r_frac, col) in enumerate((
                    (1.0, (60, 30, 90)), (0.8, (110, 74, 140)),
                    (0.6, (150, 110, 200)), (0.4, (200, 170, 240)))):
                radius = int(max_r * r_frac)
                if radius <= 0:
                    continue
                # pulse the radius
                pulse = int(4 * _math.sin(t * 3 + i))
                rr = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
                pygame.draw.circle(rr, col + (160,), (radius + 4, radius + 4),
                                  max(1, radius + pulse))
                screen.blit(rr, (cx - radius - 4, cy - radius - 4))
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

    def draw_hud(self):
        """Top HUD bar: hearts, level name, stats, message banner."""
        hud_h = HUD_ROWS * SPRITE_SIZE
        # translucent bar so the level shows through behind the HUD
        hud = pygame.Surface((SCREEN_W, hud_h), pygame.SRCALPHA)
        hud.fill((11, 15, 22, 140))
        # soft fade from the bar into the playfield
        for i in range(hud_h // 4):
            alpha = int(110 * (1 - i / (hud_h / 4)))
            pygame.draw.rect(hud, (11, 15, 22, alpha), (0, hud_h - 2 - i * 4, SCREEN_W, 4))

        # --- hearts row (left side) ---
        hearts = self.player.hearts
        heart = pygame.transform.scale_by(self.bank.heart_full, 2)
        heart_empty = pygame.transform.scale_by(self.bank.heart_empty, 2)
        hw = heart.get_width()
        hh = heart.get_height()
        heart_y = (hud_h // 2) - (hh // 2)
        for i in range(5):
            frac = max(0.0, min(1.0, hearts - i))
            x = 12 + i * (hw + 8)
            if frac >= 1:
                hud.blit(heart, (x, heart_y))
            elif frac > 0:
                partial = heart.copy()
                mask = pygame.Surface((int(hw * frac), hh), pygame.SRCALPHA)
                mask.fill((255, 255, 255, 255))
                partial.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                hud.blit(partial, (x, heart_y))
            else:
                hud.blit(heart_empty, (x, heart_y))

        # --- level name + stats (right of hearts) ---
        lvl = story.LEVELS[self.level_index]
        stats_x = 12 + 5 * (hw + 8) + 16
        # level name in gold, small caps
        name_txt = self.small_font.render(lvl["name"].upper(), True, (226, 182, 66))
        hud.blit(name_txt, (stats_x, 8))
        # stats line below
        stats = (f"HP {self.player.hp}   PSI {self.player.psi_points}   "
                 f"Bananas {self.player.bananas}   "
                 f"Family {len(self.player.freed)}/5")
        stats_txt = self.small_font.render(stats, True, (235, 235, 220))
        hud.blit(stats_txt, (stats_x, 8 + name_txt.get_height() + 4))

        self.screen.blit(hud, (0, 0))

        now = pygame.time.get_ticks()
        if now < self.message_until and self.message:
            msg = self.font.render(self.message, True, (235, 235, 220))
            bg = pygame.Surface((msg.get_width() + 16, msg.get_height() + 8))
            bg.fill((11, 15, 22))
            bg.set_alpha(210)
            self.screen.blit(bg, (SCREEN_W // 2 - bg.get_width() // 2,
                                 SCREEN_H - bg.get_height() - 10))
            self.screen.blit(msg, (SCREEN_W // 2 - msg.get_width() // 2,
                                  SCREEN_H - msg.get_height() - 6))

    def draw_title(self):
        """Title screen: gradient sky, jungle silhouette, big pixel-font title,
        the hero sprite, story blurb and a blinking prompt."""
        screen = self.screen
        import math as _math
        t = pygame.time.get_ticks() / 1000.0

        # --- gradient sky (deep night at top to warm horizon) ---
        top = (10, 14, 26)
        bottom = (46, 74, 52)
        for y in range(0, SCREEN_H, 4):
            f = y / SCREEN_H
            col = tuple(int(a + (b - a) * f) for a, b in zip(top, bottom))
            pygame.draw.rect(screen, col, (0, y, SCREEN_W, 4))

        # --- starfield (deterministic, twinkles slightly) ---
        import random as _random
        rng = _random.Random(7)
        for _ in range(80):
            sx = rng.randint(0, SCREEN_W - 4)
            sy = rng.randint(0, SCREEN_H // 3)
            tw = rng.randint(0, 60)
            if int(t * 2 + tw) % 7 == 0:
                pygame.draw.rect(screen, (240, 240, 255), (sx, sy, 3, 3))
            else:
                pygame.draw.rect(screen, (180, 195, 225), (sx, sy, 2, 2))

        # --- silhouette treeline along the bottom ---
        for i in range(-20, SCREEN_W + 48, 56):
            h = 70 + int(18 * _math.sin(i * 0.04 + t))
            pygame.draw.rect(screen, (8, 16, 12), (i, SCREEN_H - h, 44, h))
            pygame.draw.polygon(screen, (8, 16, 12),
                                [(i - 8, SCREEN_H - h + 24), (i + 22, SCREEN_H - h - 34),
                                 (i + 52, SCREEN_H - h + 24)])
        pygame.draw.rect(screen, (6, 12, 9), (0, SCREEN_H - 28, SCREEN_W, 28))

        # --- big title in the pixel font with a gold drop shadow ---
        title = "MONKEY QUEST"
        # responsive px size: never wider than the screen
        px = max(4, min(9, (SCREEN_W - 80) // (len(title) * 6)))
        tw = text_width_px(title, px)
        tx = SCREEN_W // 2 - tw // 2
        ty = max(48, SCREEN_H // 8)
        draw_text_px(screen, title, tx, ty, px, (226, 182, 66),
                     shadow=(70, 46, 12))

        # --- subtitle ---
        sub = story.TITLE_TAGLINE.upper()
        spx = max(2, min(4, (SCREEN_W - 120) // (len(sub) * 6)))
        subw = text_width_px(sub, spx)
        sub_y = ty + 7 * px + 20
        draw_text_px(screen, sub, SCREEN_W // 2 - subw // 2, sub_y,
                     spx, (235, 235, 220), shadow=(20, 26, 30))

        # --- hero sprite, big and proud, centered ---
        hero_src = self.bank.monkey["right"]
        hero_scale = max(3, min(6, round(SCREEN_W / 240)))
        hero = pygame.transform.smoothscale(
            hero_src, (hero_src.get_width() * hero_scale,
                       hero_src.get_height() * hero_scale))
        hero_cy = (sub_y + spx * 6 + SCREEN_H // 2) // 2
        screen.blit(hero, hero.get_rect(center=(SCREEN_W // 2, hero_cy)))

        # --- story blurb in a dark panel near the bottom ---
        lines = story.TITLE_STORY.strip().split("\n")
        line_h = self.small_font.get_height() + 4
        panel_w = min(SCREEN_W - 120, max(text_width_px(l, 2) for l in lines) + 48)
        panel_h = len(lines) * line_h + 24
        panel_y = SCREEN_H - panel_h - 72
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel.fill((11, 15, 22, 210))
        pygame.draw.rect(panel, (70, 46, 12), panel.get_rect(), 2)
        screen.blit(panel, (SCREEN_W // 2 - panel_w // 2, panel_y))
        y = panel_y + 12
        for line in lines:
            txt = self.small_font.render(line.strip(), True, (235, 235, 220))
            screen.blit(txt, txt.get_rect(center=(SCREEN_W // 2, y + txt.get_height() // 2)))
            y += line_h

        # --- blinking prompt ---
        self.title_blink += 1
        if (self.title_blink // 30) % 2 == 0:
            prompt = "PRESS ENTER TO BEGIN THE TRAIL"
            ppx = max(2, min(4, (SCREEN_W - 80) // (len(prompt) * 6)))
            pw = text_width_px(prompt, ppx)
            draw_text_px(screen, prompt, SCREEN_W // 2 - pw // 2, SCREEN_H - 44,
                         ppx, (226, 182, 66), shadow=(40, 28, 8))

    def draw_story(self):
        """Level intro: dark panel, big gold title, wrapped body text, prompt."""
        screen = self.screen
        screen.fill((11, 15, 22))
        lvl = story.LEVELS[self.level_index]

        # --- big gold title with a subtle shadow ---
        title_txt = lvl["name"].upper()
        title = self.bank.font_big.render(title_txt, True, (226, 182, 66))
        shadow = self.bank.font_big.render(title_txt, True, (70, 46, 12))
        title_cy = max(72, SCREEN_H // 8)
        screen.blit(shadow, shadow.get_rect(center=(SCREEN_W // 2 + 2, title_cy + 2)))
        screen.blit(title, title.get_rect(center=(SCREEN_W // 2, title_cy)))

        # --- wrap body text into a centered column ---
        max_w = min(SCREEN_W - 120, 720)
        words = self.story_text.split()
        lines = []
        line = ""
        for word in words:
            test = (line + " " + word).strip()
            if self.small_font.size(test)[0] > max_w:
                if line:
                    lines.append(line)
                line = word
            else:
                line = test
        if line:
            lines.append(line)

        # draw the wrapped lines in a dark panel
        line_h = self.small_font.get_height() + 6
        panel_w = min(max_w + 48, SCREEN_W - 40)
        panel_h = len(lines) * line_h + 32
        panel_y = title_cy + 48
        if panel_y + panel_h > SCREEN_H - 80:
            panel_y = max(48, SCREEN_H - 80 - panel_h)
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel.fill((20, 26, 34, 220))
        pygame.draw.rect(panel, (70, 46, 12), panel.get_rect(), 2)
        screen.blit(panel, (SCREEN_W // 2 - panel_w // 2, panel_y))

        y = panel_y + 16
        for ln in lines:
            txt = self.small_font.render(ln, True, (235, 235, 220))
            screen.blit(txt, (SCREEN_W // 2 - panel_w // 2 + 24, y))
            y += line_h

        # --- blinking prompt ---
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            prompt = self.small_font.render("PRESS ENTER TO CONTINUE", True, (226, 182, 66))
            screen.blit(prompt, prompt.get_rect(center=(SCREEN_W // 2, SCREEN_H - 40)))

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

        # warm festive gradient background
        top = (40, 20, 60)
        bottom = (90, 60, 30)
        for y in range(0, SCREEN_H, 4):
            f = y / SCREEN_H
            col = tuple(int(a + (b - a) * f) for a, b in zip(top, bottom))
            pygame.draw.rect(screen, col, (0, y, SCREEN_W, 4))

        # ground band (party lawn)
        pygame.draw.rect(screen, (46, 82, 50), (0, SCREEN_H - 90, SCREEN_W, 90))
        pygame.draw.rect(screen, (58, 100, 60), (0, SCREEN_H - 90, SCREEN_W, 8))

        # falling confetti (deterministic, animated by time)
        import random as _random
        rng = _random.Random(99)
        colors = [(226, 182, 66), (178, 54, 48), (90, 200, 230),
                  (110, 74, 140), (240, 228, 190)]
        for i in range(80):
            cx0 = rng.randint(0, SCREEN_W)
            speed = rng.uniform(40, 120)
            cy = (rng.randint(0, SCREEN_H) + int(t * speed)) % SCREEN_H
            col = colors[i % len(colors)]
            wob = int(6 * _math.sin(t * 3 + i))
            pygame.draw.rect(screen, col, (cx0 + wob, cy, 6, 6))

        # firework bursts (rings of dots expanding and fading)
        for f in range(3):
            period = 2.4
            phase = (t + f * 0.8) % period
            fx = SCREEN_W * (0.25 + 0.25 * f)
            fy = SCREEN_H * 0.28
            rad = int(phase * 120)
            alpha = max(0, 255 - int(phase * 120))
            burst = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            col = colors[(f * 2) % len(colors)]
            for k in range(12):
                ang = k * (_math.pi / 6)
                px = int(rad + 4 + _math.cos(ang) * rad)
                py = int(rad + 4 + _math.sin(ang) * rad)
                pygame.draw.circle(burst, col + (min(255, alpha),), (px, py), 5)
            screen.blit(burst, (fx - rad - 4, fy - rad - 4))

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
        hero = self.bank.monkey["down"]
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

        # sky gradient (golden hour)
        top = (120, 170, 220)
        bottom = (240, 200, 130)
        for y in range(0, SCREEN_H, 4):
            f = y / SCREEN_H
            col = tuple(int(a + (b - a) * f) for a, b in zip(top, bottom))
            pygame.draw.rect(screen, col, (0, y, SCREEN_W, 4))

        # sun
        pygame.draw.circle(screen, (255, 230, 140), (SCREEN_W - 140, 120), 56)
        pygame.draw.circle(screen, (255, 245, 200), (SCREEN_W - 140, 120), 40)

        # rolling field
        ground_y = SCREEN_H - 150
        pygame.draw.rect(screen, (96, 138, 74), (0, ground_y, SCREEN_W, SCREEN_H - ground_y))
        pygame.draw.rect(screen, (120, 160, 88), (0, ground_y, SCREEN_W, 10))
        # grass tufts + flowers (deterministic)
        import random as _random
        rng = _random.Random(7)
        for i in range(60):
            gx = rng.randint(0, SCREEN_W - 8)
            gy = rng.randint(ground_y + 14, SCREEN_H - 14)
            sway = int(3 * _math.sin(t * 2 + i))
            pygame.draw.rect(screen, (58, 100, 60), (gx + sway, gy, 4, 10))
            if i % 5 == 0:
                pygame.draw.circle(screen, (226, 182, 66), (gx + 2, gy - 4), 4)

        # dirt path leading to the yurt
        path_cx = SCREEN_W - 220
        for y in range(ground_y, SCREEN_H, 6):
            f = (y - ground_y) / max(1, SCREEN_H - ground_y)
            w = int(40 + 200 * f)
            pygame.draw.rect(screen, (168, 140, 90),
                             (path_cx - w // 2, y, w, 6))

        # the family home: a yurt at the end of the path
        yurt = self.bank.yurt
        yscale = 4
        big_yurt = pygame.transform.scale(yurt, (yurt.get_width() * yscale,
                                                 yurt.get_height() * yscale))
        screen.blit(big_yurt, (path_cx - big_yurt.get_width() // 2,
                               ground_y - big_yurt.get_height() + 40))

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
        hero = self.bank.monkey["right"]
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

        # gentle starfield
        import math as _math
        import random as _random
        rng = _random.Random(5)
        for i in range(70):
            sx = rng.randint(0, SCREEN_W)
            sy = rng.randint(0, SCREEN_H)
            tw = 0.5 + 0.5 * _math.sin(t * 2 + i)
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