# Maintainer: OnePlus 6 Denial port contributors
# Unofficial Denial Mobile support for the OnePlus 6 (enchilada, SDM845).
pkgname=denial-enchilada-port
pkgver=2026.12.22
pkgrel=3
pkgdesc="OnePlus 6 (enchilada) support for Denial Mobile: modem/Wi-Fi/BT bring-up, RTC, sensors, audio UCM, camera fixes, Goodix GF5288 fingerprint worker"
arch=(any)
url="https://github.com/OrangeXarot/denial-oneplus6"
license=(GPL-3.0-or-later)
depends=(rmtfs tqftpserv qrtr hexagonrpcd v4l-utils python alsa-ucm-conf wireplumber fingerprint-phonewave libqmi)
optdepends=('plymouth: boot splash helpers (power key toggle, retained splash)'
            'linux-firmware-qcom: generic Qualcomm firmware'
            'firmware-oneplus-sdm845: device firmware (modem, ADSP/CDSP/SLPI, Wi-Fi, BT NVM) from postmarketOS')
backup=(etc/dmail/device.toml)
install=$pkgname.install
source=()

package() {
  cp -a "$startdir/files/." "$pkgdir/"
  chmod 755 "$pkgdir"/usr/lib/enchilada-port/* "$pkgdir"/usr/lib/phonewave-fingerprint/gf5288-*
  chmod 644 "$pkgdir"/usr/lib/phonewave-fingerprint/gf5288/gfqsee.py
}
