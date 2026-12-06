#!/bin/bash
# FotoTisk – odinstalace
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
$SUDO rm -rf /usr/share/fototisk
$SUDO rm -f /usr/bin/fototisk /usr/share/applications/fototisk.desktop \
  /usr/share/icons/hicolor/scalable/apps/fototisk.svg \
  /usr/share/kio/servicemenus/fototisk.desktop /usr/share/kservices5/ServiceMenus/fototisk.desktop \
  /usr/share/nemo/actions/fototisk.nemo_action
rm -f "$HOME/.local/share/nautilus/scripts/Vytisknout fotky" "$HOME/.config/caja/scripts/Vytisknout fotky"
$SUDO update-desktop-database -q /usr/share/applications 2>/dev/null || true
echo "✔ FotoTisk odinstalován."
