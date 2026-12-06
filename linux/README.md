# ApplecY on Linux — first desktop prototype

This folder contains the first Linux desktop integration layer. The current ApplecY UI remains the existing HTML/JavaScript application; Electron is used as its Linux host while Linux provides the kernel, drivers, compositor and system services.

## Current scope

- Linux x64 package targets: Debian package (`.deb`) and AppImage.
- Electron detects an explicit `APPLECY_KIOSK=1` session flag and opens ApplecY fullscreen without window decorations.
- A prototype Wayland session launcher for labwc is provided.
- A sandboxed preload bridge exposes basic system information and native open/save dialogs to the UI through a small IPC allowlist.
- The existing Windows build remains separate and unchanged.

This is an early desktop-shell prototype, **not yet a complete installable ApplecY distribution or ISO**.

## Build on Debian 13 / Ubuntu

Install Node.js 22, npm, and the native tools required by Electron:

```bash
npm install --no-audit --no-fund
npm run dist:linux
```

The generated packages are placed in `release/`.

## Test safely

1. Build the Linux package or download the Linux artifact from GitHub Actions.
2. Install and test it inside a virtual machine first (QEMU/KVM, VirtualBox, or VMware).
3. Confirm graphics, audio, networking, keyboard layout, file access and shutdown/reboot behavior.
4. Do not select ApplecY as the main login session on your everyday computer until the VM test is successful.

## Enable the experimental labwc session

Install the runtime dependencies (Debian package dependencies include labwc, D-Bus user sessions, NetworkManager, PipeWire, WirePlumber, PolicyKit and Xwayland), install the ApplecY Linux package, then from a checkout of this repository run:

```bash
sudo ./linux/install-session.sh
```

Log out and choose **ApplecY** in the display manager's session selector. The session starts labwc and launches ApplecY in kiosk mode.

To return to a normal desktop, log out and choose your usual desktop session (GNOME, KDE, Xfce, etc.).

## Next engineering milestones

1. Replace demo-only UI actions with a documented, least-privilege system API.
2. Implement file manager operations, app launching, settings persistence and notifications through dedicated system services.
3. Add a native settings/control service using D-Bus and existing Linux services instead of running privileged shell commands from the UI.
4. Add a Debian live-build recipe and produce a bootable ISO only after the desktop session is reliable.
5. Add installer integration, update strategy, recovery mode and hardware compatibility testing.

## Security rules

- Never run the Electron desktop as root.
- Do not disable Chromium/Electron sandboxing to make the session start.
- Do not expose unrestricted shell execution to the renderer.
- Privileged operations must be handled by narrow, audited system services and explicit user authorization.


## Build the first ApplecY OS Live ISO

The repository now includes an experimental Debian 13 (Trixie) Live ISO recipe. It builds an amd64 hybrid ISO containing the ApplecY Debian package, labwc Wayland session, LightDM autologin for the temporary live user, and a small set of desktop utilities.

From a Debian/Ubuntu build host with live-build, debootstrap, xorriso, squashfs-tools and GRUB/Syslinux image tools installed:

```bash
npm install --no-audit --no-fund
npm run dist:linux
sudo ./linux/build-live-iso.sh
```

The ISO and SHA-256 checksum are written to `release/`. GitHub Actions also builds the ISO automatically and publishes it as the `ApplecY-OS-Live-ISO` workflow artifact. This first image is a **live-session prototype**, not yet an installer. Test it in QEMU/VirtualBox/VMware before writing it to a USB drive or booting on physical hardware. The current ApplecY shell is still the existing Electron-hosted UI; native system settings, persistent installation, disk partitioning and an installer are future milestones.
