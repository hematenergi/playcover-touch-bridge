"""Offline checks. No phone, running game, developer account or user files required."""
import contextlib
import io
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import host
import launcher


class LauncherTests(unittest.TestCase):
    def test_browser_disconnect_closes_keepalive(self):
        handler = object.__new__(host.Handler)
        handler.rfile = Mock()
        handler.rfile.readline.side_effect = ConnectionResetError
        handler.close_connection = False
        handler.handle_one_request()
        self.assertTrue(handler.close_connection)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.games = self.root / 'Applications'
        self.hsr = self.make_game(launcher.HSR, 'hkrpg')
        self.output = io.StringIO()
        redirect = contextlib.redirect_stdout(self.output)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def make_game(self, key, name):
        folder = self.games / (key + '.app')
        folder.mkdir(parents=True)
        (folder / 'Info.plist').write_bytes(plistlib.dumps(
            {'CFBundleExecutable': name}, fmt=plistlib.FMT_BINARY))
        app = folder / name
        app.touch(mode=0o755)
        return app

    def test_storage_first_launch_and_internal(self):
        launcher.check_storage(launcher.HSR, self.root)
        documents = self.root / launcher.HSR / 'Data/Documents'
        self.assertFalse(documents.exists())
        documents.mkdir(parents=True)
        launcher.check_storage(launcher.HSR, self.root)

    def test_storage_disconnect_reconnect_and_read_only(self):
        documents = self.root / launcher.HSR / 'Data/Documents'
        documents.parent.mkdir(parents=True)
        target = self.root / 'External Drive'
        documents.symlink_to(target)
        with self.assertRaisesRegex(SystemExit, 'Reconnect'):
            launcher.check_storage(launcher.HSR, self.root)
        self.assertFalse(target.exists())
        self.assertTrue(documents.is_symlink())
        target.mkdir()
        launcher.check_storage(launcher.HSR, self.root)
        with patch('launcher.os.access', return_value=False):
            with self.assertRaisesRegex(SystemExit, 'permissions'):
                launcher.check_storage(launcher.HSR, self.root)

    def test_discovery_filters_broken_bundles(self):
        self.make_game('bad', 'binary').chmod(0o644)
        self.make_game('invalid', 'file').with_name('Info.plist').write_bytes(b'invalid')
        other = self.make_game('escape', 'file')
        other.with_name('Info.plist').write_bytes(plistlib.dumps({'CFBundleExecutable': str(self.hsr)}))
        self.assertEqual(launcher.games(self.games), {launcher.HSR: self.hsr})
        self.assertEqual(launcher.pick_game(launcher.games(self.games)), self.hsr)

    def test_explicit_choice_and_missing_game(self):
        app = self.make_game('example.game', 'Game Name')
        found = launcher.games(self.games)
        self.assertEqual(launcher.pick_game(found, 'example.game.app'), app)
        self.assertEqual(launcher.pick_game(found, 'example.game'), app)
        with self.assertRaises(SystemExit):
            launcher.pick_game(found, 'missing')
        with self.assertRaises(SystemExit):
            launcher.pick_game({})

    @patch('sys.stdin.isatty', return_value=True)
    def test_menu_retries_and_defaults_to_hsr(self, _):
        app = self.make_game('a.game', 'Game')
        found = launcher.games(self.games)
        with patch('builtins.input', side_effect=['0', 'invalid', '1', '']):
            self.assertEqual(launcher.pick_game(found), app)
            self.assertEqual(launcher.pick_game(found), self.hsr)

    @patch('sys.stdin.isatty', return_value=False)
    def test_unattended_no_guess(self, _):
        self.make_game('example', 'Game')
        found = launcher.games(self.games)
        self.assertEqual(launcher.pick_game(found), self.hsr)
        with self.assertRaises(SystemExit):
            launcher.pick_game({'a': self.hsr, 'b': self.hsr})

    @patch('launcher.shutil.which', return_value='/tools/adb')
    @patch('launcher.subprocess.run')
    def test_usb_only(self, run, _):
        run.side_effect = [Mock(returncode=0, stdout='wired\n'),
                           Mock(returncode=0, stdout='package:chrome', stderr='')]
        self.assertEqual(launcher.usb_phone(), 'wired')
        self.assertEqual(run.call_args_list[0].args[0], ['adb', '-d', 'get-serialno'])
        self.assertEqual(run.call_args.args[0][:3], ['adb', '-s', 'wired'])

    @patch('launcher.shutil.which', return_value='/tools/adb')
    @patch('launcher.subprocess.run')
    def test_phone_failure_before_build(self, run, _):
        run.return_value = Mock(returncode=1, stdout='')
        with self.assertRaisesRegex(SystemExit, 'USB'):
            launcher.usb_phone()
        for message in ('unauthorized', 'offline'):
            run.side_effect = [Mock(returncode=0, stdout='wired'),
                               Mock(returncode=1, stdout='', stderr=message)]
            with self.assertRaises(SystemExit):
                launcher.usb_phone()

    @patch('host.build')
    @patch('launcher.usb_phone', return_value='wired')
    def test_read_only_commands(self, phone, build):
        with patch.object(launcher, 'APPS', self.games), patch.dict(os.environ, PLAYTOUCH_APP=''), \
                patch('launcher.shutil.which', return_value='/usr/bin/xcrun'), \
                patch('launcher.subprocess.run', return_value=Mock(returncode=0)), \
                patch('sys.platform', 'darwin'), patch('os.uname', return_value=Mock(machine='arm64')):
            for flag in ('--list-games', '--check'):
                with patch('sys.argv', ['host.py', flag]), self.assertRaises(SystemExit) as result:
                    host.main()
                self.assertEqual(result.exception.code, 0)
            build.assert_not_called()
            phone.assert_called_once()
            self.assertIn(launcher.HSR, self.output.getvalue())

    def test_game_exits_during_launch(self):
        with patch.object(host, 'BUILD', self.root), patch.object(host, 'build'), \
                patch.object(host, 'preflight', return_value=(self.hsr, 'test')), \
                patch.object(host, 'native', side_effect=OSError), \
                patch('host.subprocess.run', return_value=Mock(returncode=1)), \
                patch('host.subprocess.Popen') as launch, patch('host.time.sleep') as sleep:
            launch.return_value.poll.return_value = 1
            with self.assertRaisesRegex(SystemExit, 'Game exited'):
                host.main()
            self.assertEqual(launch.call_args.args[0], [str(self.hsr), '-ApplePersistenceIgnoreState', 'YES'])
            sleep.assert_not_called()

    def test_reverse_cleanup_on_chrome_failure(self):
        server = Mock()
        with patch('host.native') as native, patch('host.threading.Thread'), \
                patch('host.subprocess.run') as run, patch('host.stopping'):
            run.side_effect = [Mock(), Mock(returncode=1), Mock()]
            with self.assertRaisesRegex(SystemExit, 'Chrome'):
                host.serve_usb(server, 'wired', {})
            commands = [call.args[0] for call in run.call_args_list]
            self.assertIn('--no-rebind', commands[0])
            self.assertIn('com.android.chrome', commands[1])
            self.assertEqual(commands[2], ['adb','-s','wired','reverse','--remove','tcp:19470'])
            server.server_close.assert_called_once()
            native.assert_called_once_with({'op':'reset'})

    def test_busy_tunnel_is_preserved(self):
        with patch('host.native'), patch('host.stopping'), patch('host.subprocess.run') as run:
            run.side_effect = subprocess.CalledProcessError(1, ['adb'])
            with self.assertRaises(subprocess.CalledProcessError):
                host.serve_usb(Mock(), 'wired', {})
            self.assertEqual(run.call_count, 1)
