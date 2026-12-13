"""Integrity checks for the historical comparison, independent of pytest availability."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ledger',ROOT/'regression'/'verify.py')
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)


class HistoricalTests(unittest.TestCase):
    def test_exact_rebuild(self):
        self.assertEqual(ledger.verify(),dict(passed=7922,failed=71,error=24,skipped=11))
        item = json.loads((ROOT/'records/regression.json').read_bytes())
        self.assertFalse(item['single_candidate_cold_replay'])
        self.assertFalse(item['inherited_acceptance_transferred'])
        self.assertEqual(len(item['local_nonpass_matched_on_python313']),5)

    def test_duplicate_identity_refused(self):
        case = b'<testcase classname="a" name="b" />'
        with self.assertRaisesRegex(ValueError,'duplicate'):
            ledger.junit(b'<testsuite>'+case+case+b'</testsuite>')

    def test_multiple_outcomes_refused(self):
        with self.assertRaisesRegex(ValueError,'multiple outcomes'):
            ledger.junit(b'<testcase classname="a" name="b"><skipped/><error/></testcase>')

    def test_missing_receipt_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'short.zip'
            with zipfile.ZipFile(ledger.DATA) as z, zipfile.ZipFile(p,'w') as new:
                for f in z.namelist():
                    if f!='local/auxiliary_14.xml':
                        new.writestr(f,z.read(f))
            with self.assertRaisesRegex(ValueError,'incomplete outcome'):
                ledger.compile_records(p)
