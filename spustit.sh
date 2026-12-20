#!/bin/bash
# Spuštění bez instalace
cd "$(dirname "$(readlink -f "$0")")"
python3 -c "import PyQt6.QtSvg" 2>/dev/null || { echo "Chybí PyQt6 – spusťte sudo ./install.sh"; exit 1; }
exec python3 fototisk.py "$@"
