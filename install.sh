#!/bin/bash
# Instalace FotoTisku do systému bez balíčku (sudo ./install.sh)
set -e
cd "$(dirname "$(readlink -f "$0")")"
[ "$(id -u)" -eq 0 ] || exec sudo bash "$0" "$@"
if ! python3 -c "import PyQt6.QtSvg" 2>/dev/null; then
  if command -v dnf >/dev/null; then dnf install -y python3-pyqt6 qt6-qtsvg
  elif command -v apt-get >/dev/null; then apt-get install -y python3-pyqt6 python3-pyqt6.qtsvg
  elif command -v pacman >/dev/null; then pacman -S --needed --noconfirm python-pyqt6 qt6-svg
  elif command -v zypper >/dev/null; then zypper install -y python3-PyQt6
  fi
fi
bash packaging/install-files.sh ""
U="${SUDO_USER:-}"
if [ -n "$U" ]; then
  H="$(getent passwd "$U" | cut -d: -f6)"
  if [ -d "$H/.local/share/nautilus" ]; then
    install -Dm755 -o "$U" "data/nautilus-Vytisknout fotky" "$H/.local/share/nautilus/scripts/Vytisknout fotky"
  fi
fi
gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true
update-desktop-database -q 2>/dev/null || true
echo "✔ FotoTisk nainstalován. Spusťte: fototisk  (nebo pravé tlačítko na fotky → Vytisknout fotky…)"
