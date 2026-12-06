#!/bin/bash
# Sestaví DEB balíček (Ubuntu / Kubuntu / KDE Neon / Debian) – výsledek ve složce dist/
set -e
cd "$(dirname "$(readlink -f "$0")")"
VER=$(grep -oP '^VERSION = "\K[^"]+' fototisk.py)
R="$PWD/build/deb/fototisk_${VER}_all"
rm -rf "$R"; mkdir -p "$R/DEBIAN" dist
bash install.sh --destdir "$R"
cat > "$R/DEBIAN/control" <<CTRL
Package: fototisk
Version: $VER
Section: graphics
Priority: optional
Architecture: all
Depends: python3, python3-pyqt6
Maintainer: Marek Chromý <marekchromy@seznam.cz>
Description: Tisk fotografií (9x13, 10x15, kontaktní list…) na tiskárnu i do PDF
 Položka „Vytisknout fotky…“ v kontextovém menu Dolphinu, Nautilu a Nema.
CTRL
cat > "$R/DEBIAN/postinst" <<'PI'
#!/bin/sh
update-desktop-database -q /usr/share/applications 2>/dev/null || true
gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true
exit 0
PI
chmod 755 "$R/DEBIAN/postinst"
dpkg-deb --root-owner-group --build "$R" "dist/fototisk_${VER}_all.deb"
echo "✔ DEB: dist/fototisk_${VER}_all.deb"
echo "  Instalace: sudo apt install ./dist/fototisk_${VER}_all.deb"
