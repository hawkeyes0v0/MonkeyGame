"""Player-facing game options: difficulty presets and individual toggles.

The title screen's main menu opens an options screen built from two layers:

- A DIFFICULTY row (Easy / Normal / Hard). Picking one applies a named preset
  of the tuning values below. Because the presets ARE the individual options,
  changing any single option afterwards simply detaches the row from its
  preset (the row then reads "Custom" until a preset is chosen again).
- Individual OPTIONS: passive sprites, hazard damage, enemy speed, enemy
  sight, enemy contact damage and starting lives. Every one of them is a real
  gameplay lever — see `TOGGLE_KEYS` and the notes in `config.py` for what
  each feeds into. Their help strings are shown under the panel for whichever
  row the cursor is on.
- A RESTORE DEFAULTS row at the bottom, whose value column shows the key that
  runs it (`R`, from any row).

The data half (`Options`, the presets and the toggle table) is free of any
gameplay knowledge: it never imports `game` or `entities`. `Game.set_options`
is the only door in — it adopts a profile and hands its levers to the run, so
the menu can be driven straight from the tests and the dependency graph keeps
pointing one way (game -> options). `DIFFICULTY_PRESETS` holds every value the
presets set; `DEFAULTS` holds the "Normal" values a fresh install starts with,
which are deliberately the tuning the game shipped with.

Settings persist between runs in `~/.monkey_family_united/options.json`
(the file is created on the first save and is never required — a missing,
unreadable or malformed file just falls back to the defaults).
"""

import json
import os

import pygame

from .config import SCREEN_W, SCREEN_H, GOLD, CREAM
from .sprites import draw_text_px, text_width_px

# --- difficulty presets -----------------------------------------------------
# Every preset is a plain {option id: value} dict. The value ranges are the
# ones the gameplay code actually reads (see `TOGGLE_KEYS` and config.py).
DIFFICULTY_PRESETS = {
    "easy": {
        "passive_sprites": True,
        "hazard_damage": False,
        "enemy_speed": 0.75,
        "enemy_sight": 0.75,
        "enemy_contact": 0.5,
        "lives": 5,
    },
    "normal": {
        "passive_sprites": False,
        "hazard_damage": True,
        "enemy_speed": 1.0,
        "enemy_sight": 1.0,
        "enemy_contact": 1.0,
        "lives": 3,
    },
    "hard": {
        "passive_sprites": False,
        "hazard_damage": True,
        "enemy_speed": 1.25,
        "enemy_sight": 1.35,
        "enemy_contact": 1.5,
        "lives": 1,
    },
}

# The difficulty a fresh install starts on. "normal" reproduces the classic
# tuning exactly, so an untouched game plays exactly as it always did.
DEFAULT_DIFFICULTY = "normal"


# The presets in menu order, easy -> hard: one list shared by the menu, the
# cycle helper and the CLI (Options.difficulty_names returns the same thing).
DIFFICULTY_ORDER = [key for key in ("easy", "normal", "hard")
                    if key in DIFFICULTY_PRESETS]
DIFFICULTY_ORDER += sorted(set(DIFFICULTY_PRESETS) - set(DIFFICULTY_ORDER))


def difficulty_names():
    """The preset ids in easy -> hard order, for menus and CLI choices."""
    return list(DIFFICULTY_ORDER)

# Values a fresh install starts with (identical to the "normal" preset, kept
# explicit so adding a new option never silently changes a saved profile).
DEFAULTS = {
    "passive_sprites": DIFFICULTY_PRESETS[DEFAULT_DIFFICULTY]["passive_sprites"],
    "hazard_damage": DIFFICULTY_PRESETS[DEFAULT_DIFFICULTY]["hazard_damage"],
    "enemy_speed": DIFFICULTY_PRESETS[DEFAULT_DIFFICULTY]["enemy_speed"],
    "enemy_sight": DIFFICULTY_PRESETS[DEFAULT_DIFFICULTY]["enemy_sight"],
    "enemy_contact": DIFFICULTY_PRESETS[DEFAULT_DIFFICULTY]["enemy_contact"],
    "lives": DIFFICULTY_PRESETS[DEFAULT_DIFFICULTY]["lives"],
}

# Option ids the difficulty row controls, in the order the menu lists them.
DIFFICULTY_KEYS = tuple(DIFFICULTY_PRESETS[DEFAULT_DIFFICULTY])

