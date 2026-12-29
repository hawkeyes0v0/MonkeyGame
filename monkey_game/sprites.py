"""Procedurally generated pixel-art sprites (EarthBound / SNES style).

All sprites are defined as small character grids (or, for the larger scenery
and hazard tiles, as drawn polygons) and converted to surfaces, so the game
has zero external asset dependencies.

What lives here:

- The monkey hero and his family share the SAME realistic-monkey design
  (rounded head with ears, peach face, slim body); family members are
  recolored variants. Each character gets a 4-frame walk cycle — standing,
  mid-stride, body-bob and a tail-flick pose — plus the idle/throw poses.
- Poachers per weapon (machete, rifle, boss), bullets, coconuts, pickups,
  family cages and the exit portal.
- Terrain tiles: every theme's floor, wall and hazard materials. Wall tiles
  drop their rim on sides that border more wall and carry per-tile variety
  (vines, notches, braces, banners, vents, windows) so a run of walls reads as
  one feature; floor tiles blend a dissolving band of the neighbouring
  material's color so regions flow into each other. Fire tiles draw layered
  flame tongues that lean the tips in opposite directions between the two
  animation frames.
- Walk-behind structures (trees, buildings, cliffs) at 1-3 tiles wide and
  2-5 tiles tall, keyed by (theme, kind, height, width).
- A 5x5 PIXEL_FONT used for title-screen text; everything else uses the
  pygame system font via `game._get_font`.

`SpriteBank` pre-builds and caches the surfaces so a level never re-renders
sprites it already has.
"""

import pygame
import random

from .config import (
    BLACK, WHITE, CREAM, RED, RED_DARK, GOLD, GOLD_DARK, BLUE, BLUE_DARK,
    SKIN, FACE, FUR, FUR_DARK, FUR_LIGHT, GREEN, GREEN_DARK, GREY, GREY_LIGHT,
    PURPLE, ORANGE, LAVA, LAVA_DARK, CYAN, TILE, SCALE,
    OUTLINE, BROWN, BROWN_DARK, BROWN_LIGHT, STONE, STONE_LIGHT,
    LEAF_LIGHT, LEAF_DARK,
    HAZARD_TILES, LAVA as _LAVA_ID, FIRE as _FIRE_ID, SPIKES as _SPIKES_ID,
)


def surf_from_grid(grid, color_map, scale=SCALE):
    """Build a surface from a list of strings using a char->color map."""
    h = len(grid)
    w = max(len(r) for r in grid)
    surf = pygame.Surface((w * scale, h * scale), pygame.SRCALPHA)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            color = color_map.get(ch)
            if color is not None:
                pygame.draw.rect(surf, color, (x * scale, y * scale, scale, scale))
    return surf


def hflip(surf):
    return pygame.transform.flip(surf, True, False)


def _bob(surf):
    """1px body-bob variant: the same pose shifted down by one on-screen
    pixel, used as a walk-cycle frame."""
    out = pygame.Surface((surf.get_width(), surf.get_height() + 1),
                         pygame.SRCALPHA)
    out.blit(surf, (0, 1))
    return out


def _tail_wag(surf, amount):
    """Shift the sprite's TAIL region sideways for a tail-flick pose frame.

    Only pixels left of `cut_x` in the top `cut_y` rows move — for the
    monkey grids that is exactly the tail arc plus a sliver of background
    beside the torso, so the head, body and legs stay perfectly still while
    the tail flicks. Fallback 4th frame for the top-facing direction, whose
    grids carry no tail: the body still reads as shifting its weight.
    """
    w, h = surf.get_size()
    out = surf.copy()
    cut_x = int(w * 0.55)
    cut_y = int(h * 0.62)
    moved = out.subsurface(pygame.Rect(0, 0, cut_x, cut_y)).copy()
    # erase the vacated left strip so the shifted pixels don't smear
    pygame.draw.rect(moved, (0, 0, 0, 0), (0, 0, amount, cut_y))
    out.blit(moved, (amount, 0))
    return out


# ---------------------------------------------------------------------------
# Tiny 5x5 pixel font for title-screen text. Each glyph is 5 rows of 5 chars:
#   '#' lit pixel, '.' transparent.
# ---------------------------------------------------------------------------
PIXEL_FONT = {
    "A": [".###.", "#...#", "#####", "#...#", "#...#"],
    "B": ["####.", "#...#", "####.", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "####.", "#....", "#####"],
    "F": ["#####", "#....", "####.", "#....", "#...."],
    "G": [".####", "#....", "#..##", "#...#", ".####"],
    "H": ["#...#", "#...#", "#####", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#..#.", "#.#..", "##...", "#.#..", "#..#."],
    "L": ["#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "####.", "#....", "#...."],
    "Q": [".###.", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "####.", "#.#..", "#..#."],
    "S": [".####", "#....", ".###.", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", ".#.#.", "..#..", "..#..", "..#.."],
    "Z": ["#####", "...#.", "..#..", ".#...", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "#####"],
    "2": ["####.", "....#", ".###.", "#....", "#####"],
    "3": ["####.", "....#", ".###.", "....#", "####."],
    "4": ["#..#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "####."],
    "6": [".###.", "#....", "####.", "#...#", ".###."],
    "7": ["#####", "...#.", "..#..", ".#...", ".#..."],
    "8": [".###.", "#...#", ".###.", "#...#", ".###."],
    "9": [".###.", "#...#", ".####", "....#", ".###."],
    "!": ["..#..", "..#..", "..#..", ".....", "..#.."],
    ".": [".....", ".....", ".....", ".....", "..#.."],
    "-": [".....", ".....", "#####", ".....", "....."],
    "'": ["..#..", "..#..", ".....", ".....", "....."],
    "?": [".###.", "#...#", "..##.", ".....", "..#.."],
    ",": [".....", ".....", ".....", "..#..", ".#..."],
    " ": [".....", ".....", ".....", ".....", "....."],
}


def draw_text_px(surf, text, x, y, px, color, shadow=None):
    """Render text with the 5x5 pixel font. px = size of one pixel block.
    If shadow is given, a drop shadow is drawn offset by (px//2, px//2)."""
    cx = x
    if shadow is not None:
        for ch in text.upper():
            glyph = PIXEL_FONT.get(ch)
            if glyph is None:
                cx += 6 * px
                continue
            for ry, row in enumerate(glyph):
                for rx, bit in enumerate(row):
                    if bit == "#":
                        pygame.draw.rect(surf, shadow,
                                         (cx + rx * px + px // 2,
                                          y + ry * px + px // 2, px, px))
            cx += 6 * px
        cx = x
    for ch in text.upper():
        glyph = PIXEL_FONT.get(ch)
        if glyph is None:
            cx += 6 * px
            continue
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "#":
                    pygame.draw.rect(surf, color,
                                     (cx + rx * px, y + ry * px, px, px))
        cx += 6 * px
    return max(0, len(text) * 6 - 1) * px


def text_width_px(text, px):
    return max(0, len(text) * 6 - 1) * px


# ---------------------------------------------------------------------------
# Monkey hero (and family) — a REAL monkey: rounded head with a heavy brow
# ridge, prominent round ears, a peach face patch and muzzle, small beady
# eyes with a light glint, a slim body with a light chest/belly, long arms
# that reach past the hips, and a LONG thin tail that sweeps up from the
# rear in a curve. 26x16 grids; 'D' is the warm-near-black outline AND the
# eyes, so family recolors never tint the pupils:
#   D outline/eye       F fur        E fur shade (limbs/flanks)
#   L light fur (brow/crown sheen)   S peach face/muzzle/chest/belly
#   N nostril dots      . transparent
# The tail is drawn inline per direction (never a separate block): it rises
# from the rump on the rear side of each side view and from the right side
# of the back view.
# ---------------------------------------------------------------------------

# right-facing standing pose (facing right = +x): head up on the right with
# the peach face and a round ear, long arm hanging down, slim body, and the
# long tail arcing up off the left (rear).
MONKEY_RIGHT = [
    "..........................",
    ".........DDDDD............",
    "........DFFFFD.DD.........",
    ".......DFFSSD.DFFD........",
    ".......DFFSSD.DFFD........",
    "........DFFD.DD...........",
    ".......DFFFFFFD...........",
    "....DD.DFFFFFFD...........",
    "...DFF.DFFFFFFD...........",
    "...DFF..DFFFFD............",
    "...DFF..DFFFFD............",
    "....DD..DFFFD.............",
    "........DFFFD.............",
    ".......DFF.DFD............",
    ".......DD...DD............",
    "..........................",
]

# front view: the peach face front-and-center under the brow with small
# beady eyes and nostrils, round ears out to the sides, arms at the
# sides, legs below.
MONKEY_DOWN = [
    ".......DDDDDDD............",
    "......DFFLDFFD............",
    ".....DFFSSSSFD............",
    ".....DFFSNNSFD............",
    ".....DFFSSSSFD............",
    "......DFFFFFFD............",
    "....DFFFFFFFFFD...........",
    "...DFFDFFFFDFFD...........",
    "...DFF.DFFFD.FFD..........",
    "....DD.DFFFD..DD..........",
    ".......DFFFD..............",
    "......DFF.FFD.............",
    "......DD...DD.............",
    "..........................",
    "..........................",
    "..........................",
]

# back view: rounded head seen from behind with a light crown sheen 'L',
# no face, ears peeking out, arms at the sides.
MONKEY_UP = [
    ".......DDDDDDD............",
    "......DFFLLFFD............",
    ".....DFFFFFFFD............",
    ".....DFFFFFFFD............",
    ".....DFFFFFFFD............",
    "......DFFFFFFD............",
    "....DFFFFFFFFFD...........",
    "...DFFDFFFFDFFD...........",
    "...DFF.DFFFD.FFD..........",
    "....DD.DFFFD..DD..........",
    ".......DFFFD..............",
    "......DFF.FFD.............",
    "......DD...DD.............",
    "..........................",
    "..........................",
    "..........................",
]

# mid-stride variants (frame 1 of the walk cycle): legs scissor.
MONKEY_RIGHT_WALK = [
    "..........................",
    ".........DDDDD............",
    "........DFFFFD.DD.........",
    ".......DFFSSD.DFFD........",
    ".......DFFSSD.DFFD........",
    "........DFFD.DD...........",
    ".......DFFFFFFD...........",
    "....DD.DFFFFFFD...........",
    "...DFF.DFFFFFFD...........",
    "...DFF..DFFFFD............",
    "...DFF..DFFFFD............",
    "....DD..DFFFD.............",
    "........DFFFD.............",
    ".......DFF..FD............",
    ".......DD..DD.............",
    "..........................",
]

MONKEY_DOWN_WALK = [
    ".......DDDDDDD............",
    "......DFFLDFFD............",
    ".....DFFSSSSFD............",
    ".....DFFSNNSFD............",
    ".....DFFSSSSFD............",
    "......DFFFFFFD............",
    "....DFFFFFFFFFD...........",
    "...DFFDFFFFDFFD...........",
    "...DFF.DFFFD.FFD..........",
    "....DD.DFFFD..DD..........",
    ".......DFFFD..............",
    "......DFF...FFD...........",
    "......DD.....DD...........",
    "..........................",
    "..........................",
    "..........................",
]

# 4th walk frame: a tail-flick pose. The tail is re-drawn flatter (swept
# out behind) while the body, head and legs hold the bob pose, so the gait
# reads as a living animal shifting its balance rather than a bouncing
# rectangle. Char palette is identical to the standing grids.
MONKEY_RIGHT_WALK2 = [
    "..........................",
    ".........DDDDD............",
    "........DFFFFD.DD.........",
    ".......DFFSSD.DFFD........",
    ".......DFFSSD.DFFD........",
    "........DFFD.DD...........",
    ".......DFFFFFFD...........",
    "....DD.DFFFFFFD...........",
    "...DFF.DFFFFFFD...........",
    "...DFF..DFFFFD............",
    "...DFF..DFFFFD............",
    "....DD..DFFFD.............",
    "..DD....DFFFD.............",
    ".D......DFF.DFD...........",
    ".D......DD...DD...........",
    "..........................",
]

MONKEY_DOWN_WALK2 = [
    ".......DDDDDDD............",
    "......DFFLDFFD............",
    ".....DFFSSSSFD............",
    ".....DFFSNNSFD............",
    ".....DFFSSSSFD............",
    "......DFFFFFFD............",
    "....DFFFFFFFFFD...........",
    "...DFFDFFFFDFFD...........",
    "...DFF.DFFFD.FFD..........",
    "....DD.DFFFD..DD..........",
    ".......DFFFD..............",
    "......DFDFDFF.............",
    "......DD.DDD..............",
    "..........................",
    "..........................",
    "..........................",
]

# grid-shape self-check: every direction grid is 16 rows of exactly 26 chars
# (surf_from_grid trusts rows).
for _g in (MONKEY_RIGHT, MONKEY_DOWN, MONKEY_UP, MONKEY_RIGHT_WALK,
           MONKEY_RIGHT_WALK2, MONKEY_DOWN_WALK, MONKEY_DOWN_WALK2):
    assert len(_g) == 16 and all(len(r) == 26 for r in _g), _g[0]

# standing poacher (biped) used for enemies, recolored per theme.
# EarthBound-goon design: wild spiky hair, oversized black sunglasses with
# a glass glint, bulbous pot-belly, toothy grin, heavy boots. The body is
# shaded with three skin/vest tones so it reads round rather than flat:
#   K hair/outline  S skin   H lit skin (cheeks/forehead)  B sunglasses
#   G glass glint   W teeth  C vest  O shirt (lit sleeves)  D vest shade
#   Z boots         A weapon overlay    . transparent
POACHER_DOWN = [
    "..K.K..K.K..",
    ".KKKKKKKKKK.",
    ".KKKKKKKKKK.",
    ".KSSSSSSSSK.",
    ".KBGBBBBGBK.",
    ".KBWBBBBWBK.",
    "..SHHHHHHS..",
    "..SWWWWWWS..",
    ".CCCCCCCCCC.",
    "CCCCDDDDCCCC",
    "CCC.CCCC.CCC",
    "OO..CCCC..OO",
    "....DDDD....",
    "...ZZ..ZZ...",
    "...ZZ..ZZ...",
    "..ZZZ..ZZZ..",
]
POACHER_UP = [
    "..K.K..K.K..",
    ".KKKKKKKKKK.",
    ".KKKKKKKKKK.",
    ".KKKKKKKKKK.",
    ".KKSSSSSSKK.",
    "..SHHHHHHS..",
    "..SHHHHHHS..",
    "..SSSSSSSS..",
    ".CCCCCCCCCC.",
    "CCCCCCCCCCCC",
    "CCC.DDDD.CCC",
    "OO..CCCC..OO",
    "....DDDD....",
    "...ZZ..ZZ...",
    "...ZZ..ZZ...",
    "..ZZZ..ZZZ..",
]
POACHER_RIGHT = [
    "...K.K..K...",
    "..KKKKKKKK..",
    "..KKKKKKKKK.",
    "..KKSSSSSSK.",
    "..KKBBGGBBK.",
    "...SSBBBBBBK",
    "....SHHHSS..",
    "....SWWWWSS.",
    "...CCCCCCCC.",
    "..CCCCDDDDCC",
    "..CCC.CC.CC.",
    "..OO.CC..CC.",
    "....DDDD....",
    "...ZZ..ZZ...",
    "...ZZ..ZZ...",
    "..ZZZ..ZZZ..",
]

# Weapon accessory overlays drawn on top of the poacher sprites:
#   0 = machete (melee poachers): bright grey blade held at the side
#   1 = rifle (ranged poachers): long dark barrel extending across the sprite
#   2 = greatsword (boss): oversized dark blade — melee half of the boss
MACHETE_ACCENT = (210, 210, 222)
RIFLE_ACCENT = (66, 56, 48)
SWORD_ACCENT = (158, 162, 184)
GOLD_TRIM = GOLD
HAND_TONE = SKIN

# machete overlays for DOWN / UP (blade juts to the right of the body)
MACHETE_DOWN = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "...........A",
    "...........A",
    "..........HA",
    "...........A",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
]
MACHETE_UP = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "...........A",
    "...........A",
    "..........HA",
    "...........A",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
]
# machete overlays for RIGHT / LEFT (blade held out in front). These grids
# are full-body silhouettes; the poacher grid is drawn first and only the
# 'A' weapon cells are overlaid on top of it.
MACHETE_RIGHT = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    ".........CC.",
    ".........CC.",
    ".........CC.",
    "............",
    "............",
]
MACHETE_LEFT = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    ".CC.........",
    ".CC.........",
    ".CC.........",
    "............",
    "............",
]
# rifle overlays: long barrel reaching across the sprite
RIFLE_DOWN = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "..........AA",
    "..........AA",
    ".........HAA",
    "..........AA",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
]
RIFLE_UP = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "..........AA",
    "..........AA",
    ".........HAA",
    "..........AA",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
]
RIFLE_RIGHT = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "..........AA",
    ".........CC.",
    ".........CC.",
    ".........CC.",
    "............",
    "............",
]
RIFLE_LEFT = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "AA..........",
    ".CC.........",
    ".CC.........",
    ".CC.........",
    "............",
    "............",
]

