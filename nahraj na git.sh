#!/bin/bash
# Nahraje projekt na GitHub (krovak1/fototisk) a volitelně vytvoří release s balíčky z dist/
set -e
cd "$(dirname "$(readlink -f "$0")")"
REPO="krovak1/fototisk"
VER=$(grep -oP '^VERSION = "\K[^"]+' fototisk.py)
cat > .gitignore <<GI
build/
dist/
__pycache__/
*.pyc
GI
[ -d .git ] || { git init -q; git branch -M main; }
if ! git remote | grep -q origin; then
  if command -v gh >/dev/null; then
    gh repo view "$REPO" >/dev/null 2>&1 || gh repo create "$REPO" --public -d "FotoTisk – tisk fotografií pro Linux"
  fi
  git remote add origin "https://github.com/$REPO.git"
fi
git add -A
read -rp "Popis změn [Verze $VER]: " MSG
git commit -qm "${MSG:-Verze $VER}" || echo "(nic nového k commitu)"
git push -u origin main
if command -v gh >/dev/null && ls dist/* >/dev/null 2>&1; then
  read -rp "Vytvořit release v$VER s balíčky z dist/? [a/N] " A
  if [[ "$A" =~ ^[aAyY]$ ]]; then
    gh release create "v$VER" dist/* -R "$REPO" -t "FotoTisk $VER" -n "FotoTisk $VER" || \
    gh release upload "v$VER" dist/* -R "$REPO" --clobber
  fi
fi
echo "✔ Hotovo: https://github.com/$REPO"