# --- per-option menus -------------------------------------------------------
# Each entry: (attribute, label, on/off or value list, help text).
# `choices` is either [(label, value), ...] for toggles or a list of numbers
# for stepped values; `_fmt_value` renders the current one.
TOGGLES = (
    ("passive_sprites", "PASSIVE SPRITES",
     [("ON", True), ("OFF", False)],
     "The wandering critters. ON has them scatter out of the monkey's way; "
     "OFF removes them."),
    ("hazard_damage", "HAZARD DAMAGE",
     [("ON", True), ("OFF", False)],
     # Thorns and frost are priced in config.HAZARD_DAMAGE too, but no theme
     # in world.THEME_HAZARDS places them, so the help names the three the
     # hero can actually stand in.
     "Lava, fire and spikes burn you. OFF turns them into harmless floor art."),
    ("enemy_speed", "ENEMY SPEED",
     [(f"{v:.2f}x", v) for v in (0.5, 0.75, 1.0, 1.25, 1.5)],
     "How fast the poachers patrol, chase, advance while shooting."),
    ("enemy_sight", "ENEMY SIGHT",
     [(f"{v:.2f}x", v) for v in (0.5, 0.75, 1.0, 1.35, 1.75)],
     "How far a poacher notices the monkey before it reacts."),
    ("enemy_contact", "ENEMY CONTACT",
     [(f"{v:.2f}x", v) for v in (0.5, 1.0, 1.5, 2.0)],
     "Damage a poacher's swing, bullet or body-check deals."),
    ("lives", "STARTING LIVES",
     [(f"{v}", v) for v in (1, 3, 5, 9)],
     "Lives the run begins with; the last one lost ends it."),
)

TOGGLE_KEYS = tuple(key for key, _label, _choices, _help in TOGGLES)
ALL_KEYS = DIFFICULTY_KEYS + TOGGLE_KEYS


# presentation values, kept local so this module never imports game.py (which
# would be a cycle: game.py imports options to draw this menu)
GOLD_SHADOW = (70, 46, 12)
PANEL_BG = (11, 15, 22, 216)     # translucent panel behind the menu
PANEL_BORDER = GOLD_SHADOW


def _fmt_value(value):
    """Render an option value for the menu: booleans as ON/OFF, whole numbers
    as integers, everything else with two decimals."""
    if isinstance(value, bool):
        return "ON" if value else "OFF"
    if isinstance(value, float):
        return f"{value:.2f}" if value != int(value) else f"{value:.1f}"
    return str(value)


