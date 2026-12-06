#!/bin/bash
# Vše v jednom: sestaví balíčky (RPM, DEB, zip pro Windows), nahraje zdrojáky na GitHub
# a vytvoří / aktualizuje release vX.Y.Z se všemi soubory ze složky dist/.
# (Windows .exe a Setup.exe přidáš spuštěním "nahraj na git.bat" na Windows.)
set -e
cd "$(dirname "$(readlink -f "$0")")"
REPO="krovak1/fototisk"
VER=$(grep -oP '^VERSION = "\K[^"]+' fototisk.py)
TAG="v$VER"
echo "== FotoTisk $VER → github.com/$REPO =="

# --- gh CLI + přihlášení
if ! command -v gh >/dev/null; then
  if command -v dnf >/dev/null; then sudo dnf install -y gh
  elif command -v apt-get >/dev/null; then sudo apt-get install -y gh
  elif command -v pacman >/dev/null; then sudo pacman -S --needed --noconfirm github-cli
  else echo "Nainstalujte gh: https://cli.github.com"; exit 1; fi
fi
gh auth status >/dev/null 2>&1 || gh auth login -w -p https
gh auth status 2>&1 | grep -q "workflow" || gh auth refresh -h github.com -s workflow   # kvůli .github/workflows
gh auth setup-git >/dev/null 2>&1 || true

# --- balíčky
echo "==> Sestavuji balíčky…"
mkdir -p dist
rm -f dist/*.rpm dist/*.deb dist/*-windows-python.zip
command -v rpmbuild >/dev/null || { command -v dnf >/dev/null && sudo dnf install -y rpm-build; } || true
command -v rpmbuild >/dev/null && bash build-rpm.sh || echo "!! rpmbuild chybí – RPM přeskočeno"
command -v dpkg-deb >/dev/null && bash build-deb.sh || echo "!! dpkg-deb chybí – DEB přeskočeno (Fedora: sudo dnf install dpkg)"
T=$(mktemp -d); W="$T/FotoTisk-$VER-windows-python"; mkdir -p "$W"
cp fototisk.py fototisk.svg fototisk.ico README.md spustit.bat instalovat-windows.bat odinstalovat-windows.bat "$W/"
(cd "$T" && zip -qr - "FotoTisk-$VER-windows-python") > "dist/FotoTisk-$VER-windows-python.zip"; rm -rf "$T"

# --- zdrojáky
echo "==> Nahrávám zdrojové kódy…"
gh repo view "$REPO" >/dev/null 2>&1 || gh repo create "$REPO" --public -d "FotoTisk – tisk fotografií pro Linux a Windows"
[ -d .git ] || { git init -q; git branch -M main; }
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$REPO.git"
if git fetch -q origin main 2>/dev/null; then
  git reset -q --soft origin/main 2>/dev/null || true
fi
git add -A
git -c user.name="${GIT_AUTHOR_NAME:-Marek Chromý}" -c user.email="${GIT_AUTHOR_EMAIL:-marekchromy@seznam.cz}" \
  commit -qm "FotoTisk $VER" || echo "   (žádné změny v kódu)"
git push -u origin main

# --- release
echo "==> Release $TAG…"
FILES=$(ls dist/* | grep -v '/FotoTisk.exe$')
if gh release view "$TAG" -R "$REPO" >/dev/null 2>&1; then
  gh release upload "$TAG" $FILES -R "$REPO" --clobber
else
  gh release create "$TAG" $FILES -R "$REPO" -t "FotoTisk $VER" -F RELEASE_NOTES.md --target main
fi
echo "✔ Hotovo: https://github.com/$REPO/releases/tag/$TAG"
