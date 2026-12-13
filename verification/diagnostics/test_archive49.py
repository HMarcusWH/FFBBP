"""Disposable Git and parser fixtures also run when historical ZIPs are offline."""
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location('archive', Path(__file__).with_name('archive49.py'))
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)
kit = archive.kit


def zipped(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buffer.getvalue()


class Archives(unittest.TestCase):
    def setUp(self):
        self.payload = zipped({'lake-manifest.json': b'lock', 'example.log': b'result'})
        self.records = [dict(role=role, run=n, artifact=n+100, bytes=len(self.payload),
                             digest='sha256:'+kit.sha(self.payload)) for n, role in enumerate(kit.ROLES)]
        self.files = {archive.filename(r): self.payload for r in self.records}

    def test_six_parsers_and_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, data in self.files.items():
                (root/name).write_bytes(data)
            meta = {'archives': self.records}
            with patch.object(kit, 'reviewed_bytes', return_value=json.dumps(meta).encode()):
                logs = kit.archives(root, meta, b'lock')
                self.assertEqual(list(logs), kit.ROLES)
                self.assertTrue(all(v['example.log'] == b'result' for v in logs.values()))
                with self.assertRaisesRegex(ValueError, 'lockfile'):
                    kit.archives(root, meta, b'other')

    def test_membership_and_content(self):
        for changed in ({**self.files, '../x': b'x'}, {}, {**self.files, 'ci0.zip': b''},
                        {**self.files, 'ci2.zip': b'x'*len(self.payload)}):
            with self.assertRaises(ValueError):
                archive.unpack_rotated(zipped(changed), self.records)

    def test_restore_with_colliding_default_branches(self):
        # A local two-tip bundle exercises the real Git fetch without hosted data.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive.command(root, 'init', '-q', '--initial-branch=fixture')
            commit = ('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                      'commit', '--no-gpg-sign', '-qm')
            archive.command(root, *commit, 'analytical fixture', '--allow-empty')
            analytical = archive.command(root, 'rev-parse', 'HEAD')
            verifier = root/'verification/diagnostics/verify_mathematics.sh'
            verifier.parent.mkdir(parents=True)
            verifier.write_text('git rev-parse HEAD > verified-head\n')
            archive.command(root, 'add', '--', str(verifier))
            archive.command(root, *commit, 'accepted fixture')
            with patch.object(archive, 'ROOT', root), patch.object(kit, 'ANALYTICAL', analytical):
                head = archive.create_bundle(root/archive.BUNDLE)
                for default in ('accepted', 'analytical'):
                    with self.subTest(default=default), patch.dict(
                            'os.environ', GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='init.defaultBranch',
                            GIT_CONFIG_VALUE_0=default):
                        output = root/default
                        archive.exercise(root, head, output)
                        self.assertEqual((output/'verified-head').read_text().strip(), head)
                        self.assertEqual(archive.command(output, 'branch', '--show-current'), '')
                        self.assertEqual(archive.command(output, 'rev-parse', 'accepted'), head)
                        self.assertEqual(archive.command(output, 'rev-parse', 'analytical'), analytical)

    def test_corrupt_rotated_copy_falls_back_to_intact_copy(self):
        rows = [dict(id=k, name=archive.ROTATION, expired=False, size_in_bytes=9999,
                     workflow_run={'head_branch': 'main'}) for k in (1, 2)]
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            for name, data in self.files.items():
                z.writestr(name, data)
        bad = bytearray(buffer.getvalue())
        # The reserved compression block type forces an invalid deflate stream.
        bad[30 + len('ci0.zip')] |= 6
        def request(path):
            if '?' in path:
                return json.dumps({'artifacts':rows}).encode()
            if path == 'artifacts/1/zip':
                return bytes(bad)
            self.assertEqual(path, 'artifacts/2/zip')
            return buffer.getvalue()
        self.assertEqual(archive.retrieve(self.records, request), self.files)

    def test_retention_and_fallback(self):
        row = dict(id=29, name=archive.ROTATION, expired=False, size_in_bytes=9999,
                   workflow_run={'head_branch': 'main'})
        def request(path):
            if path.startswith('artifacts?'):
                return json.dumps({'artifacts':[row]}).encode()
            if path == 'artifacts/29/zip':
                return zipped(self.files)
            return self.payload
        self.assertEqual(archive.retrieve(self.records, request), self.files)
        row['expired'] = True
        self.assertEqual(archive.retrieve(self.records, request), self.files)
        with self.assertRaises(ValueError):
            archive.retrieve(self.records, lambda p: request(p) if '?' in p else b'corrupt')


if __name__ == '__main__':
    unittest.main()
