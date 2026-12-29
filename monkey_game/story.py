"""The story of Monkey Family United: The Moon Banana Quest.

WHY THE POACHERS TOOK THE FAMILY (the full storyline, now with extra silliness):

    Grandmother Maple kept the family's most precious heirloom: the MOON BANANA,
    a silver-fleshed banana said to grant one wish to any who share it. The
    Poacher King — a greedy badger lord from the Smog City — heard the legend
    and wanted the Moon Banana to power his smog machines. (The plan was
    honestly terrible: he intended to power a machine whose only job is
    making more badgers.)

    He sent his Poacher Bosses ahead of him along the Great Poacher Trail,
    but the Bosses were busy arguing over who deserved the credit:
      1. THE JUNGLE — poachers cut the family's home from the ancient trees and
         netted mother, father, sister, brother and baby banana as they slept.
         Mother's nightlight still glows in the cage. She left it on purpose —
         as a hint — because she is a better planner than she lets on.
      2. THE VILLAGE — the Trail passed through Kappa-Village, where friendly
         villagers tried to help and were politely but firmly roundhouse-kicked
         by the Poacher Captain. The family was held in the village pen while
         the Bosses held a rock-paper-scissors tournament to decide who would
         claim the Moon Banana. The Captain lost. He is still sulking.
      3. THE CASTLE — Baron Lard kept the family in the castle dungeon, fat,
         safe and force-fed nothing BUT bananas (a tragic situation for a
         monkey, a dream come true for everyone else). He is the weakest of
         the Bosses but wears armor he bought one size too small, online.
      4. THE VOLCANO — Madame Cinder, the fire-blessed Poacher Queen, took the
         family deeper, into the magma fortress, believing the Moon Banana's
         power could feed her furnace for a hundred years. It mostly just made
         the furnace smell like bananas.
      5. THE SMOG CITY — finally the Poacher King himself carried the family
         to his tower in the city of eternal smog, planning to squeeze the
         Moon Banana in his Press of Infinite Greed, a machine he assembled
         without instructions because "the instructions came second".

    The hero — a young monkey on all fours with a famously curly tail that
    he insists is "a feature" — woke to an empty home with only a single
    silver banana peel where the family had slept, plus a note from his
    mother that read: "Follow the peel. Also, bring snacks." He follows the
    Great Poacher Trail through all five lands, rescuing his family one level
    at a time, learning Banana Power moves from spirit trees (they owe him money), and
    finally confronting the Poacher King in the Smog City.

    Each level's win condition is to rescue TWO family members from their
    cages — that opens the exit door to the next land. Free them all across
    the five levels and the family is reunited — but only by defeating the
    Poacher King in the final level does the Moon Banana's wish get used:
    the poachers are turned into banana trees (badgers hate this one trick),
    and the family is restored to full health and an unlimited banana buffet.
"""

