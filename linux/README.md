# ApplecY OS Live

ApplecY is a bootable Debian 13 (Trixie) live system with a Wayland desktop powered by labwc. The desktop opens after login with its own wallpaper, window theme, desktop shortcuts, taskbar and application launcher. The former Electron interface is available as **ApplecY** in the application launcher.

## Using the desktop

- **Super+D** opens the search for installed applications. You can also click ApplecY on the taskbar.
- **Super+E** opens the PCManFM file manager. **Super+Enter** opens the Foot terminal.
- **Super+1–4** switches between workspaces. You can also switch from the desktop context menu. Click an application icon on the taskbar to raise or minimize its window.
- The gear opens network, audio, Bluetooth and display settings. Use the network applet in the taskbar’s notification area to connect to Wi-Fi.
- The power menu can end the current session, restart or shut down the machine after confirmation. The Live ISO logs in automatically, so ending a live session can return to a fresh session.

The Live ISO starts a temporary session. Changes to the live user's home and system settings disappear after reboot unless you have configured Debian Live persistence. The file manager can open compatible removable drives. ApplecY OS currently ships as a live system.

## Build the Live ISO

Run the following on a Debian 13 build host with Node.js 22, live-build, debootstrap, xorriso, squashfs-tools, GRUB for BIOS and UEFI, and Syslinux with the isolinux package.

```bash
npm install --no-audit --no-fund
npx electron-builder --linux deb --publish never
sudo ./linux/build-live-iso.sh
```

The hybrid amd64 ISO and checksum are written to `release/`. The GitHub Actions workflow publishes them as `ApplecY-OS-Live-ISO`. Boot the image in a VM or from USB. The boot configuration supports BIOS and UEFI.

## Add the ApplecY session to Debian 13

Install the native desktop dependencies on a system with a display manager that lists Wayland sessions.

```bash
sudo apt install labwc xwayland dbus-user-session libglib2.0-bin waybar wofi swaybg \
  python3-gi gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 \
  mako-notifier lxqt-policykit qt6-wayland network-manager network-manager-gnome blueman wdisplays \
  foot pcmanfm mousepad pavucontrol pipewire-audio wireplumber libnotify-bin \
  udisks2 gvfs gvfs-backends adwaita-icon-theme fonts-noto-core fonts-dejavu-core fonts-font-awesome
sudo ./linux/install-session.sh
```

Select **ApplecY** from the display manager at the next login. To add the former desktop interface to the launcher, install the optional ApplecY Debian package built above, or use `npm run dist:linux` to build both the package and an AppImage.

## ApplecY artwork

The original logo and desktop icons are stored in `linux/iso/includes.chroot/usr/share/applecy/icons/`. To redraw or export them from source, install `python3-cairo` and run `/usr/bin/python3 linux/graphics/generate-icons.py`.
