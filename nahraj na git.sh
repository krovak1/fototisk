#!/bin/bash
# VŠE V JEDNOM: zdrojáky → GitHub (krovak1/fototisk), vydání vX.Y.Z se všemi balíčky z dist/
# (Windows setup.exe + portable.zip, RPM, DEB, Arch .pkg.tar.zst, tar.gz) a balíček do AUR.
# Hotové balíčky jsou v dist/ už ze zipu. Volba --build znovu sestaví linuxové balíčky (build.sh).
# Po nahrání kódu navíc GitHub Actions vše sestaví znovu a vydání aktualizuje.
set -e
cd "$(dirname "$(readlink -f "$0")")"
REPO="krovak1/fototisk"
VER=$(python3 -c "import re;print(re.search(r'VERSION = \"([^\"]+)\"', open('fototisk_app/config.py').read()).group(1))")
TAG="v$VER"
echo "== FotoTisk $VER → github.com/$REPO =="

# ---------- gh CLI + přihlášení (s oprávněním workflow kvůli .github/workflows)
if ! command -v gh >/dev/null; then
  if command -v dnf >/dev/null; then sudo dnf install -y gh
  elif command -v apt-get >/dev/null; then sudo apt-get install -y gh
  elif command -v pacman >/dev/null; then sudo pacman -S --needed --noconfirm github-cli
  else echo "Nainstalujte gh: https://cli.github.com"; exit 1; fi
fi
gh auth status >/dev/null 2>&1 || gh auth login -w -p https -s workflow
gh auth status 2>&1 | grep -q workflow || gh auth refresh -h github.com -s workflow
gh auth setup-git >/dev/null 2>&1 || true

# ---------- balíčky
if [ "$1" = "--build" ] || ! ls dist/*.deb >/dev/null 2>&1; then
  echo "==> Sestavuji linuxové balíčky…"
  command -v rpmbuild >/dev/null || { command -v dnf >/dev/null && sudo dnf install -y rpm-build; } || true
  bash build.sh
fi
FILES=$(ls dist/*.deb dist/*.rpm dist/*.pkg.tar.zst dist/*.tar.gz dist/*-setup.exe dist/*-portable.zip 2>/dev/null || true)
echo "Soubory pro vydání:"; for f in $FILES; do echo "   $(basename "$f")"; done

# ---------- zdrojáky
echo "==> Nahrávám zdrojové kódy…"
gh repo view "$REPO" >/dev/null 2>&1 || gh repo create "$REPO" --public -d "FotoTisk – tisk fotografií pro Linux a Windows"
[ -d .git ] || { git init -q; git branch -M main; }
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$REPO.git"
if git fetch -q origin main 2>/dev/null; then git reset -q --soft origin/main; fi
git add -A
git -c user.name="Marek Chromý" -c user.email="marekchromy@seznam.cz" commit -qm "FotoTisk $VER" || echo "   (bez změn v kódu)"
git push -u origin main

# ---------- vydání
echo "==> Vydání $TAG…"
if gh release view "$TAG" -R "$REPO" >/dev/null 2>&1; then
  for a in $(gh release view "$TAG" -R "$REPO" --json assets -q '.assets[].name'); do
    [ -e "dist/$a" ] || gh release delete-asset "$TAG" "$a" -R "$REPO" -y
  done
  gh release upload "$TAG" $FILES -R "$REPO" --clobber
else
  gh release create "$TAG" $FILES -R "$REPO" -t "FotoTisk $VER" --target main --generate-notes
fi
echo "✔ Vydání: https://github.com/$REPO/releases/tag/$TAG"

# ---------- AUR (zdroj = archiv tagu na GitHubu)
echo "==> AUR…"
T=$(mktemp -d)
curl -fsSL -o "$T/src.tar.gz" "https://github.com/$REPO/archive/refs/tags/$TAG.tar.gz"
SHA=$(sha256sum "$T/src.tar.gz" | cut -d' ' -f1)
sed -e "s/@VER@/$VER/g" -e "s/@SHA@/$SHA/g" aur/PKGBUILD.in > aur/PKGBUILD
sed -e "s/@VER@/$VER/g" -e "s/@SHA@/$SHA/g" aur/SRCINFO.in > aur/.SRCINFO
if ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new aur@aur.archlinux.org help >/dev/null 2>&1; then
  git clone -q ssh://aur@aur.archlinux.org/fototisk.git "$T/aur"
  cp aur/PKGBUILD aur/.SRCINFO "$T/aur/"
  (cd "$T/aur" && git add PKGBUILD .SRCINFO && \
    git -c user.name="Marek Chromý" -c user.email="marekchromy@seznam.cz" commit -qm "fototisk $VER" && git push -q origin master) \
    || echo "   (AUR bez změn)"
  echo "✔ AUR: https://aur.archlinux.org/packages/fototisk"
else
  echo "!! AUR přeskočeno – v AUR účtu chybí SSH klíč:"
  echo "   1) účet: https://aur.archlinux.org/register   2) do profilu vlož obsah ~/.ssh/id_ed25519.pub"
  echo "   3) spusť tento skript znovu (PKGBUILD a .SRCINFO jsou připravené ve složce aur/)"
fi
rm -rf "${T:?}"
echo "Hotovo. GitHub Actions teď vše sestaví ještě jednou: https://github.com/$REPO/actions"
