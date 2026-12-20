# FotoTisk – tisk fotografií pro Linux a Windows

Obdoba „Tisk obrázků“ z Windows 10/11: označíte fotky → pravé tlačítko → **Vytisknout fotky…**
Vzhled jako Strážce a Čistič – motivy **Tmavý**, **Světlý** a **Mušle**.

## Funkce
- Rozvržení: celá stránka, 13×18, 15×21, 20×25, 10×15, 9×13, peněženka 6×9, pasová 3,5×4,5,
  2/4/6/9/12/20 na stránku, kontaktní list (35 s názvy), vlastní velikost v mm
- U pevných velikostí se automaticky spočítá, kolik se jich vejde na papír (×4, ×9…)
- Tisk na libovolnou tiskárnu nebo **Uložit jako PDF** (150/300/600 DPI)
- Papír A4, A5, A3, Letter a fotopapíry 10×15, 13×18, 9×13, 15×20, 20×30; na výšku/na šířku
- Oříznutí do rámečku, automatické otáčení (i podle EXIF), kopie, okraje, mezery, popisky,
  vodítka pro stříhání, „vyplnit stránku jednou fotkou“
- Živý náhled se stránkováním, přetahování fotek, více označených fotek = jedno okno
- Kontextové menu: Dolphin (KDE 5/6), Nautilus, Caja, Nemo, Windows 10/11 (+ Odeslat do)

## Instalace
| Systém | Soubor z [vydání](https://github.com/krovak1/fototisk/releases) |
|---|---|
| Windows 10/11 | `FotoTisk-X.Y.Z-setup.exe` – vše v jednom, **Python ani nic dalšího není potřeba** |
| Windows bez instalace | `FotoTisk-X.Y.Z-portable.zip` – rozbalit a spustit `FotoTisk.exe` |
| Fedora / openSUSE | `sudo dnf install ./fototisk-X.Y.Z-1.noarch.rpm` |
| Ubuntu / Kubuntu / KDE Neon / Debian | `sudo apt install ./fototisk_X.Y.Z_all.deb` |
| Manjaro / Arch | `sudo pacman -U fototisk-X.Y.Z-1-any.pkg.tar.zst` nebo z AUR: `yay -S fototisk` |

Ve Windows 11 je položka v kontextovém menu pod *Zobrazit další možnosti* (Shift+F10).
U přenosné verze ji zapnete v **Nastavení → Integrace do systému**.

## Skripty
| Skript | Co dělá |
|---|---|
| `./build.sh` | sestaví tar.gz, DEB, RPM a Arch balíček do `dist/` |
| `build.bat` | (Windows) sestaví `FotoTisk.exe` se vším (PyInstaller) → `setup.exe` (NSIS) + `portable.zip` |
| `sudo ./install.sh` / `sudo ./uninstall.sh` | instalace / odinstalace bez balíčku |
| `./spustit.sh`, `spustit.bat` | spuštění ze zdrojáků |
| `./nahraj na git.sh` | nahraje kód na GitHub, vytvoří vydání se všemi balíčky z `dist/` a pošle balíček do AUR |
| `nahraj na git.bat` | totéž na Windows (sestaví a přidá setup.exe + portable.zip) |

Po nahrání do `main` sestaví GitHub Actions (`.github/workflows/release.yml`) všechny balíčky
znovu a vydání `vX.Y.Z` aktualizují. Novou verzi vydáte změnou `VERSION` v `fototisk_app/config.py`.

## Struktura
```
fototisk.py              spouštěč
fototisk_app/            aplikace (ui, layout, theme, integration, winutil, config)
data/                    ikona, .desktop, kontextové menu (Dolphin, Nemo, Nautilus)
packaging/               RPM spec, PKGBUILD, debian/, install-files.sh, windows/ (PyInstaller + NSIS)
aur/                     šablony PKGBUILD a .SRCINFO pro AUR
```

Zkratky: `Ctrl+P` tisk, `Ctrl+O` přidat fotky, `PgUp/PgDown` stránky, `Ctrl+1..3` stránky aplikace.

© 2026 Marek Chromý · licence MIT
