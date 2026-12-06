# Manjaro / Arch:  makepkg -si
pkgname=fototisk
pkgver=1.2.0
pkgrel=1
pkgdesc="Tisk fotografií (9x13, 10x15, kontaktní list…) na tiskárnu i do PDF"
arch=('any')
license=('MIT')
depends=('python' 'python-pyqt6')
source=()
package() {
  cd "$startdir"
  bash install.sh --destdir "$pkgdir"
}
