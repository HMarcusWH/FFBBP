"""Controls for full current-source factor-tape comparison evidence."""
import copy
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev58_tape_replay as tape


class TapeReplayTests(unittest.TestCase):
    def test_exact_record_comparison_distinguishes_one_ulp(self):
        raw = struct.pack("<Bd", 3, 0.25)
        self.assertEqual(tape.match_record(raw, 3, 0.25), raw)
        for category, factor in ((2, 0.25), (3, float.fromhex("0x1.0000000000001p-2"))):
            with self.assertRaisesRegex(ValueError, "differs from sealed"):
                tape.match_record(raw, category, factor)

    def test_truncation_or_added_data_never_matches_a_record(self):
        raw = struct.pack("<Bd", 3, 0.25)
        for value in (b"", raw[:-1], raw + b"\x00"):
            with self.assertRaisesRegex(ValueError, "differs from sealed"):
                tape.match_record(value, 3, 0.25)

    def test_non_normal_or_non_finite_source_factors_refused(self):
        for category, factor in ((12, 0.25), (True, 0.25), (1, 0.0), (1, 1e-320),
                                 (1, float("nan")), (1, float("inf"))):
            with self.subTest(category=category, factor=factor), self.assertRaisesRegex(ValueError, "invalid source"):
                tape.match_record(b"", category, factor)

    def test_recorded_full_source_replay(self):
        result = tape.check()
        self.assertEqual(result["child_factors_compared_in_recorded_run"], 2306312)
        self.assertFalse(result["source_factors_reexecuted_by_this_check"])

    def test_partial_source_replay_or_forged_hash_rejected(self):
        report = json.loads((tape.chain.DATA / "DEV58_TAPE_REPLAY.json").read_bytes())
        originals = tape.chain.baseline()
        changed = copy.deepcopy(report)
        changed["total_child_factors_compared"] -= 1
        with self.assertRaisesRegex(ValueError, "incomplete source factor coverage"):
            tape.validate(changed, originals)
        changed = copy.deepcopy(report)
        changed["cases"][0]["regenerated_tape_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "tape not matched"):
            tape.validate(changed, originals)

    def test_source_comparison_cannot_be_promoted_to_continuous_error_certificate(self):
        report = json.loads((tape.chain.DATA / "DEV58_TAPE_REPLAY.json").read_bytes())
        report["continuous_integration_error_certified"] = True
        with self.assertRaisesRegex(ValueError, "unsupported promotion"):
            tape.validate(report, tape.chain.baseline())


if __name__ == "__main__":
    unittest.main()
