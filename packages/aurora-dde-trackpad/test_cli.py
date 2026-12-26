# SPDX-License-Identifier: GPL-2.0-only
"""Drive the command line front end against a synthetic trackpad.

Needs neither root nor hardware: the helper is copied with its four fixed
paths redirected into a temporary directory, and pkexec is replaced by a
script that records its arguments. Run from the directory holding the sources:

    python3 -B -m unittest -v test_cli
"""

from contextlib import redirect_stderr, redirect_stdout
import importlib.machinery
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REDIRECTED = {
    "Path('/sys/bus/hid/drivers')": 'drivers',
    "Path('/sys/module/hid_magicmouse/parameters')": 'module/parameters',
    "Path('/var/lib/aurora-trackpad')": 'state',
    "Path('/etc/modprobe.d/90-aurora-trackpad.conf')": 'modprobe.d/90-aurora-trackpad.conf',
}


class CliTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = root = Path(sandbox.name)

        source = (HERE / 'aurora-trackpad-click').read_text()
        for original, relative in REDIRECTED.items():
            self.assertEqual(source.count(original), 1, original)
            source = source.replace(original, f'Path({str(root / relative)!r})')
        self.helper = root / 'aurora-trackpad-click'
        self.helper.write_text(source)
        self.helper.chmod(0o755)

        # The same synthetic device as aurora-platform's tests/test_trackpad.py.
        self.params = root / 'module/parameters'
        self.params.mkdir(parents=True)
        (root / 'module/initstate').write_text('live')
        (root / 'state').mkdir()
        (root / 'modprobe.d').mkdir()
        self.level = self.params / 'haptic_click_level'
        self.level.write_text('medium\n')
        (self.params / 'haptic_press').write_text('Y\n')
        (self.params / 'haptic_deep_threshold').write_text('500\n')
        (self.params / 'haptic_deep_keycode').write_text('358\n')
        for driver, node in [('magicmouse', 'pad:1'), ('hid-apple-mtp-haptic', 'actuator:1')]:
            path = root / 'transport' / node
            path.mkdir(parents=True)
            link = root / 'drivers' / driver / node
            link.parent.mkdir(parents=True)
            link.symlink_to(path)
        caps = root / 'transport/pad:1/input/input4/capabilities'
        caps.mkdir(parents=True)
        (caps / 'abs').write_text('400000000000000\n')
        (caps / 'ff').write_text('8000 0\n')

        self.calls = root / 'pkexec.log'
        self.pkexec = root / 'pkexec'
        self.fake_pkexec('exec "$@"')

        loader = importlib.machinery.SourceFileLoader('cli', str(HERE / 'aurora-dde-trackpad'))
        self.cli = importlib.util.module_from_spec(importlib.util.spec_from_loader('cli', loader))
        loader.exec_module(self.cli)
        self.cli.HELPER = str(self.helper)
        self.cli.PKEXEC = str(self.pkexec)
        self.user(1000)

    def fake_pkexec(self, action):
        self.pkexec.write_text(f'#!/bin/sh\necho "$@" >> {self.calls}\n'
                               '[ "$1" = --disable-internal-agent ] || exit 99\n'
                               f'shift\n{action}\n')
        self.pkexec.chmod(0o755)

    def user(self, uid):
        patcher = patch.object(self.cli.os, 'geteuid', return_value=uid)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = self.cli.main(list(args))
        return status, out.getvalue(), err.getvalue()

    def test_status(self):
        for args in ((), ('status',)):
            self.assertEqual(self.run_cli(*args),
                             (0, 'Click level: medium\nForce Click key: info\n', ''))
        status, out, _ = self.run_cli('status', '--json')
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(out), {
            'available': True, 'level': 'medium', 'force': {'live': 'info', 'saved': 'info'},
            'levels': ['light', 'medium', 'firm'], 'keys': ['none', 'info', 'f13']})
        self.assertEqual(self.run_cli('level'), (0, 'medium\n', ''))
        self.assertEqual(self.run_cli('force'), (0, 'info\n', ''))
        self.assertFalse(self.calls.exists())  # reads never go through pkexec

    def test_level_goes_through_pkexec(self):
        self.assertEqual(self.run_cli('level', 'firm'), (0, '', ''))
        self.assertEqual(self.calls.read_text(), f'--disable-internal-agent {self.helper} firm\n')
        self.assertEqual(self.level.read_text(), 'firm\n')
        self.assertEqual((self.root / 'state/level').read_text(), '.AURORA_CLICK_LEVEL=firm\n')
        self.assertEqual(self.run_cli('level'), (0, 'firm\n', ''))

    def test_root_calls_the_helper_directly(self):
        self.user(0)
        self.cli.PKEXEC = str(self.root / 'missing')
        self.assertEqual(self.run_cli('level', 'light'), (0, '', ''))
        self.assertEqual(self.level.read_text(), 'light\n')
        self.assertFalse(self.calls.exists())

    def test_force_key_is_pending(self):
        status, out, err = self.run_cli('force', 'f13')
        self.assertEqual((status, err), (0, ''))
        self.assertIn('stays info until', out)
        self.assertEqual(self.calls.read_text(), f'--disable-internal-agent {self.helper} force-f13\n')
        self.assertEqual((self.root / 'modprobe.d/90-aurora-trackpad.conf').read_text(),
                         '# Managed by aurora-trackpad-click\n'
                         'options hid_magicmouse haptic_deep_keycode=183\n')
        status, out, _ = self.run_cli('status')
        self.assertEqual(status, 0)
        self.assertIn('Force Click key: info (f13 saved', out)
        status, out, _ = self.run_cli('status', '--json')
        self.assertEqual(json.loads(out)['force'], {'live': 'info', 'saved': 'f13'})
        # Selecting the live key again leaves nothing pending.
        self.assertEqual(self.run_cli('force', 'info'), (0, '', ''))

    def test_firmware_owned_clicks(self):
        (self.params / 'haptic_press').write_text('N\n')
        status, out, err = self.run_cli('status')
        self.assertEqual((status, out), (1, ''))
        self.assertIn('Firmware controls clicks', err)
        status, out, _ = self.run_cli('status', '--json')
        self.assertEqual(status, 1)
        self.assertEqual(json.loads(out)['available'], False)
        self.assertEqual(json.loads(out)['reason'], 'Firmware controls clicks')
        self.assertNotEqual(self.run_cli('level', 'firm')[0], 0)
        self.assertEqual(self.level.read_text(), 'medium\n')
        self.assertFalse((self.root / 'state/level').exists())

    def test_force_unavailable_keeps_level(self):
        (self.params / 'haptic_deep_threshold').write_text('0\n')
        status, out, _ = self.run_cli('status')
        self.assertEqual(status, 0)
        self.assertEqual(out, 'Click level: medium\nForce Click key: not available (Deep clicks disabled)\n')
        self.assertNotEqual(self.run_cli('force', 'none')[0], 0)
        self.assertEqual(self.run_cli('level', 'firm'), (0, '', ''))

    def test_not_authorized(self):
        for code in (126, 127):
            self.fake_pkexec(f'exit {code}')
            with self.assertRaises(SystemExit) as caught:
                self.run_cli('level', 'firm')
            self.assertIn('Not authorized', str(caught.exception.code))
        self.assertEqual(self.level.read_text(), 'medium\n')

    def test_only_listed_values(self):
        for args in (('level', 'loud'), ('level', '1'), ('force', '358'), ('force', 'force-f13'),
                     ('level', 'firm', 'extra'), ('silent',)):
            with self.assertRaises(SystemExit) as caught, redirect_stderr(io.StringIO()):
                self.cli.main(list(args))
            self.assertEqual(caught.exception.code, 2)
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.level.read_text(), 'medium\n')


if __name__ == '__main__':
    unittest.main()
