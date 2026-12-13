"""Receipt identity must distinguish JSON types and reject ambiguous input."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("dev54_math.py")


class ReplayIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(SCRIPT)], text=True))

    def check_bytes(self, data, expected):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "record.json"
            path.write_text(data)
            result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--check", str(path)],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        response = json.loads(result.stdout if expected == 0 else result.stderr)
        self.assertEqual(response["status"], "EXACT_MATCH" if expected == 0 else "REFUSED")
        return response

    def test_equal_canonical_json_accepts_formatting_changes(self):
        self.check_bytes(json.dumps(self.record, indent=4), 0)

    def test_boolean_cannot_replace_integer_zero(self):
        changed = deepcopy(self.record)
        changed["independent_acceptances_added"] = False
        self.check_bytes(json.dumps(changed), 2)

    def test_integer_cannot_replace_boolean(self):
        changed = deepcopy(self.record)
        changed["finite_input_bounds_only"] = 1
        self.check_bytes(json.dumps(changed), 2)

    def test_float_cannot_replace_integer_one(self):
        changed = deepcopy(self.record)
        changed["cases"]["point_inputs"]["independent_exact_targets"] = 1.0
        self.check_bytes(json.dumps(changed), 2)

    def test_duplicate_keys_refuse(self):
        self.check_bytes('{"schema":"original","schema":"replacement"}', 2)

    def test_nonfinite_json_refuses_with_structured_message(self):
        changed = deepcopy(self.record)
        changed["independent_acceptances_added"] = float("inf")
        response = self.check_bytes(json.dumps(changed), 2)
        self.assertIn("finite canonical JSON", response["reason"])


if __name__ == "__main__":
    unittest.main()
