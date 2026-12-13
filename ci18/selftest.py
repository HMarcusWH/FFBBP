"""Offline runner controls. Does not launch a guest or import solver code."""
import base64
import contextlib
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch
import verify as v


class InputControls(unittest.TestCase):
    def test_r8_pending_identities(self):
        # R8 display names replace parameters with one-based ordinals. Compare
        # the underlying identity digests, including the original parameters.
        snapshot = v.HERE.parent / 'runtime/evidence/r8/identities.csv'
        with snapshot.open(encoding='ascii', newline='') as f:
            rows = [row for row in csv.DictReader(f) if row['selection'] == 'strict']
        self.assertEqual([row['frozen_identity_sha256'] for row in rows],
                         [v.sha(key.encode()) for key in v.check_plan()])
        for row in rows:
            self.assertEqual(row['selected_outcome'], 'pending')
            self.assertEqual(row['r6_outcome'], 'pending')

    def test_kernel_security_snapshot(self):
        name, = [line.split('/')[-1] for line in (v.HERE / 'debian.sha256').read_text().splitlines()
                 if 'pkgs/linux-image-' in line]
        payload = b'simulated kernel'
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            path = Path(directory) / name
            with patch.object(fetch.urllib.request, 'urlopen', side_effect=[
                    OSError(), OSError(), io.BytesIO(b'wrong hash'), io.BytesIO(payload)]) as read:
                fetch.obtain(path, v.sha(payload))
            self.assertEqual(path.read_bytes(), payload)
            piece = 'pool/main/l/linux-signed-amd64/' + name
            security = 'pool/updates/main/l/linux-signed-amd64/' + name
            self.assertEqual([call.args[0] for call in read.call_args_list], [
                'https://deb.debian.org/debian/' + piece,
                'https://snapshot.debian.org/archive/debian/20261211T020000Z/' + piece,
                'https://security.debian.org/debian-security/' + security,
                'https://snapshot.debian.org/archive/debian-security/20261211T020000Z/' + security,
            ])


