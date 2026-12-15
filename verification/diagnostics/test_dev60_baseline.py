"""Mutation and reconciliation checks for the DEV59 freeze and private owner comparison."""
from collections import Counter
import copy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev60_baseline as ledger
import dev60_owners as owners


class Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = ledger.saved()
        cls.evidence, cls.result = ledger.check()

    def setUp(self):
        self.obs = copy.deepcopy(self.evidence["observations"])

    def test_exact_owners_remain_unresolved(self):
        rows = ledger.recount(*self.saved, self.obs)
        self.assertEqual(len(rows), 8028)
        self.assertEqual(Counter(self.result["pending"].values()), {
            "ORIGINAL_COMMON_OWNER": 34, "N17_ORIGINAL_ABI": 1,
            "U01_ORIGINAL_SOURCE_MAPS": 3, "LEGACY109_ORIGINAL_CONTEXT": 1})
        self.assertEqual(sum(r["first_pass"] is not None for r in rows.values()), 7989)
        self.assertEqual(sum(r["hosted_sweep"] == "passed" for r in rows.values()), 7419)
        self.assertFalse(self.result["all_source_tests_passed"])

    def test_failure_retention_by_context(self):
        rows = ledger.recount(*self.saved, self.obs)
        self.assertEqual(Counter(r["first_pass"] for r in rows.values()
                                 if r["hosted_sweep"] in {"failed", "error"}), {
            "restored_modules": 294, "native_original_dependencies": 69, "numerical_guests": 18,
            "linux_host": 4, "gp_profile": 2, None: 35})

    def test_duplicated_gp_cannot_award_credit(self):
        gp = self.obs["passing_identity_sha256"]["gp_profile"]
        gp[0] = gp[1]
        with self.assertRaisesRegex(ValueError, "wrong identities"):
            ledger.recount(*self.saved, self.obs)

    def test_owner_substitution_cannot_keep_same_total(self):
        self.obs["passing_identity_sha256"]["numerical_guests"][0] = next(iter(self.result["pending"]))
        with self.assertRaisesRegex(ValueError, "wrong identities"):
            ledger.recount(*self.saved, self.obs)

    def test_missing_host_context_is_not_a_pass(self):
        del self.obs["passing_identity_sha256"]["linux_host"]
        with self.assertRaisesRegex(ValueError, "missing or extra"):
            ledger.recount(*self.saved, self.obs)

    def test_rewriting_sweep_failure_rejected(self):
        delta = self.obs["sweep_delta"]
        delta[next(k for k in delta if delta[k] == "failed")] = "passed"
        with self.assertRaisesRegex(ValueError, "hosted transition"):
            ledger.recount(*self.saved, self.obs)

    def test_wrong_join_or_source_rejected(self):
        for key in ("combined_v2_sha256", "source_sha256"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "wrong source"):
                ledger.recount(*self.saved, self.obs | {key: "0" * 64})

    def test_changed_zip_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            record = self.evidence["artifacts"][0]
            (directory / (str(record["id"]) + ".zip")).write_bytes(b"x" * record["bytes"])
            with self.assertRaisesRegex(ValueError, "capture differs"):
                ledger.verify_captures(directory, [record], directory / "out")
            self.assertFalse((directory / "out").exists())


class Ownership(unittest.TestCase):
    def setUp(self):
        self.old = {"sources": [{"path": "p", "url": "u"} for _ in range(4)] + [{"path": "p"} for _ in range(3)],
                    "tasks": [{"exit": "OPEN_UNQUALIFIED"}]}
        self.new = self.old | {"sources": [{} for _ in range(7)]}

    @staticmethod
    def bundle(backlog):
        body = ledger.canonical(backlog)
        pin = ledger.digest(body).encode()
        return {owners.BACKLOG: body, owners.REGISTER: b"register " + pin, owners.GUARD: b"guard " + pin}

    def test_only_locator_removals_and_pin_changes_allowed(self):
        self.assertEqual(owners.verify_guard(self.bundle(self.old), self.bundle(self.new)), {"path": 7, "url": 4})

    def test_task_change_even_with_matching_pins_rejected(self):
        changed = self.bundle(self.new | {"tasks": [{"exit": "converted"}]})
        with self.assertRaisesRegex(ValueError, "programme change"):
            owners.verify_guard(self.bundle(self.old), changed)

    def test_extra_guard_change_rejected(self):
        changed = self.bundle(self.new)
        changed[owners.GUARD] += b" pass"
        with self.assertRaisesRegex(ValueError, "non-pin"):
            owners.verify_guard(self.bundle(self.old), changed)

    def test_modified_and_absent_paths_are_separate(self):
        result = owners.delta({"a": 1, "b": 2, "c": 3}, {"a": 1, "b": 4, "d": 3})
        self.assertEqual([result[k] for k in ("matched", "different", "missing")], [1, 1, 1])


if __name__ == "__main__":
    unittest.main()
