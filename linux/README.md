# Averon Live

[Averon motion preview and compatibility notes](AVERON.md)

Averon is a bootable live system with a Wayland desktop powered by labwc. The desktop opens after login with its own wallpaper, window theme, desktop shortcuts, taskbar and application launcher. The former Electron interface is available as **Averon** in the application launcher.

## First boot and personal account

Averon opens the full-screen setup wizard on the first Live boot. Choose the working language and region, review the licenses, set the time zone and computer name, configure the network, and choose a security update policy. Then create a local account with a username and password, or choose the demo session. After registration, Averon ends the setup session and opens the account chooser. Sign in with the account just created. The password also authorizes administrative actions.

To keep the account, home folder and settings across boots, use a Live USB with a writable partition labeled `persistence` and a `persistence.conf` at its root containing the line `/ union`. When writing the ISO in Rufus, allocate persistent storage if the slider is available. The image requests persistence when it boots. If no full-system persistence volume is found, the welcome screen labels the session as temporary. The setup utility never partitions drives.

## Using the desktop

- Click a desktop shortcut once to select it, or double-click it to open it. **Enter** opens the selected shortcut. File rows in Pathfinder use the same behavior.
- **Super+D** opens the application launcher. Close it with Escape, by clicking away or by clicking Averon again. **Alt+Shift** and **Super+Space** switch between English and Russian. Click the tray triangle to see the available system indicators and drag them onto the taskbar.
- **Workstation** is the desktop entry to folders and drives. Pathfinder is pinned to the taskbar and opens with **Super+E**. **Ctrl+N** duplicates a folder window. **Ctrl+H** reveals hidden and system entries.
- In Pathfinder press **Ctrl+L**, type `INFO` and press Enter to visit `/.averon/INFO`. Double-click ChatGPT to open the web chat or configure a separate Codex session.
- In Personalization turn off **Subtle CRT scanlines** for an unfiltered display. The effect uses a static noninteractive layer, with one faint line per four logical pixels.
- **Velora** opens web links and is pinned to the taskbar. It uses WebKitGTK and keeps bookmarks in the user profile. The launcher also includes Averon Calculator, Photos, a PDF reader and Folio.
- Right-click selected files or folders in **Pathfinder** to create an archive. Double-click a ZIP or 7z file to edit it in File Roller. RAR support is for extraction.
- Select a local archive in Pathfinder and choose **Extract**. A new numbered folder protects previous extractions. Use **Alt+Enter** for file details, **Ctrl+H** for hidden files and **Backspace** to go up a folder.
- In Velora, use **Ctrl+H** to search open tabs and pages visited in the current session, mute a tab or clear the in-memory history. **F11** toggles fullscreen. **F6** selects the address. Middle-click a tab to close it or right-click to duplicate or mute it. Local autocomplete uses bookmarks and session history. The internal Egle ID and profile paths keep existing cookies, saved tabs and bookmarks available.
- [Browser](docs/velora.png) · [Desktop](docs/desktop-glass.png) · [Workstation](docs/workstation.png)
- Open **Computer Settings → Personalization** for eleven wallpaper choices, fitting modes and timed rotation. The volume starts at 100% in new profiles and can reach 150%.
- **Lagoon Arcade** includes the free Freedoom campaigns powered by DSDA-Doom, LBreakoutHD and Neverball. Original commercial Doom data is not included.
- **Discord** uses a shared copy of the Linux client in the Live image. Login, service access and future updates still require a network connection.
- **Bubble** speaks answers locally. Click its icon under the tray triangle and choose **Close** to disable it. You can enable it again in Computer Settings.
- **Workstation** groups personal folders, mounted drives, music, pictures, Wi-Fi and network shares. From File sharing, connect to SMB, SFTP or WebDAV and copy files between the share and local folders in Pathfinder.
- **Folio** edits plain UTF-8 files and saves bold, italic and underlined text in its `.folio` document format.
- **Super+E** opens Pathfinder, the file manager, in the user's home folder. **Ctrl+Alt+T** opens the diagnostic terminal.
- **Super+1–4** switches between workspaces. You can also switch from the desktop context menu. Click an application icon on the taskbar to raise or minimize its window.
- The gear opens Averon Settings for wallpaper and sound preferences, along with network, audio, Bluetooth and display controls. Use Averon Network in the taskbar to connect to Wi-Fi. The first-boot wizard uses the same network panel.
- Click the taskbar clock to open the calendar. Averon uses the selected time zone and synchronizes its clock when it can reach a network time server.
- The power menu can end the current session, restart or shut down the machine after confirmation. The Live image shows an animated farewell screen while restarting or powering off and leaves the boot medium in place.

