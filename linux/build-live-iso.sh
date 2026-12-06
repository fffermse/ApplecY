#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ "${EUID}" -ne 0 ]]; then
  echo "This script needs root because live-build creates a Debian chroot."
  exec sudo -E bash "$0" "$@"
fi

shopt -s nullglob
DEB_PACKAGES=(release/*.deb)
if [[ "${#DEB_PACKAGES[@]}" -eq 0 ]]; then
  echo "No ApplecY .deb package found in release/. Run npm run dist:linux first." >&2
  exit 1
fi

rm -rf config chroot binary cache
mkdir -p config/packages.chroot config/package-lists
mkdir -p config/includes.chroot

# live-build requires local package filenames to end in _<architecture>.deb.
cp "${DEB_PACKAGES[0]}" config/packages.chroot/applecy-desktop_amd64.deb
cp linux/iso/package-lists/applecy.list.chroot config/package-lists/
cp -a linux/iso/includes.chroot/. config/includes.chroot/

chmod 0755 config/includes.chroot/etc/applecy/labwc/autostart
chmod 0755 config/includes.chroot/usr/local/lib/applecy/applecy-session

lb config \
  --mode debian \
  --distribution trixie \
  --mirror-bootstrap http://deb.debian.org/debian \
  --mirror-chroot http://deb.debian.org/debian \
  --mirror-chroot-security https://security.debian.org/debian-security \
  --mirror-binary http://deb.debian.org/debian \
  --mirror-binary-security https://security.debian.org/debian-security \
  --security false \
  --architectures amd64 \
  --archive-areas "main contrib non-free-firmware" \
  --binary-images iso-hybrid \
  --debian-installer none \
  --checksums sha256 \
  --apt-recommends true \
  --iso-application "ApplecY OS" \
  --iso-publisher "ApplecY Project" \
  --iso-volume "APPLECY_OS" \
  --bootappend-live "boot=live components username=applecy hostname=applecy locales=ru_RU.UTF-8 keyboard-layouts=us,ru"

lb build

mkdir -p release
find . -maxdepth 1 -type f -name "*.iso" -exec mv -f {} release/ \;
ISO_FILES=(release/*.iso)
if [[ "${#ISO_FILES[@]}" -eq 0 ]]; then
  echo "live-build finished but no ISO was found." >&2
  exit 1
fi

sha256sum "${ISO_FILES[@]}" | tee release/SHA256SUMS
printf 'Built ISO:\n'
printf ' - %s\n' "${ISO_FILES[@]}"
