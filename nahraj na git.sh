#!/bin/bash
# VŠE V JEDNOM: zdrojáky → GitHub, release vX.Y.Z se VŠEMI balíčky (Setup.exe NSIS, RPM, DEB,
# Arch .pkg.tar.zst, zip pro Windows) a balíček do AUR.
# Hotové balíčky jsou už v dist/ – skript je jen nahraje. Volba --build je sestaví znovu.
set -e
cd "$(dirname "$(readlink -f "$0")")"
REPO="krovak1/fototisk"
VER=$(grep -oP '^VERSION = "\K[^"]+' fototisk.py)
TAG="v$VER"
echo "== FotoTisk $VER → github.com/$REPO =="

# ---------- gh CLI + přihlášení
if ! command -v gh >/dev/null; then
  if command -v dnf >/dev/null; then sudo dnf install -y gh
  elif command -v apt-get >/dev/null; then sudo apt-get install -y gh
  elif command -v pacman >/dev/null; then sudo pacman -S --needed --noconfirm github-cli
  else echo "Nainstalujte gh: https://cli.github.com"; exit 1; fi
fi
gh auth status >/dev/null 2>&1 || gh auth login -w -p https -s workflow
gh auth status 2>&1 | grep -q workflow || gh auth refresh -h github.com -s workflow
gh auth setup-git >/dev/null 2>&1 || true

# ---------- (volitelně) znovu sestavit balíčky
if [ "$1" = "--build" ] || ! ls dist/*.rpm >/dev/null 2>&1; then
  echo "==> Sestavuji balíčky…"
  mkdir -p dist
  command -v rpmbuild >/dev/null && bash build-rpm.sh || echo "!! RPM přeskočeno (sudo dnf install rpm-build)"
  command -v dpkg-deb >/dev/null && bash build-deb.sh || echo "!! DEB přeskočeno (sudo dnf install dpkg)"
  command -v makensis >/dev/null && makensis -V2 -DVERSION=$VER installer-python.nsi || echo "!! Setup.exe přeskočen (sudo dnf install mingw32-nsis)"
  if command -v makepkg >/dev/null; then
    (cd aur && PKGEXT=.pkg.tar.zst makepkg -f -d --noconfirm && mv -f *.pkg.tar.zst ../dist/ && rm -rf src pkg *.tar.gz) \
      || echo "!! Arch balíček přeskočen"
  fi
fi

# ---------- zdrojáky
echo "==> Nahrávám zdrojové kódy…"
gh repo view "$REPO" >/dev/null 2>&1 || gh repo create "$REPO" --public -d "FotoTisk – tisk fotografií pro Linux a Windows"
[ -d .git ] || { git init -q; git branch -M main; }
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$REPO.git"
git fetch -q origin main 2>/dev/null && git reset -q --soft origin/main || true
git add -A
git -c user.name="Marek Chromý" -c user.email="marekchromy@seznam.cz" commit -qm "FotoTisk $VER" || echo "   (bez změn)"
git push -u origin main

# ---------- release
echo "==> Release $TAG…"
FILES=$(ls dist/* | grep -v '/FotoTisk.exe$')
if gh release view "$TAG" -R "$REPO" >/dev/null 2>&1; then
  # smazat staré/zastaralé soubory, které už v dist/ nejsou
  for a in $(gh release view "$TAG" -R "$REPO" --json assets -q '.assets[].name'); do
    [ -e "dist/$a" ] || gh release delete-asset "$TAG" "$a" -R "$REPO" -y
  done
  gh release edit "$TAG" -R "$REPO" -F RELEASE_NOTES.md
  gh release upload "$TAG" $FILES -R "$REPO" --clobber
else
  gh release create "$TAG" $FILES -R "$REPO" -t "FotoTisk $VER" -F RELEASE_NOTES.md --target main
fi
echo "✔ Release: https://github.com/$REPO/releases/tag/$TAG"

# ---------- AUR
echo "==> AUR…"
if ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new aur@aur.archlinux.org help >/dev/null 2>&1; then
  T=$(mktemp -d)
  git clone -q ssh://aur@aur.archlinux.org/fototisk.git "$T/aur"
  cp aur/PKGBUILD aur/.SRCINFO "$T/aur/"
  (cd "$T/aur" && git add PKGBUILD .SRCINFO && \
    git -c user.name="Marek Chromý" -c user.email="marekchromy@seznam.cz" commit -qm "fototisk $VER" && git push -q origin master) \
    || echo "   (AUR bez změn)"
  rm -rf "$T"
  echo "✔ AUR: https://aur.archlinux.org/packages/fototisk"
else
  echo "!! AUR přeskočeno – nemáš SSH klíč v AUR účtu."
  echo "   1) účet na https://aur.archlinux.org/register  2) do profilu vlož obsah ~/.ssh/id_ed25519.pub"
  echo "   3) spusť tento skript znovu"
fi
