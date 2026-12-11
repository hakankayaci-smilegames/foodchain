#!/bin/bash
# One-time Raspberry Pi setup for a cloned FoodChain repository.
#   bash pi/install.sh            dependencies + desktop shortcut + autostart at login
#   bash pi/install.sh --no-autostart
#   bash pi/install.sh --remove   remove shortcut and autostart (repository stays)
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)"
DESKTOP="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
AUTOSTART="$HOME/.config/autostart/foodchain-kiosk.desktop"
SHORTCUT="$DESKTOP/FoodChain.desktop"

if [ "$1" = "--remove" ]; then
    rm -f "$AUTOSTART" "$SHORTCUT"
    echo "Kısayol ve otomatik başlatma kaldırıldı."
    exit 0
fi

echo "1/4 Paketler kuruluyor (sudo şifresi istenebilir)..."
sudo apt update
sudo apt install -y python3-opencv python3-networkx python3-fastapi python3-pydantic python3-qrcode \
    python3-pyzbar python3-pyqt6 python3-httpx python3-pytest fonts-inter espeak-ng
# Arduino Nano (LED/buzzer/button) is a USB serial device: the user needs the dialout group (active after re-login)
sudo usermod -aG dialout "$USER"

echo "2/4 Betikler çalıştırılabilir yapılıyor..."
chmod +x "$DIR/pi/kiosk.sh" "$DIR/pi/stop.sh"

echo "3/4 Masaüstü kısayolu: $SHORTCUT"
mkdir -p "$DESKTOP"
cat > "$SHORTCUT" <<DESK
[Desktop Entry]
Type=Application
Name=FoodChain Kiosk
Comment=Gıda Atlası kioskunu tam ekran başlatır
Exec=$DIR/pi/kiosk.sh
Icon=applications-science
Terminal=false
Categories=Utility;
DESK
chmod +x "$SHORTCUT"
gio set "$SHORTCUT" metadata::trusted true 2>/dev/null || true
CONF="$HOME/.config/libfm/libfm.conf"
if [ -f "$CONF" ]; then   # double-click runs the shortcut without the "execute?" question
    grep -q '^quick_exec' "$CONF" && sed -i 's/^quick_exec=.*/quick_exec=1/' "$CONF" || sed -i 's/^\[config\]/[config]\nquick_exec=1/' "$CONF"
fi

if [ "$1" = "--no-autostart" ]; then
    rm -f "$AUTOSTART"
    echo "4/4 Otomatik başlatma kapalı bırakıldı."
else
    echo "4/4 Açılışta otomatik başlatma: $AUTOSTART"
    mkdir -p "$(dirname "$AUTOSTART")"
    cat > "$AUTOSTART" <<AUTO
[Desktop Entry]
Type=Application
Name=FoodChain Kiosk
Exec=$DIR/pi/kiosk.sh --loop
X-GNOME-Autostart-enabled=true
AUTO
fi

echo
echo "Kontrol: kararlar ve veri"
cd "$DIR"
PYTHONPATH=src FOODCHAIN_DATASET=data/shelf.json python3 -c "
from foodchain.rag import cache
c = cache.load(); ok = sum(1 for k in c['entries'] if cache.lookup(*k.split('|'), c))
print(f'{ok} / {len(c[\"entries\"])} GraphRAG kararı güncel')"
echo
echo "Kurulum bitti. Başlat: masaüstündeki 'FoodChain Kiosk' ya da: $DIR/pi/kiosk.sh"
echo "Kapat: $DIR/pi/stop.sh   Kayıt: ~/.cache/foodchain-kiosk.log"
