#!/bin/bash
# Odinstalace FotoTisku nainstalovaného přes install.sh
[ "$(id -u)" -eq 0 ] || exec sudo bash "$0" "$@"
rm -rf /usr/share/fototisk
rm -f /usr/bin/fototisk /usr/share/applications/fototisk.desktop /usr/share/icons/hicolor/scalable/apps/fototisk.svg \
  /usr/share/pixmaps/fototisk.svg /usr/share/kio/servicemenus/fototisk.desktop \
  /usr/share/kservices5/ServiceMenus/fototisk.desktop /usr/share/nemo/actions/fototisk.nemo_action
U="${SUDO_USER:-}"
if [ -n "$U" ]; then
  H="$(getent passwd "$U" | cut -d: -f6)"
  [ -n "$H" ] && rm -f "$H/.local/share/nautilus/scripts/Vytisknout fotky"
fi
update-desktop-database -q 2>/dev/null || true
echo "✔ FotoTisk odinstalován."
