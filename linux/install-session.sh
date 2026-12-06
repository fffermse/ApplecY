#!/bin/sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this installer as root: sudo ./linux/install-session.sh" >&2
  exit 1
fi

for command_name in labwc applecy; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Missing required command: $command_name" >&2
    exit 1
  fi
done

install -d -m 0755 /usr/local/lib/applecy /usr/share/wayland-sessions /etc/applecy/labwc
install -m 0755 linux/session/applecy-session /usr/local/lib/applecy/applecy-session
install -m 0644 linux/session/applecy.desktop /usr/share/wayland-sessions/applecy.desktop
install -m 0755 linux/session/autostart /etc/applecy/labwc/autostart

echo "ApplecY session installed. Select ApplecY from your display manager's session menu."
