"""Averon's Wi-Fi panel, shared by first-run setup and the desktop."""
import time
import uuid
import getpass
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("NM", "1.0")
from gi.repository import Gio, GLib, Gtk, NM

from applecy_ui import ask_text, button, label

SECURITY_FLAGS = getattr(NM, "80211ApSecurityFlags")
AP_FLAGS = getattr(NM, "80211ApFlags")


def ssid_bytes(access_point):
    value = access_point.get_ssid()
    return value.get_data() if value else b""


def security(access_point):
    flags = access_point.get_wpa_flags() | access_point.get_rsn_flags()
    if flags & SECURITY_FLAGS.KEY_MGMT_PSK:
        return "wpa-psk"
    if flags & SECURITY_FLAGS.KEY_MGMT_SAE:
        return "sae"
    if flags & SECURITY_FLAGS.KEY_MGMT_OWE:
        return "owe"
    if flags or access_point.get_flags() & AP_FLAGS.PRIVACY:
        return "profile"
    return None


def adapter_label(device):
    iface = device.get_iface()
    path = (Path("/sys/class/net") / iface / "device").resolve()
    usb = any(part.startswith("usb") and part[3:].isdigit() for part in path.parts)
    return ("USB · " if usb else "") + iface


def available(choices):
    # Keep one BSSID per security mode and adapter. Never switch adapters while
    # a password dialog is open, even when signal levels change.
    points = {}
    for device in choices:
        if not device.get_managed():
            continue
        active = device.get_active_access_point()
        for point in device.get_access_points():
            raw = ssid_bytes(point)
            if not raw:
                continue
            connected = bool(active and device.get_state() == NM.DeviceState.ACTIVATED
                             and active.get_path() == point.get_path())
            key = (raw, security(point), device.get_iface())
            previous = points.get(key)
            if previous is None or (connected, point.get_strength()) > (previous[2], previous[1].get_strength()):
                points[key] = (device, point, connected)
    return points


def wifi_issue(devices, tr):
    for device in devices:
        active = device.get_active_connection()
        if not active or device.get_state() != NM.DeviceState.ACTIVATED:
            continue
        if not (active.get_default() or active.get_default6()):
            return tr("Wi-Fi подключён, но не используется как основной маршрут.",
                      "Wi-Fi is connected but is not the default route.")
        configs = (active.get_ip4_config(), active.get_ip6_config())
        if not any(conf and conf.get_nameservers() for conf in configs):
            return tr("В профиле Wi-Fi нет DNS-серверов. Проверьте настройки DHCP на роутере.",
                      "No DNS servers in the Wi-Fi profile. Check the router's DHCP settings.")
    return ""


def retain_scan(cache, live, now):
    """Bridge short gaps during scans. Cached rows are display-only."""
    for key, record in live.items():
        cache[key] = (now, record)
    points = live.copy()
    for key, (seen, record) in list(cache.items()):
        if now - seen >= 16:
            del cache[key]
        elif key not in live:
            points[key] = (*record[:2], False)
    return points, points.keys() - live.keys()


def profile_for(network_name, raw, protection, password):
    connection = NM.SimpleConnection.new()
    details = NM.SettingConnection.new()
    details.props.id = network_name
    details.props.uuid = str(uuid.uuid4())
    details.props.type = "802-11-wireless"
    details.props.autoconnect_retries = 1
    details.add_permission("user", getpass.getuser(), None)
    connection.add_setting(details)
    wifi = NM.SettingWireless.new()
    wifi.props.ssid = GLib.Bytes.new(raw)
    wifi.props.mode = "infrastructure"
    connection.add_setting(wifi)
    if protection:
        credentials = NM.SettingWirelessSecurity.new()
        credentials.props.key_mgmt = protection
        if password:
            credentials.props.psk = password
        connection.add_setting(credentials)
    return connection


