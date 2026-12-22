#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ "${EUID}" -ne 0 ]]; then
  echo "This script needs root because live-build creates a Debian chroot."
  exec sudo -E bash "$0" "$@"
fi

# This script needs the *Debian* live-build (20230000+), which knows Debian 13
# (trixie) and Syslinux 6.x. Ubuntu's `live-build` package is the 2012 codebase
# (3.0~a57): its syslinux theme symlinks to /usr/lib/syslinux/isolinux.bin, a path
# that no longer exists in a trixie chroot, so lb_binary_syslinux fails with
# "cp: cannot stat '/root/isolinux/isolinux.bin'". Run this inside debian:trixie
# (the GitHub workflow does), or on a Debian 13 host.
LB_VERSION="$(lb --version 2>/dev/null | head -n1 || true)"
case "$LB_VERSION" in
  ""|*~a*|[0-9].*)
    echo "Unsupported live-build version: '${LB_VERSION:-not found}'." >&2
    echo "Use Debian 13's live-build (run inside a debian:trixie container)." >&2
    exit 1
    ;;
esac
echo "Using live-build ${LB_VERSION}"

# Bootloader files live-build's syslinux stage needs on the build host (Syslinux 6.x layout).
for f in /usr/lib/ISOLINUX/isolinux.bin /usr/lib/syslinux/modules/bios/vesamenu.c32 /usr/lib/syslinux/modules/bios/ldlinux.c32; do
  if [[ ! -e "$f" ]]; then
    echo "Missing $f: install the 'isolinux' and 'syslinux-common' packages on the build host." >&2
    exit 1
  fi
done

