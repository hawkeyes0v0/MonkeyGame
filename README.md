# 🐒 Monkey Family United: The Moon Banana Quest

A Python/pygame action-adventure game in the style of GBA-era **The Legend of
Zelda**, with an EarthBound/Mother story (and a comedian's script). Play as a
young monkey — with a light peach face, round ears and a slim, quick body —
whose family (mother, father, sister, brother and baby, all sharing
his design) is taken by poachers down the **Great Poacher Trail**. Chase them
through five diverse lands, rescue your family, throw coconuts at poachers,
and defeat the Poacher King — who built his Press of Infinite Greed without
instructions, because "the instructions came second".

All art is **procedurally generated pixel art** — there are zero external asset
files; every sprite is defined as a character grid in code.
Terrain now has distinct regional materials and details: jungle earth with
tree-trunk and bush walls, village dirt with timber-framed adobe walls, castle
flagstones with cut-stone masonry, volcanic basalt with glowing lava seams,
and city asphalt with lit concrete facades. Only the base block of tall
structures (trees, buildings, cliffs) is solid — you can walk behind the tall
part of the art. Chapter backdrops and drifting ambient particles use the same
location palettes so each land reads as its own place. Tiles that border a
different material also **blend their edges** — a soft dissolving band of the
neighbour's color at the shared seam — so floors flow from one region into
the next without hard rectangle edges. Wall tiles work the same way: each
wall knows which of its four sides are bordered by more wall, drops its
rim on those sides, and carries extra per-tile variety (vines, trunk
notches, braces, banners, vents, extra windows), so a run of trees, masonry
or facades flows together as one continuous feature. The monkey's walk cycle
is four frames — standing, mid-stride, body-bob and a tail-flick pose — so the
family moves with a lifelike, animal gait instead of a flat bounce. Fire
hazard tiles are drawn the same way: four tapered flame tongues layered in
black-body order (deep red mantle, orange body, yellow flame, white-hot core)
over a charred bed of glowing embers, with the two animation frames leaning
the tips in opposite directions so the fire actually flickers.

## Screenshots

Every image below is a real frame captured from the game's own draw path at the
native 1200x816 window size — run `python3 tools/capture_screenshots.py` to
regenerate them (see [Project layout](#project-layout)). The hero, the family
line, the critters and the projectiles are staged on the tiles the game itself
would use, so what you are looking at is what a player sees. The capture script
freezes the game clock and seeds the shared RNG for the run, so re-capturing
reproduces the same files byte for byte: a changed image always means a changed
game, never a different frame of the animation.

**Title screen** — the hero on the treeline, with the blinking prompt and the
difficulty the menu is currently set to.

![Title screen with the hero on the treeline](screenshots/title.png)

**Options screen** — the main menu's difficulty row, every toggle, and the
restore-defaults row at the bottom, opened with **O** from the title screen.
The selected row's help text is shown under the panel, and every change is
applied and saved at once.

![Options screen listing difficulty and toggles](screenshots/options.png)

**Chapter intro card** — chapter 3, the Cold Stone Castle, over that land's
backdrop palette.

![Chapter 3 intro card for the Cold Stone Castle](screenshots/chapter-card.png)

**The five lands.** Each is a window into a world that is far larger than one
screen; the shots are the views the capture script picks as the most
feature-rich.

*The Ancient Jungle* — swamp, water and mud slow the hero down, and the cages
sit off the trail rather than on it.

![Jungle level with swamp and water soft ground](screenshots/jungle.png)

*Kappa-Village* — dirt floors between timber-framed adobe walls.

![Village level with dirt floors and timber walls](screenshots/village.png)

*The Cold Stone Castle* — flagstones and spike traps.

![Castle level with flagstones and spike traps](screenshots/castle.png)

*Madame Cinder's Fortress* — basalt split by glowing lava seams.

![Volcano level with lava pools and basalt walls](screenshots/volcano.png)

*The Smog City* — asphalt streets lined with lit concrete facades.

![City level with asphalt and concrete buildings](screenshots/city.png)

**Combat.** A coconut in flight while a rifle poacher shoots back — ranged foes
advance while firing, and the hero throws at the same time.

![Combat with coconuts and rifle bullets in flight](screenshots/combat.png)

**Tail spin** — the ring sweeps every poacher within a 3-tile radius.

![Tail spin ring around the hero](screenshots/tail-spin.png)

**The family follows.** Each rescued brother, sister and parent trails the hero
in a single-file conga line, exactly as the trail buffer positions them.

![Hero with rescued family members trailing behind](screenshots/family.png)

**The Poacher Boss** — the fight at the far end of the trail, with the boss's
bullets and the hero's coconuts in flight.

![Boss fight with bullets and coconuts in flight](screenshots/boss.png)

**The family is reunited** — the first beat of the victory cutscene.

![Victory cutscene with the family reunited](screenshots/victory.png)

**The family is headed home** — the last beat, with everyone gathered in front
of their yurt at the end of the trail.

![Family gathered at their home yurt](screenshots/ending.png)

# How to Start and Play the Game

## 1. Dependencies

| Dependency | Needed for | Notes |
|------------|------------|-------|
| **Git** *(optional)* | downloading the repo | Only if you clone instead of downloading the ZIP. |
| **Python 3.9 or newer** | running the game | The only real requirement. Works on Windows, macOS and Linux. No other packages, binaries or assets are needed. |
| **pygame** (`pygame-ce`) | the game engine | Installed **automatically** by the launch scripts, or manually with `pip install pygame-ce`. We use [pygame-ce](https://pyga.me) (pygame Community Edition) because it ships prebuilt wheels for every supported Python version on all three OSes — plain `pygame` sometimes has to compile from source on brand-new Pythons and fails without system build tools. Both editions work; the game imports simply as `pygame`. |

**Installing Python** (skip if you already have 3.9+):

- **Windows:** download the installer from [python.org/downloads](https://www.python.org/downloads/) and
  **tick "Add python.exe to PATH"** during setup (or install from the Microsoft Store).
- **macOS:** `brew install python3` with [Homebrew](https://brew.sh), or the installer from python.org.
- **Linux:** your package manager, e.g. `sudo apt install python3 python3-venv` (Debian/Ubuntu) or
  `sudo dnf install python3` (Fedora). You also need `python3-venv` on Debian/Ubuntu for the automatic
  venv setup; if it is missing, the launcher falls back to installing pygame into your current Python.

You can check your version anywhere with:

```bash
python --version    # Windows
python3 --version   # macOS / Linux
```

## 2. Get the game

```bash
git clone https://github.com/hawkeyes0v0/MonkeyGame.git
cd MonkeyGame
```

(or download the ZIP from GitHub and extract it)

## 3. Launch — pick your platform

| Platform | Command | What to run |
|----------|---------|-------------|
| **Windows** | double-click **`play.bat`** in Explorer | or from a terminal: `python play.py` |
| **macOS / Linux** | `./play.sh` | or from a terminal: `python3 play.py` |

That's it. You can run the scripts **from any directory** and the game works
no matter where the repo folder lives — they locate the repo themselves, e.g.
`python3 /any/where/MonkeyGame/play.sh` or `C:\wherever\MonkeyGame\play.bat`.

**What the first run does automatically** (later runs start instantly):

1. Checks that your Python is 3.9+.
2. Creates a private virtual environment `.venv/` inside the repo
   (gitignored — it never pollutes your system Python).
3. Installs `pygame-ce` into it — prebuilt wheels, no compiler needed.
4. Starts the game in a resizable, scaled 1200x816 window at 60 FPS
   (25x17 tiles of 48 px, with a 2-row HUD band over the top).

**Troubleshooting the launcher:**

- *"Python was not found"* — install Python (see step 1); on Windows make sure
  "Add python.exe to PATH" was ticked.
- *venv creation fails on Linux* — install the venv package
  (`sudo apt install python3-venv`) or let the script fall back to
  `pip install pygame-ce` for your current Python (it prints what it is doing).
- *No internet on the first run* — the dependency install needs one-time
  internet access; afterwards the game runs fully offline.

### Alternative: manual install (any platform)

```bash
pip install pygame-ce
python main.py        # use python3 on macOS/Linux
```

You can also start directly on a chosen level (1-based; values beyond the
last level clamp to it), on a difficulty preset, and with a chosen world seed:

```bash
python main.py --level 3 --seed 777
python main.py --difficulty easy      # or normal / hard
```

`--difficulty` is a one-launch override: it wins over the saved options profile
but does not rewrite what the options screen saved. Omit it and the game starts
on whatever difficulty you last chose (normal on a fresh install) — see
[Difficulty and options](#difficulty-and-options).

`play.py`, `play.sh` and `play.bat` forward any parameters through to the
game, so `./play.sh --level 3` and `./play.sh --difficulty hard` work too.

## 4. Play

1. Press **Enter/Space** on the title screen, then step through the story
   screens with **Enter/Space**. Want a different challenge? Press **O** on
   the title screen first and pick a difficulty — see
   [Difficulty and options](#difficulty-and-options).
2. Explore with **Arrow keys / WASD** — a scrolling camera keeps the monkey
   centered on the map.
3. **Rescue the 2 family cages** (walk over a golden cage) **and defeat the
   level's boss** — only then does the exit portal appear, right where the boss
   fell. Step into the portal to travel to the next land.
4. **Fight**: **H** throws a coconut (175 ms between throws) and **B** whips
   your tail in a circle around you (900 ms between spins). Hold two movement
   keys to throw **diagonally**. Touching a poacher hurts you, so keep your
   distance or lure them into hazards.
5. **Watch your hearts** (top HUD, 1 heart = 4 HP, shown in halves and
   quarters; you start with 5 hearts = 20 HP). Pick up **bananas** (every
   5th one heals 4 HP and +1 Banana Power) and **hearts** (+8 HP; eaten at
   full health they push you above max). You carry **3 lives** (5 on easy,
   1 on hard — see below): each death revives you on the spot at full health,
   and losing your last one ends the run. Press **R** after a game over to
   start a fresh run right away, with the options you last chose.
6. Rescued family members follow you single-file behind the monkey,
   EarthBound-style. Clear all **five lands** to see the ending.

See [Controls](#controls) and [How to play](#how-to-play) below for the full
mechanics.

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

## Difficulty and options

Press **O** on the title screen to open the options screen. Every change is
applied to the game **and saved immediately** — there is no confirm button, and
a change made mid-run takes effect on the very next frame. Scrolling through the
menu costs nothing: the screen edits a copy of your choices, so backing out with
nothing changed touches nothing on disk. The choices are remembered in
`~/.monkey_family_united/options.json`, so a fresh launch starts on the
difficulty you last played; the file is optional, and a missing or corrupt one
simply falls back to the defaults.

The **difficulty** row picks a preset and sets all six options at once:

| Option | Easy | Normal | Hard |
|--------|------|--------|------|
| Passive sprites | ON | OFF | OFF |
| Hazard damage | OFF | ON | ON |
| Enemy speed | 0.75x | 1.0x | 1.25x |
| Enemy sight | 0.75x | 1.0x | 1.35x |
| Enemy contact | 0.5x | 1.0x | 1.5x |
| Starting lives | 5 | 3 | 1 |

**Normal is the tuning the game shipped with**, so an untouched game plays
exactly as it always did. Change any single option afterwards and the difficulty
row switches to **CUSTOM**, because it no longer matches a preset.

The individual rows (same screen, arrow down from the difficulty row):

- **Passive sprites** — whether the level's critters exist at all. They are the
  game's only passive sprites: harmless themed animals (birds, rats, pigeons
  depending on the land) that never attack and cannot be attacked. **ON** also
  makes them *alert*: they notice the monkey and scuttle out of his way instead
  of ambling past, so they never block a lane or hide a poacher. **OFF** removes
  them for a cleaner trail.
- **Hazard damage** — whether lava, fire and spikes cost HP. Two more hazard
  tiles (thorns and frost) are priced in `config.py` but no land places them
  yet, so the option covers the three you can actually stand in. The tiles are
  **always drawn** (they are terrain you can see and plan around); this option
  only decides whether standing on one hurts. **OFF** turns them into
  harmless floor art.
- **Enemy speed** — multiplier on every poacher pace: patrol, charge, and the
  advance-while-shooting creep ranged poachers use. Choices 0.5x-1.5x.
- **Enemy sight** — multiplier on how far a poacher notices the monkey before
  it reacts. Both the melee and the (twice as long) rifle sightlines scale
  together, so the ratio the AI is tuned around never changes. Choices
  0.5x-1.75x.
- **Enemy contact** — multiplier on the damage a poacher's swing, bullet or
  body-check deals. It never scales below 1, so a foe can always still hurt you.
  Choices 0.5x-2.0x.
- **Starting lives** — 1, 3, 5 or 9. This is the one option that only bites at
  the next run: it sets the monkey's lives before the next level starts, so
  changing it mid-run never hands back a life you have already lost. Losing
  your last one ends the run, and **R** after a game over restarts with
  whatever options you have now.

The bottom of the menu is a **RESTORE DEFAULTS** row, whose value column shows
the key that runs it: **R** resets every option to the normal preset from
wherever the cursor happens to be (moving onto that row and pressing
Left/Right does nothing — there is nothing to cycle there). Then press
**Enter/Space/Escape** to go back to the title. Escape while the menu is open
backs out of the menu — it does not quit the game.

## Controls

| Key | Action |
|-----|--------|
| Arrow keys / WASD | Move (8 directions — hold two movement keys to walk diagonally) |
| H | Throw a coconut (18 tiles/s, 15-tile range, 175 ms cooldown; diagonal when you are moving diagonally). 1 base damage, boosted by Banana Power — melee poachers take 2 hits, rifle poachers 3, bosses 4 at base damage |
| B | **Tail spin**: whip the tail in a full circle, damaging every poacher within a 3-tile radius (900 ms cooldown; same Banana Power boost as coconuts) |
| O (title) | Open the **options** screen (difficulty, passive sprites, hazard damage, …) |
| Arrows / WASD (options) | Move the menu cursor |
| Left / Right, A / D, Tab (options) | Change the selected option's value |
| R (options) | Restore the default (normal) options — works from any row |
| Enter / Space / Escape (options) | Back to the title screen (Escape here backs out, it does not quit) |
| Enter / Space (title, story) | Start game / continue past a story screen |
| Enter / Space (victory cutscene) | Skip ahead to "THE END"; a second press there quits the game |
| R (game over) | Start a fresh run immediately (with your current options) |
| Escape | Quit (except on the options screen, where it backs out) |

## How to play

- Each level is a **large procedurally generated world** with a random shape,
  size, height and travel direction (**east, west, north or south**, random
  per seed — the map flips to portrait when the trail runs north-south): one
  single winding trail crossing the map, built from straight legs joined by
  frequent turns of up to 90 degrees, with alternating wide/thin sections,
  dead-end maze pockets and
  theme-appropriate decor (vine paths and lily ponds in the jungle, dirt roads
  between houses in the village, pillar halls in the castle, obsidian paths
  past lava in the volcano, grid streets in the city). A **scrolling camera**
  keeps the monkey centered.
- Each level's travel **length grows 1.25x per level** (120 → 150 → 187 →
  234 → 293 tiles), so the later stages span far more screens.
- The start and end safe areas of every level are large, **enemy-free zones**:
  you spawn in the start zone and the level's boss guards the end zone.
- Each level has **exactly 2 family cages**, hidden along the trail, plus a
  handful of **poachers** (every fourth one carries a rifle), **8 bananas** and
  **3 hearts**.
- Every level has a few **wandering animals** that amble slowly around: birds,
  butterflies and frogs in the jungle; chickens, dogs and cats in the village;
  rats, bats and ghosts in the castle; lizards, salamanders and bats in the
  volcano; pigeons, rats and cats in the city. They are the **passive sprites**
  of the options screen — switch them off for a run without any of them, or on
  to have them scatter out of the monkey's way.
- **Damaging hazards** dot the middle band of each level, themed to the land:
  **lava** pools in the volcano (6 HP), **spike** traps in the castle and city
  (5 HP), **fire** in the village, castle, volcano and city (4 HP). They hurt
  while you stand on them — the damage is throttled to once per second by your
  invulnerability window — but are never placed where they could seal a
  corridor or a rescue route. (Two more hazard tiles are defined in the config:
  thorns and frost, which are not generated on any level yet.)
- **Soft ground slows you down**: water, swamp, sand and mud tiles are all
  walkable, but your movement speed drops to 50% while you are standing on
  them. Soft ground covers the floor of the swamp/sand/mud themed sub-regions
  (so the jungle's swamp and mud pools, the village's and volcano's sand, and
  the castle's and city's mud), plus a handful of small drifts scattered
  around the corridor; shallow river water you can wade or swim across.
- Each map is split into **themed sub-regions** that match its setting and each
  has its own ground color and props: the jungle contains a meadow, a swamp, a
  river crossing, a mushroom grove and a vine thicket; the village has crop
  fields, an orchard, a pumpkin patch, a well plaza and a market lane; the
  castle holds a throne hall, armory, dungeon vault, frozen cellar and great
  kitchen; the volcano offers a lava field, ash slope, steam vents, bone yard
  and obsidian shelf; the city has a town square, construction site, riverfront
  park, market alley and avenue. Each region's ground is **tinted into the
  level's own palette** (its speckles use the theme's detail colors, and the
  ambient mote layer is drawn from the theme's highlight and accent tones),
  so every area reads as its own place without ever clashing with its
  surroundings. Each level's **story screen gives you a clue**:
  it names the regions the map contains (where the two family cages may hide)
  and where the boss — and his exit portal — await (the far end of the trail).
  A cage is never placed on or beside a hazard, so every rescue approach is
  safe, and cages always spawn a good distance from the starting point —
  rescuing family is always a journey into the middle of the level.
- Walk with **Arrow keys / WASD**. The monkey walks at **4.5 tiles/sec**,
  **faster than any poacher** — a chasing foe moves at 75% of your *current*
  speed, so he stays behind even while you wade or trudge through soft ground
  (and even more so at the 50% melee charge pace), and you can always break
  away. **Soft ground is everyone's penalty**: a poacher standing on the same
  swamp, sand, mud or water tile moves at 50% of its own pace too, so the
  chase slows down with you instead of closing the gap while you wade. Melee
  poachers wander at a third of that pace, **swing from a standoff** just
  outside your body instead of crowding your tile, and a foe that cannot
  reach you walks to the nearest open tile beside you instead of wedging
  diagonally against your body. Touch a **golden cage** to rescue that family
  member — rescued family follow you in a line, EarthBound-style.
- **Win condition per level: defeat the level's boss and rescue 2 family
  members.** The **exit portal opens on the tile where the boss dies** — and
  it only appears once both conditions are met, opening the way to the next
  land. Cages are walk-over; **poachers are solid** and hurt
  you on contact (Zelda-style touch damage with knockback and brief
  invulnerability).
- Poachers come in three varieties: **machete** enemies (the majority, melee
  contact damage), **rifle** enemies (~1 in 4, fire traveling bullets at you)
  and one **boss per level** guarding the level's end — when he falls, the
  exit portal opens beneath him. He wields BOTH a rifle and a great sword;
  his attack scales with the level.
- **Awareness differs by weapon**: melee poachers only lunge when you are
  close, while rifle poachers (and the boss's rifle) **see you from twice
  as far**. Ranged foes do not hold still either: a spotted rifle enemy
  **keeps moving while it shoots**, advancing at 3/4 pace toward you and
  firing, and every boss **moves under fire on all five levels** — his rifle
  half tracks your current pace (including soft-ground and water slowdown),
  so he can never be pinned in place by outrunning him. They hold at melee
  reach instead of walking into your body, and break off to patrol once you
  leave the sightline. Bullets fall out of the air after 6.5 tiles, short of
  even the rifle sightline.
- Every enemy has a **health bar** that appears above its head after the
  first hit. Durability scales with threat level: **machete** poachers fall
  to **2** coconut hits, **rifle** poachers to **3**, and the **boss** soaks
  **4** (at base 1 damage per coconut).
- Defeat poachers by **throwing coconuts** (H, 175 ms cooldown; the
  coconut flies at 18 tiles/sec and falls out of the air after 15 tiles —
  diagonals are capped slightly shorter, at 95% of that range), with the
  **tail spin** melee attack (B — a full-circle whip that damages every
  poacher inside a 3-tile radius, 900 ms cooldown), or by luring them into
  hazards. Every kill grants +1 Banana Power.
- **Banana Power**: every banana collected and every poacher beaten adds +1 to
  your Banana Power meter, and it **carries over between levels**. Each full
  10 points makes your coconuts hit 1.5x harder, stacked multiplicatively
  (10-19 power → 1.5 damage, 20-29 → 2.25, 30-39 → 3.375). Damage stays
  fractional — enemy health is float-based — so a boosted hit really does
  shave a partial pip off a 2-HP foe: at 10+ power rifle poachers die in 2
  hits and the boss in 3.
- **Bananas** heal 4 HP every 5 collected; **hearts** restore 8 HP — and a
  heart eaten at FULL health pushes you above max HP for the rest of that
  level (the extra headroom resets with the next level's fresh hero).
- Clear all five levels to trigger the 17-second victory cutscene: a field
  reunion (0-6 s), the family's walk home to the yurt (6-17 s), then
  **THE END**. The beats are joined by a fade through black rather than a hard
  cut — ENTER (or SPACE) skips ahead to **THE END**, and a second one there
  quits the game.

## Project layout

```
main.py                  # entry point (creates the resizable, scaled window)
play.py / play.sh / play.bat   # cross-platform launchers: check Python,
                         #   build a private .venv, install pygame-ce, run main.py
monkey_game/
  config.py              # display sizes and 60 FPS target, movement speeds,
                         #   enemy sight ranges, per-theme palettes, tile ids,
                         #   hazard damage, soft-ground tiles, walk-behind
                         #   structure encoding (height/kind/width), win rules,
                         #   and the difficulty-option notes the options menu
                         #   and the enemy AI both read
  story.py               # the full storyline, level defs the game reads
                         #   (ids, names, themes, region-clue intro text) and
                         #   title-screen text. The per-level boss tuples,
                         #   rescue_text, LEVEL_FAMILY and the Banana Power
                         #   / PK move tables are reference data only — no
                         #   gameplay code reads them (real boss durability
                         #   lives in config.BOSS_MAX_HP, attacks in
                         #   entities.Poacher, win rules in config)
  sprites.py             # procedural pixel-art sprites (hero/family walk
                         #   cycle, poachers, tiles, fire, tall structures)
                         #   + 5x5 pixel font for title text
  world.py               # deterministic level generator (waypoint-trail
                         #   corridor, maze pockets, soft ground, regions,
                         #   hazards, cages/enemies/pickups/animals placement)
  entities.py            # monkey hero (8-way movement, knockback, invulner-
                         #   ability), poachers (machete/rifle/boss AI),
                         #   bullets, coconuts, pickups, wandering animals
                         #   (which flee the hero when passive sprites are ON)
  options.py             # the main menu's options screen: the easy/normal/hard
                         #   difficulty presets, the individual toggles, JSON
                         #   persistence in ~/.monkey_family_united/, and the
                         #   menu drawing (the game owns the key handling)
  game.py                # game loop and states (title/options/story/playing/
                         #   gameover/victory), combat, Banana Power, HUD,
                         #   ending cutscenes, all render caching
tests/
  test_game.py           # headless tests: maps, movement, combat, AI,
                         #   playthrough, UI screens, victory cutscene,
                         #   difficulty options and their persistence
tools/
  capture_screenshots.py # re-captures the README screenshots headlessly
                         #   (SDL dummy video driver) from the game's own
                         #   draw path onto the fixed map seed the tests use;
                         #   takes an optional output directory and never
                         #   touches the real options profile. Freezes the game
                         #   clock and seeds the shared RNG so a re-capture
                         #   reproduces the same bytes unless the game changed
screenshots/
  *.png                  # the 1200x816 frames shown at the top of this
                         #   README; regenerate with the script above
```

## Performance notes

The game targets a steady 60 FPS (16.7 ms per frame) on a 1200x816 window,
and a headless 200-frame run of the busiest level measures about
**1.0-1.4 ms/frame**. The optimizations that get it there are all baked into
the render path:

- Each level's static ground is **pre-rendered once** into a single surface
  (keyed by level, map seed and theme) and blitted as one camera-window
  blit. Only animated tiles (water, lava, fire) are drawn per frame, and
  their surfaces are cached per shimmer frame. The build costs roughly
  0.1-0.3 s per level (0.11 s for the 120x65 jungle up to 0.29 s for the
  292x69 city), so it runs during `load_level` — behind the level's story
  screen — instead of hitching the first gameplay frame.
- Only poachers within **12 tiles** of the hero are simulated per frame
  (`ACTIVE_ENEMY_RANGE`); the far ones keep their last pose. No sightline
  reaches past the visible screen, so update cost stays flat as levels grow.
- **Off-screen poachers are culled** before drawing: a foe outside the camera
  window skips both its sprite blit and its health-bar blit.
- The hero is blitted **once per frame**: occlusion by a walk-behind
  structure is resolved *before* the structure pass
  (`Game._behind_structure`), so he is not drawn unconditionally and then
  drawn again on top of the tall art.
- Follower trails are sampled every 6 px of movement instead of every frame;
  off-screen animals idle instead of running collision checks; HUD text and
  partial hearts are re-rendered only when their value changes; and static
  screens (title, story backdrops, victory cutscenes) pre-render their
  unchanged layers.

The one deliberate non-optimization: the HUD composites a **copy** of its
translucent chrome each frame. Skipping the copy and drawing text straight
onto the screen was measurably faster but visibly wrong — antialiased glyph
edges blend against transparent black instead of the bar, so the text fringes.
Correctness won there.

## Tests

The suite is a single dependency-free script with no test framework — it runs
headless, uses a fixed map seed so placement is deterministic, and ends by
printing `ALL REMAKE TESTS PASSED`:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python3 tests/test_game.py
```

One environment quirk worth knowing: the suite reads and writes the options
profile the way the real game does, so the block that covers the menu points
`HOME` at a throwaway directory for its own duration and removes it afterwards.
A test run therefore never touches the profile in your real home directory —
but any test you add *before* that block will write to it, so point `HOME`
somewhere harmless if you extend the suite.

It checks, per level: the map shape and the 1.25x length growth, spawn and
enemy placement rules, cage reachability (including a `CAGE_CORRIDOR_W`-wide
route), themed sub-regions present, and the hazard route-protection rule. Then
for gameplay: 8-way movement, wall collision, camera scrolling, enemy patrol,
chase, diagonal approach (the wedged-foe fix), enemies moving inside the real
game loop while far ones stay frozen, weapon mix and the melee/ranged sightline
radii, ranged foes firing while advancing (and every boss doing so on all five
levels), cage rescue and the win condition, single-file family following, tall
walk-behind structures, cage walk-over, enemy solidity and touch damage,
coconut attack / health bar / cooldown / speed / range / diagonal throws,
Banana Power gains and carry-over, over-max hearts, a full five-level
playthrough to the victory cutscene, headless renders of every screen state,
regional art and tile edge blending, wall diversity, knockback wall safety,
water and soft-ground slowdown for the hero, poachers slowed by the soft
ground under THEIR own feet, the tail spin, the H / B attack keymap, and the
options menu: the presets really move the levers the AI reads, each toggle
gates the behaviour it claims to (hazard tiles stop hurting when the damage
is off, critters stop spawning when passive sprites are off), the menu keys
work through the real keydown path, and a saved profile survives a restart
while a corrupt one falls back to the defaults.
