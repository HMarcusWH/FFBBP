"""Ephemeral parser controls only. Does not launch a guest or import project code."""
import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify as v


class ReaderControls(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)

    def simulate(self, group, *, skip=False, repeat=False, wrong=False, changed_source=False):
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
        suite = ET.SubElement(root, 'testsuite', tests=str(len(tests)), failures='0',
                              errors='0', skipped=str(int(skip)))
        for key in tests:
            cls, name = key.split('::')
            child = ET.SubElement(suite, 'testcase', classname=cls, name=name)
        if skip:
            ET.SubElement(child, 'skipped')
        encoded = base64.b64encode(ET.tostring(root)).decode()
        profile = dict(machine='x86_64', simd=['AVX512_SKX'], python='3.13.5 (reader control)',
                       scipy='1.17.0', pytest='9.0.2', numpy='2.3.5', blas=v.BLAS)
        lines = ['START STRICT', 'IDENTITY ' + v.sha(v.canonical(meta)),
                 'ARITHMETIC ' + json.dumps(profile), 'STATUS strict 0',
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
        from unittest.mock import patch
        with patch.object(v, 'sources', return_value={'another.py': '0' * 64}):
            with self.assertRaisesRegex(ValueError, 'checkout differs'):
                v.aggregate(self.root, self.root)

    def test_nonpass(self):
        self.assertFalse(v.verify('b', self.simulate('b', skip=True), True)['passed'])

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
