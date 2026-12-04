#!/bin/bash
# Close the kiosk and keep it closed (the autostart loop stops too). Start again with pi/kiosk.sh.
touch "$HOME/.cache/foodchain-kiosk.stop"
pkill -f "[k]iosk.sh --loop"
pkill -f "[p]ython3 -m foodchain.ui"
echo "Kiosk kapatıldı."
