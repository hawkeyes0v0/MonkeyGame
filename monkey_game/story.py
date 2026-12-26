"""The story of Monkey Quest.

WHY THE POACHERS TOOK THE FAMILY (the full storyline):

    Grandmother Maple kept the family's most precious heirloom: the MOON BANANA,
    a silver-fleshed banana said to grant one wish to any who share it. The
    Poacher King — a greedy badger lord from the Smog City — heard the legend
    and wanted the Moon Banana to power his smog machines and enslave the
    forest tribes.

    He sent his Poacher Bosses ahead of him along the Great Poacher Trail:
      1. THE JUNGLE — poachers cut the family's home from the ancient trees and
         netted mother, father, sister, brother and baby banana as they slept.
      2. THE VILLAGE — the Trail passed through Kappa-Village, where friendly
         villagers tried to help and were roundhouse-kicked by the Poacher
         Captain. The family was held in the village pen while the Bosses
         argued over who would claim the Moon Banana.
      3. THE CASTLE — the Poacher Boss, Baron Lard, kept the family in the
         castle dungeon, fat and safe, while he hunted for the Moon Banana
         himself. Baron Lard is the weakest of the Bosses but wears armor.
      4. THE VOLCANO — Madame Cinder, the fire-blessed Poacher Queen, took the
         family deeper, into the magma fortress, believing the Moon Banana's
         power could feed her furnace for a hundred years.
      5. THE SMOG CITY — finally the Poacher King himself carried the family
         to his tower in the city of eternal smog, planning to squeeze the
         Moon Banana in his Press of Infinite Greed.

    The hero — a young monkey on all fours with a famously curly tail — woke
    to an empty home with only a single silver banana peel where the family
    had slept. He follows the Great Poacher Trail through all five lands,
    rescuing his family one level at a time, learning PSI moves from spirit
    trees, and finally confronting the Poacher King in the Smog City.

    Each level's win condition is to rescue TWO family members from their
    cages — that opens the exit door to the next land. Free them all across
    the five levels and the family is reunited — but only by defeating the
    Poacher King in the final level does the Moon Banana's wish get used:
    the poachers are turned into banana trees, and the family is restored to
    full health.
"""

# Level definitions in trail order. Each entry:
#   name        : display name
#   theme       : palette key
#   boss        : (name, hp, attack, psi_power)
#   intro       : story text shown when the level loads
#   rescue_text : shown when the last cage of the level is freed
LEVELS = [
    {
        "id": "jungle",
        "name": "THE ANCIENT JUNGLE",
        "theme": "jungle",
        "boss": ("Poacher Boss Thornjaw", 6, 3, 0),
        "intro": (
            "The family's home was cut from the ancient trees and they were "
            "netted as they slept. Mother, Father, Sister, Brother and Baby "
            "were dragged away down the Great Poacher Trail. Follow the trail "
            "out of the jungle — the poachers left silver banana peel behind.\n\n"
            "The Ancient Jungle is a labyrinth of winding vine paths between "
            "giant trees, lily ponds and mushroom rings. Corridors twist and "
            "branch; look for the glowing exit portal hidden somewhere in the "
            "undergrowth. Free two family members from their cages to open it."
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
        "intro": (
            "Kappa-Village once sheltered lost travelers. Now the Poacher "
            "Captain Bellowpatch rules the pen where your family is held. "
            "The villagers are locked in their homes — free them and find "
            "the way deeper down the Trail.\n\n"
            "Straight dirt roads run between houses, fences, crop fields and "
            "wells. The exit portal glows somewhere along the village roads — "
            "rescue two family members to open it."
        ),
        "rescue_text": (
            "The village pen is empty! Bellowpatch fled north to his Castle "
            "of Cold Stone. The villagers give you a PSI Sparkle — use it "
            "in battle to heal."
        ),
    },
    {
        "id": "castle",
        "name": "THE COLD STONE CASTLE",
        "theme": "castle",
        "boss": ("Baron Lard the Fat", 10, 5, 2),
        "intro": (
            "Baron Lard the Fat keeps your family locked in the castle dungeon "
            "while he hunts for the Moon Banana himself. He is the weakest of "
            "the three great Bosses, but his armor is thick and he has learned "
            "a PSI trick or two.\n\n"
            "The Cold Stone Castle is a maze of straight stone halls lined with "
            "pillars, rugs, braziers and armor stands. The exit portal shimmers "
            "somewhere in the castle — free two family members to open it. "
            "Search the hall, free the family, and climb to the keep."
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
        "intro": (
            "Madame Cinder, the fire-blessed Poacher Queen, carries your family "
            "deeper — into her magma fortress. She believes the Moon Banana can "
            "feed her furnace for a hundred years.\n\n"
            "Winding obsidian paths snake past lava flows, steam vents, rock "
            "clusters and bone piles. The exit portal burns somewhere in the "
            "fortress — rescue two family members to open it. Cross the lava, "
            "free the family, and break her furnace heart."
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
        "intro": (
            "The Poacher King himself holds your family at the top of his tower "
            "in the city of eternal smog. His Press of Infinite Greed waits to "
            "squeeze the Moon Banana.\n\n"
            "Straight grid streets run between skyscrapers, lamps, vans and "
            "manholes. The exit portal hums somewhere in the Smog City — free "
            "two family members to open it. Climb the tower, free the family one "
            "last time, and end the Poacher trade forever."
        ),
        "rescue_text": (
            "The family is free! The Poacher King stands before you at the top "
            "of his tower. Defeat him and the Moon Banana's wish will set the "
            "world right."
        ),
    },
]

# Family members caged per level (in trail order)
LEVEL_FAMILY = {
    "jungle": ["mother", "father"],
    "village": ["sister", "brother"],
    "castle": ["baby"],
    "volcano": [],       # Cinder holds no new members; her level is the gauntlet
    "city": [],          # the King holds everyone — handled by boss fight
}

# PSI moves unlocked as the story progresses
PSI_MOVES = [
    {"name": "PK Sparkle", "cost": 0, "power": 0, "heal": 4,
     "desc": "Heal 4 HP with warm PSI light.", "unlock_level": 1},
    {"name": "PK Freeze", "cost": 3, "power": 5, "heal": 0,
     "desc": "Ice PSI damage (5).", "unlock_level": 2},
    {"name": "PK Fire", "cost": 5, "power": 8, "heal": 0,
     "desc": "Fire PSI damage (8).", "unlock_level": 3},
    {"name": "PK Starstorm", "cost": 8, "power": 12, "heal": 0,
     "desc": "Ultimate PSI damage (12).", "unlock_level": 5},
]

# Flavor text for the title screen
TITLE_TAGLINE = "A journey down the Great Poacher Trail"
TITLE_STORY = (
    "The poachers came in the night and took your family —\n"
    "mother, father, sister, brother and baby — down the\n"
    "Great Poacher Trail. Only a silver banana peel remains.\n"
    "Follow it through five lands and bring them home."
)