class NetworkPane(Gtk.Box):
    def __init__(self, translate):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=11)
        self.tr = translate
        self.client = None
        self.error = ""
        self.busy = False
        self.activation = None
        self.failed_key = None
        self.cache = {}
        self.last_scan = -20
        self.pending = None
        self.request = Gio.Cancellable()
        self.timer = None
        self.status = label()
        self.notice = label(subtitle=True)
        self.notice.set_no_show_all(True)
        self.pack_start(self.status, False, False, 0)
        self.pack_start(self.notice, False, False, 0)
        actions = Gtk.Box(spacing=8)
        self.wifi = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.wifi_handler = self.wifi.connect("state-set", self.set_wifi)
        actions.pack_start(label("Wi-Fi"), False, False, 0)
        actions.pack_start(self.wifi, False, False, 0)
        self.rescan = button(self.tr("Обновить список", "Refresh networks"), self.scan)
        actions.pack_end(self.rescan, False, False, 0)
        self.pack_start(actions, False, False, 0)

        self.networks = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, activate_on_single_click=False)
        self.placeholder = Gtk.Label(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, wrap=True,
                                     justify=Gtk.Justification.CENTER, margin=12)
        self.placeholder.get_style_context().add_class("applecy-muted")
        self.networks.set_placeholder(self.placeholder)
        self.placeholder.show()
        self.networks.connect("row-selected", self.selection_changed)
        self.networks.connect("row-activated", lambda _list, _row: self.connect_selected())
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=180)
        scroll.get_style_context().add_class("applecy-list")
        scroll.add(self.networks)
        self.pack_start(scroll, True, True, 0)
        self.action = button(self.tr("Подключиться", "Connect"), lambda _button: self.cancel_attempt() if self.pending else self.connect_selected(), True)
        self.action.set_halign(Gtk.Align.END)
        self.pack_start(self.action, False, False, 0)
        self.connect("destroy", self.dispose_panel)

        self.status.set_text(self.tr("Проверяю подключение…", "Checking the connection…"))
        self.wifi.set_sensitive(False)
        self.rescan.set_sensitive(False)
        self.action.set_sensitive(False)
        NM.Client.new_async(self.request, self.client_ready)

    def dispose_panel(self, _widget):
        self.request.cancel()
        self.cancel_attempt()
        if self.timer:
            GLib.source_remove(self.timer)

    def client_ready(self, _source, result):
        if self.request.is_cancelled():
            return
        try:
            self.client = NM.Client.new_finish(result)
        except GLib.Error:
            self.status.set_text(self.tr("Сетевые настройки недоступны.", "Network settings are unavailable."))
            return
        self.refresh()
        self.timer = GLib.timeout_add_seconds(2, self.refresh)
        self.scan()

    def devices(self):
        return [device for device in self.client.get_devices() if isinstance(device, NM.DeviceWifi)]

    def set_wifi(self, _widget, enabled):
        if self.client:
            self.client.wireless_set_enabled(enabled)
            self.error = ""
        return True

    def scan(self, _button=None):
        if self.busy or not self.client or not self.client.wireless_get_enabled():
            return
        self.last_scan = time.monotonic()
        if _button:
            self.error = ""
        for device in self.devices():
            if not device.get_managed() or device.get_state() < NM.DeviceState.DISCONNECTED:
                continue
            device.request_scan_async(self.request, self.scanned)

    def scanned(self, device, result):
        if self.request.is_cancelled():
            return
        try:
            device.request_scan_finish(result)
        except GLib.Error:
            # Previously discovered networks can still be displayed and selected.
            pass
        self.refresh()

    def refresh(self):
        choices = self.devices()
        enabled = self.client.wireless_get_enabled()
        self.wifi.handler_block(self.wifi_handler)
        self.wifi.set_state(enabled)
        self.wifi.set_active(enabled)
        self.wifi.handler_unblock(self.wifi_handler)
        self.wifi.set_sensitive(not self.busy and bool(choices) and self.client.wireless_hardware_get_enabled())
        self.rescan.set_sensitive(not self.busy and bool(choices) and enabled)

        connectivity = self.client.get_connectivity()
        status = self.client.get_state()
        if not self.client.get_nm_running():
            message = self.tr("Сетевые настройки недоступны.", "Network settings are unavailable.")
        elif status == NM.State.CONNECTING:
            message = self.tr("Настройка сети…", "Setting up network…")
        elif status in (NM.State.CONNECTED_LOCAL, NM.State.CONNECTED_SITE, NM.State.CONNECTED_GLOBAL) and not self.client.connectivity_check_get_enabled():
            message = self.tr("Сеть подключена. Проверка интернета отключена.", "Connected. Internet checks are disabled.")
        elif connectivity == NM.ConnectivityState.FULL:
            message = self.tr("Интернет подключён.", "Internet connected.")
        elif connectivity == NM.ConnectivityState.PORTAL:
            message = self.tr("Эта сеть требует подтверждения доступа.", "This network requires sign-in.")
        elif status in (NM.State.CONNECTED_LOCAL, NM.State.CONNECTED_SITE, NM.State.CONNECTED_GLOBAL):
            message = self.tr("Сеть подключена. Доступ в Интернет не подтверждён.",
                              "Network connected. Internet access has not been confirmed.")
        else:
            message = self.tr("Активного подключения пока нет.", "There is no active connection.")
        self.status.set_text(message)

        notice = self.error or wifi_issue(choices, self.tr)
        if self.pending:
            left = max(0, int(self.deadline - time.monotonic() + 0.99))
            notice = self.tr(f"Подключение · осталось до {left} с", f"Connecting · up to {left} s left")
        elif self.busy:
            notice = self.tr("Отключение…", "Disconnecting…")
        self.notice.set_text(notice)
        self.notice.set_visible(bool(notice))
        if not choices:
            empty = self.tr("Адаптер Wi-Fi не найден.", "No Wi-Fi adapter was found.")
        elif not enabled:
            empty = self.tr("Wi-Fi выключен.", "Wi-Fi is off.")
        else:
            empty = self.tr("Нет доступных сетей Wi-Fi.", "No Wi-Fi networks are available.")
        self.placeholder.set_text(empty)

        if not enabled:
            self.cache.clear()
        now = time.monotonic()
        live = available(choices) if enabled else {}
        if enabled and choices and not live and not self.busy and now - self.last_scan >= 15:
            self.scan()
        points, stale = retain_scan(self.cache, live, now)
        selected = self.networks.get_selected_row()
        selection = selected.key if selected else None
        records = sorted(points.items(), key=lambda item: (
            not item[1][2], -((item[1][1].get_strength() + 24) // 25), item[0][0], item[0][2]
        ))
        signature = tuple((key, key in stale, device.get_path(), point.get_path(), connected, (point.get_strength() + 24) // 25)
                          for key, (device, point, connected) in records)
        if signature != getattr(self, "signature", None):
            self.signature = signature
            for child in self.networks.get_children():
                child.destroy()
            for key, (device, point, connected) in records:
                row = Gtk.ListBoxRow()
                row.key, row.device, row.point, row.connected = key, device, point, connected
                content = Gtk.Box(spacing=8)
                content.get_style_context().add_class("applecy-action-row")
                identity = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                identity.add(label(key[0].decode("utf-8", errors="replace")))
                band = point.get_frequency() / 1000
                identity.add(label(f"{adapter_label(device)}  ·  {band:.1f} GHz", subtitle=True))
                content.pack_start(identity, True, True, 0)
                strength = (point.get_strength() + 24) // 25
                signal = Gtk.Image.new_from_icon_name(
                    ("network-wireless-signal-none-symbolic", "network-wireless-signal-weak-symbolic",
                     "network-wireless-signal-ok-symbolic", "network-wireless-signal-good-symbolic",
                     "network-wireless-signal-excellent-symbolic")[strength],
                    Gtk.IconSize.MENU
                )
                if key in stale:
                    row.set_sensitive(False)
                    content.pack_end(label(self.tr("Поиск…", "Searching…"), subtitle=True), False, False, 0)
                elif connected:
                    content.pack_end(label(self.tr("Подключено", "Connected"), subtitle=True), False, False, 0)
                content.pack_end(signal, False, False, 0)
                if key[1]:
                    content.pack_end(Gtk.Image.new_from_icon_name("changes-prevent-symbolic", Gtk.IconSize.MENU),
                                     False, False, 0)
                row.add(content)
                self.networks.add(row)
                if key == selection:
                    self.networks.select_row(row)
            self.networks.show_all()
        self.selection_changed(self.networks, self.networks.get_selected_row())
        return GLib.SOURCE_CONTINUE

    def selection_changed(self, _list, row):
        if self.pending:
            self.action.set_sensitive(True)
            self.action.set_label(self.tr("Отменить", "Cancel"))
            return
        self.action.set_sensitive(row is not None and row.get_sensitive() and not self.busy)
        self.action.set_label(self.tr("Отключиться", "Disconnect") if row and row.connected else
                              self.tr("Подключиться", "Connect"))

    def connection_error(self):
        self.error = self.tr("Не удалось изменить подключение. Проверь пароль и параметры сети.",
                             "Could not change the connection. Check its password and settings.")

    def start_attempt(self, profile, device, point, key, new=False):
        token = self.pending = Gio.Cancellable()
        self.busy = True
        self.deadline = time.monotonic() + 35
        self.timeout_id = GLib.timeout_add(35000, self.cancel_attempt, True)
        start = self.client.add_and_activate_connection_async if new else self.client.activate_connection_async
        finish = self.client.add_and_activate_connection_finish if new else self.client.activate_connection_finish
        start(profile, device, point.get_path(), token,
              lambda client, result: self.finished(finish, result, key, token))
        self.refresh()

    def end_attempt(self):
        if self.activation:
            self.activation.handler_disconnect(self.activation_handler)
            self.activation = None
        if self.pending:
            GLib.source_remove(self.timeout_id)
            self.pending = None
        self.busy = False

    def cancel_attempt(self, expired=False):
        if self.pending:
            active, token = self.activation, self.pending
            self.end_attempt()
            token.cancel()
            if active and active.get_state() == NM.ActiveConnectionState.ACTIVATING:
                self.client.deactivate_connection_async(active, None, None)
            if expired:
                self.error = self.tr("За 35 секунд сеть не ответила. Повторите подключение.",
                                     "Network did not respond within 35 seconds. Retry the connection.")
            if not self.request.is_cancelled():
                self.refresh()
        return GLib.SOURCE_REMOVE

    def finished(self, finish, result, key=None, token=None):
        if self.request.is_cancelled() or token is not self.pending:
            return
        try:
            active = finish(result)
        except GLib.Error as exc:
            self.end_attempt()
            self.failed_key = key
            self.connection_error()
            self.error += " " + exc.message
        else:
            if key and active:
                self.activation = active
                self.activation_handler = active.connect("notify::state", self.activation_changed, key)
                self.activation_changed(active, None, key)
            else:
                self.end_attempt()
        self.refresh()

    def activation_changed(self, active, _property, key):
        state = active.get_state()
        if state == NM.ActiveConnectionState.ACTIVATED:
            self.failed_key = None
        elif state in (NM.ActiveConnectionState.DEACTIVATING, NM.ActiveConnectionState.DEACTIVATED):
            self.failed_key = key
            self.connection_error()
            reason = active.get_state_reason()
            reasons = NM.ActiveConnectionStateReason
            if reason in (reasons.NO_SECRETS, reasons.LOGIN_FAILED):
                self.error = self.tr("Проверьте пароль и подключитесь снова.", "Check the password and reconnect.")
            elif reason == reasons.IP_CONFIG_INVALID:
                self.error = self.tr("Роутер не выдал IP-адрес.", "Router did not assign an IP address.")
            elif reason == reasons.DEVICE_REMOVED:
                self.error = self.tr("Адаптер отключён.", "Adapter removed.")
            else:
                dev = self.client.get_device_by_iface(key[2])
                code = dev.get_state_reason() if dev else None
                if code == NM.DeviceStateReason.SSID_NOT_FOUND:
                    self.error = self.tr("Точка доступа исчезла из зоны видимости.", "Access point out of range.")
                elif code in (NM.DeviceStateReason.IP_CONFIG_UNAVAILABLE, NM.DeviceStateReason.DHCP_FAILED):
                    self.error = self.tr("Не удалось получить IP по DHCP.", "DHCP address unavailable.")
                elif code == NM.DeviceStateReason.SUPPLICANT_TIMEOUT:
                    self.error = self.tr("Точка доступа не ответила при авторизации.", "Authentication timed out.")
                else:
                    self.error = self.tr("Соединение прервано", "Connection interrupted") + f" (NM {int(reason)}/{int(code or 0)})"
            self.error += " · " + key[2]
        else:
            return
        self.end_attempt()
        self.refresh()

    def connect_selected(self):
        row = self.networks.get_selected_row()
        if not row or not row.get_sensitive() or self.busy:
            return

        self.error = ""
        if row.connected:
            active = row.device.get_active_connection()
            if active:
                self.busy = True
                self.client.deactivate_connection_async(active, self.request, lambda client, result:
                    self.finished(client.deactivate_connection_finish, result))
                self.refresh()
            return

        raw, protection, _iface = row.key
        for profile in row.device.filter_connections(self.client.get_connections()):
            setting = profile.get_setting_wireless()
            if (row.key != self.failed_key or protection == "profile") and (
                setting and row.point.connection_valid(profile) and setting.get_ssid() and setting.get_ssid().get_data() == raw
            ):
                self.start_attempt(profile, row.device, row.point, row.key)
                return

        if protection == "profile":
            self.error = self.tr("Для этой сети нужен предварительно настроенный профиль.",
                                 "This network requires a preconfigured profile.")
            self.refresh()
            return

        network_name = raw.decode("utf-8", errors="replace")
        password = None
        if protection in ("wpa-psk", "sae"):
            password = ask_text(self.get_toplevel(), "Wi-Fi Password", network_name + " · " + adapter_label(row.device),
                                password=True)
            if password is None:
                return
            if (protection == "wpa-psk" and not (
                8 <= len(password.encode("utf-8")) <= 63 or
                len(password) == 64 and all(char in "0123456789abcdefABCDEF" for char in password)
            )) or (protection == "sae" and not password):
                self.error = self.tr("Введи действительный пароль сети.", "Enter a valid network password.")
                self.refresh()
                return

        connection = profile_for(network_name, raw, protection, password)
        if self.request.is_cancelled():
            return
        current = available(self.devices()).get(row.key)
        if not current:
            self.error = self.tr("Сеть пропала. Обновите список.", "Network disappeared. Refresh the list.")
            self.refresh()
            return
        device, point, connected = current
        if connected:
            self.refresh()
            return
        if adapter_label(device).startswith("USB"):
            connection.get_setting_wireless().props.powersave = NM.SettingWirelessPowersave.DISABLE
        self.start_attempt(connection, device, point, row.key, new=True)
