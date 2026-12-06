#!/bin/bash
# Spuštění bez instalace (z této složky)
cd "$(dirname "$(readlink -f "$0")")"
python3 -c "import PyQt6" 2>/dev/null || { echo "Chybí PyQt6 – spusťte ./install.sh nebo: pip install PyQt6"; exit 1; }
exec python3 fototisk.py "$@"