class Options:
    """The live set of player options plus the state of the options screen.

    Attribute names match `TOGGLE_KEYS`, so `opts.hazard_damage` reads the
    current setting and `Game.set_options(opts)` hands them all to a run.
    """

    def __init__(self, difficulty=None, **overrides):
        # difficulty is derived from the values unless told otherwise, so
        # Options(enemy_speed=0.75) still reads as a coherent profile
        self.difficulty = difficulty
        for key in ALL_KEYS:
            value = DEFAULTS[key] if key not in overrides else overrides[key]
            setattr(self, key, value)
        if difficulty is None:
            self.difficulty = self.detect_difficulty()
        elif self.difficulty not in DIFFICULTY_PRESETS:
            self.difficulty = DEFAULT_DIFFICULTY
        # menu cursor state (kept with the options so the two stay together)
        self.rows = list(self.menu_rows())
        self.selected = 0

    # ------------------------------------------------------------------
    # presets
    # ------------------------------------------------------------------
    @staticmethod
    def difficulty_names():
        """Difficulty ids in menu order: easy, normal, hard."""
        return difficulty_names()

    def detect_difficulty(self):
        """The preset id whose values this profile matches, or None once any
        option has been changed away from it (the menu then shows "Custom")."""
        for name, preset in DIFFICULTY_PRESETS.items():
            if all(getattr(self, key) == value
                   for key, value in preset.items()):
                return name
        return None

    def apply_preset(self, name):
        """Apply a difficulty preset by name. Returns False for an unknown
        preset so callers can ignore a bad name instead of half-applying."""
        preset = DIFFICULTY_PRESETS.get(name)
        if preset is None:
            return False
        for key, value in preset.items():
            setattr(self, key, value)
        self.difficulty = self.detect_difficulty()
        return True

    def matches_preset(self, name):
        """True when every option currently holds the named preset's value."""
        preset = DIFFICULTY_PRESETS.get(name)
        return preset is not None and all(
            getattr(self, key) == value for key, value in preset.items())

    def as_dict(self):
        """A JSON-friendly snapshot of the profile."""
        return {key: getattr(self, key) for key in ALL_KEYS}

    # ------------------------------------------------------------------
    # menu bookkeeping
    # ------------------------------------------------------------------
    @staticmethod
    def menu_rows():
        """Row ids in menu order: the difficulty row first, then every
        option row, then the reset row."""
        return (["difficulty"] + list(TOGGLE_KEYS) + ["defaults"])

    def move_selection(self, delta):
        """Move the menu cursor by `delta` rows, wrapping at both ends.
        Returns the newly selected row id."""
        self.selected = (self.selected + delta) % len(self.rows)
        return self.rows[self.selected]

    def select_row(self, index):
        """Jump the cursor to an absolute row index (clamped)."""
        self.selected = max(0, min(int(index), len(self.rows) - 1))
        return self.rows[self.selected]

    def selected_key(self):
        """The row id under the cursor."""
        return self.rows[self.selected]

    def cycle_selected(self, step=1):
        """Cycle the value under the cursor by `step` slots and return the new
        value, or None when the row holds nothing to cycle (the reset row).

        The difficulty row moves through the presets; an option row moves
        through its own choices and re-derives the difficulty row, so a hand
        tweak immediately reads CUSTOM."""
        key = self.selected_key()
        if key == "difficulty":
            names = self.difficulty_names()
            current = self.difficulty or names[0]
            at = names.index(current) if current in names else 0
            return self.apply_preset(names[(at + step) % len(names)])
        if key == "defaults":
            return None
        for opt_key, _label, choices, _help in TOGGLES:
            if opt_key != key:
                continue
            values = [value for _label, value in choices]
            current = getattr(self, opt_key)
            at = values.index(current) if current in values else 0
            new = values[(at + step) % len(values)]
            setattr(self, opt_key, new)
            self.difficulty = self.detect_difficulty()
            return new
        return None

    # ------------------------------------------------------------------
    # feeding the game
    # ------------------------------------------------------------------
    def apply_to(self, game):
        """Deprecated shim. The live levers are now copied by
        `Game.apply_options`, which `set_options` calls; this only exists so
        an older caller still works. Prefer `Game.set_options(profile)`."""
        game.options = self
        game.apply_options()
        return game

    # ------------------------------------------------------------------
    # persistence
    # ------------------------------------------------------------------
    @staticmethod
    def default_path():
        """Where the profile is saved (None when the home directory cannot be
        located, in which case nothing is persisted)."""
        base = os.path.expanduser("~")
        if not base or base == "~":
            return None
        return os.path.join(base, ".monkey_family_united", "options.json")

    def save(self, path=None):
        """Write the profile to JSON. Never raises: a read-only home
        directory simply means the settings are not remembered."""
        path = path or self.default_path()
        if path is None:
            return False
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(self.as_dict(), fh, indent=2, sort_keys=True)
        except OSError:
            return False
        return True

    @classmethod
    def load(cls, path=None):
        """Load the saved profile, falling back to the defaults. Any key that
        is missing or holds the wrong type is ignored, so an older or
        hand-edited file can never produce an unusable menu."""
        path = path or cls.default_path()
        data = {}
        if path:
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    loaded = json.load(fh)
                if isinstance(loaded, dict):
                    data = loaded
            except (OSError, ValueError):
                data = {}
        kwargs = {}
        for key in ALL_KEYS:
            value = data.get(key)
            if isinstance(value, bool) or isinstance(value, int) \
                    or isinstance(value, float):
                kwargs[key] = value
        difficulty = data.get("difficulty")
        if difficulty not in DIFFICULTY_PRESETS:
            difficulty = None
        return cls(difficulty, **kwargs)


# ---------------------------------------------------------------------------
# Menu rendering (kept here so the game module stays about the game)
# ---------------------------------------------------------------------------

