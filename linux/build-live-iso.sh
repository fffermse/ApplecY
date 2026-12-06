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
mkdir -p config/package-lists config/includes.chroot
mkdir -p config/includes.chroot/usr/local/share/applecy
mkdir -p config/hooks/normal

# Install ApplecY from a local .deb after the Debian chroot has its signed
# repositories configured. Putting it in packages.chroot makes live-build
# generate a temporary local signing key inside the chroot (requires gpg
# before the package-install stage), which minimal Debian bootstrap lacks.
cp "${DEB_PACKAGES[0]}" config/includes.chroot/usr/local/share/applecy/applecy-desktop.deb
cat > config/hooks/normal/9999-install-applecy.hook.chroot <<'HOOK'
#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y /usr/local/share/applecy/applecy-desktop.deb
rm -f /usr/local/share/applecy/applecy-desktop.deb
rmdir /usr/local/share/applecy 2>/dev/null || true
HOOK
chmod 0755 config/hooks/normal/9999-install-applecy.hook.chroot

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
  --linux-packages none \
  --initsystem systemd \
  --archive-areas "main contrib non-free-firmware" \
  --binary-images iso-hybrid \
  --debian-installer none \
  --checksums sha256 \
  --apt-recommends true \
  --iso-application "ApplecY OS" \
  --iso-publisher "ApplecY Project" \
  --iso-volume "APPLECY_OS" \
  --bootappend-live "boot=live components username=applecy hostname=applecy locales=ru_RU.UTF-8 keyboard-layouts=us,ru"

# Force the systemd backend: Ubuntu's live-build package can generate a
# sysvinit package list even when the target Debian system uses systemd.
LIVE_PACKAGE_LIST="config/package-lists/live.list.chroot"
if [[ -f "$LIVE_PACKAGE_LIST" ]]; then
  sed -i 's/^live-config-sysvinit$/live-config-systemd/' "$LIVE_PACKAGE_LIST"
  if ! grep -qx "live-config-systemd" "$LIVE_PACKAGE_LIST"; then
    printf '\nlive-config-systemd\n' >> "$LIVE_PACKAGE_LIST"
  fi
fi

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
