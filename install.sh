#!/bin/bash
# FotoTisk – instalace do systému (Fedora, Ubuntu/Kubuntu/Neon, Manjaro/Arch, openSUSE)
#   ./install.sh                 – nainstaluje závislosti + aplikaci (sudo)
#   ./install.sh --destdir DIR   – jen nakopíruje soubory do DIR (pro stavbu balíčků)
set -e
cd "$(dirname "$(readlink -f "$0")")"

DESTDIR=""
NODEPS=0
while [ $# -gt 0 ]; do
  case "$1" in
    --destdir) DESTDIR="$2"; NODEPS=1; shift 2 ;;
    --nodeps) NODEPS=1; shift ;;
    *) shift ;;
  esac
done

SUDO=""
if [ -z "$DESTDIR" ] && [ "$(id -u)" -ne 0 ]; then SUDO="sudo"; fi

if [ $NODEPS -eq 0 ]; then
  echo "==> Instaluji závislosti (PyQt6)…"
  if command -v dnf >/dev/null; then $SUDO dnf install -y python3-pyqt6
  elif command -v apt-get >/dev/null; then $SUDO apt-get install -y python3-pyqt6
  elif command -v pacman >/dev/null; then $SUDO pacman -S --needed --noconfirm python-pyqt6
  elif command -v zypper >/dev/null; then $SUDO zypper install -y python3-PyQt6
  else echo "!! Neznámý správce balíčků – nainstalujte PyQt6 ručně (pip install PyQt6)"; fi
fi

D="$DESTDIR"
echo "==> Kopíruji soubory…"
$SUDO install -Dm755 fototisk.py              "$D/usr/share/fototisk/fototisk.py"
$SUDO install -Dm644 fototisk.svg             "$D/usr/share/fototisk/fototisk.svg"
$SUDO install -Dm755 fototisk-launcher.sh     "$D/usr/bin/fototisk"
$SUDO install -Dm644 fototisk.desktop         "$D/usr/share/applications/fototisk.desktop"
$SUDO install -Dm644 fototisk.svg             "$D/usr/share/icons/hicolor/scalable/apps/fototisk.svg"
# KDE Dolphin – Plasma 6 (KF6) i Plasma 5 (KF5); servisní menu musí být spustitelné
$SUDO install -Dm755 fototisk-servicemenu.desktop "$D/usr/share/kio/servicemenus/fototisk.desktop"
$SUDO install -Dm755 fototisk-servicemenu.desktop "$D/usr/share/kservices5/ServiceMenus/fototisk.desktop"
# Nemo (Cinnamon)
$SUDO install -Dm644 fototisk.nemo_action     "$D/usr/share/nemo/actions/fototisk.nemo_action"
# Nautilus / Caja – šablona skriptu (do profilu uživatele se kopíruje níže)
$SUDO install -Dm755 "nautilus-Vytisknout fotky" "$D/usr/share/fototisk/nautilus-Vytisknout fotky"

if [ -z "$DESTDIR" ]; then
  # Nautilus/Caja skript pro aktuálního uživatele
  U="${SUDO_USER:-$USER}"
  H="$(getent passwd "$U" | cut -d: -f6)"
  for dir in "$H/.local/share/nautilus/scripts" "$H/.config/caja/scripts"; do
    parent="$(dirname "$dir")"
    if [ -d "$parent" ]; then
      mkdir -p "$dir"
      cp "nautilus-Vytisknout fotky" "$dir/Vytisknout fotky"
      chmod +x "$dir/Vytisknout fotky"
      [ "$(id -u)" -eq 0 ] && chown -R "$U": "$dir" 2>/dev/null || true
    fi
  done
  $SUDO update-desktop-database -q /usr/share/applications 2>/dev/null || true
  $SUDO gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true
  command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true
  command -v kbuildsycoca5 >/dev/null && kbuildsycoca5 >/dev/null 2>&1 || true
  echo
  echo "✔ Hotovo. Pravé tlačítko na fotky (nebo složku) → „Vytisknout fotky…“"
  echo "  (v Dolphinu případně restartujte Dolphin, v Nautilu: Skripty → Vytisknout fotky)"
fi
