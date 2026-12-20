Name:           fototisk
Version:        1.3.0
Release:        1%{?dist}
Summary:        FotoTisk – tisk fotografií na tiskárnu i do PDF
License:        MIT
URL:            https://github.com/krovak1/fototisk
Source0:        fototisk-%{version}.tar.gz
BuildArch:      noarch
Requires:       python3 python3-pyqt6 qt6-qtsvg

%description
Tisk fotografií ve stylu „Tisk obrázků“ z Windows: rozvržení 9×13, 10×15, 13×18,
celá stránka, kontaktní list, pasové fotky… na tiskárnu nebo do PDF.
Položka „Vytisknout fotky…“ v kontextovém menu Dolphinu, Nautilu a Nema.

%prep
%autosetup

%build

%install
bash packaging/install-files.sh %{buildroot}

%files
%license LICENSE
%{_bindir}/fototisk
%{_datadir}/fototisk
%{_datadir}/applications/fototisk.desktop
%{_datadir}/icons/hicolor/scalable/apps/fototisk.svg
%{_datadir}/pixmaps/fototisk.svg
%{_datadir}/kio/servicemenus/fototisk.desktop
%{_datadir}/kservices5/ServiceMenus/fototisk.desktop
%{_datadir}/nemo/actions/fototisk.nemo_action

%post
gtk-update-icon-cache -q %{_datadir}/icons/hicolor 2>/dev/null || :
update-desktop-database -q 2>/dev/null || :

%changelog
* Sun Dec 20 2026 Marek Chromý <marekchromy@seznam.cz> - 1.3.0-1
- Nový vzhled (jako Strážce a Čistič), motivy Tmavý/Světlý/Mušle
- Windows: samostatné exe se všemi knihovnami + instalátor NSIS
- Nastavení: kontextové menu, výchozí složka PDF

* Sun Dec 06 2026 Marek Chromý <marekchromy@seznam.cz> - 1.2.0-1
- Kontextové menu Windows, jedno okno pro více fotek, světlý motiv
