"""Averon's computer settings and supported desktop system services."""
import getpass
import json
import os
from pathlib import Path
import pwd
import shutil
import socket
from zoneinfo import available_timezones

from applecy_ui import GdkPixbuf, Gtk, ask_text, button, image, label, tr, window
from gi.repository import Gio, GLib
from applecy_state import load as read_state, save as write_state

from applecy_recovery import locate
from applecy_wallpapers import GALLERY
from applecy_privacy import show as show_privacy

LIB = "/usr/local/lib/applecy/"
ADMIN = "/usr/bin/pkexec"
HELPER = LIB + "applecy-admin"
ACCOUNTS = "org.freedesktop.Accounts"


class ComputerSettings(Gtk.Application):
    def __init__(self, load, save, play, wallpaper):
        super().__init__(application_id="org.applecy.ComputerSettings")
        self.load, self.save, self.play = load, save, play
        self.wallpaper = wallpaper
        self.view = None

    def do_activate(self):
        if self.view:
            self.view.present()
            return
        self.view, content = window("Computer Settings", "settings", 850, 580, self)
        self.view.set_size_request(620, 420)
        self.view.connect("destroy", lambda *_: setattr(self, "view", None))
        banner = Gtk.Box(spacing=12)
        banner.get_style_context().add_class("computer-settings-banner")
        banner.add(image("mark", 54))
        title = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title.add(self.heading(tr("Параметры компьютера", "Computer Settings")))
        title.add(label("Averon · " + socket.gethostname(), subtitle=True))
        banner.pack_start(title, True, True, 0)
        content.pack_start(banner, False, False, 0)

        pane = Gtk.Box(spacing=14)
        content.pack_start(pane, True, True, 0)
        self.sidebar = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, activate_on_single_click=True)
        self.sidebar.get_style_context().add_class("computer-settings-sidebar")
        side_scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_width=162)
        side_scroll.add(self.sidebar)
        rail = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        search = Gtk.SearchEntry(placeholder_text=tr("Найти настройку", "Find setting"), width_chars=17)
        rail.add(search)
        rail.pack_start(side_scroll, True, True, 0)
        pane.pack_start(rail, False, False, 0)
        keywords = {
            "system": "диспетчер задач процессы cpu ram task manager монитор экран память разрешение уведомления политика конфиденциальность privacy display",
            "power": "батарея сон питание battery sleep",
            "appearance": "полосы монитор crt scanlines ночь тёмная темная тема ярлыки сетка night dark grid пузырек маскот обои фон оформление анимации музыка wallpaper bubble theme",
            "devices": "интернет звук громкость bluetooth wi-fi volume sound",
            "accounts": "пароль пользователь password",
            "recovery": "сброс reset",
        }
        def filter_pages(entry):
            term = entry.get_text().casefold().replace("ё", "е").strip()
            first = None
            for item in self.sidebar.get_children():
                tags = item.caption + " " + item.page + " " + keywords.get(item.page, "")
                visible = term in tags.casefold().replace("ё", "е")
                item.set_visible(visible)
                if visible and not first:
                    first = item
            if term and first:
                self.sidebar.select_row(first)
            self.note("" if first else tr("Ничего не найдено", "No matches"))
        search.connect("search-changed", filter_pages)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=145)
        self.stack.set_hhomogeneous(False)
        self.stack.set_vhomogeneous(False)
        pane.pack_start(self.stack, True, True, 0)
        self.status = label("", subtitle=True)
        self.status.set_no_show_all(True)
        content.pack_start(self.status, False, False, 0)
        pages = (
            ("system", "computer", tr("Система", "System"), self.system),
            ("power", "power", tr("Питание и сон", "Power and sleep"), self.power),
            ("appearance", "photos", tr("Персонализация", "Personalization"), self.appearance),
            ("accounts", "home", tr("Учётные записи", "Accounts"), self.accounts),
            ("devices", "network", tr("Сеть и устройства", "Network and devices"), self.devices),
            ("time", "calendar", tr("Дата и время", "Date and time"), self.time),
            ("apps", "files", tr("Приложения", "Applications"), self.apps),
            ("recovery", "settings", tr("Восстановление", "Recovery"), self.recovery),
        )
        for name, icon, caption, build in pages:
            row = Gtk.ListBoxRow()
            row.page = name
            row.build = build
            row.caption = caption
            line = Gtk.Box(spacing=8, margin=7)
            line.add(image(icon, 22))
            line.pack_start(label(caption), True, True, 0)
            row.add(line)
            self.sidebar.add(row)
        self.sidebar.connect("row-selected", self.choose_page)
        self.sidebar.select_row(self.sidebar.get_row_at_index(0))
        self.view.show_all()
        self.view.present()

    @staticmethod
    def heading(text):
        title = label(text)
        title.get_style_context().add_class("applecy-heading")
        return title

    def choose_page(self, _list, row):
        if row is None:
            return
        self.note("")
        old = self.stack.get_child_by_name(row.page)
        if old is not None:
            old.destroy()
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=13, margin_end=10)
        page.pack_start(self.heading(row.caption), False, False, 0)
        row.build(page)
        scroll.add(page)
        self.stack.add_named(scroll, row.page)
        scroll.show_all()
        self.stack.set_visible_child(scroll)

    def note(self, text):
        self.status.set_text(text)
        self.status.set_visible(bool(text))

    def launch(self, argv):
        try:
            Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
        except GLib.Error:
            self.note(tr("Не удалось открыть приложение.", "Could not open the application."))

    def command(self, argv, success=None, payload=None, announce=True, failure=None):
        flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE
        if payload is not None:
            flags |= Gio.SubprocessFlags.STDIN_PIPE
        try:
            task = Gio.Subprocess.new(argv, flags)
        except GLib.Error:
            self.note(tr("Команда недоступна на этом компьютере.", "This system command is unavailable."))
            if failure:
                failure()
            return
        self.hold()

        def completed(process, result):
            try:
                _ok, output, _error = process.communicate_utf8_finish(result)
                if self.view is None:
                    return
                if process.get_successful():
                    if announce:
                        self.note(tr("Настройка применена.", "Setting applied."))
                    if success:
                        success(output)
                else:
                    response = (output or "").strip()
                    self.note({
                        "exists": tr("Такое имя пользователя уже занято.", "That username already exists."),
                        "invalid": tr("Проверьте поля и доступность операции.", "Check the fields and operation availability."),
                    }.get(response, tr("Операция отменена или недоступна.", "The operation was cancelled or unavailable.")))
                    if failure:
                        failure()
            except GLib.Error:
                if self.view:
                    self.note(tr("Не удалось применить настройку.", "Could not apply the setting."))
                    if failure:
                        failure()
            finally:
                self.release()

        task.communicate_utf8_async(payload, None, completed)

    def change(self, key, value):
        try:
            if key == "mascot" and value:
                display = self.view.get_display()
                monitor = display.get_monitor_at_window(self.view.get_window())
                index = next((i for i in range(display.get_n_monitors())
                              if display.get_monitor(i) == monitor), 0)
                prefs = read_state("preferences.json", {})
                prefs.update(mascot=True, bubble_monitor=index, bubble_request=str(GLib.get_monotonic_time()))
                if not write_state("preferences.json", prefs):
                    raise OSError()
            else:
                self.save(key, value)
            if key == "animations":
                Gtk.Settings.get_default().set_property("gtk-enable-animations", value)
            self.note("")
            return True
        except OSError:
            self.note(tr("Не удалось сохранить настройку.", "Could not save the setting."))
            return False

    def switch(self, key, caption):
        row = Gtk.Box(spacing=8)
        row.pack_start(label(caption), True, True, 0)
        toggle = Gtk.Switch(active=self.load()[key], valign=Gtk.Align.CENTER)
        toggle.connect("state-set", lambda _widget, current: not self.change(key, current))
        row.add(toggle)
        return row

    def link(self, page, caption, argv):
        action = button(caption, lambda *_: self.launch(argv))
        action.set_halign(Gtk.Align.START)
        page.pack_start(action, False, False, 0)

    def confirm(self, title, detail, action, callback):
        dialog = Gtk.MessageDialog(transient_for=self.view, modal=True, message_type=Gtk.MessageType.QUESTION,
                                   buttons=Gtk.ButtonsType.NONE, text=title, secondary_text=detail)
        dialog.add_button(tr("Отмена", "Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(action, Gtk.ResponseType.ACCEPT)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        accepted = dialog.run() == Gtk.ResponseType.ACCEPT
        dialog.destroy()
        if accepted:
            callback()

    def system(self, page):
        page.add(label(tr("Сведения о компьютере", "About this computer"), subtitle=True))
        memory = Path("/proc/meminfo").read_text().splitlines()[0].split()[1]
        disk = shutil.disk_usage(Path.home())
        page.add(label(f"Averon  ·  {socket.gethostname()}"))
        page.add(label(tr(f"Оперативная память · {int(memory) / 2**20:.1f} ГБ",
                          f"RAM · {int(memory) / 2**20:.1f} GiB")))
        page.add(label(tr(f"Свободно на томе профиля · {disk.free / 2**30:.1f} ГБ",
                          f"Profile volume free space · {disk.free / 2**30:.1f} GiB")))
        page.add(button(tr("Политика конфиденциальности", "Privacy policy"),
                        lambda *_: show_privacy(self.view, tr)))
        self.link(page, tr("Открыть Вычислитель", "Open Workstation"), (LIB + "applecy-computer",))
        self.link(page, tr("Диспетчер задач", "Task Manager"), (LIB + "averon-tasks",))
        self.link(page, tr("Разрешение и дисплеи", "Resolution and displays"), ("wdisplays",))
        page.pack_start(self.switch("quiet", tr("Не беспокоить", "Do not disturb")), False, False, 0)

    def power(self, page):
        page.add(label(tr("Профиль энергопотребления", "Power profile"), subtitle=True))
        profiles = Gtk.ComboBoxText()
        profiles.set_sensitive(False)
        page.add(profiles)
        captions = {
            "power-saver": tr("Энергосбережение", "Power saver"),
            "balanced": tr("Сбалансированный", "Balanced"),
            "performance": tr("Производительность", "Performance"),
        }

        unavailable = label(tr("Профили питания недоступны на этом устройстве.",
                               "Power profiles are unavailable on this device."), subtitle=True)
        unavailable.set_no_show_all(True)
        page.add(unavailable)
        confirmed = None

        def change_profile(menu):
            target = menu.get_active_id()
            if not target or target == confirmed:
                return
            menu.set_sensitive(False)

            def applied(_output):
                nonlocal confirmed
                confirmed = target
                menu.set_sensitive(True)

            def failed():
                menu.set_active_id(confirmed)
                menu.set_sensitive(True)

            self.command(("powerprofilesctl", "set", target), applied, failure=failed)

        def listed(output):
            nonlocal confirmed
            for line in output.splitlines():
                identifier = line.strip().lstrip("*").strip().removesuffix(":")
                if identifier in captions:
                    profiles.append(identifier, captions[identifier])
                    if line.lstrip().startswith("*"):
                        confirmed = identifier
                        profiles.set_active_id(identifier)
            if profiles.get_model().iter_n_children(None):
                profiles.set_sensitive(True)
                profiles.connect("changed", change_profile)
            else:
                unavailable.show()

        self.command(("powerprofilesctl", "list"), listed, announce=False, failure=unavailable.show)
        page.add(label(tr("Время бездействия в сеансе Averon", "Idle time in an Averon session"), subtitle=True))
        for key, title, choices in (
            ("display_idle", tr("Выключать экран через", "Turn the display off after"), (60, 180, 300, 600, 900, 1800)),
            ("sleep_idle", tr("Переходить в сон через", "Suspend after"), (300, 600, 900, 1800, 3600)),
        ):
            row = Gtk.Box(spacing=9)
            row.pack_start(label(title), True, True, 0)
            menu = Gtk.ComboBoxText()
            menu.append("0", tr("Никогда", "Never"))
            for seconds in choices:
                menu.append(str(seconds), tr(f"{seconds // 60} мин", f"{seconds // 60} min"))
            menu.set_active_id(str(self.load()[key]))
            menu.connect("changed", lambda item, setting=key: self.change(setting, int(item.get_active_id() or 0)))
            row.add(menu)
            page.add(row)
        self.link(page, tr("Перейти в сон сейчас", "Suspend now"), ("systemctl", "suspend"))

    def appearance(self, page):
        page.add(self.heading(tr("Рабочий стол", "Desktop")))
        page.add(self.switch("night", tr("Ночь · интерфейс, фон и Пузырёк", "Night · interface, wallpaper and Bubble")))
        page.add(self.switch("scanlines", tr("Лёгкие полосы старого монитора", "Subtle CRT scanlines")))
        page.add(self.switch("hide_icons", tr("Скрыть ярлыки", "Hide desktop icons")))
        page.add(self.switch("grid", tr("Привязывать к сетке", "Snap to grid")))
        page.add(self.switch("compact", tr("Маленькие значки", "Small icons")))
        bubble = Gtk.Box(spacing=14)
        bubble.get_style_context().add_class("computer-settings-bubble")
        bubble.add(image("bubble", 106))
        description = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        description.add(self.heading(tr("Пузырёк", "Bubble")))
        description.add(label(tr("Парит над панелью рабочего стола.", "Floats above the desktop taskbar."), subtitle=True))
        description.add(self.switch("mascot", tr("Включить маскота", "Enable the mascot")))
        def recover(_):
            if write_state("mascot-position-v2.json", {}) and self.change("mascot", True):
                self.choose_page(self.sidebar, self.sidebar.get_selected_row())
        description.add(button(tr("Вернуть Пузырька на этот экран", "Bring Bubble to this screen"), recover))
        self.link(description, "Bubble Surf  ·  H-main", (LIB + "applecy-surf",))
        bubble.pack_start(description, True, True, 0)
        page.pack_start(bubble, False, False, 0)

        values = self.load()
        gallery = Gtk.FlowBox(min_children_per_line=2, max_children_per_line=3,
                              selection_mode=Gtk.SelectionMode.NONE, row_spacing=4, column_spacing=4)
        page.add(self.heading(tr("Дневной фон", "Daytime wallpaper")))
        self.link(page, tr("Riviera  ·  Живые обои и таймер", "Riviera  ·  Live wallpaper and timer"), (LIB + "averon-riviera",))
        page.add(gallery)
        options = {}
        def select(path):
            if self.change("wallpaper", path):
                for key, tile in options.items():
                    style = tile.get_style_context()
                    (style.add_class if key == path else style.remove_class)("suggested-action")
        for path, ru, en in GALLERY:
            try:
                pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 146, 82, True)
            except GLib.Error:
                continue
            tile = Gtk.Button()
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            card.add(Gtk.Image.new_from_pixbuf(pix))
            card.add(Gtk.Label(label=tr(ru, en)))
            tile.add(card)
            tile.connect("clicked", lambda _, value=str(path): select(value))
            options[str(path)] = tile
            if str(path) == values["wallpaper"]:
                tile.get_style_context().add_class("suggested-action")
            gallery.add(tile)
        for key, caption, items in (
                ("placement", tr("Положение", "Fit"), (("fill", "Заполнить", "Fill"),
                  ("fit", "Вписать", "Fit"), ("center", "По центру", "Center"), ("tile", "Плитка", "Tile"))),
                ("rotation", tr("Менять обои", "Rotate wallpapers"), (("0", "Вручную", "Manually"),
                  ("300", "Каждые 5 минут", "Every 5 minutes"), ("1800", "Каждые 30 минут", "Every 30 minutes"),
                  ("3600", "Каждый час", "Every hour")))):
            row = Gtk.Box(spacing=8)
            row.pack_start(label(caption), True, True, 0)
            chooser = Gtk.ComboBoxText()
            for code, ru, en in items:
                chooser.append(code, tr(ru, en))
            chooser.set_active_id(values[key])
            chooser.connect("changed", lambda item, field=key: self.change(field, item.get_active_id()))
            row.add(chooser)
            page.add(row)

        def choose_wallpaper(_button):
            picker = Gtk.FileChooserNative.new("Choose a Picture", self.view, Gtk.FileChooserAction.OPEN,
                                               tr("Выбрать", "Choose"), tr("Отмена", "Cancel"))
            pictures = Gtk.FileFilter()
            pictures.set_name(tr("Изображения", "Images"))
            pictures.add_pixbuf_formats()
            picker.add_filter(pictures)
            if picker.run() == Gtk.ResponseType.ACCEPT:
                path = picker.get_filename()
                try:
                    GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 96, 96, True)
                except (TypeError, GLib.Error):
                    self.note(tr("Не удалось открыть изображение.", "Could not open the image."))
                else:
                    select(path)
            picker.destroy()

        page.add(button(tr("Выбрать обои", "Choose wallpaper"), choose_wallpaper))
        page.add(button(tr("Вернуть обои Averon", "Restore Averon wallpaper"), lambda *_: select(self.wallpaper)))
        page.add(self.switch("animations", tr("Анимации интерфейса", "Interface animations")))
        page.add(self.switch("startup", tr("Звук запуска и приветственная музыка", "Startup sounds and welcome music")))
        page.add(self.switch("ambient", tr("Тихая фоновая музыка", "Quiet ambient music")))
        page.add(button(tr("Прослушать звук запуска", "Play startup chime"), lambda *_: self.play("startup.ogg", .56)))

    def accounts(self, page):
        current = pwd.getpwuid(os.getuid())
        page.add(label(tr("Текущая учётная запись", "Current account"), subtitle=True))
        if current.pw_name == "applecy":
            page.add(label(tr("Гость · пробный сеанс Averon", "Guest · Averon live session")))
        else:
            page.add(label(f"{current.pw_gecos.split(',')[0] or current.pw_name}  ·  {current.pw_name}"))
            page.add(button(tr("Изменить отображаемое имя", "Change display name"), self.change_name))
            self.link(page, tr("Сменить пароль", "Change password"), ("foot", "--title=Change Password", "/usr/bin/passwd"))
            page.add(button(tr("Добавить локальную учётную запись", "Add a local account"), self.add_account))
        people = [person for person in pwd.getpwall() if 1000 <= person.pw_uid < 60000 and person.pw_name != "applecy"
                  and person.pw_shell not in ("/usr/sbin/nologin", "/bin/false")]
        page.add(label(tr("Локальные пользователи", "Local users"), subtitle=True))
        for person in sorted(people, key=lambda entry: entry.pw_name):
            page.add(label(f"{person.pw_gecos.split(',')[0] or person.pw_name}  ·  {person.pw_name}"))
        page.add(button(tr("Выйти из сеанса", "Sign out"), lambda *_: self.confirm(
            tr("Выйти из сеанса Averon?", "Sign out of Averon?"), tr("Сохраните открытые документы.", "Save any open documents."),
            tr("Выйти", "Sign out"), lambda: self.launch(("labwc", "--exit")))))

    def change_name(self, _button):
        current = getpass.getuser()
        value = ask_text(self.view, "Display Name", tr("Отображаемое имя", "Display name"),
                         pwd.getpwnam(current).pw_gecos.split(",")[0])
        if value is None:
            return
        value = value.strip()
        if not value or len(value) > 60 or any(character in value for character in ":,\r\n"):
            self.note(tr("Введите имя длиной от 1 до 60 символов.", "Enter a name between 1 and 60 characters."))
            return
        uid = pwd.getpwnam(current).pw_uid
        self.command(("gdbus", "call", "--system", "--dest", ACCOUNTS, "--object-path",
                      f"/org/freedesktop/Accounts/User{uid}", "--method", ACCOUNTS + ".User.SetRealName", value),
                     lambda _: self.refresh_page("accounts"))

    def add_account(self, _button):
        dialog = Gtk.Dialog(title="Add Local Account", transient_for=self.view, modal=True, use_header_bar=True)
        dialog.add_button(tr("Отмена", "Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(tr("Создать", "Create"), Gtk.ResponseType.ACCEPT)
        body = dialog.get_content_area()
        body.set_spacing(8)
        body.set_margin_start(18)
        body.set_margin_end(18)
        body.set_margin_top(12)
        body.set_margin_bottom(12)
        fields = {}
        for key, text in (("username", tr("Имя входа латиницей", "Username in Latin characters")),
                          ("name", tr("Отображаемое имя", "Display name")),
                          ("password", tr("Пароль от 8 символов", "Password of at least 8 characters")),
                          ("repeat", tr("Повторите пароль", "Repeat the password"))):
            body.add(label(text))
            entry = Gtk.Entry(visibility=key not in {"password", "repeat"}, max_length=128)
            body.add(entry)
            fields[key] = entry
        dialog.show_all()
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            values = {key: entry.get_text() for key, entry in fields.items()}
            if values.pop("repeat") != values["password"]:
                self.note(tr("Пароли не совпадают.", "The passwords do not match."))
            else:
                self.command((ADMIN, HELPER, "create-user"),
                             lambda _: self.refresh_page("accounts"),
                             json.dumps(values) + "\n")
        dialog.destroy()

    def devices(self, page):
        for caption, argv in (
            (tr("Wi-Fi и проводная сеть", "Wi-Fi and Ethernet"), (LIB + "applecy-network",)),
            ("Bluetooth", ("blueman-manager",)),
            (tr("Громкость", "Volume"), (LIB + "applecy-volume",)),
            (tr("Дисплеи", "Displays"), ("wdisplays",)),
            (tr("Накопители и USB", "Drives and USB"), (LIB + "applecy-computer",)),
        ):
            self.link(page, caption, argv)

    def time(self, page):
        page.add(label(tr("Текущий часовой пояс", "Current time zone"), subtitle=True))
        zone = Path("/etc/localtime").resolve().as_posix().partition("/zoneinfo/")[2] or "Etc/UTC"
        chosen = Gtk.ComboBoxText.new_with_entry()
        for name in sorted(available_timezones()):
            chosen.append(name, name)
        chosen.set_active_id(zone)
        page.add(chosen)
        page.add(button(tr("Применить пояс", "Apply time zone"), lambda *_: self.set_zone(chosen.get_child().get_text())))
        page.add(button(tr("Включить синхронизацию по сети", "Enable network time"),
                        lambda *_: self.command(("timedatectl", "set-ntp", "true"))))
        page.add(button(tr("Выключить синхронизацию по сети", "Disable network time"),
                        lambda *_: self.command(("timedatectl", "set-ntp", "false"))))
        self.link(page, tr("Часы и календарь", "Clock and calendar"), (LIB + "applecy-clock",))

    def set_zone(self, zone):
        if zone in available_timezones():
            self.command(("timedatectl", "set-timezone", zone))
        else:
            self.note(tr("Выберите часовой пояс из списка.", "Choose a time zone from the list."))

    def apps(self, page):
        page.add(label(tr("Управление установленными приложениями и файлами.", "Manage installed applications and files."),
                       subtitle=True))
        self.link(page, tr("Центр приложений", "Application Center"), (LIB + "applecy-applications",))
        self.link(page, tr("Открыть консоль", "Open terminal"), ("foot",))
        self.link(page, tr("Открыть Путеводитель", "Open Pathfinder"), (LIB + "applecy-files",))

    def recovery(self, page):
        try:
            state = locate()
        except (OSError, ValueError):
            state = None
        page.add(label(tr("При сбросе Averon загрузится с заводскими настройками. Прежние файлы, аккаунты и приложения "
                          "останутся в отдельной области на постоянном разделе флешки и будут занимать место.",
                          "A reset starts Averon with factory defaults. Previous files, accounts and apps remain in a separate "
                          "area on the USB persistence partition and still use space."), subtitle=True))
        if state is None:
            page.add(label(tr("Для сброса нужен активный постоянный раздел Live USB со стандартной конфигурацией.",
                              "Reset is available with an active Live USB persistence partition using the standard layout.")))
        elif state.pending:
            page.add(label(tr("Сброс запланирован на следующую загрузку.", "Reset is scheduled for the next boot.")))
            page.add(button(tr("Отменить сброс", "Cancel reset"), lambda *_: self.recovery_action("cancel-reset")))
            page.add(button(tr("Перезагрузиться", "Restart"), lambda *_: self.confirm(
                tr("Перезагрузить компьютер?", "Restart the computer?"), tr("Сохраните открытые документы.", "Save any open documents."),
                tr("Перезагрузиться", "Restart"), lambda: self.launch((LIB + "applecy-power", "reboot")))))
        else:
            page.add(button(tr("Сброс до заводских настроек", "Reset to factory defaults"), lambda *_: self.confirm(
                tr("Запланировать сброс Averon?", "Schedule an Averon reset?"),
                tr("При следующей загрузке откроется мастер первоначальной настройки. Подтвердите действие паролем администратора.",
                   "The first-run wizard will open after the next boot. Confirm this action with an administrator password."),
                tr("Запланировать сброс", "Schedule reset"), lambda: self.recovery_action("reset"))))

    def recovery_action(self, action):
        self.command((ADMIN, HELPER, action), lambda _: self.refresh_page("recovery"))

    def refresh_page(self, name):
        selected = self.sidebar.get_selected_row()
        if selected and selected.page == name:
            self.choose_page(self.sidebar, selected)