# boss: a comically enormous poacher — tall top hat with a gold band,
# shades with a glass glint, crimson greatcoat with gold buttons and a
# cream shirtfront, heavy boots. Palette chars:
#   K hat/hair  S skin  H lit skin  B shades  G glint  W teeth
#   R coat  E coat shade  G gold buttons (same char as glint is fine —
#     both read as bright accents)  O cream shirt  Z boots  A blade
BOSS_DOWN = [
    "....KKKKKKKK....",
    "...KKKKKKKKKK...",
    "...KGGGGGGGGK...",
    "..KKKKKKKKKKKK..",
    "...SHHHHHHHHS...",
    "...KBGBBBBGBK...",
    "...KBWBBBBWBK...",
    "...KBBBBBBBBK...",
    "....SHHWWHHHS...",
    "....SSWWWWSS....",
    "..RRRROOOORRRR..",
    ".RRRRRROGRRRRRR.",
    ".RRRRRROGRRRRRR.",
    ".RRRRRRROGRRRRR.",
    "..RREERRRRRRRR..",
    "...SS.ZZZZ.SS...",
    "...ZZ..ZZ..ZZ...",
    "..ZZZ..ZZ..ZZZ..",
]
BOSS_UP = [
    "....KKKKKKKK....",
    "...KKKKKKKKKK...",
    "...KGGGGGGGGK...",
    "..KKKKKKKKKKKK..",
    "...KKKKKKKKKK...",
    "...KSSSSSSSSK...",
    "....SHHHHHHS....",
    "....SHHHHHHS....",
    "....SSSSSSSS....",
    "....SSSSSSSS....",
    "..RRRRRRRRRRRR..",
    ".RRRRRRRRGRRRRR.",
    ".RRRRRRRRGRRRRR.",
    ".RRRRRRRRGRRRRR.",
    "..RREERRRRRRRR..",
    "...SS.ZZZZ.SS...",
    "...ZZ..ZZ..ZZ...",
    "..ZZZ..ZZ..ZZZ..",
]
BOSS_RIGHT = [
    ".....KKKKKKKK...",
    "....KKKKKKKKKK..",
    "....KGGGGGGGGK..",
    "...KKKKKKKKKKKK.",
    "....SHHHHHHHHK..",
    "....KBBBBGBBKK..",
    "....SBBBBBBBKK..",
    ".....SHHHSSSS...",
    ".....SWWWWHHS...",
    "......SWWSSS....",
    "....RRRROOOOR...",
    "...RRRRRROGRRR..",
    "...RRRRRROGRRR..",
    "...RRRRRRRGRRR..",
    "....RREERRRRR...",
    "....SS.ZZZZ.SS..",
    "....ZZ..ZZ..ZZ..",
    "...ZZZ..ZZ.ZZZ..",
]

# family member accessory overlays drawn on top of the monkey design
RIBBON_DOWN = ["R..............."]
CURL_RIGHT = ["..........RR......"]