# Level definitions in trail order. Each entry:
#   id          : stable slug (tests key their diagnostics on it)
#   name        : display name
#   theme       : palette key
#   boss        : (name, hp, attack, banana_power) — REFERENCE ONLY, see the
#                 note above LEVEL_FAMILY: the real boss is config.BOSS_MAX_HP
#                 with entities.Poacher's attack
#   areas       : the themed sub-regions of this level (mirrors
#                 config.REGIONS[theme], which is what the generator actually
#                 reads); the intro text clues the player about them, since
#                 the cages can hide in any of these areas. REFERENCE ONLY.
#   intro       : story text shown when the level loads. It includes a CLUE
#                 about where the level map leads (its themed areas), where
#                 the two family cages may hide (hidden among those areas —
#                 the generator scatters them there) and where the boss and
#                 his exit portal await (the far end of the trail).
#   rescue_text : REFERENCE ONLY flavor text, never shown by the game
LEVELS = [
    {
        "id": "jungle",
        "name": "THE ANCIENT JUNGLE",
        "theme": "jungle",
        "boss": ("Poacher Boss Thornjaw", 6, 3, 0),
        "areas": ("meadow", "swamp", "river crossing", "mushroom grove",
                  "vine thicket"),
        "intro": (
            "The family's home was cut from the ancient trees and they were "
            "netted as they slept. Mother, Father, Sister, Brother and Baby "
            "were dragged away down the Great Poacher Trail — leaving only a "
            "single silver banana peel and Mother's nightlight (still on, "
            "because Mother planned this all along).\n\n"
            "CLUE OF THE PEEL: this jungle is a labyrinth of winding vine "
            "paths, and the trail wanders through a flowery MEADOW, a squelchy "
            "SWAMP, a noisy RIVER CROSSING, a Mushroom GROVE and a ticklish "
            "VINE THICKET. The poachers stuffed your family's two cages "
            "somewhere in those areas — keep an eye out for golden bars and "
            "familiar giggling.\n\n"
            "And at the FAR END of the trail, sniffling into his handkerchief "
            "because his boots got muddy, waits Poacher Boss Thornjaw. When "
            "he falls, the exit portal will open exactly where he stands. Free "
            "two family members and he's yours."
        ),
        "rescue_text": (
            "You found the first trail of the poachers! The Jungle Boss fled "
            "toward Kappa-Village. His boots are already muddy with the road."
        ),
    },
    {
        "id": "village",
        "name": "KAPPA-VILLAGE",
        "theme": "village",
        "boss": ("Poacher Captain Bellowpatch", 8, 4, 0),
        "areas": ("crop fields", "orchard", "pumpkin patch", "well plaza",
                  "market lane"),
        "intro": (
            "Kappa-Village once sheltered lost travelers. Now the Poacher "
            "Captain Bellowpatch rules the pen where your family is held — "
            "he lost the Bosses' rock-paper-scissors tournament fairly and "
            "clearly, and he would like everyone to know it was rigged.\n\n"
            "CLUE OF THE PEEL: straight dirt roads run between tall crop "
            "FIELDS, a sneaky ORCHARD, a suspicious PUMPKIN PATCH, a well "
            "PLAZA and a bustling MARKET LANE. Your family's two cages hide "
            "somewhere in those areas — probably behind a pumpkin. Definitely "
            "behind a pumpkin.\n\n"
            "At the far end of the roads waits the sulking Captain. When he "
            "falls, the exit portal opens beneath him. Rescue two family "
            "members to open it — then tell him rock beats paper."
        ),
        "rescue_text": (
            "The village pen is empty! Bellowpatch fled north to his Castle "
            "of Cold Stone. The villagers give you a Banana Power Sparkle — use it "
            "in battle to heal."
        ),
    },
    {
        "id": "castle",
        "name": "THE COLD STONE CASTLE",
        "theme": "castle",
        "boss": ("Baron Lard the Fat", 10, 5, 2),
        "areas": ("throne hall", "armory", "dungeon vault", "frozen cellar",
                  "great kitchen"),
        "intro": (
            "Baron Lard the Fat keeps your family locked in the castle dungeon "
            "while he hunts for the Moon Banana himself. He is the weakest of "
            "the great Bosses, but his armor is thick, he knows a Banana Power trick "
            "or two, and his armor was definitely bought one size too small. "
            "Do not mention it.\n\n"
            "CLUE OF THE PEEL: the castle is a maze of stone halls — a grand "
            "THRONE HALL, a clanky ARMORY, a gloomy DUNGEON VAULT, a FREEZER "
            "of a FROZEN CELLAR and a suspiciously fragrant GREAT KITCHEN "
            "(he force-feeds the family nothing but bananas; a tragedy for "
            "you, a buffet for them). Your family's two cages hide in one of "
            "those areas — listen for humming.\n\n"
            "Baron Lard guards the keep at the far end — when he falls, the "
            "exit portal shimmers where he stands. Free two family members to "
            "open it."
        ),
        "rescue_text": (
            "The dungeon cage is empty! Baron Lard shrieks and flees into the "
            "vents toward the volcano. Madame Cinder is waiting for him."
        ),
    },
    {
        "id": "volcano",
        "name": "MADAME CINDER'S FORTRESS",
        "theme": "volcano",
        "boss": ("Madame Cinder, Poacher Queen of Fire", 12, 6, 4),
        "areas": ("lava field", "ash slope", "steam vents", "bone yard",
                  "obsidian shelf"),
        "intro": (
            "Madame Cinder, the fire-blessed Poacher Queen, carries your family "
            "deeper — into her magma fortress. She believes the Moon Banana can "
            "feed her furnace for a hundred years. It mostly just made the "
            "furnace smell like bananas, which she finds INSULTING.\n\n"
            "CLUE OF THE PEEL: winding paths snake past a bubbling LAVA FIELD, "
            "a powdery ASH SLOPE, hissing STEAM VENTS, a spooky BONE YARD "
            "(decorative; the sign says 'please do not lick') and a slick "
            "OBSIDIAN SHELF. Your family's two cages hide somewhere in those "
            "areas — the cages are fine, but please stop setting them on "
            "fire, dear.\n\n"
            "Madame Cinder waits at the fortress's far end — when she falls, "
            "the exit portal burns where she stands. Rescue two family members "
            "to open it and break her furnace heart (gently; it is antique)."
        ),
        "rescue_text": (
            "Cinder's furnace is cold and her family is free! She howls and "
            "escapes up the smoke stack toward the Smog City. The final trail "
            "begins."
        ),
    },
    {
        "id": "city",
        "name": "THE SMOG CITY",
        "theme": "city",
        "boss": ("The Poacher King", 16, 8, 6),
        "areas": ("town square", "construction site", "riverfront park",
                  "market alley", "avenue"),
        "intro": (
            "The Poacher King himself holds your family at the top of his "
            "tower in the city of eternal smog. His Press of Infinite Greed "
            "waits to squeeze the Moon Banana — a machine he built without "
            "instructions, because 'the instructions came second'.\n\n"
            "CLUE OF THE PEEL: grid streets run between skyscrapers, through "
            "a dusty TOWN SQUARE, a noisy CONSTRUCTION SITE, a leafy RIVERFRONT "
            "PARK, a sketchy MARKET ALLEY and a long grey AVENUE. Your family's "
            "two cages hide somewhere among them — the King insists the cages "
            "are 'part of the tour'.\n\n"
            "The King himself guards the far end of the streets — when he "
            "falls, the exit portal hums where he stands. Free two family "
            "members to open it and end the Poacher trade forever."
        ),
        "rescue_text": (
            "The family is free! The Poacher King stands before you at the top "
            "of his tower. Defeat him and the Moon Banana's wish will set the "
            "world right."
        ),
    },
]