class ReaderControls(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)

    def simulate(self, group, *, mark=None, repeat=False, wrong=False, changed_source=False):
        folder = self.root / group
        folder.mkdir()
        meta = v.identity(group, 'b' * 64 if changed_source else 'a' * 64)
        build = dict(identity=meta, source_files=3, readback_members=10,
                     iso_sha256='1'*64, initrd_sha256='2'*64, inventory_sha256='3'*64)
        (folder / 'build.json').write_text(json.dumps(build))
        (folder / 'boot.exit').write_text('1\n')
        (folder / 'bochsrc').write_text('reader control only')
        (folder / 'console.log').write_text('\n'.join([
            '=' * 72, 'Bochs is exiting with the following message:',
            '[ACPI  ] ACPI control: soft power off', '=' * 72]))
        (folder / 'shutdown.log').write_text(
            '987p[ACPI  ] >>PANIC<< ACPI control: soft power off\n'
            '987i[SIM   ] quit_sim called with exit code 1\n')
        tests = meta['identities'].copy()
        if repeat:
            tests[1] = tests[0]
        if wrong:
            tests[1] = v.selection('c')[0][0]
        root = ET.Element('testsuites')
        suite = ET.SubElement(root, 'testsuite', tests=str(len(tests)),
                              failures=str(int(mark == 'failure')),
                              errors=str(int(mark == 'error')),
                              skipped=str(int(mark == 'skipped')))
        for key in tests:
            cls, name = key.split('::')
            child = ET.SubElement(suite, 'testcase', classname=cls, name=name)
        if mark:
            ET.SubElement(child, mark)
        status = int(mark in ('error', 'failure'))
        encoded = base64.b64encode(ET.tostring(root)).decode()
        profile = dict(machine='x86_64', simd=['AVX512_SKX'], python='3.13.5 (reader control)',
                       scipy='1.17.0', pytest='9.0.2', numpy='2.3.5', blas=v.BLAS)
        lines = ['START STRICT', 'IDENTITY ' + v.sha(v.canonical(meta)),
                 'ARITHMETIC ' + json.dumps(profile), f'STATUS strict {status}',
                 'START strict tests.xml', encoded, 'END strict tests.xml', 'FINISHED',
                 '[   1.0] reboot: Power down']
        (folder / 'serial.log').write_bytes(('\r\n'.join(lines)+'\r\n').encode())
        return folder

    def test_partition(self):
        for group in v.GROUPS:
            v.verify(group, self.simulate(group), True)
        self.assertEqual(v.aggregate(self.root)['counts'], {'passed':18})

    def test_foreign_checkout(self):
        for group in v.GROUPS:
            v.verify(group, self.simulate(group), True)
        with patch.object(v, 'sources', return_value={'another.py': '0' * 64}):
            with self.assertRaisesRegex(ValueError, 'checkout differs'):
                v.aggregate(self.root, self.root)

    def test_nonpass(self):
        for group, mark, outcome in [('a', 'failure', 'failed'), ('b', 'skipped', 'skipped'),
                                     ('c', 'error', 'error')]:
            with self.subTest(mark=mark):
                result = v.verify(group, self.simulate(group, mark=mark), True)
                self.assertFalse(result['passed'])
                self.assertEqual(result['counts'][outcome], 1)
        joined = v.aggregate(self.root)
        self.assertFalse(joined['passed'])
        self.assertEqual(joined['counts'], {'passed': 15, 'failed': 1, 'skipped': 1, 'error': 1})

    def test_missing_record(self):
        folder = self.simulate('a')
        (folder / 'boot.exit').unlink()
        with self.assertRaisesRegex(v.VerificationError, 'group a: missing boot.exit'):
            v.verify('a', folder, True)

    def test_power_down_in_payload_after_success(self):
        # The original hosted run had status 0 and normal ACPI shutdown, but
        # the final kernel message split the queued base64 before FINISHED.
        folder = self.simulate('c')
        serial = folder / 'serial.log'
        start = b'START strict tests.xml\r\n'
        before, payload = serial.read_bytes().split(start)
        self.assertIn(b'STATUS strict 0', before)
        serial.write_bytes(before + start + payload[:100] +
                           b'[   30.043345] reboot: Power down\r\nIi')
        with self.assertRaisesRegex(v.VerificationError, 'guest power down'):
            v.verify('c', folder, True)
        self.assertFalse((folder / 'tests.xml').exists())
        self.assertFalse((folder / 'result.json').exists())

    def test_cli_diagnostic(self):
        folder = self.simulate('c')
        serial = folder / 'serial.log'
        serial.write_bytes(serial.read_bytes().replace(b'1.17.0', b'untrusted input'))
        result = subprocess.run([sys.executable, '-I', '-B', v.HERE / 'verify.py',
                                 '--group', 'c', folder, '--export'],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('group c: guest requires scipy 1.17.0', result.stderr)
        self.assertNotIn('untrusted input', result.stderr)
        self.assertFalse((folder / 'result.json').exists())

    def test_repeated_case(self):
        with self.assertRaises(ValueError):
            v.decode('a',self.simulate('a',repeat=True))

    def test_other_group(self):
        with self.assertRaises(ValueError):
            v.decode('b',self.simulate('b',wrong=True))

    def test_mixed_source(self):
        for group in v.GROUPS:
            v.verify(group,self.simulate(group,changed_source=group=='b'),True)
        with self.assertRaises(ValueError):
            v.aggregate(self.root)

    def test_changed_receipt(self):
        folder = self.simulate('a')
        v.verify('a',folder,True)
        (folder / 'tests.xml').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            v.verify('a',folder)

    def test_driver_and_profile(self):
        folder = self.simulate('a')
        for filename, old, new in [
                ('boot.exit','1','137'), ('boot.exit','1','0'),
                ('shutdown.log','987i','999i'), ('console.log','power off','panic'),
                ('serial.log','Power down','reset'), ('serial.log','FINISHED','NOT FINISHED'),
                ('serial.log','IDENTITY ','IDENTITY 0'), ('serial.log','AVX512_SKX','AVX2'),
                ('serial.log','SkylakeX','Haswell'), ('serial.log','3.13.5','3.13.4'),
                ('serial.log','STATUS strict 0','STATUS strict 1')]:
            with self.subTest(field=old, replacement=new):
                path = folder / filename
                saved = path.read_bytes()
                path.write_bytes(saved.replace(old.encode(), new.encode(), 1))
                with self.assertRaises(ValueError):
                    v.decode('a',folder)
                path.write_bytes(saved)


if __name__ == '__main__':
    unittest.main()
