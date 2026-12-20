#!/bin/bash
# Sestaví balíčky FotoTisku: tar.gz + DEB (+ RPM a Arch/Manjaro, pokud jsou k dispozici nástroje)
set -e
cd "$(dirname "$0")"
VER=$(python3 -c "import re;print(re.search(r'VERSION = \"([^\"]+)\"', open('fototisk_app/config.py').read()).group(1))")
DIST="$PWD/dist"; mkdir -p "$DIST"
rm -f "${DIST:?}"/*.tar.gz "${DIST:?}"/*.deb "${DIST:?}"/*.rpm "${DIST:?}"/*.pkg.tar.zst
echo "== FotoTisk $VER =="

TMP=$(mktemp -d)
mkdir "$TMP/fototisk-$VER"
cp -r fototisk.py fototisk_app data packaging README.md LICENSE install.sh uninstall.sh "$TMP/fototisk-$VER/"
find "$TMP" -name "__pycache__" -type d -prune -exec rm -rf {} +
tar -C "$TMP" -czf "$DIST/fototisk-$VER.tar.gz" "fototisk-$VER"
echo "✔ $DIST/fototisk-$VER.tar.gz"

# DEB (Ubuntu, Kubuntu, KDE Neon, Debian)
if command -v dpkg-deb >/dev/null; then
  R="$TMP/deb"; mkdir -p "$R/DEBIAN"
  bash packaging/install-files.sh "$R"
  sed "s/@VERSION@/$VER/" packaging/debian/control.in > "$R/DEBIAN/control"
  install -m 0755 packaging/debian/postinst "$R/DEBIAN/"
  dpkg-deb --root-owner-group --build "$R" "$DIST/fototisk_${VER}_all.deb" >/dev/null
  echo "✔ $DIST/fototisk_${VER}_all.deb"
fi

# RPM (Fedora, openSUSE…)
if command -v rpmbuild >/dev/null; then
  RB="$TMP/rpmbuild"; mkdir -p "$RB"/{SOURCES,SPECS,BUILD,RPMS,SRPMS}
  cp "$DIST/fototisk-$VER.tar.gz" "$RB/SOURCES/"
  sed "s/^Version:.*/Version:        $VER/" packaging/fototisk.spec > "$RB/SPECS/fototisk.spec"
  rpmbuild --define "_topdir $RB" -bb "$RB/SPECS/fototisk.spec" >/dev/null
  cp "$RB"/RPMS/noarch/*.rpm "$DIST/"
  echo "✔ RPM: $(ls "$DIST"/*.rpm)"
fi

# Arch / Manjaro (makepkg nesmí běžet jako root)
if command -v makepkg >/dev/null; then
  A="$TMP/arch"; mkdir -p "$A"
  sed "s/^pkgver=.*/pkgver=$VER/" packaging/PKGBUILD > "$A/PKGBUILD"
  cp "$DIST/fototisk-$VER.tar.gz" "$A/"
  if [ "$(id -u)" -ne 0 ]; then
    (cd "$A" && PKGEXT=.pkg.tar.zst makepkg -f --nodeps >/dev/null)
  elif id builder >/dev/null 2>&1; then
    chmod 755 "$TMP"; chown -R builder "$A"
    su builder -c "cd '$A' && PKGEXT=.pkg.tar.zst makepkg -f --nodeps >/dev/null"
  fi
  if ls "$A"/*.pkg.tar.zst >/dev/null 2>&1; then
    cp "$A"/*.pkg.tar.zst "$DIST/"
    echo "✔ Arch/Manjaro: $(ls "$DIST"/*.pkg.tar.zst)"
  fi
fi
rm -rf "${TMP:?}"
echo "Hotovo → $DIST"