The startup chime plays on login by default. The first desktop login also plays a short mix of the three tracks available in Workstation. The author, license and track sources are recorded in `/usr/share/applecy/music/CREDITS.txt`. You can turn it off or enable the quiet ambient track under **Averon Settings → Averon Sounds**. Wallpaper and sound preferences are saved per user. Averon currently ships as a live system.

## Build the Live ISO

Run the following on a Debian 13 build host with Node.js 22, live-build, debootstrap, xorriso, squashfs-tools, GRUB for BIOS and UEFI, and Syslinux with the isolinux package.

```bash
npm install --no-audit --no-fund
npx electron-builder --linux deb --publish never
sudo ./linux/build-live-iso.sh
```

The hybrid amd64 ISO and checksum are written to `release/`. The GitHub Actions workflow publishes them as `Averon-Live-ISO`. Boot the image in a VM or from USB. The boot configuration supports BIOS and UEFI.

## Add the Averon session to Debian 13

Install the native desktop dependencies on a system with a display manager that lists Wayland sessions.

```bash
sudo apt install python3-libarchive-c unar libarchive-tools librsvg2-common mpv freedoom dsda-doom neverball lbreakouthd file-roller 7zip zip unzip unrar-free xz-utils labwc xwayland dbus-user-session libglib2.0-bin waybar wofi swaybg \
  python3-gi python3-pywayland python3-cffi-backend gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 gir1.2-nm-1.0 \
  python3-gi-cairo gir1.2-webkit2-4.1 gir1.2-poppler-0.18 webp-pixbuf-loader \
  glib-networking bubblewrap xdg-dbus-proxy xdg-utils shared-mime-info desktop-file-utils gir1.2-gstreamer-1.0 gstreamer1.0-pulseaudio gstreamer1.0-plugins-good gstreamer1.0-libav \
  mako-notifier lxpolkit network-manager blueman wdisplays \
  foot pulseaudio-utils pipewire-audio pipewire-bin wireplumber libnotify-bin \
  udisks2 gvfs gvfs-backends openssh-client avahi-daemon adwaita-icon-theme fonts-noto-core fonts-dejavu-core fonts-font-awesome
sudo ./linux/install-session.sh
```

Select **Averon** from the display manager at the next login. To add the former desktop interface to the launcher, install the optional Averon Debian package built above, or use `npm run dist:linux` to build both the package and an AppImage.

## Averon artwork

The original logo and desktop icons are stored in `linux/iso/includes.chroot/usr/share/applecy/icons/`. The application PNGs are the master artwork. To redraw the system glyphs without replacing the three master logos, install `python3-cairo` and run `/usr/bin/python3 linux/graphics/generate-icons.py`.

Run `/usr/bin/python3 linux/graphics/generate-farewell.py` to redraw the Averon power screens.

The original chime and ambient track can be rebuilt with `python3 linux/graphics/generate-sounds.py <directory>`. The packaged audio uses Ogg Vorbis.

## Upstream components

The Live image is built from Debian 13 (Trixie) packages with Debian Live tooling. The package repository configuration, component copyright notices and licenses ship with the image.

## Boot options

Averon starts automatically. Press Esc during the bootloader countdown and select **Averon (safe graphics)** to use software rendering while keeping display detection active. This applies to one boot. During first setup, **Ctrl+Alt+G** restarts setup with software rendering, discarding unsubmitted form entries. The shortcut is disabled while creating an account and on the desktop. On additional displays, click **Set up on this screen** to move the form without restarting it.

