"""Public checks for the archived identities and comparison rules."""
import csv
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import census


class Census(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = census.recovery.ledger()

    def test_exact_frozen_table(self):
        self.assertEqual(len(self.rows), 8028)
        self.assertEqual(set(self.rows), {row[census.KEY] for row in census.sweep.historical()})

    def test_lost_pass_cannot_be_cancelled_by_another_profile(self):
        left = {scope: {} for scope in census.CONTEXTS}
        a, b = list(self.rows)[:2]
        left["public"] = {a: ("passed", ""), b: ("skipped", "")}
        left["restored"] = {a: ("error", "missing input")}
        staged = {"public": {a: ("failed", "different result")},
                  "restored": {a: ("passed", "")}}
        rows, shifts, counts = census.comparison(self.rows, left, staged)
        self.assertEqual(len(rows), 8028)
        self.assertEqual(len(shifts), 2)
        self.assertEqual(counts["public"]["new_losses"], 1)
        self.assertEqual(counts["public"]["baseline_only"], 1)
        self.assertEqual(counts["public"]["new_losses_by_module"][0]["cause"], "different result")
        self.assertEqual(counts["restored"]["new_losses"], 0)

    def test_only_the_six_initialized_sqlite_sidecars_are_expected(self):
        names = ("n32/N32_SIGNED_EPOCH_1", "n32/N32_SIGNED_EPOCH_2", "n33/N33_GOVERNED_JOURNAL")
        valid = {f"evidence/{name}.sqlite-{suffix}": census.digest(data)
                 for name in names for suffix, data in (("wal", b""), ("shm", b"initialized"))}
        census.check_sidecars(valid)
        log = "evidence/n32/N32_SIGNED_EPOCH_1.sqlite-wal"
        for changed in (valid | {"unrelated": census.digest(b"")}, valid | {log: census.digest(b"written")},
                        {k: v for k, v in valid.items() if k != log}):
            with self.assertRaisesRegex(ValueError, "invalid SQLite sidecars"):
                census.check_sidecars(changed)

    def test_collection_error_is_not_an_assertion(self):
        log = "tests/test_a.py\nE   ImportError: missing test dependency\n1 error"
        self.assertEqual(census.cause("unobserved", log), "ImportError: missing test dependency")
        self.assertEqual(census.cause("unobserved", ""), "no matching observation")

    def test_csv_quotes_formula_prefixes(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "unsafe.csv"
            census.write_csv(path, [{"detail": " =x"}], ["detail"])
            with path.open(newline="") as stream:
                self.assertEqual(next(csv.DictReader(stream))["detail"], "' =x")


if __name__ == "__main__":
    unittest.main()
