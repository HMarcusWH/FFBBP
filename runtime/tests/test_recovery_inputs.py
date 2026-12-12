"""Small refusal cases for the two recovery interfaces."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import ffbbp_build as build
from regression import native_inputs as native


class Recovery(unittest.TestCase):
    def test_bad_previous_manifest_cannot_publish(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/'pkg'
            (folder/'previous').mkdir(parents=True)
            out=Path(work)/'previous'
            with zipfile.ZipFile(folder/'previous/delta.zip','w') as archive:
                archive.writestr('MANIFEST.json',b'{}')
            with patch.object(build,'ROOT',folder), self.assertRaisesRegex(ValueError,'wrong previous manifest'):
                build.stage_previous(out)
            self.assertFalse(out.exists())

    def test_existing_or_internal_output_refused(self):
        with tempfile.TemporaryDirectory() as work:
            old=Path(work)/'source'
            old.write_bytes(b'keep')
            for p in (old, ROOT/'new_output'):
                with self.assertRaises(ValueError):
                    build.stage_previous(p)
                with self.assertRaises(ValueError):
                    native.prepare(old,[old,old],p)
            self.assertEqual(old.read_bytes(),b'keep')

    def test_archive_or_part_mismatch_cannot_publish(self):
        with tempfile.TemporaryDirectory() as work:
            raw=Path(work)/'wrong'
            raw.write_bytes(b'no package')
            for parts in ([raw],[raw,raw],[raw,raw,raw]):
                with self.assertRaises(ValueError):
                    native.prepare(raw,parts,Path(work)/'output')
            self.assertFalse((Path(work)/'output').exists())

    def test_archive_byte_identity_and_missing_dependency(self):
        with self.assertRaises(ValueError):
            native.verified(b'other',native.BYTE)
        check=native.package_versions({'ffbbp-nonexistent-dependency-for-test':'0'})
        self.assertEqual(next(iter(check.values())),dict(required='0',observed=None,matches=False))
