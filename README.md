# FotoTisk – tisk fotografií pro Linux

Obdoba „Tisk obrázků“ z Windows 10/11: označíte fotky → pravé tlačítko → **Vytisknout fotky…**

## Funkce
- Rozvržení: celá stránka, 13×18, 15×21, 20×25, 10×15, 9×13, peněženka 6×9, pasová 3,5×4,5,
  2/4/6/9/12/20 na stránku, kontaktní list (35 s názvy), vlastní velikost v mm
- U pevných velikostí se automaticky spočítá, kolik se jich na papír vejde (vidět v seznamu „×4“)
- Tisk na libovolnou tiskárnu (CUPS) nebo **Uložit jako PDF** (150/300/600 DPI)
- Papír A4, A5, A3, Letter a fotopapíry 10×15, 13×18, 9×13, 15×20, 20×30; na výšku/na šířku
- Oříznutí do rámečku / celá fotka, automatické otáčení, kopie, okraje, mezery,
  popisky, vodítka pro stříhání, „vyplnit stránku jednou fotkou“
- Vzhled: tmavý, světlý (barva mušle) nebo podle systému
- Živý náhled se stránkováním, přetahování fotek, otáčení podle EXIF, pamatuje si nastavení
- Kontextové menu: Dolphin (KDE 5/6), Nautilus, Caja, Nemo; funguje i na složku

## Linux
| Skript | Co dělá |
|---|---|
| `./install.sh` | nainstaluje PyQt6 + aplikaci + kontextové menu |
| `./uninstall.sh` | odinstaluje |
| `./spustit.sh [fotky]` | spuštění bez instalace |
| `./build-rpm.sh` | RPM balíček do `dist/` (Fedora) |
| `./build-deb.sh` | DEB balíček do `dist/` (Kubuntu, Neon) |
| `makepkg -si` | Manjaro/Arch (PKGBUILD); AUR balíček je ve složce `aur/` |

## Windows
| Skript | Co dělá |
|---|---|
| `installer-python.nsi` | NSIS instalátor sestavitelný i na Linuxu (`makensis`), Python doinstaluje sám |
| `build-windows.bat` | sestaví `FotoTisk.exe` (PyInstaller) a instalátor `FotoTisk-X.Y.Z-Setup.exe` (NSIS, `installer.nsi`) |
| `instalovat-windows.bat` | instalace bez exe (Python + PyQt6), kontextové menu + *Odeslat do* |
| `spustit.bat` | spuštění bez instalace |
| `odinstalovat-windows.bat` | odinstaluje verzi z `instalovat-windows.bat` |

Instalátor (Setup.exe) přidá položku **Vytisknout fotky (FotoTisk)** do kontextového menu fotek
i složek, *Odeslat do*, nabídku Start a odinstalaci v Nastavení → Aplikace.

## Nahrání na GitHub + release
`./nahraj na git.sh` nahraje kód, vytvoří/aktualizuje release se všemi balíčky z `dist/`
(Setup.exe, RPM, DEB, Arch, zip) a pošle balíček do AUR. `./nahraj na git.sh --build` je předtím sestaví znovu.

Stačí spustit **jeden** skript – nahraje kód i workflow `.github/workflows/release.yml`.
Od té chvíle GitHub Actions při každém releasu/tagu `vX.Y.Z` sám sestaví RPM, DEB,
Windows `Setup.exe` (NSIS) a `portable.exe` a přidá je do releasu
(ručně: Actions → Release → Run workflow).

- Linux: `./nahraj na git.sh` – sestaví RPM + DEB + zip, nahraje kód a vytvoří release `vX.Y.Z`
- Windows: `nahraj na git.bat` – sestaví Setup.exe + portable.exe, nahraje kód a přidá je do releasu

Ve Windows 11 je položka pod *Zobrazit další možnosti* (Shift+F10) – stejně jako u jiných klasických programů.
Víc označených fotek se vždy otevře v jednom okně.

Zkratky: `Ctrl+P` tisk, `PgUp/PgDown` stránky.
