#!/bin/bash
# Nainstaluje soubory FotoTisku do DESTDIR (používají ho DEB, RPM, Arch i install.sh)
set -e
SRC="$(cd "$(dirname "$0")/.." && pwd)"
D="${1:-}"
install -d "$D/usr/share/fototisk" "$D/usr/bin"
cp -r "$SRC/fototisk_app" "$D/usr/share/fototisk/"
find "$D/usr/share/fototisk" -name "__pycache__" -type d -prune -exec rm -rf {} +
install -m 0755 "$SRC/fototisk.py" "$D/usr/share/fototisk/fototisk.py"
install -m 0755 "$SRC/data/fototisk.sh" "$D/usr/bin/fototisk"
install -Dm 0644 "$SRC/data/fototisk.desktop" "$D/usr/share/applications/fototisk.desktop"
install -Dm 0644 "$SRC/data/fototisk.svg" "$D/usr/share/icons/hicolor/scalable/apps/fototisk.svg"
install -Dm 0644 "$SRC/data/fototisk.svg" "$D/usr/share/pixmaps/fototisk.svg"
# kontextové menu: Dolphin (KDE 6 i 5), Nemo; Nautilus má jen uživatelské skripty → šablona
install -Dm 0755 "$SRC/data/fototisk-dolphin.desktop" "$D/usr/share/kio/servicemenus/fototisk.desktop"
install -Dm 0755 "$SRC/data/fototisk-dolphin.desktop" "$D/usr/share/kservices5/ServiceMenus/fototisk.desktop"
install -Dm 0644 "$SRC/data/fototisk.nemo_action" "$D/usr/share/nemo/actions/fototisk.nemo_action"
install -Dm 0755 "$SRC/data/nautilus-Vytisknout fotky" "$D/usr/share/fototisk/nautilus-Vytisknout fotky"
