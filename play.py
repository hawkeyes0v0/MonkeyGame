#!/usr/bin/env python3
"""Universal launch script for Monkey Family United: The Moon Banana Quest — Windows, macOS and Linux.

It locates the repo from wherever it is invoked, checks the Python version,
installs the single dependency (pygame) into a private venv the first time,
and then runs the game. Just clone the repo and run this script from any
directory:

    python /path/to/MonkeyGame/play.py
"""

import os
import subprocess
import sys
import venv

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(REPO_ROOT, "main.py")
VENV_DIR = os.path.join(REPO_ROOT, ".venv")
MIN_PY = (3, 9)

# Pygame distribution to install — the community edition (pygame-ce) ships
# prebuilt wheels for every supported Python on all three platforms.
PYGAME_PKG = "pygame-ce"


def say(msg: str) -> None:
    print(f"[MonkeyGame] {msg}")


def python_ok(version_info) -> bool:
    return version_info >= MIN_PY


def venv_python() -> str:
    """Path to the python interpreter inside the private venv."""
    if os.name == "nt":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def system_has_pygame() -> bool:
    """Return True if the current interpreter can already import pygame."""
    try:
        import pygame  # noqa: F401
        return True
    except ImportError:
        return False


def venv_has_pygame(py: str) -> bool:
    """Return True if the venv interpreter exists and can import pygame."""
    if not os.path.exists(py):
        return False
    try:
        r = subprocess.run([py, "-c", "import pygame"],
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL,
                           cwd=REPO_ROOT)
        return r.returncode == 0
    except OSError:
        return False


def ensure_venv() -> str:
    """Return the interpreter to run the game with, installing if needed.

    Order of preference:
    1. the private venv inside the repo (created on first run),
    2. the current Python if it already has pygame installed,
    3. system Python + pip --user as a last resort.
    """
    py = venv_python()

    if venv_has_pygame(py):
        return py

    if not os.path.exists(py):
        say(f"First run: creating virtual environment in {VENV_DIR} ...")
        try:
            venv.create(VENV_DIR, with_pip=True)
        except Exception as exc:  # e.g. minimal distro without ensurepip
            say(f"Could not create a venv ({exc}).")
            say("Falling back to the current Python interpreter.")
            py = sys.executable
            if system_has_pygame():
                return py
            subprocess.call([py, "-m", "pip", "install", PYGAME_PKG])
            if not system_has_pygame():
                say(f"ERROR: {PYGAME_PKG} could not be installed.")
                say("Install it manually:  python3 -m pip install pygame-ce")
                sys.exit(1)
            return py

        say("Installing pygame (this happens only once) ...")
        # install the community edition: it ships prebuilt wheels for all
        # supported Pythons on all three platforms, while plain 'pygame'
        # would force a source build on very new Pythons.
        r = subprocess.call([py, "-m", "pip", "install", PYGAME_PKG])
        if r != 0:
            say(f"pip install {PYGAME_PKG} failed — trying plain pygame.")
            subprocess.call([py, "-m", "pip", "install", "pygame"])
        if not venv_has_pygame(py):
            say("ERROR: pygame could not be installed into the venv.")
            say("On Ubuntu/Debian you may also need:")
            say("  sudo apt-get install python3-venv python3-pip")
            say("Install manually:  " + py + " -m pip install pygame-ce")
            sys.exit(1)
        say("pygame installed. Ready to play!")
        return py

    # venv exists but pygame missing (e.g. half-finished first run): top it up
    say("Installing pygame ...")
    subprocess.call([py, "-m", "pip", "install", PYGAME_PKG])
    if not venv_has_pygame(py):
        say("ERROR: pygame could not be installed into the venv.")
        sys.exit(1)
    return py


def main() -> None:
    if not python_ok(sys.version_info):
        say(f"Python {'.'.join(map(str, MIN_PY))}+ is required "
            f"(found {'.'.join(map(str, sys.version_info[:3]))}).")
        sys.exit(1)

    if not os.path.exists(MAIN):
        say(f"ERROR: cannot find main.py next to this script ({REPO_ROOT}).")
        sys.exit(1)

    py = ensure_venv()

    say("Launching the game ...")
    # run with the repo root as cwd so any relative assets resolve correctly
    os.chdir(REPO_ROOT)
    # forward any parameters (e.g. --level 3) straight through to the game
    sys.exit(subprocess.call([py, MAIN] + sys.argv[1:]))


if __name__ == "__main__":
    main()