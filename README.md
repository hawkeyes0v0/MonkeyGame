# 🐒 Monkey Quest: The Great Poacher Trail

A Python/pygame action-adventure game in the style of GBA-era **The Legend of
Zelda**, with an EarthBound/Mother story. Play as a young monkey — on all
fours, with a famously curly tail — whose family (mother, father, sister,
brother and baby, all sharing his design) is taken by poachers down the
**Great Poacher Trail**. Chase them through five diverse lands, rescue your
family, throw coconuts at poachers, and defeat the Poacher King.

All art is **procedurally generated pixel art** — there are zero external asset
files; every sprite is defined as a character grid in code.

## The Story (why the family was taken)

Grandmother Maple kept the family heirloom: the **Moon Banana**, a silver-fleshed
banana that grants one wish to anyone who shares it. The greedy **Poacher King** of
the Smog City heard the legend and wanted it to power his smog machines and enslave
the forest tribes. His Poacher Bosses ambushed the family along the Trail:

1. **The Ancient Jungle** — the family's home is cut from the trees; Mother and
   Father are netted as they slept. (Boss: Poacher Boss Thornjaw)
2. **Kappa-Village** — the family is held in the village pen while the Bosses argue
   over the Moon Banana. (Boss: Poacher Captain Bellowpatch)
3. **The Cold Stone Castle** — Baron Lard the Fat keeps the family in his dungeon
   while he hunts for the banana himself. (Boss: Baron Lard the Fat)
4. **Madame Cinder's Fortress** — the fire-blessed Poacher Queen takes the family
   into her magma fortress, believing the banana can feed her furnace forever.
   (Boss: Madame Cinder)
5. **The Smog City** — the Poacher King himself holds everyone at the top of his
   tower, waiting to squeeze the Moon Banana in his Press of Infinite Greed.
   (Final Boss: The Poacher King)

Free every cage, defeat the King, and the Moon Banana's wish turns the poachers
into banana trees — a closing cutscene shows the family reunited at home before
**THE END**.

## Requirements

- Python 3.8+
- pygame (`pip install pygame`)

## Run

```bash
python main.py
```

## Controls

| Key | Action |
|-----|--------|
| Z / X / Space | Throw a coconut (ranged attack; defeats a poacher in one hit) |
| Enter / Space (title, story) | Start game / continue past a story screen |
| Enter (victory cutscene) | Skip ahead once the scene has settled; at "THE END" it exits the game |
| R | Retry after game over |
| Escape | Quit |

## How to play

- Each level is a **large 120x60-tile procedurally generated world**: one
  single weaving corridor crossing the map left to right, with alternating
  wide/thin sections, dead-end maze pockets and theme-appropriate decor (vine
  paths and lily ponds in the jungle, dirt roads between houses in the village,
  pillar halls in the castle, obsidian paths past lava in the volcano, grid
  streets in the city). A **scrolling camera** keeps the monkey centered.
- The first and last 14 columns of every level are large, **enemy-free safe
  areas**: you spawn in the start zone and the exit portal sits in the end zone.
- Every level has **wandering animals**: birds, butterflies and frogs in the
  jungle; chickens, dogs and cats in the village; rats, bats and ghosts in the
  castle; lizards, salamanders and bats in the volcano; pigeons, rats and cats
  in the city.
- **Damaging hazards** (lava, fire, spikes, thorns, ice) dot the middle band of
  each level — they hurt while you stand on them but never seal a corridor.
- Walk with **Arrow keys / WASD**. Touch a **golden cage** to rescue that family
  member — rescued family follow you in a line, EarthBound-style.
- **Win condition per level: rescue 2 family members.** That opens the exit
  portal to the next land. Cages are walk-over; **poachers are solid** and hurt
  you on contact (Zelda-style touch damage with knockback and brief
  invulnerability).
- Poachers come in three varieties: **machete** enemies (the majority, melee
  contact damage), **rifle** enemies (~1 in 4, fire traveling bullets at you)
  and one **boss per level** at the level's far (east) edge, wielding BOTH a
  rifle and a great sword. Boss HP and attack scale with the level.
- Defeat poachers by **throwing coconuts** (Z/X/Space, 350 ms cooldown) or by
  luring them into hazards. Each kill grants +1 PSI.
- **Bananas** heal every 5 collected; **hearts** restore 8 HP.
- Clear all five levels to trigger the victory cutscene: family reunion, the
  walk home to the yurt, and **THE END**.

## Project layout

```
main.py                  # entry point
monkey_game/
  config.py              # display sizes, per-theme palettes, tile constants,
                         #   hazard damage, walk-behind structure encoding
  story.py               # the full storyline, level defs (names, themes, bosses)
  sprites.py             # procedural pixel-art sprites + 5x5 pixel font
  world.py               # deterministic level generator (weaving corridor,
                         #   maze pockets, hazards, entity placement)
  entities.py            # monkey hero, poachers (machete/rifle/boss), bullets,
                         #   coconuts, pickups, animals
  game.py                # game loop, states, title/story/HUD screens,
                         #   combat, victory cutscene
tests/
  test_game.py           # headless tests: maps, movement, combat, playthrough,
                         #   UI screens, victory cutscene
```

## Tests

```bash
SDL_VIDEODRIVER=dummy python3 tests/test_game.py
```