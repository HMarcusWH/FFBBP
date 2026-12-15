"""No stored observations or evaluation labels are needed for this campaign."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "runtime/source"))
import ffbbp
ffbbp.__path__.insert(0, str(HERE / "runtime/ffbbp"))
from ffbbp import dev60_hgco as api, n29_variable_hgco as law, n30_durable_replay as db
from ffbbp_research_reference.n29_independent_generator import generate


class Reconstruction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "case.sqlite"
        case = generate(index=0, seed=5)[0]
        self.journal = db.RevisionJournal.initialize(self.path, case)
        self.addCleanup(lambda: self.journal.close())
        self.case, self.pin = self.journal.snapshot()

    def test_roundtrip_read_only_and_tamper(self):
        with self.assertRaises(db.Refusal):
            api.verify_checkpoint(self.journal, self.pin, {})
        c = api.commit_checkpoint(self.journal, self.pin)
        self.assertEqual(c["ancestry"]["proposal_count"], 1)
        self.assertEqual(c["ancestry"]["factor_count"], 5)
        self.assertEqual(c["ancestry"]["root_count"], 7)
        self.assertEqual(c, api.commit_checkpoint(self.journal, self.pin))
        self.journal.close()
        self.journal = db.RevisionJournal(self.path)
        before = self.journal.db.total_changes
        self.assertTrue(api.verify_checkpoint(self.journal, self.pin, json.loads(json.dumps(c))))
        for key in ("owner", "claim", "functionals", "ancestry", "receipt", "independent_acceptance"):
            with self.subTest(key=key), self.assertRaises(db.Refusal):
                api.verify_checkpoint(self.journal, self.pin, dict(c, **{key: "modified"}))
        self.assertEqual(before, self.journal.db.total_changes)

    def test_withdrawal_and_late_correction(self):
        c = api.commit_checkpoint(self.journal, self.pin)
        token = self.journal.apply("withdraw-h", "H:1:A", 1, "WITHDRAW", None, self.pin)
        with self.assertRaises(db.StaleGeneration):
            api.commit_checkpoint(self.journal, self.pin)
        with self.assertRaises(db.Refusal):
            api.verify_checkpoint(self.journal, token, c)
        after = api.commit_checkpoint(self.journal, token)
        self.assertEqual(after["ancestry"]["proposal_count"], 0)
        self.assertEqual(len(after["ancestry"]["unit_likelihoods"]), 1)
        self.assertEqual(after["ancestry"]["factor_count"], 4)
        op = law.make_op("C", 0, "A", "ACTIVE", event="SINGLE", mark=0.36, exposure=0.65)
        late = self.journal.apply("late-c", "C:0:A", 1, "CORRECT", op, token)
        final = api.commit_checkpoint(self.journal, late)
        self.assertNotEqual(final["ancestry"]["graph_sha256"], after["ancestry"]["graph_sha256"])
        self.assertNotEqual(final["functionals"], after["functionals"])
        self.assertTrue(api.verify_checkpoint(self.journal, late, final))

    def test_edited_pin_or_receipt_refused(self):
        bad = copy.deepcopy(self.pin)
        bad["revisions"]["O:1:A"] += 1
        with self.assertRaises(db.StaleGeneration):
            api.commit_checkpoint(self.journal, bad)
        c = api.commit_checkpoint(self.journal, self.pin)
        self.journal.db.execute("UPDATE verified_receipts SET report_json = '{}'")
        with self.assertRaises(db.JournalCorrupt):
            api.verify_checkpoint(self.journal, self.pin, c)

    def test_shared_tail_cancellation_refuses_before_receipt(self):
        # Both inherited implementations use the same subtraction. At
        # 1e-16 some latent field rows vanish. At 1e-14 the support can
        # survive even though the likelihood ratios are wrong.
        pin = self.pin
        for revision, exposure in enumerate((1e-16, 1e-14, 1e-12, 1e-300), 1):
            op = law.make_op("C", 0, "A", "ACTIVE", event="OVERFLOW_2PLUS", exposure=exposure)
            pin = self.journal.apply(f"tiny-{revision}", "C:0:A", revision, "CORRECT", op, pin)
            with self.subTest(exposure=exposure):
                with self.assertRaisesRegex(db.Refusal, "unresolved censored count tail"):
                    api.commit_checkpoint(self.journal, pin)
                with self.assertRaisesRegex(db.Refusal, "unresolved censored count tail"):
                    api.verify_checkpoint(self.journal, pin, {})
                self.assertIsNone(self.journal.latest_receipt())
        op = law.make_op("C", 0, "A", "ACTIVE", event="OVERFLOW_2PLUS", exposure=0.65)
        pin = self.journal.apply("resolved", "C:0:A", 5, "CORRECT", op, pin)
        check = api.commit_checkpoint(self.journal, pin)
        self.assertEqual(len(check["functionals"]["field"]), 4)
        self.assertTrue(api.verify_checkpoint(self.journal, pin, check))

    def test_tiny_exposure_alone_does_not_forbid_single_or_empty(self):
        pin = self.pin
        for revision, event in enumerate(("SINGLE", "EMPTY"), 1):
            op = law.make_op("C", 0, "A", "ACTIVE", event=event, exposure=1e-16,
                             mark=0. if event == "SINGLE" else None)
            pin = self.journal.apply(f"valid-{revision}", "C:0:A", revision, "CORRECT", op, pin)
            check = api.commit_checkpoint(self.journal, pin)
            self.assertEqual(len(check["functionals"]["field"]), 4)
            self.assertTrue(api.verify_checkpoint(self.journal, pin, check))

    def test_underflowed_joint_refuses_before_receipt(self):
        op = law.make_op("C", 0, "A", "ACTIVE", event="SINGLE", mark=0., exposure=1e-300)
        pin = self.journal.apply("tiny-single", "C:0:A", 1, "CORRECT", op, self.pin)
        with self.assertRaisesRegex(db.Refusal, "lost or subnormal joint path mass"):
            api.commit_checkpoint(self.journal, pin)
        self.assertIsNone(self.journal.latest_receipt())

    def test_malformed_mass(self):
        for v in (float("nan"), -1, 0, 0.9):
            with self.assertRaises(db.Refusal):
                api._functionals({((1,1,1), (2,1,1), "a", "b"): v})


if __name__ == "__main__":
    unittest.main()