def draw_menu(screen, opts):
    """Draw the options screen over an already-blitted background.

    A translucent panel with a gold border lists the difficulty row, one row
    per option and a restore-defaults row; the selected row is highlighted
    and shows its current value right-aligned. The help text of the selected
    row sits under the panel and the key hints along the bottom, so the menu
    explains itself without a second screen.

    The panel is deliberately semi-transparent and the game's own pixel font
    is used for the header, so the screen reads as part of the title art
    rather than a system dialog bolted on top of it.
    """
    body_font = pygame.font.Font(None, 26)
    small_font = pygame.font.Font(None, 22)
    px = 3  # pixel-font block size for the header

    panel_w = min(SCREEN_W - 160, 720)
    row_h = 34
    head_h = 44
    foot_h = 34
    panel_h = head_h + row_h * len(opts.rows) + foot_h
    # a scrim over the whole screen so the title art behind stays visible but
    # never competes with the menu text
    scrim = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    scrim.fill((6, 8, 14, 150))
    screen.blit(scrim, (0, 0))
    panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    panel.fill(PANEL_BG)
    pygame.draw.rect(panel, PANEL_BORDER, panel.get_rect(), 2)
    header = "OPTIONS"
    draw_text_px(panel, header, (panel_w - text_width_px(header, px)) // 2,
                 14, px, GOLD, shadow=GOLD_SHADOW)

    x_label = 40
    x_value = panel_w - 24
    y = head_h
    for index, key in enumerate(opts.rows):
        at = y + index * row_h
        if index == opts.selected:
            pygame.draw.rect(panel, (38, 54, 104),
                             (10, at - 4, panel_w - 20, row_h - 2))
            pygame.draw.rect(panel, GOLD, (10, at - 4, panel_w - 20, row_h - 2), 1)
            color = GOLD
        else:
            color = CREAM
        label, value = _row_text(opts, key)
        txt = body_font.render(label, True, color)
        panel.blit(txt, (x_label, at))
        vtxt = body_font.render(value, True, color)
        panel.blit(vtxt, (x_value - vtxt.get_width(), at))
        if index == opts.selected:
            panel.blit(body_font.render(">", True, GOLD), (x_label - 20, at))

    # help text for the selected row, wrapped under the panel
    lines = _wrap(_help_for(opts.selected_key()), small_font, panel_w - 48)
    screen.blit(panel, (SCREEN_W // 2 - panel_w // 2, 120))
    hy = 120 + panel_h + 12
    for line in lines:
        txt = small_font.render(line, True, CREAM)
        screen.blit(txt, txt.get_rect(center=(SCREEN_W // 2,
                                              hy + txt.get_height() // 2)))
        hy += txt.get_height() + 2
    # key hints along the bottom of the screen
    hints = small_font.render("ARROWS SELECT   LEFT/RIGHT CHANGE   "
                              "R DEFAULTS   ENTER BACK", True, GOLD)
    screen.blit(hints, hints.get_rect(center=(SCREEN_W // 2, SCREEN_H - 30)))


def _row_text(opts, key):
    """(label, value) for one menu row."""
    if key == "difficulty":
        names = opts.difficulty_names()
        value = opts.difficulty.upper() if opts.difficulty in names else "CUSTOM"
        return "DIFFICULTY", value
    if key == "defaults":
        return "RESTORE DEFAULTS", "R"
    for opt_key, opt_label, choices, _help in TOGGLES:
        if opt_key == key:
            return opt_label, _value_label(choices, getattr(opts, opt_key))
    return key.upper(), _fmt_value(getattr(opts, key, ""))


def _value_label(choices, current):
    """The menu label for an option's current value."""
    for label, value in choices:
        if value == current:
            return label
    return _fmt_value(current)


def _help_for(key):
    """Help text for a menu row."""
    if key == "difficulty":
        return ("Easy, Normal or Hard: a preset covering critters, hazards, "
                "poacher speed, poacher sight, contact damage and starting "
                "lives. Change any option below and this row reads CUSTOM "
                "until a preset is picked again.")
    if key == "defaults":
        return "Put every option back to the Normal preset."
    for opt_key, _label, _choices, help_text in TOGGLES:
        if opt_key == key:
            return help_text
    return ""


def _wrap(text, font, max_w):
    """Wrap `text` into lines no wider than `max_w` pixels."""
    lines = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if font.size(candidate)[0] <= max_w or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines
