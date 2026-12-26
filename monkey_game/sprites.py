"""Procedurally generated pixel-art sprites (EarthBound / SNES style).

All sprites are defined as small character grids and converted to surfaces,
so the game has zero external asset dependencies. The monkey hero and his
family share the SAME quadruped design (body on all fours, curly tail);
family members are recolored variants.
"""

import pygame
import random

from .config import (
    BLACK, WHITE, CREAM, RED, RED_DARK, GOLD, GOLD_DARK, BLUE, BLUE_DARK,
    SKIN, FUR, FUR_DARK, FUR_LIGHT, GREEN, GREEN_DARK, GREY, GREY_LIGHT,
    PURPLE, ORANGE, LAVA, LAVA_DARK, CYAN, TILE, SCALE,
    HAZARD_TILES, LAVA as _LAVA_ID, FIRE as _FIRE_ID, SPIKES as _SPIKES_ID,
    THORNS as _THORNS_ID, ICE as _ICE_ID,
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
# Monkey hero (and family) — quadruped, curly tail. Cleanly outlined 20x16
# grids:  D outline  F fur  L light fur  S face/muzzle  E eye  N nose
#           M muzzle shade  . transparent
# ---------------------------------------------------------------------------

MONKEY_RIGHT = [
    "..........................",
    "..........................",
    "..................DDDD....",
    ".................DFFFFD...",
    "..DDDD..........DFEFEFFD..",
    ".D...D..........DFFFFNFD..",
    ".D.DDD..........DFFSSFFD..",
    ".D.DDD...........DFFFFD...",
    "..................DDDD....",
    "......DDDDDDDDDDDD........",
    "........DFFFFFFFFD........",
    "........DDDDDDDDDD........",
    ".........D..D..D.D........",
    ".........D..D..D.D........",
    "..........................",
    "..........................",
]

MONKEY_DOWN = [
    "..........................",
    "............DDDD..........",
    "...........DDFFDD.........",
    "..........DDFFFFDD........",
    "..DDDD....DEFFFEFD........",
    ".D...D....DFFNFFFD........",
    ".D.DDD....DDSSSFDD........",
    ".D.DDD.....DDFFDD.........",
    "............DDDD..........",
    "......DDDDDDDDDDDD........",
    "........DFFFFFFFFD........",
    "........DDDDDDDDDD........",
    ".........D..D..D.D........",
    ".........D..D..D.D........",
    "..........................",
    "..........................",
]

MONKEY_UP = [
    "..........................",
    "............DDDD..........",
    "...........DDFFDD.........",
    "..........DDFFFFDD........",
    "..DDDD....DFFFFFFD........",
    ".D...D....DFFFFFFD........",
    ".D.DDD....DDFFFFDD........",
    ".D.DDD.....DDFFDD.........",
    "............DDDD..........",
    "......DDDDDDDDDDDD........",
    "........DFFFFFFFFD........",
    "........DDDDDDDDDD........",
    ".........D..D..D.D........",
    ".........D..D..D.D........",
    "..........................",
    "..........................",
]

# standing poacher (biped) used for enemies, recolored per theme
POACHER_DOWN = [
    "...KKKKKK...",
    "..KKKKKKKK..",
    ".KKSSSSSSKK.",
    ".KKSBSBSBKK.",
    "..SSSSSSSS..",
    "...SSSSSS...",
    "..CCCCCCCC..",
    ".CCCCCCCCCC.",
    ".CC.CCCC.CC.",
    "CC..CCCC..CC",
    "....KK.KK...",
    "....BB.BB...",
]
POACHER_UP = [
    "...KKKKKK...",
    "..KKKKKKKK..",
    ".KKKKKKKKKK.",
    ".KKKKKKKKKK.",
    "..KKKKKKKK..",
    "...KKKKKK...",
    "..CCCCCCCC..",
    ".CCCCCCCCCC.",
    ".CC.CCCC.CC.",
    "CC..CCCC..CC",
    "....KK.KK...",
    "....BB.BB...",
]
POACHER_RIGHT = [
    "....KKKKKK..",
    "...KKKKKKKK.",
    "....KSSSSKK.",
    "....KSSBSBK.",
    ".....SSSSSS.",
    "....SSSSSS..",
    "...CCCCCCC..",
    "..CCCCCCCCC.",
    "....CCCCC.C.",
    "....CC.CC...",
    "....KK.KK...",
    "....BB.BB...",
]

# Weapon accessory overlays drawn on top of the poacher sprites:
#   0 = machete (melee poachers): bright grey blade held at the side
#   1 = rifle (ranged poachers): long dark barrel extending across the sprite
#   2 = greatsword (boss): oversized dark blade — melee half of the boss
MACHETE_ACCENT = (205, 205, 215)
RIFLE_ACCENT = (60, 52, 46)
SWORD_ACCENT = (150, 155, 175)

# machete overlays for DOWN / UP (blade juts to the right of the body)
MACHETE_DOWN = [
    "............",
    "............",
    "............",
    "............",
    "............",
    "............",
    "..........AA",
    "..........AA",
    "..........AA",
    "..........AA",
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
    "..........AA",
    "..........AA",
    "..........AA",
    "..........AA",
    "............",
    "............",
]
# machete overlays for RIGHT / LEFT (blade extends in front of the hero)
MACHETE_RIGHT = [
    "....KKKKKK..",
    "...KKKKKKKK.",
    "....KSSSSKK.",
    "....KSSBSBK.",
    ".....SSSSSS.",
    "....SSSSSS..",
    "...CCCCCCC..",
    "AA.CCCCCCC.A",
    "AA.CCCCC..A.",
    "....CC.CC...",
    "....KK.KK...",
    "....BB.BB...",
]
MACHETE_LEFT = [
    "..KKKKKK....",
    ".KKKKKKKK...",
    ".KKSSSSKK...",
    ".KKBKSSSS...",
    "SSSSSS.......",
    "..SSSSSS.....",
    "..CCCCCCC...",
    "A.CCCCCCC.AA",
    ".A.CCCCC..A.",
    "...CC.CC....",
    "...KK.KK....",
    "...BB.BB....",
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
    "..........AA",
    "..........AA",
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
    "..........AA",
    "..........AA",
    "............",
    "............",
]
RIFLE_RIGHT = [
    "....KKKKKK..",
    "...KKKKKKKK.",
    "....KSSSSKK.",
    "....KSSBSBK.",
    ".....SSSSSS.",
    "....SSSSSS..",
    "...CCCCCCC..",
    "AA.CCCCCCC.A",
    "AA.CCCCC..A.",
    "....CC.CC...",
    "....KK.KK...",
    "....BB.BB...",
]
RIFLE_LEFT = [
    "..KKKKKK....",
    ".KKKKKKKK...",
    ".KKSSSSKK...",
    ".KKBKSSSS...",
    "SSSSSS.......",
    "..SSSSSS.....",
    "..CCCCCCC...",
    "A.CCCCCCC.AA",
    ".A.CCCCC..A.",
    "...CC.CC....",
    "...KK.KK....",
    "...BB.BB....",
]

# boss: larger biped with hat, greatsword in one hand and a rifle in the other
# K hat, S skin, R red coat, A greatsword blade, W rifle
BOSS_DOWN = [
    "......KKKK.....",
    ".....KKKKKK....",
    "....KKKKKKKK...",
    "...KKSSSSSSKK..",
    "....SSSSSSSS...",
    ".....SSSSSS....",
    "...RRRRRRRRRR..",
    "..RRRRRRRRRRRR.",
    ".A.RRRRRRRRRR.W",
    "A.RRRRRRRRRR.WW",
    ".A..RRRRRRR..WW",
    ".A...KK.KK..WW.",
    "....KK.KK......",
]
BOSS_UP = [
    "......KKKK.....",
    ".....KKKKKK....",
    "....KKKKKKKK...",
    "...KKKKKKKKKK..",
    "...KKKKKKKKKK..",
    "....KKKKKKKK...",
    ".....KKKKKK....",
    "...RRRRRRRRRR..",
    "..RRRRRRRRRRRR.",
    ".A.RRRRRRRRRR.W",
    "A.RRRRRRRRRR.WW",
    ".A..RRRRRRR..WW",
    "....KK..KK..WW.",
    "....KK.KK......",
]
BOSS_RIGHT = [
    ".......KKKK....",
    "......KKKKKK...",
    ".....KKKKKKKK..",
    ".....KKSSSSKK..",
    "......SSSSSS...",
    ".....SSSSSS....",
    "....RRRRRRRR...",
    "...RRRRRRRRRR..",
    "....RRRRRRRR.AW",
    "...RRRRRRR..AWW",
    "....RRRRRR...WW",
    "....KK..KK..WW.",
    "....KK.KK......",
]

# family member accessory overlays drawn on top of the monkey design
RIBBON_DOWN = ["R..............."]
CURL_RIGHT = ["..........RR......"]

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
    "KWWWWWWWWWWWWWWWWWWWK",
    "KWWWWWWWWWWWWWWWWWWWK",
]

# coconut projectile (thrown by the hero, GBA-Zelda style combat)
COCONUT_GRID = [
    "...KKKK...",
    "..KLLLLK..",
    ".KLDDLLK.",
    ".KLDLDDK.",
    ".KLDLDDK.",
    ".KLDDLLK.",
    "..KLLLLK..",
    "...KKKK...",
]

# cage, exit door, hearts, banana, PSI sparkle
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

PSI_GRID = [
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
TREE_GRID = [
    "....GGGGGG....",
    "..GGLLLLLLGG..",
    ".GLLLLLLLLLLG.",
    ".GLLLWWLLLLLG.",
    ".GLLWWWWWWLLG.",
    ".GLLLLLLLLLLG.",
    "..GGLLLLLLGG..",
    "...GGGGGGGG...",
    "....TTTTTT....",
    "....TTTTTT....",
    "....TDDDDT....",
    "....TTTTTT....",
    ".....TTTT.....",
    ".....TTTT.....",
]
FLOWER_GRID = [
    "................",
    "...R......R.....",
    "..RYR....RYR....",
    "...R......R.....",
    "................",
    "....G.....G.....",
    "....G.....G.....",
    "................",
]
MUSHROOM_GRID = [
    "................",
    "...RRRRRR.......",
    "..RRWRRWRR......",
    "..RRRRRRRR......",
    "....WWWW........",
    "....WWWW........",
    "................",
    "................",
]
LILY_GRID = [

    ".................",
    "...GG............",
    "..GGGG.....G.....",
    "..GGGG....GGG....",
    "...GG.....GPG....",
    "..........GGG....",
    ".................",
    ".................",

]
VINE_GRID = [

    "VV..VV..VV..VV.",
    ".VV..VV..VV..V.",
    "VV..VV..VV..VV.",
    "..VV..VV..VV..V",
    "VV..VV..VV..VV.",
    ".VV..VV..VV..V.",
    "VV..VV..VV..VV.",
    "..VV..VV..VV..V",

]
HOUSE_GRID = [

    "....RRRRRRRR....",
    "..RRRRRRRRRRRR..",
    ".RRRRRRRRRRRRRR.",
    ".WWWWWWWWWWWWWW.",
    ".WWBBBWWBBBWWW..",
    ".WWBBBWWBBBWWW..",
    ".WWWWWWWWWWWWWW.",
    ".WWWWWWDDWWWWWW.",
    ".WWWWWWDDWWWWWW.",
    ".WWWWWWDDWWWWWW.",
    ".WWWWWWWWWWWWWW.",

]
WELL_GRID = [

    "....KKKK........",
    "..KK....KK......",
    ".K..WW..K.......",
    ".K.WWWW.K.......",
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
    ".G..G..G..G.....",
    ".GG.GG.GG.GG....",
    ".YYYYYYYYYYYY...",
    ".DDDDDDDDDDDD...",
    "................",
    "................",
    "................",

]
FENCE_GRID = [

    "K...K...K...K....",
    "K...K...K...K....",
    "KKKKKKKKKKKKKK...",
    "K...K...K...K....",
    "K...K...K...K....",
    "KKKKKKKKKKKKKK...",
    ".................",
    ".................",

]
FLOWERS_ROW_GRID = [

    "................",
    ".R..Y..R..Y.....",
    ".G..G..G..G.....",
    "................",
    "................",
    "................",
    "................",
    "................",

]
PILLAR_GRID = [
    ".GGGGGGGG.",
    "..GGGGGG..",
    "...GGGG...",
    "...GGGG...",
    "...GGGG...",
    "...GGGG...",
    "..GGGGGG..",
    ".GGGGGGGG.",
]
BARREL_GRID = [

    "..KKKKKK........",
    ".KTTTTTTK.......",
    ".KTTLLTTK.......",
    ".KTTTTTTK.......",
    ".KTTLLTTK.......",
    ".KTTTTTTK.......",
    "..KKKKKK........",
    "................",

]
RUG_GRID = [
    "PPPPPPPPPPPP",
    "PPPPPPPPPPPP",
    "PPPPPPPPPPPP",
    "PPPPPPPPPPPP",
    "PPPPPPPPPPPP",
    "PPPPPPPPPPPP",
]
ARMOR_GRID = [
    "...KKKK...",
    "..KSSSSK..",
    "..KSSSSK..",
    "...KKKK...",
    "..KKKKKK..",
    ".KKKKKKKK.",
    "..KKKKKK..",
    "...KKKK...",
]
TORCH_GRID = [
    "................",
    "......OO........",
    ".....OYYO.......",
    "......OO........",
    "......TT........",
    "......TT........",
    "......TT........",
    "................",
]
ROCK_GRID = [
    "................",
    "...RRRRRR.......",
    "..RRLLLLRR......",
    ".RRLDLLLDRR.....",
    ".RRRRRRRRRR.....",
    "..RRRRRRRR......",
    "................",
    "................",
]
CRATER_GRID = [
    "....KKKK....",
    "..KKOOOOKK..",
    ".KOOOOOOOOK.",
    ".KOOlllOOOK.",
    ".KOlllllOOK.",
    ".KOOOOOOOOK.",
    "..KKOOOOKK..",
    "....KKKK....",
]
LAVA_FLOW_GRID = [

    ".................",
    ".OO........OO....",
    "OOOO......OOOO...",
    ".OO........OO....",
    ".................",
    "...OO....OO......",
    "..OOOO..OOOO.....",
    "...OO....OO......",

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
    "..KKKK..........",
    "..KKKK..........",
    "...KK...........",
    "................",
    "................",
    "................",
]
BONE_GRID = [
    "................",
    "..W....W........",
    ".WWW..WWW.......",
    "..W....W........",
    "................",
    "................",
    "................",
    "................",
]
LAMP_GRID = [
    "......YY........",
    ".....YYYY.......",
    "......YY........",
    "......KK........",
    "......KK........",
    "......KK........",
    "......KK........",
    "................",
]
SKYSCRAPER_GRID = [
    "..KKKKKKKKKKKK..",
    "..KWWKKWWKKWWK..",
    "..KKKKKKKKKKKK..",
    "..KWWKKWWKKWWK..",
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
    ".BBBBBBBBBBB....",
    ".BBWWBBWWBBB....",
    ".BBBBBBBBBBB....",
    "..KK......KK....",
    "................",
    "................",
]
MANHOLE_GRID = [
    "................",
    "....KKKKKK......",
    "...KKKKKKKK.....",
    "...KKKKKKKK.....",
    "....KKKKKK......",
    "................",
    "................",
    "................",
]
GREEN_PATCH_GRID = [
    "................",
    "..GG....GG......",
    ".GGGG..GGGG.....",
    "..GG....GG......",
    "................",
    "................",
    "................",
    "................",
]
DUMPSTER_GRID = [
    "................",
    ".GGGGGGGG.......",
    ".GGGGGGGG.......",
    ".KKKKKKKK.......",
    ".K......K.......",
    ".K......K.......",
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
    ".WWBW WW",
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
        # monkey sprites render at HALF the pixel count of the old design:
        # the monkey grid is ~26 px wide, so use half the old character scale
        s2 = max(1, round(0.75 * TILE * SCALE / 16))
        # poachers stay at the original character scale
        s_char = max(SCALE, round(1.5 * TILE * SCALE / 16))
        # --- monkey (hero + family share this design, recolored) ---
        right = surf_from_grid(MONKEY_RIGHT, self._monkey_map(FUR, FUR_DARK), s2)
        down = surf_from_grid(MONKEY_DOWN, self._monkey_map(FUR, FUR_DARK), s2)
        up = surf_from_grid(MONKEY_UP, self._monkey_map(FUR, FUR_DARK), s2)
        self.monkey = {
            "right": right,
            "left": hflip(right),
            "down": down,
            "up": up,
        }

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
            r = surf_from_grid(MONKEY_RIGHT, cmap, s2)
            self.family[name] = {
                "right": r,
                "left": hflip(r),
                "down": surf_from_grid(MONKEY_DOWN, cmap, s2),
                "up": surf_from_grid(MONKEY_UP, cmap, s2),
            }

        # --- enemy poachers, recolored per theme.
        # Each direction has three variants: bare, machete (melee) and rifle
        # (ranged). The weapon overlay grid recolors its 'A' cells, so the
        # blade/barrel stands out against the poacher's clothing. ---
        self.poacher = {}
        enemy_colors = {
            "jungle": ((74, 66, 90), POACHER_SKIN_LOCAL),
            "village": ((110, 60, 50), POACHER_SKIN_LOCAL),
            "castle": ((60, 60, 90), (180, 180, 190)),
            "volcano": ((140, 50, 30), (200, 140, 110)),
            "city": ((30, 34, 50), (210, 180, 160)),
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
        for theme_name, (cloth, skin) in enemy_colors.items():
            self.poacher[theme_name] = {}
            for weapon in (0, 1):           # 0 machete, 1 rifle
                for d in ("down", "up", "right", "left"):
                    grid = weapon_grids[(weapon, d if d != "left" else "right")]
                    if d == "left":
                        grid = _flip_grid(grid)
                    cmap = {"K": BLACK, "C": cloth, "S": skin, "B": BLACK}
                    cmap["A"] = weapon_accents[weapon]
                    self.poacher[theme_name][(weapon, d)] = \
                        surf_from_grid(grid, cmap, s_char)

        # --- boss sprite: larger than a poacher, dark coat + greatsword ---
        boss_scale = max(SCALE, round(2.0 * TILE * SCALE / 16))
        boss_grids = {"down": BOSS_DOWN, "up": BOSS_UP}
        right_rows = BOSS_RIGHT
        self.boss = {}
        for d in ("down", "up", "right", "left"):
            grid = boss_grids.get(d, right_rows if d != "left" else _flip_grid(right_rows))
            cmap = {"K": BLACK, "R": (110, 34, 40), "S": (200, 168, 130),
                    "A": (170, 175, 195), "W": (58, 50, 44)}
            self.boss[d] = surf_from_grid(grid, cmap, boss_scale)

        # --- walk-behind tall structures (2-5 tiles tall), keyed (kind, height) ---
        self.tall = {}
        for kind in (0, 1, 2):          # 0 tree, 1 building, 2 cliff
            for height in (2, 3, 4, 5):
                self.tall[(kind, height)] = self._make_tall(kind, height)

        # --- props ---
        self.cage = surf_from_grid(CAGE_GRID, {"K": GOLD_DARK}, s)
        self.door = surf_from_grid(DOOR_GRID, {"K": BLACK, "D": (90, 60, 40), "G": GOLD}, s)
        self.heart_full = surf_from_grid(HEART_FULL, {"R": RED, "D": RED_DARK}, s)
        self.heart_empty = surf_from_grid(HEART_EMPTY, {"D": (70, 40, 40)}, s)
        self.banana = surf_from_grid(BANANA_GRID, {"Y": GOLD, "G": GREEN_DARK}, s)
        self.psi = surf_from_grid(PSI_GRID, {"W": WHITE, "B": CYAN}, s)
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

    def _build_decorations(self):
        s = SCALE
        D = {}

        jungle = {
            10: (TREE_GRID, {"G": GREEN_DARK, "L": GREEN, "T": FUR_DARK}),
            11: (FLOWER_GRID, {"R": RED, "Y": GOLD, "G": GREEN}),
            12: (MUSHROOM_GRID, {"R": RED, "W": CREAM}),
            13: (VINE_GRID, {"V": GREEN_DARK}),
            14: (GREEN_PATCH_GRID, {"G": GREEN}),
            15: (LILY_GRID, {"G": GREEN_DARK, "P": (220, 140, 180)}),
            16: (FLOWERS_ROW_GRID, {"R": RED, "Y": GOLD, "G": GREEN}),
        }
        village = {
            20: (HOUSE_GRID, {"R": RED_DARK, "W": CREAM, "B": BLUE_DARK, "D": FUR_DARK}),
            21: (WELL_GRID, {"K": FUR_DARK, "W": BLUE}),
            22: (SCARECROW_GRID, {"Y": GOLD, "K": FUR_DARK}),
            23: (CROP_GRID, {"G": GREEN, "Y": GOLD, "D": FUR_DARK}),
            24: (GREEN_PATCH_GRID, {"G": GREEN}),
            25: (FLOWERS_ROW_GRID, {"R": RED, "Y": GOLD, "G": GREEN}),
            26: (FENCE_GRID, {"K": FUR_DARK}),
        }
        castle = {
            30: (PILLAR_GRID, {"G": GREY_LIGHT}),
            31: (BARREL_GRID, {"K": FUR_DARK, "T": FUR, "L": GOLD}),
            32: (RUG_GRID, {"P": PURPLE}),
            33: (ARMOR_GRID, {"K": GREY, "S": GREY_LIGHT}),
            34: (GREEN_PATCH_GRID, {"G": (90, 130, 90)}),
            35: (TORCH_GRID, {"O": ORANGE, "Y": GOLD, "T": FUR_DARK}),
        }
        volcano = {
            40: (ROCK_GRID, {"R": (70, 50, 50), "L": (100, 70, 60), "D": (40, 28, 28)}),
            41: (CRATER_GRID, {"K": (40, 24, 24), "O": LAVA_DARK, "l": LAVA}),
            42: (LAVA_FLOW_GRID, {"O": LAVA}),
            43: (STEAM_GRID, {"W": (200, 200, 210)}),
            44: (OBSIDIAN_GRID, {"K": (30, 26, 34)}),
            45: (BONE_GRID, {"W": CREAM}),
        }
        city = {
            50: (LAMP_GRID, {"Y": GOLD, "K": (60, 64, 80)}),
            51: (SKYSCRAPER_GRID, {"K": (44, 48, 66), "W": CYAN, "D": (30, 32, 44)}),
            52: (VAN_GRID, {"B": BLUE, "W": CYAN, "K": BLACK}),
            53: (MANHOLE_GRID, {"K": (40, 44, 56)}),
            54: (GREEN_PATCH_GRID, {"G": (70, 110, 70)}),
            55: (DUMPSTER_GRID, {"G": (80, 100, 80), "K": (50, 54, 66)}),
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
            self.animals[name] = surf_from_grid(grid, cmap, s)

    # ------------------------------------------------------------------
    def _make_tall(self, kind, height):
        """Procedural walk-behind structure, drawn tile-by-tile so it stays
        crisp: width 3 tiles (one corridor), height 2-5 tiles.

        kind 0 = tree (foliage canopy + trunk), 1 = building/masonry block,
        kind 2 = cliff/rock face. The bottom row is the SOLID base tile; the
        rows above it are what the player walks behind.
        """
        s = SCALE
        w = s * 8  # 2 tiles wide: reads as a structure, still fits corridors
        h = height * s * 16  # full height in pixels
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        rng = random.Random(kind * 977 + height * 31)
        base = (height - 1) * s * 16  # y of the base row

        if kind == 0:      # tree
            trunk = FUR_DARK
            leaf_a, leaf_b = GREEN_DARK, GREEN
            # trunk: base row + middle rows, textured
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
            # canopy: stacked blob rows above the base, wide at the bottom
            rows = base // (s * 8) + 3
            for r in range(rows):
                frac = (r + 1) / rows
                band_h = s * 8
                y0 = base - band_h * (r + 1)
                if y0 < 0:
                    y0 = 0
                bw = int(w * (0.55 + 0.45 * frac))
                x0 = (w - bw) // 2
                for yy in range(y0, min(h, y0 + band_h), s):
                    pygame.draw.rect(surf, leaf_a if (r % 2) else leaf_b,
                                     (x0, yy, bw, s))
                    # dithered leaf texture
                    for k in range(bw // (s * 3)):
                        lx = x0 + rng.randint(0, bw - s)
                        col = leaf_b if (r % 2) else leaf_a
                        col = (min(255, col[0] + 26), min(255, col[1] + 26), col[2])
                        pygame.draw.rect(surf, col, (lx, yy, s, s))
            return surf

        if kind == 1:      # building / masonry
            wall = (96, 82, 74)
            wall_hi = (122, 106, 94)
            roof = (58, 48, 44)
            # body rows
            for y in range(0, h, s):
                row = y // s
                shade = wall if row % 3 else wall_hi
                pygame.draw.rect(surf, shade, (0, y, w, s))
                # brick seams
                if row % 2 == 0:
                    pygame.draw.rect(surf, (40, 34, 32), (0, y, w, s // 2))
                # windows every few rows
                if row % 4 == 1 and y < base:
                    for wx in range(s * 2, w - s * 4, s * 6):
                        pygame.draw.rect(surf, (24, 26, 40), (wx, y, s * 2, s * 2))
                        pygame.draw.rect(surf, (226, 182, 66), (wx + s // 2, y + s // 2, s, s))
            # roof cap
            pygame.draw.rect(surf, roof, (0, 0, w, s * 2))
            pygame.draw.rect(surf, (30, 26, 24), (0, 0, w, s))
            # door on the base row
            dw = s * 4
            pygame.draw.rect(surf, (46, 34, 28), ((w - dw) // 2, base, dw, h - base))
            pygame.draw.rect(surf, (226, 182, 66), ((w - dw) // 2 + dw - s * 2,
                                                     base + s * 2, s, s))
            return surf

        # kind 2: cliff / rock face
        rock = (84, 74, 78)
        rock_hi = (112, 100, 104)
        rock_lo = (52, 46, 50)
        for y in range(0, h, s):
            row = y // s
            shade = rock_hi if row % 5 == 0 else rock_lo if row % 5 == 4 else rock
            pygame.draw.rect(surf, shade, (0, y, w, s))
            # crack lines
            if row % 3 == 0:
                cx = rng.randint(0, w - s * 2)
                pygame.draw.rect(surf, rock_lo, (cx, y, s, s * 2))
            # highlight speckles
            for k in range(3):
                sx = rng.randint(0, w - s)
                pygame.draw.rect(surf, rock_hi, (sx, y, s // 2, s // 2))
        # jagged top edge
        for x in range(0, w, s * 2):
            top = rng.randint(0, s * 2)
            pygame.draw.rect(surf, rock_hi, (x, top, s * 2, s))
        return surf

    @staticmethod
    def _monkey_map(fur, dark, accent_color=None):
        cmap = {
            "F": fur, "D": dark, "S": SKIN, "B": BLACK, "N": (60, 40, 30),
            "L": FUR_LIGHT, ".": None, " ": None,
        }
        if accent_color is not None:
            cmap["R"] = accent_color
        return cmap


POACHER_SKIN_LOCAL = (200, 168, 130)


def tile_surface(bank, tile_id, theme_name, frame=0):
    """Draw a themed floor/wall/water tile with rich procedural texture."""
    from .config import THEMES, FLOOR, WALL, WATER, EXIT, EMPTY
    t = THEMES[theme_name]
    size = TILE * SCALE
    s = SCALE
    surf = pygame.Surface((size, size))
    rng = random.Random(hash((theme_name, tile_id, frame // 2)) & 0xFFFF)

    if tile_id == FLOOR:
        surf.fill(t["floor"])
        # mottled ground: deterministic speckle pattern
        for gy in range(0, size, s * 2):
            for gx in range(0, size, s * 2):
                if rng.random() < 0.35:
                    col = t["floor2"]
                    pygame.draw.rect(surf, col, (gx, gy, s, s))
                elif rng.random() < 0.12:
                    pygame.draw.rect(surf, t["wall"], (gx, gy, s, s))
        # faint tile seam
        pygame.draw.rect(surf, t["floor2"], (0, 0, size, s // 2))
        pygame.draw.rect(surf, t["floor2"], (0, 0, s // 2, size))
        return surf

    if tile_id == WALL:
        # masonry block: base, lit top edge, dark seams, speckled grain
        surf.fill(t["wall"])
        pygame.draw.rect(surf, t["wall2"], (0, 0, size, s))          # lit top
        pygame.draw.rect(surf, BLACK, (0, size - s, size, s))        # shadow bottom
        pygame.draw.rect(surf, BLACK, (size - s, 0, s, size))        # shadow right
        # brick courses
        mid = size // 2
        pygame.draw.rect(surf, t["wall2"], (0, mid, size, s // 2))
        pygame.draw.rect(surf, BLACK, (0, mid + s // 2, size, s // 2))
        # vertical seams offset per course
        off = 0 if frame % 2 == 0 else size // 4
        for bx in range(-size // 2 + off, size, size // 2):
            pygame.draw.rect(surf, BLACK, (bx, 0, s // 2, mid))
            pygame.draw.rect(surf, BLACK, (bx + size // 4, mid, s // 2, size - mid))
        # grain speckle
        for _ in range(6):
            gx = rng.randint(0, size - s)
            gy = rng.randint(0, size - s)
            pygame.draw.rect(surf, t["wall2"], (gx, gy, s // 2, s // 2))
        return surf

    if tile_id == WATER:
        surf.fill(t["water"])
        # animated ripple bands + glints
        off = (frame * s) % size
        for i, wy in enumerate((size // 4, size // 2, 3 * size // 4)):
            shift = (off + i * size // 3) % size
            pygame.draw.rect(surf, WHITE, (shift, wy, size // 3, s // 2))
            pygame.draw.rect(surf, t["wall2"] if "wall2" in t else t["floor2"],
                             ((shift + size // 2) % size, wy + s, size // 4, s // 2))
        # sparkles
        if rng.random() < 0.5:
            pygame.draw.rect(surf, WHITE, (rng.randint(0, size - s), rng.randint(0, size - s), s, s))
        return surf

    if tile_id in HAZARD_TILES:
        return _hazard_surface(tile_id, theme_name, frame)

    # fallback floor
    surf.fill(t["floor"])
    return surf


def _hazard_surface(tile_id, theme_name, frame=0):
    """Procedural texture for damaging hazard tiles (lava, fire, spikes,
    thorns, ice). Animated where it makes sense."""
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
        # flickering flames on a charred base
        surf.fill((40, 20, 16))
        for fx in range(0, size, s * 3):
            h = rng.randint(size // 3, size - s)
            pygame.draw.rect(surf, (232, 92, 40), (fx, size - h, s * 2, h))
            pygame.draw.rect(surf, (250, 180, 60), (fx + s // 2, size - h, s, h // 2))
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

    if tile_id == _THORNS_ID:
        # thorny vine patch
        surf.fill((30, 60, 30))
        for _ in range(8):
            gx = rng.randint(0, size - s * 2)
            gy = rng.randint(0, size - s * 2)
            pygame.draw.rect(surf, (60, 110, 50), (gx, gy, s, s * 2))
            pygame.draw.rect(surf, (140, 160, 90), (gx + s // 2, gy, s // 2, s))
        return surf

    if tile_id == _ICE_ID:
        # slippery frost
        surf.fill((150, 190, 220))
        for _ in range(6):
            gx = rng.randint(0, size - s * 2)
            gy = rng.randint(0, size - s * 2)
            pygame.draw.rect(surf, (210, 235, 250), (gx, gy, s * 2, s))
        pygame.draw.rect(surf, WHITE, (0, 0, size, s // 2))
        return surf

    surf.fill(t["floor"])
    return surf
