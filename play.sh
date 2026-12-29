#!/bin/sh
# Monkey Family United: The Moon Banana Quest launcher for macOS and Linux.
# Works from any directory: resolves its own location, then hands off to play.py.
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$DIR" || exit 1

if command -v python3 >/dev/null 2>&1; then
    exec python3 "$DIR/play.py" "$@"
fi
if command -v python >/dev/null 2>&1; then
    exec python "$DIR/play.py" "$@"
fi

echo "[MonkeyGame] Python 3 not found."
if command -v brew >/dev/null 2>&1; then
    echo "Install it with:  brew install python3"
elif command -v apt-get >/dev/null 2>&1; then
    echo "Install it with:  sudo apt-get install python3 python3-venv"
elif command -v dnf >/dev/null 2>&1; then
    echo "Install it with:  sudo dnf install python3"
else
    echo "Install Python 3 from https://www.python.org/downloads/"
fi
exit 1