### Night, Office and Bubble Surf

- **Super+I → Personalization → Night** changes Averon windows, the taskbar, the wallpaper and Bubble. Switch it off to resume the daytime gallery. The same page controls icon size, visibility and alignment. Third-party apps may use their own colors.
- The desktop shows shortcuts and up to 64 visible regular files and folders from the desktop directory, subject to screen space. Open **Desktop** in Pathfinder for the full listing. Hiding an icon leaves its file intact.
- Use **Super+Left/Right** to tile windows, **Super+Up** to toggle maximize and **Super+Down** to minimize.
- **Averon Office** launches LibreOffice Writer, Calc and Impress. Right-click the desktop or use **Create** in Pathfinder to make ODT, ODS or widescreen ODP documents. LibreOffice also supports DOCX, XLSX and PPTX. In Folio press **Ctrl+F**, type a phrase and press Enter to cycle through results.
- Open **Bubble Surf** from Lagoon Arcade or Personalization. Choose **Аркада** for the classic surf game. Press Space or click to start and jump. Pearls are worth five points and clearing a reef earns one. Press P to pause and Escape to quit. The high score belongs to the local profile.

[Moonlit desktop](docs/night.png) · [Bubble Surf by H-main](docs/bubble-surf.png)

### Averon Task Manager

**Ctrl+Shift+Esc** opens Task Manager. The same tool is available through Settings → System. Search by name or PID, sort the columns, or pause sampling to inspect the list. CPU percentages use the entire machine as 100%. The memory column shows resident memory, which can include shared pages. The green trace shows processor load, the blue trace shows RAM use. End task sends SIGTERM after confirmation to eligible processes owned by the current user. The process may handle or ignore that request.

**Super+Ctrl+Left/Right** switches workspaces. Hold **Shift** as well to take the focused window with you.

[Task Manager](docs/tasks.png)

### Bubble Surf · Праздник в бухте

[Титульный экран](docs/summer.png) · [Прогулка по бухте](docs/bay-coast.png) · [Маяк](docs/lighthouse.png) · [Музыка и лицензии](iso/includes.chroot/usr/share/applecy/bay/CREDITS.txt)

В летнем приключении H-main Пузырёк помогает друзьям собрать открытки и подготовить праздник на маяке. Клавиша M отключает весь звук.

- Выбери «Начать лето». В каждой из 12 глав по три поручения. По бухте можно ходить стрелками, WASD или щелчком по земле. Жёлтая метка показывает цель. Нажми на узел мини-карты, чтобы пройти к нему по открытым мостам. Пробел или Enter рядом с персонажем начинает разговор.
- Подбирай письма и жетоны на ходу, включай пронумерованные фонари по порядку. В кино собери катушки с фильмами. Кассеты с расшифровками в альбоме можно собирать по желанию.
- Задание завершается сразу после выполнения цели. В кафе и студии работают цифры 1–4, на рыбалке — пробел, на радио — стрелки или мышь. Открывай снимки кликом либо стрелками и пробелом. Количество ошибок влияет на звёзды.
- Выбор на открытке делается клавишами 1 и 2. В маяке используй стрелки. F11 переключает полный экран. Esc ставит игру на паузу.


- После завершённой смены прогресс сохраняется в профиле. «Заново» требует подтверждения. Для сохранения между загрузками Live нужен постоянный профиль.

### Файлы и программы

В «Путеводителе» нажмите Ctrl+L и введите `/` для открытия системного диска или `~` для своей папки. Ctrl+H показывает скрытые каталоги. В Velora при отправке файла на сайт укажите нужный документ в окне выбора. Новая загрузка с тем же именем получит номер в скобках.

В меню «Пуск» откройте «Центр приложений», выберите программу в каталоге, нажмите «Установить» и подтвердите выбор. Пакеты загружаются из системных репозиториев. Для этого нужны интернет и свободное место. В Live-сеансе без постоянного хранилища изменения пропадут при перезагрузке.
