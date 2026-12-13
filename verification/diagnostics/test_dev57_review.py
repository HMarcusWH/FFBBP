"""Exercise the bounded handshake, sanitized environment and truthful derivation."""
from __future__ import annotations

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev57_review as review
import dev57_source


class ReviewControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(review.SOURCE))
        path = review.SOURCE / 'tests/test_n31_governed_worker.py'
        spec = importlib.util.spec_from_file_location('n31_handshake_checks', path)
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def child_marker(self, code, timeout=2.0):
        with subprocess.Popen([sys.executable, '-I', '-B', '-c', code],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=dev57_source.sanitized_environment()) as child:
            try:
                self.module._wait_for_uncommitted(child.stdout, timeout=timeout)
            finally:
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=5)

    def test_partial_marker_has_whole_deadline(self):
        start = time.monotonic()
        with self.assertRaisesRegex(TimeoutError, 'uncommitted handshake'):
            self.child_marker("import sys,time;sys.stdout.write('UNCOM');sys.stdout.flush();time.sleep(3)", timeout=0.15)
        self.assertLess(time.monotonic() - start, 2)

    def test_silent_child_has_whole_deadline(self):
        start = time.monotonic()
        with self.assertRaises(TimeoutError):
            self.child_marker('import time;time.sleep(3)', timeout=0.15)
        self.assertLess(time.monotonic() - start, 2)

    def test_early_eof_and_unexpected_marker_refused(self):
        with self.assertRaisesRegex(RuntimeError, 'exited'):
            self.child_marker('pass')
        with self.assertRaisesRegex(RuntimeError, 'unexpected'):
            self.child_marker("print('WRONG')")

    def test_handshake_size_is_bounded(self):
        with self.assertRaisesRegex(RuntimeError, 'size bound'):
            self.child_marker("import sys,time;sys.stdout.write('X'*80);sys.stdout.flush();time.sleep(3)")

    def test_complete_marker_accepted(self):
        self.child_marker("import time;print('UNCOMMITTED',flush=True);time.sleep(3)")

    def test_environment_drops_credentials_overrides_and_fixture_paths(self):
        fake = {key: 'synthetic-only' for key in (
            'AWS_SECRET_ACCESS_KEY', 'GITHUB_TOKEN', 'SSH_AUTH_SOCK', 'LD_PRELOAD',
            'DYLD_INSERT_LIBRARIES', 'PYTHONPATH', 'PYTHONHOME', 'PYTEST_ADDOPTS',
            'HOME', 'GIT_CONFIG_COUNT', 'GIT_CONFIG_KEY_0', 'FFBBP_N24_INPUT_DIR',
            'FFBBP_REVIEW_SENTINEL')}
        env = dev57_source.sanitized_environment(fake)
        self.assertFalse(set(fake) & set(env))
        code = "import json,os;print(json.dumps(sorted(os.environ)))"
        observed = json.loads(subprocess.check_output([sys.executable, '-I', '-B', '-c', code],
                                                      env=env, timeout=5))
        self.assertFalse(set(fake) & set(observed))
        self.assertEqual(env['OPENBLAS_NUM_THREADS'], '1')
        self.assertEqual(env['PYTEST_DISABLE_PLUGIN_AUTOLOAD'], '1')

    def test_derived_reports_keep_errors_and_original_bytes(self):
        original = {name: (review.DATA / name).read_bytes() for name in review.XML_INPUTS}
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            report = review.public_exports(out)
            self.assertEqual(report['new_test_executions'], 0)
            self.assertEqual(report['exports'][1]['outcomes'], {'passed': 19, 'error': 5})
            self.assertEqual(review.check_public_exports(out)['verified_exports'], 3)
            for name, raw in original.items():
                self.assertEqual((review.DATA / name).read_bytes(), raw)
            target = out / report['exports'][1]['derived']
            target.write_bytes(target.read_bytes().replace(b'errors="5"', b'errors="0"'))
            with self.assertRaisesRegex(ValueError, 'derived evidence'):
                review.check_public_exports(out)

    def test_duplicate_identity_and_dtd_are_refused(self):
        raw = (review.DATA / review.XML_INPUTS[0]).read_bytes()
        start, end = raw.index(b'<testcase '), raw.index(b' />') + 3
        duplicate = raw[:end] + raw[start:end] + raw[end:]
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            review.normalize_junit(duplicate)
        with self.assertRaisesRegex(ValueError, 'unsupported XML'):
            review.normalize_junit(b'<!DOCTYPE testsuites>' + raw)


if __name__ == '__main__':
    unittest.main()
