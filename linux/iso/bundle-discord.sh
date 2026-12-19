#!/bin/sh
# Run only during the ISO build. Discord's Debian package is a bootstrapper.
set -eu
apt-get install -y --no-install-recommends xvfb xauth
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
chown nobody:nogroup "$work"
# The launcher replaces itself with Electron after installation. Its exit
# status without a desktop session is not an indication of install success.
(
    cd "$work"
    ulimit -c 0
    runuser -u nobody -- env -i HOME="$work" PATH=/usr/bin:/bin LANG=C.UTF-8 \
        XDG_CONFIG_HOME="$work/config" XDG_RUNTIME_DIR="$work" \
        timeout -k 5s 240s xvfb-run -a dbus-run-session -- /usr/bin/discord
) >"$work.log" 2>&1 || true
source_dir="$work/config/discord"
if ! grep -q 'Bootstrap complete' "$work.log"; then
    tail -n 10 "$work.log" >&2
    rm -f "$work.log"
    exit 1
fi
rm -f "$work.log"
version=$(sed -n 's/^next = "\([0-9][0-9.]*\)"$/\1/p' "$source_dir/install-state/app.toml")
test -n "$version"
app="$source_dir/app-$version"
test -x "$app/Discord"
test -s "$app/resources/app.asar"
test -d "$app/modules/discord_desktop_core-1"
# Only share the client files, never the build user's database, logs or profile.
dest=/usr/lib/applecy-discord
install -d "$dest"
mv "$app" "$dest/app-$version"
chown -hR root:root "$dest"
chmod -R u=rwX,go=rX "$dest"
printf '%s\n' "$version" > "$dest/version"
