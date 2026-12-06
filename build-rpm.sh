#!/bin/bash
# Sestaví RPM balíček (Fedora / openSUSE) – výsledek ve složce dist/
set -e
cd "$(dirname "$(readlink -f "$0")")"
VER=$(grep -oP '^VERSION = "\K[^"]+' fototisk.py)
command -v rpmbuild >/dev/null || sudo dnf install -y rpm-build
TOP="$PWD/build/rpm"; rm -rf "$TOP"; mkdir -p "$TOP"/{BUILD,RPMS,SOURCES,SPECS,SRPMS} dist
tar czf "$TOP/SOURCES/fototisk-$VER.tar.gz" --transform "s,^,fototisk-$VER/," \
  fototisk.py fototisk.svg fototisk.desktop fototisk-servicemenu.desktop fototisk.nemo_action \
  fototisk-launcher.sh "nautilus-Vytisknout fotky" install.sh
cat > "$TOP/SPECS/fototisk.spec" <<SPEC
Name:           fototisk
Version:        $VER
Release:        1%{?dist}
Summary:        Tisk fotografií v rozvržení 9x13, 10x15, kontaktní list… na tiskárnu i do PDF
License:        MIT
BuildArch:      noarch
Source0:        fototisk-$VER.tar.gz
Requires:       python3-pyqt6

%description
FotoTisk – tisk fotek ve stylu „Tisk obrázků“ z Windows. Položka
„Vytisknout fotky…“ v kontextovém menu Dolphinu, Nautilu a Nema.

%prep
%setup -q

%install
bash install.sh --destdir %{buildroot}

%files
/usr/bin/fototisk
/usr/share/fototisk
/usr/share/applications/fototisk.desktop
/usr/share/icons/hicolor/scalable/apps/fototisk.svg
/usr/share/kio/servicemenus/fototisk.desktop
/usr/share/kservices5/ServiceMenus/fototisk.desktop
/usr/share/nemo/actions/fototisk.nemo_action
SPEC
rpmbuild --define "_topdir $TOP" -bb "$TOP/SPECS/fototisk.spec"
cp "$TOP"/RPMS/noarch/*.rpm dist/
echo "✔ RPM: $(ls dist/*.rpm)"
echo "  Instalace: sudo dnf install ./dist/fototisk-*.rpm"
