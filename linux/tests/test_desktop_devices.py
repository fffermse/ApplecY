"""Run under the Averon GTK/libnm runtime. No network or display required."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'iso/includes.chroot/usr/local/lib/applecy'))
from applecy_network import wifi_issue, NetworkPane, retain_scan, available, profile_for, GLib, NM, SECURITY_FLAGS
from averon_games import command


class DesktopDevices(unittest.TestCase):
    def test_adapter_selection(self):
        def device(name, strengths):
            adapter = Mock()
            adapter.get_iface.return_value = name
            adapter.get_active_access_point.return_value = None
            points = []
            for strength in strengths:
                point = Mock()
                point.get_ssid.return_value = GLib.Bytes.new(b'Same network')
                point.get_strength.return_value = strength
                point.get_wpa_flags.return_value = 0
                point.get_rsn_flags.return_value = SECURITY_FLAGS.KEY_MGMT_PSK
                points.append(point)
            adapter.get_access_points.return_value = points
            return adapter
        usb = device('wlx123', [25, 82])
        builtin = device('wlan0', [93])
        points = available([builtin, usb])
        self.assertEqual(len(points), 2)
        dev, point, connected = points[b'Same network', 'wpa-psk', 'wlx123']
        self.assertIs(dev, usb)
        self.assertEqual(point.get_strength(), 82)
        self.assertFalse(connected)
        usb.get_active_access_point.return_value = point
        usb.get_state.return_value = NM.DeviceState.CONFIG
        self.assertFalse(next(iter(available([usb]).values()))[2])
        usb.get_state.return_value = NM.DeviceState.ACTIVATED
        self.assertTrue(next(iter(available([usb]).values()))[2])

    def test_route_and_dns(self):
        def tr(ru, en):
            return en
        device = Mock()
        device.get_state.return_value = NM.DeviceState.ACTIVATED
        active = device.get_active_connection.return_value
        active.get_default.return_value = active.get_default6.return_value = False
        self.assertIn('default route', wifi_issue([device], tr))
        active.get_default.return_value = True
        active.get_ip6_config.return_value = None
        config = active.get_ip4_config.return_value
        config.get_nameservers.return_value = []
        self.assertIn('DNS', wifi_issue([device], tr))
        config.get_nameservers.return_value = ['192.168.1.1']
        self.assertFalse(wifi_issue([device], tr))

    def test_scan_gap(self):
        cache = {}
        key = (b'AP', None, 'wlx123')
        live = {key: (Mock(), Mock(), True)}
        self.assertEqual(retain_scan(cache, live, 2), (live, set()))
        shown, stale = retain_scan(cache, {}, 12)
        self.assertEqual(stale, {key})
        self.assertFalse(shown[key][2])
        self.assertEqual(retain_scan(cache, live, 14), (live, set()))
        self.assertEqual(retain_scan(cache, {}, 30), ({}, set()))

    def test_activation_timeout_and_late_result(self):
        panel = Mock()
        panel.tr = lambda ru, en: ru
        panel.request.is_cancelled.return_value = False
        panel.end_attempt = lambda: NetworkPane.end_attempt(panel)
        NetworkPane.start_attempt(panel, Mock(), Mock(), Mock(), ('AP', None, 'wlx'))
        token = panel.pending
        active = panel.activation
        active.get_state.return_value = NM.ActiveConnectionState.ACTIVATING
        NetworkPane.cancel_attempt(panel, True)
        self.assertTrue(token.is_cancelled())
        self.assertFalse(panel.busy)
        self.assertIn("35", panel.error)
        panel.client.deactivate_connection_async.assert_called_once_with(active, None, None)
        late = Mock()
        NetworkPane.finished(panel, late, Mock(), 'AP', token)
        late.assert_not_called()

    def test_windowed_games(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            command('neverball', 1280, 720, home, True)
            self.assertEqual((home / '.neverball/neverballrc').read_text().splitlines(),
                             ['fullscreen 0', 'width 1024', 'height 540'])
            command('lbreakouthd', 1280, 720, home, True)
            self.assertIn('mode=1', (home / '.lbreakouthd/lbreakouthd.conf').read_text())
            self.assertIn('-window', command('freedoom1', 1280, 720, home, True))

    def test_personal_networks(self):
        for mode in ('wpa-psk', 'sae', 'owe', None):
            password = 'wifi-test' if mode in ('wpa-psk','sae') else None
            profile = profile_for('Demo', b'Demo', mode, password)
            self.assertTrue(profile.verify())
            self.assertEqual(profile.get_setting_connection().get_num_permissions(), 1)

    def test_game_video_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            command('neverball', 1920, 1080, home)
            path = home / '.neverball/neverballrc'
            path.write_text(path.read_text()+'camera 2\n')
            command('neverball', 1024, 768, home)
            self.assertEqual(path.read_text(), 'fullscreen 1\nwidth 1024\nheight 768\ncamera 2\n')
            command('lbreakouthd', 1366, 768, home)
            self.assertIn('mode=0', (home / '.lbreakouthd/lbreakouthd.conf').read_text())
            for game in ('freedoom1','freedoom2'):
                args = command(game, 1366, 768, home)
                self.assertIn('-fullscreen', args)
                self.assertIn('/usr/share/games/doom/'+game+'.wad', args)
            with self.assertRaises(ValueError):
                command('unknown', 800, 600, home)


if __name__ == '__main__':
    unittest.main()
