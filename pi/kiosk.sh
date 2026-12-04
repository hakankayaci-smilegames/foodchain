#!/bin/bash
# FoodChain kiosk launcher for the Raspberry Pi (runs from the cloned repository, wherever it is).
#   pi/kiosk.sh          start (or restart) the kiosk; used by the desktop shortcut
#   pi/kiosk.sh --loop   start and restart after a crash; used by autostart at login
DIR="$(cd "$(dirname "$0")/.." && pwd)"
STOP="$HOME/.cache/foodchain-kiosk.stop"
LOG="$HOME/.cache/foodchain-kiosk.log"
mkdir -p "$HOME/.cache"
rm -f "$STOP"

if [ "$1" != "--loop" ] && pgrep -f "[k]iosk.sh --loop" >/dev/null; then
    # the autostart loop is running: closing the app makes the loop open a fresh one
    pkill -f "[p]ython3 -m foodchain.ui"
    exit 0
fi
pkill -f "[p]ython3 -m foodchain.ui"
sleep 1

cd "$DIR" || exit 1
export PYTHONPATH="$DIR/src" FOODCHAIN_DATASET="$DIR/data/shelf.json" QT_QPA_PLATFORM=xcb

if [ "$1" = "--loop" ]; then
    sleep 5   # let the desktop finish starting
    while [ ! -f "$STOP" ]; do
        echo "--- $(date '+%F %T') kiosk açılıyor" >>"$LOG"
        python3 -m foodchain.ui >>"$LOG" 2>&1
        [ -f "$STOP" ] && break
        sleep 3
    done
else
    echo "--- $(date '+%F %T') kiosk açılıyor (kısayol)" >>"$LOG"
    exec python3 -m foodchain.ui >>"$LOG" 2>&1
fi
