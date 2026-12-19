#!/bin/sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this installer as root: sudo ./linux/install-session.sh" >&2
  exit 1
fi

for command_name in labwc dbus-run-session dbus-update-activation-environment waybar wofi swaybg mako foot lxpolkit pactl blueman-manager wdisplays pw-play notify-send update-mime-database update-desktop-database; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Missing required command: $command_name. See linux/README.md." >&2
    exit 1
  fi
done

if ! /usr/bin/python3 -c 'import gi; gi.require_version("Gtk", "3.0"); gi.require_version("WebKit2", "4.1"); gi.require_version("Poppler", "0.18"); gi.require_version("GtkLayerShell", "0.1"); gi.require_version("NM", "1.0")' 2>/dev/null; then
  echo "Missing desktop Python bindings. See linux/README.md." >&2
  exit 1
fi

source_dir="$(dirname "$(realpath "$0")")/iso/includes.chroot"
cd "$source_dir"
find etc/applecy etc/wireplumber usr/local/lib/applecy usr/share/wayland-sessions usr/share/themes/ApplecY usr/share/backgrounds/applecy usr/share/applecy usr/local/share/applications usr/local/share/mime/packages etc/xdg/applecy-mimeapps.list -type f |
while IFS= read -r file; do
  case "$file" in
    usr/local/lib/applecy/register-account) continue ;;
    *.py) mode=0644 ;;
    */autostart|usr/local/lib/applecy/*) mode=0755 ;;
    *) mode=0644 ;;
  esac
  install -D -m "$mode" "$file" "/$file"
done

update-mime-database /usr/local/share/mime
update-desktop-database /usr/local/share/applications

echo "ApplecY session installed. Select ApplecY from your display manager's session menu."