shopt -s nullglob
DEB_PACKAGES=(release/*.deb)
if [[ "${#DEB_PACKAGES[@]}" -eq 0 ]]; then
  echo "No Averon .deb package found in release/. Run npm run dist:linux first." >&2
  exit 1
fi

rm -rf config chroot binary cache
mkdir -p config/package-lists config/includes.chroot
mkdir -p config/includes.chroot/usr/local/share/applecy
mkdir -p config/hooks/normal

# Install Averon from a local .deb after the Debian chroot has its signed
# repositories configured. Avoid packages.chroot because it triggers local
# repository signing before gpg is available in the minimal bootstrap.
cp "${DEB_PACKAGES[0]}" config/includes.chroot/usr/local/share/applecy/applecy-desktop.deb
discord=config/includes.chroot/usr/local/share/applecy/discord.deb
curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location \
  --retry 3 --connect-timeout 15 --max-time 180 --output "$discord" \
  https://stable.dl2.discordapp.net/distro/app/stable/linux/x64/1.0.176/Discord.deb
printf '%s  %s\n' 732a5141ef8f2f05aeff5e9809c4ddfd6b4ca9b137bcb92369ac86247e6fce42 "$discord" | sha256sum --check
cat > config/hooks/normal/9999-install-applecy.hook.chroot <<'HOOK'
#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y /usr/local/share/applecy/applecy-desktop.deb
apt-get install -y --no-install-recommends /usr/local/share/applecy/discord.deb
LC_ALL=C.UTF-8 PYTHONPATH=/usr/local/lib/applecy python3 -B /usr/local/share/applecy/test_archives.py
rm -f /usr/local/share/applecy/test_archives.py
test -x /usr/local/lib/applecy/graphics-session
test -x /usr/local/lib/applecy/applecy-welcome
test -x /usr/local/lib/applecy/applecy-office
test -x /usr/local/lib/applecy/applecy-surf
test -x /usr/local/lib/applecy/applecy-mascot
test -r /usr/local/lib/applecy/averon_games.py
test -r /usr/share/games/doom/freedoom1.wad
test -r /usr/share/games/doom/freedoom2.wad
test -r /usr/share/games/neverball/map-medium/title.sol
test -x /usr/local/lib/applecy/averon-tasks
for asset in friends.png bossa.ogg shore.ogg waves.ogg voice-0.ogg voice-1.ogg voice-2.ogg voice-3.ogg; do
  test -r "/usr/share/applecy/bay/$asset"
done
test -x /usr/local/lib/applecy/applecy-applications
test -x /usr/bin/pkcon
python3 -B -c "import gi; gi.require_version('Gst','1.0'); from gi.repository import Gst; Gst.init(None); assert Gst.ElementFactory.find('playbin')"
test -r /etc/applecy/night.css
test -r /etc/applecy/waybar/night.css
test -x /usr/bin/libreoffice
for module in writer calc impress; do
  test -r "/usr/share/applications/libreoffice-${module}.desktop"
done
test -r /usr/share/backgrounds/applecy/azure-leap.png
test -r /usr/share/backgrounds/applecy/moonwater.png
for app in /usr/bin/mpv /usr/games/freedoom1 /usr/games/freedoom2 /usr/games/dsda-doom /usr/games/lbreakouthd /usr/games/neverball; do
  test -x "$app"
done
test -x /usr/bin/file-roller
test -r /usr/share/applications/org.gnome.FileRoller.desktop
test -x /usr/bin/discord
test -x /usr/share/discord/updater_bootstrap
test -r /usr/share/pixmaps/discord.png
test -r /usr/share/applications/discord.desktop
rm -f /usr/local/share/applecy/discord.deb
sh /usr/local/share/applecy/bundle-discord.sh
rm -f /usr/local/share/applecy/bundle-discord.sh
chmod 0755 /.averon /.averon/INFO /.averon/INFO/.support
chmod 0644 /.averon/INFO/ChatGPT
test -r /.averon/INFO/ChatGPT
test -x /.averon/INFO/.support/start
test -x /.averon/INFO/.support/codex
test -r /usr/lib/applecy-voice/models/ru_RU-denis-medium.onnx
test -r /usr/lib/applecy-voice/models/en_US-john-medium.onnx
test -x /usr/lib/applecy-chat/llama-cli
test -r /usr/lib/applecy-chat/model.gguf
test -r /usr/share/applecy/mascot/talk-blink.png
test -r /usr/share/applecy/mascot/think-c.png
test -r /usr/share/applecy/mascot/sad-open.png
test -r /usr/share/applecy/mascot/asleep.png
sed -i -e 's/^# ru_RU[.]UTF-8 UTF-8$/ru_RU.UTF-8 UTF-8/' -e 's/^# en_US[.]UTF-8 UTF-8$/en_US.UTF-8 UTF-8/' -e 's/^# en_GB[.]UTF-8 UTF-8$/en_GB.UTF-8 UTF-8/' /etc/locale.gen
locale-gen
systemctl enable systemd-timesyncd.service
update-mime-database /usr/local/share/mime
python3 -B /usr/share/applecy/style-apps.py
test -s /usr/share/applecy/egle/new-tab.html
test -r /usr/local/lib/applecy/applecy_scanlines.py
update-desktop-database /usr/local/share/applications
install -Dm0644 /usr/share/applecy/icons/mark.png /usr/share/pixmaps/averon.png
rm -f /etc/os-release
install -m 0644 /etc/applecy/os-release /etc/os-release
chmod 0440 /etc/sudoers.d/applecy-setup
chown root:root /etc/sudoers.d/applecy-setup /usr/local/lib/applecy/register-account
visudo -c -f /etc/sudoers.d/applecy-setup
dpkg-query -W -f='${Package}\n' | LC_ALL=C sort -u > /usr/share/applecy/base-packages
# The distro kernel packages create their initramfs before the custom theme is copied.
update-initramfs -u -k all
manifest=$(mktemp)
trap 'rm -f "$manifest"' EXIT
for initrd in /boot/initrd.img-*; do
  lsinitramfs "$initrd" > "$manifest"
  for asset in applecy.plymouth applecy.script splash.png wordmark.png farewell.png restart.png glass-bubble.png apex.png flare.png goodbye.png reboot.png dot.png $(seq -f "shine-%g.png" 0 41); do
    grep -Fx "usr/share/plymouth/themes/applecy/$asset" "$manifest"
  done
  grep -Fx 'etc/plymouth/plymouthd.conf' "$manifest"
  grep -Fx 'usr/lib/x86_64-linux-gnu/liblzma.so.5' "$manifest"
done
rm -f /usr/local/share/applecy/applecy-desktop.deb
rmdir /usr/local/share/applecy 2>/dev/null || true
HOOK
chmod 0755 config/hooks/normal/9999-install-applecy.hook.chroot

cp linux/iso/package-lists/applecy.list.chroot config/package-lists/
cp -a linux/iso/includes.chroot/. config/includes.chroot/
# Build against the same Debian GTK ABI as the Live image.
if ! pkg-config --exists gtk+-3.0; then
  apt-get install -y --no-install-recommends pkg-config libgtk-3-dev
fi
gcc -O2 -Wall -shared -fPIC linux/iso/task-menu.c -o config/includes.chroot/usr/local/lib/applecy/task-menu.so \
  $(pkg-config --cflags --libs gtk+-3.0)
install -m 0644 linux/tests/test_archives.py config/includes.chroot/usr/local/share/applecy/
install -m 0644 linux/iso/bundle-discord.sh config/includes.chroot/usr/local/share/applecy/
# Bundle the official standalone amd64 Codex CLI, pinned to its upstream artifact digest.
(
  download=$(mktemp -d)
  trap 'rm -rf "$download"' EXIT
  archive=codex-x86_64-unknown-linux-musl
  version=rust-v0.177.4
  curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location \
    --retry 3 --connect-timeout 15 --max-time 300 --output "$download/$archive.tar.gz" \
    "https://github.com/openai/codex/releases/download/$version/$archive.tar.gz"
  printf '%s  %s\n' ce7f935d57c42f85e579062da33705e99bd1f88dd174d2abd866db077e63d22c "$download/$archive.tar.gz" \
    | sha256sum --check
  destination=config/includes.chroot/.averon/INFO/.support/codex
  tar --extract --gzip --to-stdout --file "$download/$archive.tar.gz" "$archive" > "$destination"
  chmod 0755 "$destination"
  mkdir "$download/home"
  HOME="$download/home" CODEX_HOME="$download/home/.codex" "$destination" --version
)
bash linux/bundle-mascot-voice.sh config/includes.chroot/usr/lib/applecy-voice
bash linux/bundle-mascot-chat.sh config/includes.chroot/usr/lib/applecy-chat
cp -a linux/iso/bootloaders config/bootloaders
install -m 0644 linux/iso/includes.chroot/usr/share/plymouth/themes/applecy/bootloader.png \
  config/bootloaders/grub-pc/splash.png
install -m 0644 linux/iso/includes.chroot/usr/share/plymouth/themes/applecy/bootloader.png \
  config/bootloaders/syslinux_common/splash.png
chown -R 0:0 config/includes.chroot

chmod 0755 config/includes.chroot/etc/applecy/labwc/autostart
chmod 0755 config/includes.chroot/usr/local/lib/applecy/applecy-session

LIVE_BOOT_ARGS="boot=live components persistence noeject live-config.noroot live-config.noautologin username=applecy user-fullname=Averon hostname=averon locales=ru_RU.UTF-8 keyboard-layouts=us,ru"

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
  --initsystem systemd \
  --archive-areas "main contrib non-free-firmware" \
  --binary-images iso-hybrid \
  --bootloaders "syslinux,grub-efi" \
  --checksums sha256 \
  --apt-recommends true \
  --iso-application "Averon" \
  --iso-publisher "H-main" \
  --iso-volume "AVERON" \
  --bootappend-live "$LIVE_BOOT_ARGS quiet splash plymouth.use-simpledrm=1 loglevel=0 systemd.show_status=false rd.systemd.show_status=false vt.global_cursor_default=0" \
  --bootappend-live-failsafe "$LIVE_BOOT_ARGS quiet nosplash averon.graphics=safe systemd.show_status=false vt.global_cursor_default=0"

lb build
# Check the expanded templates, not only the source configuration.
grep -Fq "averon.graphics=safe" binary/boot/grub/grub.cfg
if grep -Eq "@[A-Z_]+@" binary/boot/grub/grub.cfg; then
  echo "Unexpanded boot menu placeholder" >&2
  exit 1
fi

mkdir -p release
ISO_FILES=()
for image in ./*.iso; do
  [ -f "$image" ] || continue
  name=${image##*/}
  target="release/${name/#live-image-/Averon-}"
  mv -f "$image" "$target"
  ISO_FILES+=("$target")
done
if [[ "${#ISO_FILES[@]}" -eq 0 ]]; then
  echo "live-build finished but no ISO was found." >&2
  exit 1
fi

sha256sum "${ISO_FILES[@]}" | tee release/SHA256SUMS
printf 'Built ISO:\n'
printf ' - %s\n' "${ISO_FILES[@]}"
