"""Small, disposable parser fixtures also run when historical ZIPs are offline."""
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
