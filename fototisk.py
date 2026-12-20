#!/usr/bin/env python3
"""FotoTisk – tisk fotografií (9×13, 10×15, kontaktní list…) na tiskárnu i do PDF.

  fototisk [SOUBORY nebo SLOŽKY …]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    if "--version" in sys.argv:
        from fototisk_app.config import VERSION
        print(VERSION)
        sys.exit(0)
    from fototisk_app.ui import main
    sys.exit(main())