# ---------------------------------------------------------------------------
# Reference data. The blocks below (LEVEL_FAMILY, BANANA_POWER_MOVES/PSI_MOVES)
# and the per-level "boss" tuples / "rescue_text" strings in LEVELS above are
# NOT read by any gameplay code — the real boss durability lives in
# config.BOSS_MAX_HP, its attacks in entities.Poacher, and the win rules in
# config.FAMILY_PER_LEVEL. They document the intended story so future content
# has somewhere to live; nothing in the shipped game depends on them.
# ---------------------------------------------------------------------------

# Family members caged per level (in trail order)
LEVEL_FAMILY = {
    "jungle": ["mother", "father"],
    "village": ["sister", "brother"],
    "castle": ["baby"],
    "volcano": [],       # Cinder holds no new members; her level is the gauntlet
    "city": [],          # the King holds everyone — handled by boss fight
}

# Banana Power moves unlocked as the story progresses
BANANA_POWER_MOVES = [
    {"name": "PK Sparkle", "cost": 0, "power": 0, "heal": 4,
     "desc": "Heal 4 HP with warm Banana Power light.", "unlock_level": 1},
    {"name": "PK Freeze", "cost": 3, "power": 5, "heal": 0,
     "desc": "Ice Banana Power damage (5).", "unlock_level": 2},
    {"name": "PK Fire", "cost": 5, "power": 8, "heal": 0,
     "desc": "Fire Banana Power damage (8).", "unlock_level": 3},
    {"name": "PK Starstorm", "cost": 8, "power": 12, "heal": 0,
     "desc": "Ultimate Banana Power damage (12).", "unlock_level": 5},
]
# backwards-compatible alias
PSI_MOVES = BANANA_POWER_MOVES

# Flavor text for the title screen (family-first, extra silly)
TITLE_TAGLINE = "The Monkey Family's Great Moon Banana Quest"
TITLE_STORY = (
    "The poachers came in the night and took your family —\n"
    "mother, father, sister, brother and baby — down the\n"
    "Great Poacher Trail. All that remains: a silver banana\n"
    "peel, Mother's nightlight (still on — she planned this)\n"
    "and a note: 'Follow the peel. Also, bring snacks.'\n"
    "Five lands, two cages per level, one very curly tail."
)