def apply_accessories(frames, member):
    """Tint family accessories: a red bow on the mother, a blue cap band on
    the father, ribbons on the kids. Blits are pixel-aligned to the sprite's
    own character grid scale."""
    for surf in frames.values():
        cw = surf.get_width() // 26
        ch = surf.get_height() // 16
        if member == "mother":       # pink bow on top of the head
            bow = pygame.Surface((cw * 4, ch * 2), pygame.SRCALPHA)
            pygame.draw.rect(bow, (232, 96, 140), (0, 0, cw, ch * 2))
            pygame.draw.rect(bow, (232, 96, 140), (cw * 3, 0, cw, ch * 2))
            pygame.draw.rect(bow, (255, 160, 190), (cw, 0, cw * 2, ch))
            pygame.draw.rect(bow, (180, 60, 100), (cw, ch, cw * 2, ch))
            surf.blit(bow, (9 * cw, 0))
        elif member == "father":     # blue cap band across the brow
            band = pygame.Surface((cw * 5, ch), pygame.SRCALPHA)
            pygame.draw.rect(band, (58, 78, 148), (0, 0, cw * 5, ch))
            pygame.draw.rect(band, (96, 122, 196), (0, 0, cw * 5, max(1, ch // 2)))
            surf.blit(band, (10 * cw, 3 * ch))
        elif member == "sister":     # red ribbon
            ribbon = pygame.Surface((cw * 3, ch * 2), pygame.SRCALPHA)
            pygame.draw.rect(ribbon, RED, (0, 0, cw, ch * 2))
            pygame.draw.rect(ribbon, RED, (cw * 2, 0, cw, ch * 2))
            pygame.draw.rect(ribbon, (226, 92, 84), (cw, 0, cw, ch))
            surf.blit(ribbon, (11 * cw, 0))
        elif member == "brother":    # tiny green cap
            cap = pygame.Surface((cw * 4, ch * 2), pygame.SRCALPHA)
            pygame.draw.rect(cap, GREEN_DARK, (0, ch, cw * 4, ch))
            pygame.draw.rect(cap, (92, 138, 84), (cw, 0, cw * 2, ch))
            surf.blit(cap, (10 * cw, 1 * ch))
        elif member == "baby":       # orange pacifier clip dot
            pac = pygame.Surface((cw, ch), pygame.SRCALPHA)
            pygame.draw.rect(pac, ORANGE, (0, 0, cw, ch))
            surf.blit(pac, (14 * cw, 4 * ch))

# the family's home: a round yurt with a door, drawn for the ending cutscene
YURT_GRID = [
    "........KKKK........",
    ".....KKRRRRRRKK.....",
    "...KKRRRRRRRRRRKK...",
    "..KRRRRRRRRRRRRRRK..",
    ".KRRRRRRRRRRRRRRRRK.",
    ".KWWWWWWWWWWWWWWWWK.",
    "KWWWWWWWWWWWWWWWWWWK",
    "KWW..WWWWWWWWWW..WWK",
    "KWW..WWDDDDWW..WWWWK",
    "KWW..WDDDDDDW..WWWWK",
    "KWW..WDDKKDDW..WWWWK",
    "KWW..WDDKKDDW..WWWWK",
    "KWWWWWWWWWWWWWWWWWWK",
    "KWWWWWWWWWWWWWWWWWWK",
]

# coconut projectile (thrown by the hero, GBA-Zelda style combat)
COCONUT_GRID = [
    "...KKKK...",
    "..KLLLLK..",
    ".KLDDLLK..",
    ".KLDLDDK..",
    ".KLDLDDK..",
    ".KLDDLLK..",
    "..KLLLLK..",
    "...KKKK...",
]

# cage, exit door, hearts, banana, Banana Power sparkle
CAGE_GRID = [
    "KKKKKKKKKKKK",
    "K.K..K..K..K",
    "K.K..K..K..K",
    "KKKKKKKKKKKK",
    "K.K..K..K..K",
    "K.K..K..K..K",
    "KKKKKKKKKKKK",
    "K.K..K..K..K",
    "K.K..K..K..K",
    "KKKKKKKKKKKK",
]

DOOR_GRID = [
    ".KKKKKKKK.",
    ".KDDDDDDK.",
    ".KDGDDGDK.",
    ".KDDDDDDK.",
    ".KDDGDDDK.",
    ".KDDGDDDK.",
    ".KDDDDDDK.",
    ".KDDDDDDK.",
    ".KDDDDDDK.",
    ".KKKKKKKK.",
]

HEART_FULL = [
    ".RR..RR.",
    "RRRRRRRR",
    "RRRRRRRR",
    ".RRRRRR.",
    "..RRRR..",
    "...RR...",
    "........",
    "........",
]
HEART_EMPTY = [
    "..D..D..",
    ".DDDDDD.",
    ".D....D.",
    ".D....D.",
    "..D..D..",
    "...D....",
    "........",
    "........",
]

BANANA_GRID = [
    "....G.....",
    "...GG.....",
    "..YYY.....",
    ".YYYY.....",
    "YYYY......",
    "YYY.......",
    ".YYYYY....",
    "..YYYYY...",
    "....YYYYY.",
    "......YY..",
]

BANANA_POWER_GRID = [
    "...W...",
    "..WWW..",
    ".WWBWW.",
    "WWBBBWW",
    ".WWBWW.",
    "..WWW..",
    "...W...",
]

SPARKLE_GRID = [
    "..W..",
    ".WWW.",
    "WWBWW",
    ".WWW.",
    "..W..",
]

# --- decoration grids (16x16 unless noted) ---
# Every grid uses one palette vocabulary so props across themes stay
# cohesive: G/g dark & light foliage, T/t dark & light timber, R/r red,
# Y/y gold, W white/cream, B/blue, K near-black outline, S grey/stone,
# O orange, P purple, plus '.' transparent.
TREE_GRID = [
    "....KKKKKK....",
    "..KKGGGGGGKK..",
    ".KGGgGGGGGGgK.",
    ".KGgGGGGGgGGK.",
    ".KGGGgGGGGGGK.",
    ".KGgGGGGGGgGK.",
    "..KKGGGGGGKK..",
    "....KKKKKK....",
    "....KtTtK.....",
    "....KtTtK.....",
    "....KTDtK.....",
    "....KtTtK.....",
    "...KttTtK.....",
    "...KttttK.....",
]
FLOWER_GRID = [
    "................",
    "...R......Y.....",
    "..RyR....YrY....",
    "...R......Y.....",
    "................",
    "...g....g....g..",
    "...g....g....g..",
    "................",
]
MUSHROOM_GRID = [
    "................",
    "....KKKKK.......",
    "...KRRrRRRK.....",
    "..KRrRRrRRrK....",
    "..KRRRRRRRRK....",
    "....KwwwwK......",
    ".....KwwK.......",
    "......KK........",
]
LILY_GRID = [
    "................",
    "...GG...........",
    "..GGGG.....g....",
    "..GGGG....gGg...",
    "...GG.....gPgg..",
    "..........gGg...",
    "................",
    "................",
]
VINE_GRID = [
    "GG..GG..GG..GG..",
    "gG..gG..gG..gG..",
    "GG..GG..GG..GG..",
    "..GG..GG..GG..G.",
    "GG..GG..GG..GG..",
    "gG..gG..gG..gG..",
    "GG..GG..GG..GG..",
    "..GG..GG..GG..G.",
]
HOUSE_GRID = [
    ".....RRRRRR.....",
    "...RRRRRRRRRR...",
    "..RRrRRRRRRrRR..",
    ".RRRRRRRRRRRRRR.",
    ".KWWWWWWWWWWWWK.",
    ".KWBbBWWBbBWWK..",
    ".KWBbBWWBbBWWK..",
    ".KWWWWWWWWWWWWK.",
    ".KWWWWKDDKWWWWK.",
    ".KWWWWKDDKWWWWK.",
    ".KWWWWKDDKWWWWK.",
    ".KKKKKKKKKKKKKK.",
]
WELL_GRID = [
    "....KKKK........",
    "..KK....KK......",
    ".K..WW..K.......",
    ".K.WBBW.K.......",
    ".K..WW..K.......",
    "..KKKKKK........",
    "................",
    "................",
]
SCARECROW_GRID = [
    "................",
    "......YY........",
    ".....YYYY.......",
    "......YY........",
    "...K.KKKK.K.....",
    "......KK........",
    "......KK........",
    ".....K..K.......",
    "................",
]
CROP_GRID = [
    "................",
    ".g..g..g..g.....",
    ".Gg.Gg.Gg.Gg....",
    ".YyYYYYYYYYYy...",
    ".tttttttttttt...",
    "................",
    "................",
    "................",
]
FENCE_GRID = [
    "t...t...t...t...",
    "t...t...t...t...",
    "ttttttttttttt...",
    "T...T...T...T...",
    "T...T...T...T...",
    "ttttttttttttt...",
    "................",
    "................",
]
FLOWERS_ROW_GRID = [
    "................",
    ".R..Y..R..Y.....",
    ".g..g..g..g.....",
    "................",
    "................",
    "................",
    "................",
    "................",
]
PILLAR_GRID = [
    ".KSSSSSSSK.",
    "..SSsSSsS..",
    "...SSSSS...",
    "...SsSSs...",
    "...SSSSS...",
    "...SSsSS...",
    "..SSsSSSS..",
    ".KSSSSSSSK.",
]
BARREL_GRID = [
    "..KKKKKK........",
    ".KTTTTTTK.......",
    ".KTTLLTTK.......",
    ".KTTTTTTK.......",
    ".KYLLLTKY.......",
    ".KTTTTTTK.......",
    "..KKKKKK........",
    "................",
]
RUG_GRID = [
    "KKKKKKKKKKKKKKKK",
    "KPPpPPpPPpPPpPPK",
    "KPYYpPPpPPpPPYYK",
    "KPPpPPpPPpPPpPPK",
    "KPPpPPpPPpPPpPPK",
    "KKKKKKKKKKKKKKKK",
]
ARMOR_GRID = [
    "...KKKK...",
    "..KSSsSK..",
    "..KsSSsK..",
    "...KKKK...",
    "..KKKKKK..",
    ".KKsKKsKK.",
    "..KKKKKK..",
    "...KKKK...",
]
TORCH_GRID = [
    "................",
    "......OO........",
    ".....OYYO.......",
    "......OO........",
    "......Tt........",
    "......Tt........",
    "......Tt........",
    "................",
]
ROCK_GRID = [
    "................",
    "...SSSSSS.......",
    "..SSssssSS......",
    ".SSsSsssDSSS....",
    ".SSSSSSSSSSS....",
    "..SSSSSSSSS.....",
    "................",
    "................",
]
CRATER_GRID = [
    "....KKKK....",
    "..KKOOOOKK..",
    ".KOOooOOOOK.",
    ".KOoyyloOOK.",
    ".KOoyllyOOK.",
    ".KOOoooOOOK.",
    "..KKOOOOKK..",
    "....KKKK....",
]
LAVA_FLOW_GRID = [
    "................",
    ".OO........OO...",
    "OoOy......OoOy..",
    ".OO........OO...",
    "................",
    "...OO....OO.....",
    "..OoOO..OoOO....",
    "...OO....OO.....",
]
STEAM_GRID = [
    "......WW........",
    ".....W..W.......",
    "......WW........",
    "................",
    "................",
    "................",
    "................",
    "................",
]
OBSIDIAN_GRID = [
    "................",
    "...KK...........",
    "..KKKK..K.......",
    "..KKKK.KKK......",
    "...KK..KKKK.....",
    ".......KK.......",
    "................",
    "................",
]
BONE_GRID = [
    "................",
    "..W....W........",
    ".WWW..WWW.......",
    "..W....W........",
    ".....W..........",
    "....WWWW........",
    "................",
    "................",
]
LAMP_GRID = [
    "......KK........",
    ".....KYYK.......",
    ".....KYyK.......",
    "......KK........",
    "......KK........",
    "......KK........",
    "......KK........",
    "....KKKKKK......",
]
SKYSCRAPER_GRID = [
    "..KKKKKKKKKKKK..",
    "..KWWKKWWKKWWK..",
    "..KKKKKKKKKKKK..",
    "..KWWKKyyKKWWK..",
    "..KKKKKKKKKKKK..",
    "..KWWKKWWKKWWK..",
    "..KKKKKKKKKKKK..",
    "..KWWKKWWKKWWK..",
    "..KKKKKKKKKKKK..",
    "..KKKKDDDDKKKK..",
    "..KKKKDDDDKKKK..",
]
VAN_GRID = [
    "................",
    "..BBBBBBBBB.....",
    ".BBWWBBBWWBB....",
    ".BBbBBBBbBBB....",
    ".BBBBBBBBBBB....",
    "..KK......KK....",
    "..KK......KK....",
    "................",
]
MANHOLE_GRID = [
    "................",
    "....KKKKKK......",
    "...KSSSSSSK.....",
    "...KSsSSsSK.....",
    "...KSsSSsSK.....",
    "....KKKKKK......",
    "................",
    "................",
]
GREEN_PATCH_GRID = [
    "................",
    "..gG....gG......",
    ".gGGG..gGGG.....",
    "..gG....gG......",
    "................",
    "................",
    "................",
    "................",
]
DUMPSTER_GRID = [
    "................",
    ".KKKKKKKK.......",
    ".KGGgGGgK.......",
    ".KKKKKKKK.......",
    ".KGgGGgGK.......",
    ".KGGgGGgK.......",
    ".KKKKKKKK.......",
    "................",
]

# --- animal grids (8x8) ---
BIRD_GRID = [
    "..BB....",
    ".BBBB...",
    "BBWBBB..",
    ".BBBB.O.",
    "..BBBB..",
    "...B.B..",
    "........",
    "........",
]
BUTTERFLY_GRID = [
    "R......R",
    "RR....RR",
    ".RRRRRR.",
    "..K..K..",
    ".RRRRRR.",
    "RR....RR",
    "R......R",
    "........",
]
FROG_GRID = [
    ".G....G.",
    ".GG..GG.",
    ".GGGGGG.",
    "GWGGGGWG",
    ".GGGGGG.",
    ".G.GG.G.",
    "........",
    "........",
]
CHICKEN_GRID = [
    "...WW...",
    "..WWWW..",
    ".WWBWWW.",
    ".WWWWWO.",
    "..WWWW..",
    "...WW...",
    "..K..K..",
    "........",
]
DOG_GRID = [
    "..DD....",
    ".DDDD...",
    ".DBDDB..",
    ".DDDDDD.",
    "..DDDD..",
    "..D..D..",
    "........",
    "........",
]
CAT_GRID = [
    "K......K",
    "KK....KK",
    ".KKKKKK.",
    ".KBKKBK.",
    ".KKKKKK.",
    "..K..K..",
    "........",
    "........",
]
RAT_GRID = [
    "........",
    ".G....G.",
    ".GGGGGG.",
    "GBGGGGBG",
    ".GGGGGG.",
    "..G..G..",
    "........",
    "........",
]
BAT_GRID = [
    "........",
    "K......K",
    "KK.KK.KK",
    ".KKKKKK.",
    "..KRRK..",
    "..KKKK..",
    "........",
    "........",
]
GHOST_GRID = [
    "..WWWW..",
    ".WWWWWW.",
    ".WBWWBW.",
    ".WWWWWW.",
    ".WWWWWW.",
    ".W.W.W..",
    "........",
    "........",
]
LIZARD_GRID = [
    "........",
    ".GG.....",
    ".GGGG...",
    "GBGGGG..",
    ".GGGGG..",
    "..G.G.G.",
    "........",
    "........",
]
SALAMANDER_GRID = [
    "........",
    ".RR.....",
    ".RRRR...",
    "RROORRR.",
    ".RRRRR..",
    "..R.R.R.",
    "........",
    "........",
]
PIGEON_GRID = [
    "..GG....",
    ".GGGG...",
    "GGWGGG..",
    ".GGGGG.O",
    "..GGGG..",
    "...G.G..",
    "........",
    "........",
]


class SpriteBank:
    """Holds every surface used in the game."""

    def __init__(self):
        s = SCALE
        # monkey sprites: 26x16 realistic-monkey grid at 3px/char = 78x48,
        # keeping the 48px sprite height the rest of the game assumes.
        s2 = max(1, round(TILE * SCALE / 16))
        # poachers stay at the original character scale
        s_char = max(SCALE, round(1.5 * TILE * SCALE / 16))
        # --- monkey (hero + family share this design, recolored) ---
        # 3-frame walk cycle keyed by (direction, frame): frame 0 is the
        # standing pose, 1 is the mid-stride pose, 2 is a 1px body bob so
        # the gait reads even when standing on a single grid variant.
        m_cmap = self._monkey_map(FUR, FUR_DARK)
        base = {
            "right": surf_from_grid(MONKEY_RIGHT, m_cmap, s2),
            "down": surf_from_grid(MONKEY_DOWN, m_cmap, s2),
            "up": surf_from_grid(MONKEY_UP, m_cmap, s2),
        }
        r_walk = surf_from_grid(MONKEY_RIGHT_WALK, m_cmap, s2)
        d_walk = surf_from_grid(MONKEY_DOWN_WALK, m_cmap, s2)
        r_walk2 = surf_from_grid(MONKEY_RIGHT_WALK2, m_cmap, s2)
        d_walk2 = surf_from_grid(MONKEY_DOWN_WALK2, m_cmap, s2)
        walk = {"right": r_walk, "down": d_walk}
        walk2 = {"right": r_walk2, "down": d_walk2}
        # 4-frame walk cycle: 0 = standing pose, 1 = mid-stride legs,
        # 2 = standing pose with a 1px body bob, 3 = tail-flick pose
        # (bob + a flicked tail) so the gait reads as a living animal.
        self.monkey = {}
        for d, surf in base.items():
            self.monkey[(d, 0)] = surf
            self.monkey[(d, 1)] = walk[d] if d in walk else _bob(surf)
            self.monkey[(d, 2)] = _bob(surf)
            self.monkey[(d, 3)] = walk2[d] if d in walk2 else _tail_wag(_bob(surf), 2)
        # left mirrors the right-facing frames
        self.monkey[("left", 0)] = hflip(self.monkey[("right", 0)])
        self.monkey[("left", 1)] = hflip(self.monkey[("right", 1)])
        self.monkey[("left", 2)] = _bob(hflip(base["right"]))
        self.monkey[("left", 3)] = hflip(self.monkey[("right", 3)])
        # convenience: single standing surface per direction (cutscenes/HUD)
        self.monkey_standing = {d: self.monkey[(d, 0)]
                                for d in ("up", "down", "left", "right")}

        # --- family member variants (same design, different fur palettes) ---
        self.family = {}
        family_palettes = [
            ("mother", FUR_LIGHT, (150, 100, 110)),   # lighter fur + pink ribbon
            ("father", FUR_DARK, BLUE_DARK),          # darker fur + blue cap band
            ("sister", (190, 140, 100), RED),        # warm tan + red ribbon
            ("brother", (120, 90, 70), GREEN_DARK),  # young brown + green
            ("baby", CREAM, ORANGE),                  # baby cream + orange
        ]
        for name, fur, accent in family_palettes:
            cmap = self._monkey_map(fur, FUR_DARK, accent_color=accent)
            base = {
                "right": surf_from_grid(MONKEY_RIGHT, cmap, s2),
                "down": surf_from_grid(MONKEY_DOWN, cmap, s2),
                "up": surf_from_grid(MONKEY_UP, cmap, s2),
            }
            fwalk = {
                "right": surf_from_grid(MONKEY_RIGHT_WALK, cmap, s2),
                "down": surf_from_grid(MONKEY_DOWN_WALK, cmap, s2),
            }
            fwalk2 = {
                "right": surf_from_grid(MONKEY_RIGHT_WALK2, cmap, s2),
                "down": surf_from_grid(MONKEY_DOWN_WALK2, cmap, s2),
            }
            frames = {}
            for d, surf in base.items():
                frames[(d, 0)] = surf
                frames[(d, 1)] = fwalk[d] if d in fwalk else _bob(surf)
                frames[(d, 2)] = _bob(surf)
                # lifelike 4th frame: the tail flicks while the body bobs
                frames[(d, 3)] = (fwalk2[d] if d in fwalk2
                                  else _tail_wag(_bob(surf), 2))
            frames[("left", 0)] = hflip(frames[("right", 0)])
            frames[("left", 1)] = hflip(frames[("right", 1)])
            frames[("left", 2)] = _bob(hflip(base["right"]))
            frames[("left", 3)] = hflip(frames[("right", 3)])
            self.family[name] = {
                "frames": frames,
                # standing pose per direction (cutscenes use this)
                "right": frames[("right", 0)],
                "left": frames[("left", 0)],
                "down": frames[("down", 0)],
                "up": frames[("up", 0)],
            }

        # --- enemy poachers, recolored per theme.
        # Each direction has three variants: bare, machete (melee) and rifle
        # (ranged). The weapon overlay grid recolors its 'A' cells, so the
        # blade/barrel stands out against the poacher's clothing. ---
        self.poacher = {}
        enemy_colors = {
            "jungle": ((74, 66, 90), (222, 176, 120), (250, 210, 160), (140, 190, 90)),
            "village": ((110, 60, 50), (236, 196, 150), (255, 228, 186), (226, 120, 84)),
            "castle": ((60, 60, 90), (176, 142, 110), (216, 184, 150), (150, 120, 190)),
            "volcano": ((140, 50, 30), (206, 150, 112), (240, 190, 148), (250, 160, 60)),
            "city": ((30, 34, 50), (226, 190, 152), (252, 226, 190), (96, 204, 232)),
        }
        def _flip_grid(grid):
            return [row[::-1] for row in grid]

        weapon_grids = {
            (0, "down"): MACHETE_DOWN, (0, "up"): MACHETE_UP,
            (0, "right"): MACHETE_RIGHT,
            (1, "down"): RIFLE_DOWN, (1, "up"): RIFLE_UP,
            (1, "right"): RIFLE_RIGHT,
        }
        weapon_accents = {0: MACHETE_ACCENT, 1: RIFLE_ACCENT}
        # keyed by (weapon, direction, walk frame). Frames 1/2 are the
        # standing pose shifted 1px down/up so the biped's feet read as a
        # step while it moves.
        body_grids = {"down": POACHER_DOWN, "up": POACHER_UP,
                      "right": POACHER_RIGHT}
        def _compose_poacher(cloth, skin, skin_hi, weapon, d):
            """Draw the poacher's full body, then overlay its weapon.

            The body grid and the weapon overlay share the same 16x16
            footprint: the overlay is rendered with transparent 'A' cells
            only (plus 'H' for the gripping hand) and blitted on top, so
            the enemy reads as a character holding a tool instead of a
            floating blade.
            """
            grid = body_grids["right" if d == "left" else d]
            cloth_hi = tuple(min(255, c + 34) for c in cloth)
            cloth_lo = tuple(max(0, c - 30) for c in cloth)
            cmap = {"K": BLACK, "C": cloth, "O": cloth_hi, "D": cloth_lo,
                    "S": skin, "H": skin_hi, "B": BLACK, "W": WHITE,
                    "G": (160, 200, 210),   # sunglasses glass glint
                    "Z": (58, 46, 40)}      # boots
            surf = surf_from_grid(grid, cmap, s_char)
            # Weapon overlay: mirror it for LEFT by flipping the composed
            # right-facing surface. 'A' is the weapon accent, 'H' the
            # gripping hand (skin highlight); everything else is transparent.
            if d != "left":
                overlay_grid = weapon_grids[(weapon, d)]
                accent = weapon_accents[weapon]
            else:
                overlay_grid = weapon_grids[(weapon, "right")]
                accent = weapon_accents[weapon]
            ocmap = {"A": accent, "H": skin_hi}
            overlay = surf_from_grid(overlay_grid, ocmap, s_char)
            if d == "left":
                overlay = hflip(overlay)
                base = hflip(surf)
            else:
                base = surf
            base.blit(overlay, (0, 0))
            return base
        for theme_name, (cloth, skin, skin_hi, trim) in enemy_colors.items():
            self.poacher[theme_name] = {}
            for weapon in (0, 1):           # 0 machete, 1 rifle
                for d in ("down", "up", "right", "left"):
                    surf = _compose_poacher(cloth, skin, skin_hi, weapon, d)
                    self.poacher[theme_name][(weapon, d, 0)] = surf
                    # lifelike gait: step / bob / deep-bob weight shift
                    self.poacher[theme_name][(weapon, d, 1)] = _bob(surf)
                    self.poacher[theme_name][(weapon, d, 2)] = _bob(_bob(surf))

        # --- boss sprite: larger than a poacher, dark coat + greatsword ---
        # same 3-frame walk-cycle convention as the poachers.
        boss_scale = max(SCALE, round(2.0 * TILE * SCALE / 16))
        boss_grids = {"down": BOSS_DOWN, "up": BOSS_UP}
        right_rows = BOSS_RIGHT
        # The boss is a caricature: crimson greatcoat, brass buttons, dark
        # shades, pale face, gleaming steel blade. The 'O' shirt cells get a
        # cream tone so the arms read against the coat; 'Z' cells are his
        # polished boots; 'E' the coat's shaded folds.
        coat = (146, 40, 46)
        coat_lo = (98, 26, 32)
        cmap = {"K": BLACK, "R": coat, "E": coat_lo, "G": GOLD,
                "S": (222, 182, 140), "H": (242, 210, 168),
                "A": (178, 184, 206), "B": BLACK,
                "W": (244, 240, 228), "O": CREAM, "Z": (46, 38, 34)}
        self.boss = {}
        for d in ("down", "up", "right", "left"):
            grid = boss_grids.get(d, right_rows if d != "left" else _flip_grid(right_rows))
            surf = surf_from_grid(grid, cmap, boss_scale)
            self.boss[(d, 0)] = surf
            # lifelike gait: step / bob / deep-bob weight shift
            self.boss[(d, 1)] = _bob(surf)
            self.boss[(d, 2)] = _bob(_bob(surf))

        # --- walk-behind structures are built from each region's materials ---
        # keyed by (theme, kind, height, width): structures come in 1-3 tile
        # widths and 2-5 tile heights.
        self.tall = {}
        for theme_name in ("jungle", "village", "castle", "volcano", "city"):
            for kind in (0, 1, 2):
                for height in (2, 3, 4, 5):
                    for width in (1, 2, 3):
                        self.tall[(theme_name, kind, height, width)] = \
                            self._make_tall(kind, height, theme_name, width)

        # --- props ---
        self.cage = surf_from_grid(CAGE_GRID, {"K": GOLD_DARK}, s)
        self.door = surf_from_grid(DOOR_GRID, {"K": BLACK, "D": (90, 60, 40), "G": GOLD}, s)
        self.heart_full = surf_from_grid(HEART_FULL, {"R": RED, "D": RED_DARK}, s)
        self.heart_empty = surf_from_grid(HEART_EMPTY, {"D": (70, 40, 40)}, s)
        self.banana = surf_from_grid(BANANA_GRID, {"Y": GOLD, "G": GREEN_DARK}, s)
        self.banana_power = surf_from_grid(BANANA_POWER_GRID, {"W": WHITE, "B": CYAN}, s)
        self.sparkle = surf_from_grid(SPARKLE_GRID, {"W": WHITE, "B": CYAN}, s)
        self.coconut = surf_from_grid(COCONUT_GRID, {"K": FUR_DARK, "L": FUR, "D": (60, 38, 20)}, s)
        self.yurt = surf_from_grid(
            YURT_GRID,
            {"K": FUR_DARK, "R": RED_DARK, "W": CREAM, "D": (70, 46, 30)},
            s,
        )
        self.bullet = pygame.Surface((4 * max(1, s), 4 * max(1, s)), pygame.SRCALPHA)
        pygame.draw.circle(self.bullet, (255, 210, 90),
                           self.bullet.get_rect().center, max(1, 2 * max(1, s)))
        pygame.draw.circle(self.bullet, (255, 255, 200),
                           self.bullet.get_rect().center, max(1, s))

        # --- decorations, keyed by (theme, decor id) ---
        self.decor = {}
        self._build_decorations()

        # --- animals, keyed by sprite name ---
        self.animals = {}
        self._build_animals()

        self.font_big = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        self.tile_cache = {}

    def _build_decorations(self):
        s = SCALE
        D = {}

        # Every table below speaks the SAME shared palette vocabulary
        # (G/g foliage, T/t timber, R/r red, Y/y gold, W white, B/blue,
        # K outline, S/s stone, O orange, P purple, . transparent) so all
        # props read as one cohesive SNES-era set.
        jungle = {
            10: (TREE_GRID, {"K": OUTLINE, "G": GREEN, "g": LEAF_LIGHT,
                             "t": BROWN, "T": BROWN_LIGHT, "D": BROWN_DARK}),
            11: (FLOWER_GRID, {"R": RED, "Y": GOLD, "r": (236, 138, 166), "y": (244, 206, 110),
                               "g": GREEN, "G": GREEN_DARK}),
            12: (MUSHROOM_GRID, {"K": OUTLINE, "R": RED, "r": (236, 116, 92),
                                 "w": CREAM}),
            13: (VINE_GRID, {"G": GREEN, "g": GREEN_DARK}),
            14: (GREEN_PATCH_GRID, {"g": GREEN, "G": LEAF_LIGHT}),
            15: (LILY_GRID, {"g": GREEN_DARK, "G": GREEN, "P": (236, 156, 186)}),
            16: (FLOWERS_ROW_GRID, {"R": RED, "Y": GOLD, "g": GREEN}),
        }
        village = {
            20: (HOUSE_GRID, {"R": (178, 74, 52), "r": (146, 56, 40),
                              "W": CREAM, "B": (96, 130, 180),
                              "b": BLUE_DARK, "D": FUR_DARK, "K": OUTLINE}),
            21: (WELL_GRID, {"K": OUTLINE, "W": BROWN_LIGHT, "B": BLUE}),
            22: (SCARECROW_GRID, {"Y": GOLD, "K": OUTLINE}),
            23: (CROP_GRID, {"g": GREEN, "G": LEAF_LIGHT, "Y": GOLD,
                             "y": GOLD_DARK, "t": BROWN, "T": BROWN_LIGHT}),
            24: (GREEN_PATCH_GRID, {"g": GREEN, "G": LEAF_LIGHT}),
            25: (FLOWERS_ROW_GRID, {"R": RED, "Y": GOLD, "g": GREEN}),
            26: (FENCE_GRID, {"t": BROWN_LIGHT, "T": BROWN}),
        }
        castle = {
            30: (PILLAR_GRID, {"K": OUTLINE, "S": GREY_LIGHT, "s": STONE_LIGHT}),
            31: (BARREL_GRID, {"K": OUTLINE, "T": BROWN, "L": GOLD_DARK,
                               "Y": GOLD}),
            32: (RUG_GRID, {"K": (70, 40, 96), "P": PURPLE, "p": (96, 62, 122),
                            "Y": GOLD}),
            33: (ARMOR_GRID, {"K": OUTLINE, "S": GREY_LIGHT, "s": STONE_LIGHT,
                              "B": (40, 44, 58)}),
            34: (GREEN_PATCH_GRID, {"g": (96, 130, 96), "G": (128, 158, 110)}),
            35: (TORCH_GRID, {"O": ORANGE, "Y": GOLD, "T": BROWN, "t": BROWN_LIGHT}),
        }
        volcano = {
            40: (ROCK_GRID, {"S": (96, 68, 64), "s": (128, 92, 76),
                             "D": (52, 34, 34)}),
            41: (CRATER_GRID, {"K": (40, 24, 24), "O": LAVA_DARK,
                               "o": (120, 36, 22), "y": GOLD, "l": LAVA}),
            42: (LAVA_FLOW_GRID, {"O": LAVA, "o": LAVA_DARK, "y": GOLD}),
            43: (STEAM_GRID, {"W": (206, 208, 218)}),
            44: (OBSIDIAN_GRID, {"K": (46, 38, 52)}),
            45: (BONE_GRID, {"W": CREAM}),
        }
        city = {
            50: (LAMP_GRID, {"Y": GOLD, "y": (250, 224, 140),
                             "K": (72, 78, 96)}),
            51: (SKYSCRAPER_GRID, {"K": (52, 58, 78), "W": (110, 170, 200),
                                   "y": (250, 220, 130), "D": (34, 36, 50)}),
            52: (VAN_GRID, {"B": (70, 130, 160), "W": (150, 210, 230),
                            "b": BLUE_DARK, "K": OUTLINE}),
            53: (MANHOLE_GRID, {"K": (46, 50, 64), "S": (92, 96, 112),
                                "s": (124, 128, 144)}),
            54: (GREEN_PATCH_GRID, {"g": (78, 118, 78), "G": (108, 148, 96)}),
            55: (DUMPSTER_GRID, {"K": OUTLINE, "G": (88, 116, 92),
                                 "g": (64, 88, 70)}),
        }

        for theme_name, table in (("jungle", jungle), ("village", village),
                                  ("castle", castle), ("volcano", volcano),
                                  ("city", city)):
            for decor_id, (grid, cmap) in table.items():
                self.decor[(theme_name, decor_id)] = surf_from_grid(grid, cmap, s)

    def _build_animals(self):
        s = SCALE  # critters are sized relative to tiles
        tables = {
            "bird": (BIRD_GRID, {"B": BLUE, "W": WHITE, "O": ORANGE}),
            "butterfly": (BUTTERFLY_GRID, {"R": RED, "K": BLACK}),
            "frog": (FROG_GRID, {"G": GREEN, "W": WHITE}),
            "chicken": (CHICKEN_GRID, {"W": WHITE, "B": BLACK, "O": ORANGE, "K": BLACK}),
            "dog": (DOG_GRID, {"D": FUR, "B": BLACK}),
            "cat": (CAT_GRID, {"K": (60, 56, 66), "B": BLACK}),
            "rat": (RAT_GRID, {"G": GREY, "B": BLACK}),
            "bat": (BAT_GRID, {"K": (40, 36, 50), "R": RED}),
            "ghost": (GHOST_GRID, {"W": (220, 224, 235), "B": BLACK}),
            "lizard": (LIZARD_GRID, {"G": (90, 140, 80), "B": BLACK}),
            "salamander": (SALAMANDER_GRID, {"R": LAVA, "O": GOLD}),
            "pigeon": (PIGEON_GRID, {"G": GREY_LIGHT, "W": WHITE, "O": ORANGE}),
        }
        for name, (grid, cmap) in tables.items():
            surf = surf_from_grid(grid, cmap, s)
            # 2-frame walk cycle: the critter scuttles between its standing
            # pose and a 1px bob while it actually moves.
            self.animals[name] = {0: surf, 1: _bob(surf)}

    # ------------------------------------------------------------------
    def _make_tall(self, kind, height, theme_name, width=1):
        """Procedural walk-behind structure, drawn tile-by-tile so it stays
        crisp: width 1-3 tiles, height 2-5 tiles.

        kind 0 = tree (foliage canopy + trunk), 1 = building/masonry block,
        kind 2 = cliff/rock face. The bottom row is the SOLID base tile; the
        rows above it are what the player walks behind.
        """
        s = SCALE
        w = s * 8 * width  # width in tiles: 1-3 tiles wide
        h = height * s * 16  # full height in pixels
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        rng = random.Random(kind * 977 + height * 31 + width * 7 +
                            sum(map(ord, theme_name)))
        base = (height - 1) * s * 16  # y of the base row
        palette = {
            "jungle": ((26, 50, 32), (54, 92, 48), (92, 132, 62)),
            "village": ((72, 54, 38), (128, 98, 62), (190, 156, 104)),
            "castle": ((38, 40, 54), (78, 80, 100), (132, 136, 152)),
            "volcano": ((28, 22, 28), (72, 42, 40), (142, 62, 42)),
            "city": ((24, 30, 44), (54, 66, 84), (96, 124, 142)),
        }[theme_name]

        if kind == 0:      # tree
            trunk = (72, 48, 32) if theme_name != "volcano" else (48, 34, 30)
            leaf_a, leaf_b = palette[1], palette[2]
            if theme_name == "volcano":
                leaf_a, leaf_b = (54, 38, 34), (112, 54, 38)
            # trunk: base row + middle rows, textured, with root flare
            tw = s * 4
            tx = (w - tw) // 2
            for y in range(base, h):
                shade = trunk if (y // s) % 2 else (trunk[0] + 18, trunk[1] + 14, trunk[2] + 10)
                pygame.draw.rect(surf, shade, (tx, y, tw, s))
                # bark grain
                for k in range(2):
                    gx = tx + rng.randint(0, tw - s)
                    pygame.draw.rect(surf, (trunk[0] // 2, trunk[1] // 2, trunk[2] // 2),
                                    (gx, y, s // 2, s))
            # root flare: the trunk widens where it meets the ground
            for side in (-1, 1):
                rx = tx + (tw if side > 0 else -s * 2)
                pygame.draw.rect(surf, trunk, (rx, h - s * 2, s * 2, s * 2))
                pygame.draw.rect(surf, (trunk[0] // 2, trunk[1] // 2, trunk[2] // 2),
                                 (rx + s // 2, h - s, s, s))
            # canopy: stacked blob rows above the base, wide at the bottom.
            # Each band is a run of overlapping circles so the silhouette
            # reads as organic foliage rather than a rectangle.
            rows = base // (s * 8) + 3
            for r in range(rows):
                frac = (r + 1) / rows
                band_h = s * 8
                y0 = base - band_h * (r + 1)
                if y0 < 0:
                    y0 = 0
                bw = int(w * (0.55 + 0.45 * frac))
                x0 = (w - bw) // 2
                cy = y0 + band_h // 2
                # overlapping leaf clumps across the band
                n_clumps = max(2, bw // (s * 4))
                for k in range(n_clumps):
                    cx = x0 + int(bw * (k + 0.5) / n_clumps)
                    rad = int(bw * 0.32) + (s if r % 2 else 0)
                    col = leaf_a if (r + k) % 2 else leaf_b
                    pygame.draw.circle(surf, col, (cx, cy), rad)
                # fill the band body so clumps merge into a solid canopy
                pygame.draw.rect(surf, leaf_a if (r % 2) else leaf_b,
                                 (x0, y0 + band_h // 4, bw, band_h // 2))
                # dithered leaf texture + lighter top highlights
                for k in range(bw // (s * 3)):
                    lx = x0 + rng.randint(0, bw - s)
                    col = leaf_b if (r % 2) else leaf_a
                    col = (min(255, col[0] + 26), min(255, col[1] + 26), col[2])
                    pygame.draw.rect(surf, col, (lx, y0, s, s))
                hi = (min(255, leaf_b[0] + 40), min(255, leaf_b[1] + 40),
                      min(255, leaf_b[2] + 30))
                for k in range(bw // (s * 4)):
                    lx = x0 + rng.randint(0, bw - s)
                    pygame.draw.rect(surf, hi, (lx, y0, s, s // 2))
            return surf

        if kind == 1:      # building / masonry
            wall, wall_hi, roof = palette
            # body rows
            for y in range(0, h, s):
                row = y // s
                shade = wall if row % 3 else wall_hi
                pygame.draw.rect(surf, shade, (0, y, w, s))
                seam = palette[0]
                if row % 2 == 0:
                    pygame.draw.rect(surf, seam, (0, y, w, s // 2))
                # Windows and masonry details are region-specific.
                if theme_name in ("village", "city") and row % 4 == 1 and y < base:
                    for wx in range(s * 2, w - s * 4, s * 6):
                        pygame.draw.rect(surf, (24, 26, 40), (wx, y, s * 2, s * 2))
                        glass = (226, 182, 66) if theme_name == "village" else (90, 190, 220)
                        pygame.draw.rect(surf, glass, (wx + s // 2, y + s // 2, s, s))
                elif theme_name == "castle" and row % 5 == 2 and y < base:
                    pygame.draw.rect(surf, (22, 24, 34), (w // 2 - s, y, s * 2, s * 3))
                elif theme_name == "volcano" and row % 4 == 2:
                    pygame.draw.rect(surf, (196, 76, 40), (s, y, s, s // 2))
            # roof cap
            pygame.draw.rect(surf, roof, (0, 0, w, s * 2))
            pygame.draw.rect(surf, palette[0], (0, 0, w, s))
            if theme_name == "village":
                pygame.draw.polygon(surf, (142, 54, 42),
                                    [(0, s * 3), (w // 2, 0), (w, s * 3)])
            elif theme_name == "castle":
                for x in range(0, w, s * 2):
                    pygame.draw.rect(surf, wall_hi, (x, 0, s, s * 2))
            elif theme_name == "city":
                for x in range(s, w, s * 3):
                    pygame.draw.rect(surf, (90, 190, 220), (x, s, s, s))
            # door on the base row
            dw = s * 4
            pygame.draw.rect(surf, (46, 34, 28), ((w - dw) // 2, base, dw, h - base))
            hardware = (226, 182, 66) if theme_name != "city" else (90, 200, 230)
            pygame.draw.rect(surf, hardware, ((w - dw) // 2 + dw - s * 2,
                                               base + s * 2, s, s))
            return surf

        # kind 2: cliff / rock face. Built from stacked, irregular boulder
        # polygons so the silhouette reads as natural rock, not a flat wall.
        rock_lo, rock, rock_hi = palette
        # fill the body first
        pygame.draw.rect(surf, rock, (0, 0, w, h))
        # stacked boulder bands: each band is a run of overlapping polygons
        band_h = s * 8
        n_bands = max(1, h // band_h)
        for b in range(n_bands):
            y0 = h - band_h * (b + 1)
            if y0 < 0:
                y0 = 0
            shade = rock if b % 2 else rock_hi if b % 3 == 0 else rock_lo
            n_chunks = max(2, w // (s * 4))
            for k in range(n_chunks):
                cx = int(w * (k + 0.5) / n_chunks)
                cw = int(w / n_chunks) + s * 2
                ch = band_h + s * 2
                # irregular hexagonal boulder chunk
                pts = [(cx - cw // 2, y0 + ch),
                       (cx - cw // 2 + s, y0 + ch // 3),
                       (cx - cw // 4, y0),
                       (cx + cw // 4, y0 + s // 2),
                       (cx + cw // 2 - s, y0 + ch // 3),
                       (cx + cw // 2, y0 + ch)]
                col = shade if (b + k) % 2 else rock
                pygame.draw.polygon(surf, col, pts)
                # lit top facet on each boulder
                pygame.draw.polygon(surf, rock_hi,
                                    [(cx - cw // 4, y0), (cx + cw // 4, y0 + s // 2),
                                     (cx, y0 + s)])
        # crack lines running down the face
        for _ in range(max(2, w // (s * 4))):
            cx = rng.randint(0, w - s)
            cy = rng.randint(0, h - s * 3)
            pygame.draw.line(surf, rock_lo, (cx, cy),
                             (cx + rng.randint(-s, s), cy + s * 3), s // 2)
        # highlight speckles
        for _ in range(w * h // (s * s * 6)):
            sx = rng.randint(0, w - s)
            sy = rng.randint(0, h - s)
            pygame.draw.rect(surf, rock_hi, (sx, sy, s // 2, s // 2))
        if theme_name == "volcano":
            for _ in range(max(1, h // (s * 6))):
                gy = rng.randint(0, h - s)
                pygame.draw.line(surf, (214, 78, 36), (rng.randint(0, w - s * 2), gy),
                                 (rng.randint(0, w - s), gy + s * 2), s // 2)
        elif theme_name == "jungle":
            # moss creeping up the lower face
            for _ in range(max(2, w // (s * 3))):
                mx = rng.randint(0, w - s * 2)
                my = rng.randint(h // 2, h - s)
                pygame.draw.rect(surf, (64, 112, 58), (mx, my, s * 2, s))
        return surf

    @staticmethod
    def _monkey_map(fur, dark, accent_color=None):
        # Realistic monkey design: 'D' is the universal warm-near-black,
        # used as both the chunky outline and the beady eyes so family
        # recolors never tint the pupils. 'S' is the peach face/muzzle/
        # chest patch, 'E' darker limb/fur shading, 'L' the crown/brow
        # sheen, 'N' the nostril dots.
        cmap = {
            "F": fur, "D": BLACK, "S": FACE, "E": dark, "N": (46, 30, 24),
            "L": FUR_LIGHT, ".": None, " ": None,
        }
        if accent_color is not None:
            cmap["R"] = accent_color
        return cmap


POACHER_SKIN_LOCAL = (200, 168, 130)


def tile_surface(bank, tile_id, theme_name, frame=0, tile_x=0, tile_y=0,
                 region_mat=None, edge_grid=None, edge_decor=None):
    """Return a cached, region-specific tile with crisp pixel-art material detail.

    `region_mat` is the fill color of a themed sub-region (config.REGIONS):
    FLOOR tiles drawn with it use the region's ground material (e.g. swamp
    moss, crop-field dirt, bone-yard dust) instead of the theme's base floor.

    `edge_grid`/`edge_decor` are the level's tile and decor grids. When
    provided, tiles bordering a different material get soft transition
    edges (their color dissolves into the neighbour's at the shared seam)
    so floors flow from one tile/material into the next.
    """
    from .config import THEMES, FLOOR, WALL, WATER, SWAMP, SAND, MUD
    t = THEMES[theme_name]
    size = TILE * SCALE
    s = SCALE
    variant = (tile_x * 17 + tile_y * 31) % 16
    animated = tile_id in (WATER, _LAVA_ID, _FIRE_ID)
    frame_key = frame % 2 if animated else 0
    # Wall flow mask: which of the four sides of a WALL tile are bordered by
    # more wall (0=up 1=right 2=down 3=left). Interior sides blend their
    # scenery into the neighbour's instead of drawing a hard edge, so a run
    # of wall tiles reads as one continuous feature.
    wall_mask = None
    if tile_id == WALL and edge_grid is not None:
        wall_mask = 0
        for side, (ny, nx) in enumerate(((tile_y - 1, tile_x),
                                         (tile_y, tile_x + 1),
                                         (tile_y + 1, tile_x),
                                         (tile_y, tile_x - 1))):
            if (0 <= ny < len(edge_grid)
                    and 0 <= nx < len(edge_grid[ny])
                    and edge_grid[ny][nx] == WALL):
                wall_mask |= 1 << side
    # Edge-blend variant: 1..15 when the tile borders a different material
    # (corridor vs region, region vs region, soft vs firm ground), 0 for
    # plain tiles. Edges of variant tiles are drawn with the neighbour's
    # material so tiles dissolve into each other instead of hard-cutting.
    evariant = 0
    edge_key = ()
    edges = ()
    # the color this tile's body is painted with (for edge dissolving)
    own_paint = region_mat if (tile_id == FLOOR and region_mat is not None) \
        else {WATER: t["water"], SWAMP: (52, 74, 48),
              SAND: (214, 186, 128), MUD: (104, 82, 56)}.get(tile_id,
                                                             t["floor"])
    if not animated:
        from .config import (_MATS, REGIONS as _REGIONS,
                             REGION_DECOR_BASE as _RDB, SOLID_TILES as _SOLID)

        def _mat_of(d):
            """Material color for a tile: region material or theme base."""
            if d >= _RDB:
                defs = _REGIONS.get(theme_name, [])
                i = d - _RDB
                if 0 <= i < len(defs):
                    return _MATS.get(defs[i]["mat"])
                return None
            return t["floor"]

        # (grid tile id, decor id) -> displayed material color, so soft
        # ground drifts and hazards are matched by what is actually drawn
        def _mat_of_tile(nt, nd):
            if nt == FLOOR:
                return _mat_of(nd)
            if nt == WATER:
                return _MATS.get("riverbed") or t["floor"]
            if nt == SWAMP:
                return _MATS.get("swamp") or t["floor"]
            if nt == SAND:
                return _MATS.get("sand") or t["floor"]
            if nt == MUD:
                return _MATS.get("mud") or t["floor"]
            return None

        def _soft_of(tile, d):
            """Soft/slow material family ('sand'/'mud'/None) or None."""
            if tile in (SWAMP, SAND, MUD):
                return ("sand" if theme_name in ("village", "volcano")
                        else "mud")
            return None

        self_mat = region_mat if (tile_id == FLOOR and region_mat is not None) \
            else t["floor"]
        self_soft = _soft_of(tile_id, None)
        if edge_grid is not None and edge_decor is not None:
            # (side, neighbor material, neighbor soft family), side:
            # 0=up 1=right 2=down 3=left
            edges = []
            for side, (ny, nx) in enumerate(((tile_y - 1, tile_x),
                                             (tile_y, tile_x + 1),
                                             (tile_y + 1, tile_x),
                                             (tile_y, tile_x - 1))):
                if not (0 <= ny < len(edge_grid)
                        and 0 <= nx < len(edge_grid[ny])):
                    continue
                nt = edge_grid[ny][nx]
                if nt in _SOLID:
                    continue      # wall faces keep their own solid texture
                nd = edge_decor[ny][nx]
                nsoft = _soft_of(nt, nd)
                if nt == tile_id and nsoft is None \
                        and (nd >= _RDB) == (region_mat is not None):
                    continue      # same tile and same region: no seam
                nmat = _mat_of_tile(nt, nd)
                # skip if the neighbor paints the same color as this tile
                npaint = {WATER: t["water"], SWAMP: (52, 74, 48),
                          SAND: (214, 186, 128),
                          MUD: (104, 82, 56)}.get(nt, nmat)
                if npaint is not None and npaint != own_paint:
                    edges.append((side, npaint, nsoft))
            # a third distinct material would need its own edge mask; rare
            # in blob regions, so keep the two earliest edges only
            edges = edges[:2]
            edge_key = (self_mat, self_soft,
                        tuple((s, c) for s, c, _ in edges))
            if edges:
                evariant = 1 + sum(1 << s for s, _, _ in edges)
    cache_key = (theme_name, tile_id, variant, frame_key, region_mat,
                 evariant, edge_key, wall_mask or 0)
    cached = bank.tile_cache.get(cache_key)
    if cached is not None:
        return cached
    surf = pygame.Surface((size, size))
    theme_seed = sum((i + 1) * ord(ch) for i, ch in enumerate(theme_name))
    rng = random.Random(theme_seed + tile_id * 7919 + variant * 104729 + frame_key * 31)

    # --- Soft-edge transition painting -------------------------------------
    # Tiles bordering a DIFFERENT material get their shared edge painted in
    # a blend of the two materials, with a 2-step dissolve into the tile's
    # own texture and a few speckles crossing the seam. The eye then reads
    # one material flowing into the next instead of two hard rectangles
    # butting together.
    def _paint_edges(paint_surf, own_mat, self_is_soft, nedges):
        """Draw blend bands along the blended edges of `paint_surf`.

        `nedges` is the list of (side, neighbor_color, soft_family) tuples
        recorded while computing the cache key; side 0=up 1=right 2=down
        3=left. Returns nothing; the surface is modified in place.
        """
        band = s * 2          # outer band, mostly the neighbour's color
        inner = s             # dissolve step toward the tile's own color
        for side, ncol, nsoft in nedges:
            # dissolve: neighbour color at the seam, then a 2:1 blend
            # toward this tile's own material so the boundary is soft
            blend = tuple((a * 2 + b) // 3 for a, b in zip(ncol, own_mat))
            for frac, col in ((band, ncol), (inner, blend)):
                if side == 0:
                    rect = (0, 0, size, frac)
                elif side == 1:
                    rect = (size - frac, 0, frac, size)
                elif side == 2:
                    rect = (0, size - frac, size, frac)
                else:
                    rect = (0, 0, frac, size)
                pygame.draw.rect(paint_surf, col, rect)
            # ragged seam: notch the boundary line with alternating
            # blend-colored tabs so it is not a straight rectangle edge
            step = s * 2
            horiz = side in (0, 2)
            for i in range(0, size - step, step * 2):
                col = ncol if (i // step) % 2 == 0 else blend
                if horiz:
                    y = band - s if side == 0 else size - band
                    pygame.draw.rect(paint_surf, col, (i, y, step, s))
                else:
                    x = band - s if side == 3 else size - band
                    pygame.draw.rect(paint_surf, col, (x, i, s, step))

    if tile_id == FLOOR and region_mat is not None:
        # themed sub-region ground: fill with the region material and add a
        # little material speckle so the area reads as its own place. The
        # speckle uses the theme's OWN detail colors, so the region's floor
        # texture belongs to the same material family as the corridor
        # instead of floating on top of it.
        surf.fill(region_mat)
        light = tuple(min(255, c + 26) for c in region_mat)
        dark = tuple(max(0, c - 22) for c in region_mat)
        for _ in range(8):
            gx, gy = rng.randrange(1, size - s), rng.randrange(1, size - s)
            col = light if rng.random() < 0.6 else dark
            pygame.draw.rect(surf, col, (gx, gy, s * rng.choice((1, 2)), s))
        dA, dB = t["detailA"], t["detailB"]
        for _ in range(3):
            gx, gy = rng.randrange(1, size - s), rng.randrange(1, size - s)
            pygame.draw.rect(surf, dA, (gx, gy, s * rng.choice((1, 2)), s // 2))
        for _ in range(2):
            gx, gy = rng.randrange(1, size - s), rng.randrange(1, size - s)
            pygame.draw.rect(surf, dB, (gx, gy, s, s))
        if edges:
            _paint_edges(surf, region_mat, self_soft, edges)
        bank.tile_cache[cache_key] = surf
        return surf

    if tile_id == FLOOR:
        surf.fill(t["floor"])
        dA, dB = t["detailA"], t["detailB"]
        dHi, dLo = t["detailHi"], t["detailLo"]
        if theme_name == "jungle":
            # mossy floor: soft light patches, grass tufts and fallen leaves,
            # all drawn from the jungle palette so tiles stay cohesive
            for _ in range(3):
                gx, gy = rng.randrange(0, size - s * 3), rng.randrange(0, size - s * 3)
                pygame.draw.ellipse(surf, dA, (gx, gy, s * 4, s * 3))
            for _ in range(4):
                gx, gy = rng.randrange(s, size - s * 2), rng.randrange(s, size - s * 2)
                # little grass tuft: three blades
                for bx in (0, s, s * 2):
                    pygame.draw.rect(surf, dB if bx else dHi,
                                     (gx + bx, gy + (s // 2 if bx == s else 0), s // 2, s))
            for _ in range(2):
                gx, gy = rng.randrange(size - s * 2), rng.randrange(size - s * 2)
                pygame.draw.rect(surf, dLo, (gx, gy, s * 2, s))  # leaf shadow
            if variant % 3 == 0:
                pygame.draw.rect(surf, dHi, (size // 2, size // 2, s, s))
        elif theme_name == "village":
            # packed-earth path: horizontal straw flecks and a subtle rut
            for _ in range(6):
                gx, gy = rng.randrange(s, size - s * 2), rng.randrange(s, size - s * 2)
                pygame.draw.rect(surf, dA, (gx, gy, s * rng.choice((2, 3)), s // 2))
            for _ in range(3):
                gx, gy = rng.randrange(s, size - s * 2), rng.randrange(s, size - s * 2)
                pygame.draw.rect(surf, dB, (gx, gy, s, s // 2))  # straw highlight
            gy = size // 2 + (variant % 3) * s // 2
            pygame.draw.line(surf, dLo, (0, gy), (size, gy), s // 2)
            if variant % 4 == 0:
                pygame.draw.rect(surf, dHi, (s, s, s, s))  # pebble
        elif theme_name == "castle":
            # flagstone floor: offset courses, chipped corners, sheen
            half = size // 2
            pygame.draw.rect(surf, dLo, (0, 0, size, s // 2))
            pygame.draw.rect(surf, dLo, (0, half, size, s // 2))
            pygame.draw.rect(surf, dLo, (half, 0, s // 2, half))
            off = (variant % 2) * (size // 4)
            for gy in (0, half):
                for gx in range(off, size, size // 2):
                    pygame.draw.rect(surf, dLo, (gx, gy, s // 2, half))
            for _ in range(3):
                gx, gy = rng.randrange(s, size - s * 2), rng.randrange(s, size - s * 2)
                pygame.draw.rect(surf, dA, (gx, gy, s, s))     # worn spot
            pygame.draw.rect(surf, dB, (s * 2, s * 2, s, s // 2))  # sheen
            if variant % 5 == 0:
                pygame.draw.rect(surf, dLo, (size - s * 3, size - s * 2, s * 2, s))
        elif theme_name == "volcano":
            # cracked basalt: dark plates, glowing seams, ember specks
            for _ in range(4):
                gx, gy = rng.randrange(s, size - s * 2), rng.randrange(s, size - s * 2)
                pygame.draw.rect(surf, dLo, (gx, gy, s * 2, s))
            for _ in range(3):
                gx, gy = rng.randrange(size - s * 2), rng.randrange(size - s * 2)
                pygame.draw.rect(surf, dA, (gx, gy, s, s))
            if variant % 3 == 0:
                # glowing crack through the plate
                x0, y0 = s, size - s * 2
                pygame.draw.line(surf, (178, 60, 32), (x0, y0),
                                 (size // 2, size // 2), s // 2)
                pygame.draw.line(surf, (178, 60, 32), (size // 2, size // 2),
                                 (size - s, s), s // 2)
                pygame.draw.rect(surf, (232, 92, 40), (size // 2 - s // 2,
                                                       size // 2 - s // 2, s, s))
            if variant % 4 == 1:
                pygame.draw.rect(surf, (250, 160, 60), (s * 2, s * 3, s // 2, s // 2))
        elif theme_name == "city":
            # asphalt slab: expansion joints, tar patches, painted marking
            pygame.draw.rect(surf, dLo, (0, 0, size, s // 2))
            pygame.draw.rect(surf, dLo, (0, 0, s // 2, size))
            for _ in range(5):
                gx, gy = rng.randrange(s, size - s * 2), rng.randrange(s, size - s * 2)
                pygame.draw.rect(surf, dA, (gx, gy, s, s))
            for _ in range(2):
                gx, gy = rng.randrange(s, size - s * 2), rng.randrange(s, size - s * 2)
                pygame.draw.rect(surf, dB, (gx, gy, s * 2, s // 2))
            if variant % 4 == 0:
                # faded lane marking on the avenue slabs
                pygame.draw.rect(surf, (196, 190, 150), (size // 2 - s // 2, 0,
                                                         s, size))
            if variant % 5 == 2:
                pygame.draw.rect(surf, dHi, (s * 2, size - s * 2, s, s // 2))
        if edges:
            _paint_edges(surf, t["floor"], self_soft, edges)
        bank.tile_cache[cache_key] = surf
        return surf

    if tile_id == WALL:
        # Each region's walls are built from that setting's own scenery:
        # jungle = layered tree trunks, vines and canopy, village = timber-
        # framed adobe, castle = cut-stone masonry, volcano = basalt with
        # lava seams, city = concrete facade with lit windows. Walls blend
        # their scenery across sides that are bordered by more wall (masks
        # from the neighbor grid) and carry more per-tile variety.
        surf.fill(t["wall"])
        wm = wall_mask or 0

        def _open_sides():
            """Sides whose wall border is not itself a wall tile."""
            return [side for side in range(4) if not (wm & (1 << side))]

        def _edge_band(side, col):
            """Paint a full-length scenery band along an open side."""
            if side == 0:
                pygame.draw.rect(surf, col, (0, 0, size, s))
            elif side == 2:
                pygame.draw.rect(surf, col, (0, size - s, size, s))
            elif side == 3:
                pygame.draw.rect(surf, col, (0, 0, s, size))
            else:
                pygame.draw.rect(surf, col, (size - s, 0, s, size))

        def _edge_dots(side, col, n=2):
            """Scatter dots along an open side so scenery spills over it."""
            for i in range(n):
                pos = rng.randrange(s, size - s * 2)
                if side == 0:
                    pygame.draw.rect(surf, col, (pos, 0, s, s))
                elif side == 2:
                    pygame.draw.rect(surf, col, (pos, size - s, s, s))
                elif side == 3:
                    pygame.draw.rect(surf, col, (0, pos, s, s))
                else:
                    pygame.draw.rect(surf, col, (size - s, pos, s, s))

        if theme_name == "jungle":
            # layered canopy: dark undergrowth, varied leaf clumps, vines
            # and a woody trunk woven through. Trunks reach the top of the
            # tile so vertical wall runs read as one tall tree line.
            pygame.draw.rect(surf, (26, 52, 32), (0, 0, size, size))
            for _ in range(14 + variant % 5):
                gx = rng.randrange(-s, size)
                gy = rng.randrange(-s, size)
                r = rng.randrange(s * 2, s * 4)
                col = rng.choice(((34, 74, 42), (44, 92, 50), t["wall2"],
                                  (58, 108, 58), (72, 126, 66),
                                  (24, 44, 30)))
                pygame.draw.circle(surf, col, (gx, gy), r)
            # lighter leaf highlights on the upper clumps
            for _ in range(6):
                gx = rng.randrange(size)
                gy = rng.randrange(size // 2)
                pygame.draw.circle(surf, (112, 150, 74), (gx, gy),
                                   rng.randrange(s, s * 2))
            # hanging vines drop from the top edge so canopy rows connect
            for _ in range(2 + variant % 3):
                vx = rng.randrange(s, size - s)
                vlen = rng.randrange(size // 2, size - s)
                pygame.draw.line(surf, (58, 108, 58), (vx, 0),
                                 (vx + rng.randrange(-s, s + 1), vlen), s // 2)
                pygame.draw.circle(surf, (96, 140, 70),
                                   (vx + rng.randrange(-s, s + 1), vlen), s)
            # woody trunk strips: variant-dependent count and position,
            # full height so vertical runs read as one continuous trunk
            for _ in range(2 + variant % 3):
                gx = rng.randrange(s, size - s * 2)
                pygame.draw.rect(surf, (74, 52, 34), (gx, 0, s * 2, size))
                pygame.draw.rect(surf, (96, 68, 44), (gx + s // 2, 0, s, size))
                # bark notch highlights
                for _ in range(2):
                    ny = rng.randrange(size)
                    pygame.draw.rect(surf, (60, 42, 28),
                                     (gx + s // 2, ny, s, s // 2))
            # roots spread along an open bottom so the tree line meets the
            # ground instead of stopping dead
            if not (wm & (1 << 2)):
                for _ in range(3):
                    rx = rng.randrange(s, size - s * 2)
                    pygame.draw.line(surf, (74, 52, 34), (rx, size - s * 2),
                                     (rx + rng.randrange(-s * 2, s * 2 + 1),
                                      size - s // 2), s)
        elif theme_name == "village":
            # adobe wall with exposed timber framing and a tiled cap. The
            # cap tiles run the full width so roof rows stay continuous;
            # variant-dependent number of braces breaks up long runs.
            surf.fill((172, 132, 88))
            pygame.draw.rect(surf, (140, 104, 66), (0, 0, size, s * 2))
            for _ in range(6 + variant % 4):
                gx, gy = rng.randrange(size), rng.randrange(s * 2, size)
                pygame.draw.rect(surf, (196, 156, 108), (gx, gy, s * 2, s))
            # a few adobe blocks with visible seams
            for _ in range(3 + variant % 3):
                bx = rng.randrange(s, size - s * 3)
                by = rng.randrange(s * 3, size - s * 3)
                pygame.draw.rect(surf, (150, 116, 76),
                                 (bx, by, s * 3, s * 2), 1)
            # timber posts: left/right posts only on open sides so interior
            # joins blend into the neighbour tile
            if not (wm & (1 << 3)):
                pygame.draw.rect(surf, (92, 62, 44), (0, 0, s, size))
            if not (wm & (1 << 1)):
                pygame.draw.rect(surf, (92, 62, 44), (size - s, 0, s, size))
            # diagonal braces (1-2 depending on variant)
            for _ in range(1 + variant % 2):
                if _ % 2:
                    pygame.draw.line(surf, (92, 62, 44), (s, s * 2),
                                     (size - s, size - s * 2), s)
                else:
                    pygame.draw.line(surf, (92, 62, 44),
                                     (size - s, s * 2), (s, size - s * 2), s)
            # terracotta tile cap along the top, full width for continuity
            for gx in range(0, size, s * 2):
                pygame.draw.rect(surf, (150, 74, 52), (gx, 0, s * 2, s))
                pygame.draw.rect(surf, (178, 92, 62), (gx, 0, s, s))
            # a hanging shutter or window accent on some variants
            if variant % 3 == 0:
                wx = rng.randrange(s * 2, size - s * 4)
                pygame.draw.rect(surf, (70, 48, 36),
                                 (wx, s * 3, s * 2, s * 2))
                pygame.draw.rect(surf, (140, 96, 60),
                                 (wx + s // 2, s * 3 + s // 2, s, s))
        elif theme_name == "castle":
            # cut-stone masonry: offset courses with mortar lines and
            # variant-dependent block sizes; occasional arched niche or
            # banner keeps long hall walls from looking uniform
            surf.fill(t["wall"])
            pygame.draw.rect(surf, t["wall2"], (0, 0, size, s))
            course_h = s * 2 + (s if variant % 2 else 0)
            for gy in range(s, size, course_h):
                off = (gy // (s * 2) % 2) * (size // 4)
                pygame.draw.line(surf, (34, 36, 48), (0, gy), (size, gy),
                                 s // 2)
                for gx in range(off, size, size // 2):
                    pygame.draw.line(surf, (34, 36, 48), (gx, gy),
                                     (gx, min(size, gy + course_h)), s // 2)
            # chiselled highlights on a couple of stones
            for _ in range(3):
                gx = rng.randrange(size - s * 2)
                gy = rng.randrange(s, size - s)
                pygame.draw.line(surf, (110, 110, 130), (gx, gy),
                                 (gx + s * 2, gy), s // 2)
            if variant % 5 == 0:
                # arched wall niche
                nx0 = size // 2 - s
                pygame.draw.rect(surf, (24, 26, 38),
                                 (nx0, s * 3, s * 3, size - s * 6))
                pygame.draw.arc(surf, (24, 26, 38),
                                (nx0, s * 2, s * 3, s * 3), 0, 3.14159, s)
            elif variant % 5 == 2:
                # hanging banner
                pygame.draw.rect(surf, (110, 40, 46),
                                 (size // 2 - s, s * 2, s * 2, size // 2))
                pygame.draw.rect(surf, (200, 170, 90),
                                 (size // 2 - s, s * 2 + size // 4, s * 2,
                                  s // 2))
        elif theme_name == "volcano":
            # jagged basalt rock face split by glowing lava seams. Crack
            # count varies with the tile so seams read as a vein network
            # crossing the whole wall rather than repeating identical cells.
            surf.fill((52, 30, 32))
            for _ in range(9 + variant % 4):
                gx, gy = rng.randrange(-s, size), rng.randrange(-s, size)
                pts = [(gx, gy), (gx + s * 3, gy + s), (gx + s * 2, gy + s * 3),
                       (gx - s, gy + s * 2)]
                col = rng.choice(((70, 40, 40), (88, 48, 42), t["wall2"],
                                  (44, 26, 28)))
                pygame.draw.polygon(surf, col, pts)
            # glowing cracks, count depends on variant
            for _ in range(3 + variant % 3):
                x0, y0 = rng.randrange(size), rng.randrange(size)
                pygame.draw.line(surf, (214, 78, 36), (x0, y0),
                                 (min(size, x0 + s * 3),
                                  min(size, y0 + s * 2)), s // 2)
                pygame.draw.line(surf, (255, 140, 60), (x0, y0),
                                 (min(size, x0 + s * 2),
                                  min(size, y0 + s)), s // 2)
            # a molten seam runs along the bottom on open-bottom tiles so
            # lava veins connect between wall runs
            if not (wm & (1 << 2)):
                pygame.draw.rect(surf, (214, 78, 36),
                                 (0, size - s, size, s // 2))
        elif theme_name == "city":
            # concrete facade panel: window grid density varies with the
            # variant, steel ledge spans the full width, occasional vent
            # or panel seam breaks up long facades
            surf.fill((44, 48, 62))
            pygame.draw.rect(surf, t["wall2"],
                             (s, s, size - s * 2, size - s * 2))
            n_win = 3 + variant % 3
            for _ in range(n_win):
                gx = rng.randrange(s, size - s * 3)
                gy = rng.randrange(s, size - s * 4)
                window = pygame.Rect(gx, gy, s * 2, s * 3)
                pygame.draw.rect(surf, (28, 32, 46), window)
                lit = rng.random() < 0.6
                pygame.draw.rect(surf, (255, 214, 120) if lit
                                 else (80, 170, 200),
                                 window.inflate(-s, -s), 1)
            if variant % 4 == 2:
                # ventilation unit
                vx = rng.randrange(s, size - s * 3)
                pygame.draw.rect(surf, (60, 66, 84),
                                 (vx, s * 4, s * 3, s * 2))
                for i in range(3):
                    pygame.draw.rect(surf, (30, 34, 48),
                                     (vx + s, s * 4 + i * s // 2, s * 2,
                                      s // 4))
            # horizontal steel ledge + rivets, full width for continuity
            pygame.draw.rect(surf, (70, 76, 94), (0, size - s * 2, size, s))
            for gx in range(s, size, s * 3):
                pygame.draw.rect(surf, (110, 118, 138),
                                 (gx, size - s * 2 + s // 2, s // 2,
                                  s // 2))
        # soft, scenery-specific rim only on sides facing non-wall tiles:
        # wall runs share their texture with neighbours instead of every
        # cell getting a hard border, so the run reads as one feature
        _rim_cols = {
            "jungle": ((16, 34, 22), (96, 140, 70)),
            "village": ((120, 88, 56), (178, 92, 62)),
            "castle": ((34, 36, 48), (110, 110, 130)),
            "volcano": ((30, 16, 18), (255, 140, 60)),
            "city": ((28, 32, 46), (110, 118, 138)),
        }.get(theme_name, ((20, 20, 28), t["wall2"]))
        for side in _open_sides():
            _edge_band(side, _rim_cols[0])
            _edge_dots(side, _rim_cols[1], n=1 + variant % 2)
        if variant % 4 == 0:
            pygame.draw.line(surf, t["wall2"], (0, 0), (size, 0), s // 2)
        if variant % 4 == 1 and not (wm & (1 << 1)):
            pygame.draw.line(surf, BLACK,
                             (size - s // 2, 0), (size - s // 2, size),
                             s // 2)
        bank.tile_cache[cache_key] = surf
        return surf

    if tile_id == WATER:
        # shallow water: deep base tone, lighter ripple bands and a foam
        # glint, all tinted from the theme palette so rivers/lakes match
        # their surroundings instead of flashing pure white
        base = t["water"]
        light = tuple(min(255, c + 46) for c in base)
        dark = tuple(max(0, c - 26) for c in base)
        surf.fill(base)
        # gentle horizontal banding (depth variation)
        for i, wy in enumerate((size // 4, size // 2, 3 * size // 4)):
            pygame.draw.rect(surf, dark if i % 2 else light,
                             (0, wy, size, s // 2))
        # animated surface ripple: two drifting dashes per band
        off = (frame * s) % size
        for i, wy in enumerate((size // 4, size // 2, 3 * size // 4)):
            shift = (off + i * size // 3) % size
            pygame.draw.rect(surf, light, (shift, wy, size // 3, s // 2))
            pygame.draw.rect(surf, t["detailHi"] if "detailHi" in t else WHITE,
                             ((shift + size // 2) % size, wy, size // 5, s // 2))
        # foam sparkle
        if rng.random() < 0.5:
            pygame.draw.rect(surf, light,
                             (rng.randint(0, size - s), rng.randint(0, size - s), s, s))
        bank.tile_cache[cache_key] = surf
        return surf

    if tile_id in HAZARD_TILES:
        surf = _hazard_surface(tile_id, theme_name, frame)
        bank.tile_cache[cache_key] = surf
        return surf

    if tile_id in (SWAMP, SAND, MUD):
        # soft slow-ground tiles: each reads clearly as its own surface
        if tile_id == SWAMP:
            # murky bog: dark olive water with a sunken sheen, lily glints
            base, light, dark = (52, 74, 48), (78, 104, 66), (34, 52, 32)
            surf.fill(base)
            for _ in range(5):
                gx, gy = rng.randrange(0, size - s * 3), rng.randrange(0, size - s * 3)
                pygame.draw.ellipse(surf, dark, (gx, gy, s * 3, s * 2))
            for _ in range(3):
                gx, gy = rng.randrange(0, size - s), rng.randrange(0, size - s)
                pygame.draw.rect(surf, light, (gx, gy, s * 2, s // 2))
            if variant % 3 == 0:
                pygame.draw.ellipse(surf, (110, 150, 84),
                                    (size - s * 3, size - s * 3, s * 2, s * 2))
        elif tile_id == SAND:
            # loose beach/desert sand: warm grain, wind ripples, shell fleck
            base, light, dark = (214, 186, 128), (236, 212, 160), (186, 156, 102)
            surf.fill(base)
            for i, wy in enumerate((size // 4, size // 2, 3 * size // 4)):
                shift = (variant * s + i * size // 5) % size
                pygame.draw.rect(surf, light, (shift, wy, size // 2, s // 2))
            for _ in range(6):
                gx, gy = rng.randrange(0, size - s), rng.randrange(0, size - s)
                pygame.draw.rect(surf, dark if rng.random() < 0.5 else light,
                                 (gx, gy, s // 2, s // 2))
            if variant % 4 == 1:
                pygame.draw.rect(surf, WHITE,
                                 (size - s * 2, size // 2, s, s))
        else:
            # trodden mud: wet brown with boot prints and a sticky glint
            base, light, dark = (104, 82, 56), (136, 110, 78), (78, 60, 40)
            surf.fill(base)
            for _ in range(4):
                gx, gy = rng.randrange(0, size - s * 2), rng.randrange(0, size - s * 2)
                pygame.draw.ellipse(surf, dark, (gx, gy, s * 2, s))
            if variant % 2 == 0:
                pygame.draw.ellipse(surf, dark,
                                    (size // 3, size // 3, s * 2, s * 2))
                pygame.draw.ellipse(surf, light,
                                    (size // 3, size // 3, s * 2, s // 2))
            pygame.draw.rect(surf, light,
                             (rng.randrange(0, size - s), rng.randrange(0, size - s),
                              s, s // 2))
        if edges:
            # soft ground drifts blend into the surrounding floor
            _paint_edges(surf, own_paint, self_soft, edges)
        bank.tile_cache[cache_key] = surf
        return surf

    # fallback floor
    surf.fill(t["floor"])
    if edges:
        _paint_edges(surf, t["floor"], self_soft, edges)
    bank.tile_cache[cache_key] = surf
    return surf


def _hazard_surface(tile_id, theme_name, frame=0):
    """Procedural texture for damaging hazard tiles (lava, fire, spikes).
    Animated where it makes sense."""
    from .config import THEMES
    t = THEMES[theme_name]
    size = TILE * SCALE
    s = SCALE
    surf = pygame.Surface((size, size))
    rng = random.Random((tile_id * 7919 + frame) & 0xFFFF)

    if tile_id == _LAVA_ID:
        # bubbling lava: dark crust with glowing cracks
        surf.fill((120, 30, 10))
        for _ in range(10):
            gx = rng.randint(0, size - s * 2)
            gy = rng.randint(0, size - s * 2)
            pygame.draw.rect(surf, (232, 92, 40), (gx, gy, s * 2, s))
            pygame.draw.rect(surf, (250, 160, 60), (gx + s // 2, gy, s, s))
        # animated glow pulse
        pulse = (frame % 2) * s
        pygame.draw.rect(surf, (255, 200, 80), (0, size // 2 + pulse, size, s // 2))
        return surf

    if tile_id == _FIRE_ID:
        # Real-feeling flames: several tongues of overlapping triangles in
        # the black-body-radiation order (deep red base -> orange ->
        # yellow -> near-white hot core), swaying sideways between the two
        # animation frames, over a charred ember bed with glowing coals.
        surf.fill((36, 18, 14))
        # charred ground texture + ember bed
        for _ in range(6):
            gx = rng.randint(0, size - s * 2)
            gy = rng.randint(size - s * 2, size - s // 2)
            pygame.draw.rect(surf, (26, 12, 10), (gx, gy, s * 2, s // 2))
        for _ in range(4):
            gx = rng.randint(0, size - s)
            pygame.draw.rect(surf, (200 + rng.randint(0, 55),
                                    70 + rng.randint(0, 50), 24),
                             (gx, size - s - rng.randint(0, s // 2),
                              s, s // 2))
        # flame tongues: (x center, height fraction, sway direction)
        tongues = ((size * 0.18, 0.85, 1), (size * 0.42, 1.0, -1),
                   (size * 0.66, 0.75, 1), (size * 0.86, 0.9, -1))
        layers = (((214, 62, 24), 1.00),      # deep red outer mantle
                  ((244, 118, 30), 0.82),     # orange body
                  ((252, 186, 52), 0.60),     # yellow flame
                  ((255, 244, 190), 0.36))    # white-hot core
        sway = (frame % 2) * s // 2           # lean alternates per frame
        for cx0, hfrac, sdir in tongues:
            h = int((size - s * 2) * hfrac)
            base_y = size - s                 # flames rise from the bed
            top_x = cx0 + sdir * sway * 2     # tip leans with the sway
            for col, hf in layers:
                w = max(s, int(s * 2.5 * hf))
                hh = int(h * hf)
                tip = (int(top_x * hf + cx0 * (1 - hf)), base_y - hh)
                pygame.draw.polygon(
                    surf, col,
                    [(int(cx0 - w), base_y), (int(cx0 + w), base_y), tip])
            # a detached ember spark above the tallest tongues
            if hfrac >= 0.9:
                pygame.draw.rect(
                    surf, (255, 210, 120),
                    (int(top_x), base_y - h - s - (frame % 2) * s // 2,
                     s // 2 + 1, s // 2 + 1))
        return surf

    if tile_id == _SPIKES_ID:
        # metal spike trap: dark plate with light spikes
        surf.fill((50, 50, 60))
        for sx in range(0, size, s * 3):
            pygame.draw.polygon(surf, (180, 180, 195),
                                [(sx, size), (sx + s, size // 3), (sx + s * 2, size)])
            pygame.draw.polygon(surf, (230, 230, 240),
                                [(sx + s // 2, size), (sx + s, size // 3), (sx + s + s // 2, size)])
        return surf

    surf.fill(t["floor"])
    return surf
