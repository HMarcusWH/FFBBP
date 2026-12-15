"""Numerical, source binding and durable replay checks on the active DEV61 package."""
from __future__ import annotations

from collections import defaultdict
from contextlib import closing
from decimal import Decimal as D, localcontext
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

if os.environ.get("FFBBP_DEV61_SOURCE"):
    sys.path.insert(0, os.environ["FFBBP_DEV61_SOURCE"])

from ffbbp import dev60_hgco as checkpoint, n29_variable_hgco as law, n30_durable_replay as db
from ffbbp_research_reference import n29_independent_variable_oracle as oracle
from ffbbp_research_reference import n30_independent_offline as offline
from ffbbp_research_reference.n29_independent_generator import generate

SCALES = (1e-145, 1e-17, 1e-16, 1e-14, 1e-12, 1e-8, 1e-5, .65, 5.)
LEGACY_N29 = "538ed3f74f24c8a3bca1beb9afe75b4511ecdd50fca4363035422515cfb14daf"


def series(r):
    """High precision, positive, forward Poisson sum for the reference checks."""
    term = (-r).exp() * r**2 / 2
    total = term
    for k in range(3, 151):
        term *= r / k
        total += term
    if not 0 < term < D("1e-95") * total:
        raise ArithmeticError("test reference did not converge")
    return total


def opportunity(exposure, event="OVERFLOW_2PLUS"):
    return law.make_op("C", 0, "A", "ACTIVE", event=event, exposure=exposure,
                       mark=0. if event == "SINGLE" else None)


def case_with(op):
    base = generate(index=0, seed=5)[0]
    base["C"][0][0] = op
    return law.make_case(base["H"], base["C"], base["O"], base["derived_proposals"])


def reweight(exposure, base_evidence, groups):
    # Compute only the questioned C:0:A emission independently. Other factors
    # are from an exhaustive binary64 run with that opportunity unavailable.
    with localcontext() as ctx:
        ctx.prec = 100
        weights = defaultdict(D)
        for (f, t, u), mass in groups.items():
            exponent = (D(".35") if f == 1 else D("-.20")) * D(".9") + D(".08") * u
            r = D.from_float(exposure) * D(".6") * exponent.exp()
            weights[db.canonical([f, t])] += D.from_float(mass) * D(".9") * series(r)
        z = sum(weights.values())
        return float(z * D.from_float(base_evidence)), {k: float(w / z) for k, w in weights.items()}


class Overflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.sqlite"

    def test_tail_across_scales_and_switch(self):
        with localcontext() as ctx:
            ctx.prec = 100
            for rate in (*SCALES, 2.2e-154, math.nextafter(1., 0.), 1., math.nextafter(1., 2.), 12.):
                with self.subTest(rate=rate):
                    want = float(series(D.from_float(rate)))
                    self.assertTrue(math.isclose(law._p2plus(rate), want, rel_tol=1e-15, abs_tol=0.))
                    self.assertEqual(oracle._tail(rate), want)
        for rate in (0., -1., math.inf, math.nan, 1e-154, 1e-300, 5e-324):
            with self.subTest(rate=rate):
                with self.assertRaises(law.Refusal):
                    law._p2plus(rate)
                with self.assertRaises(ValueError):
                    oracle._tail(rate)

    def test_full_path_evidence_field_and_readback(self):
        base = case_with(law.make_op("C", 0, "A", "UNAVAILABLE"))
        base_z, base_joint, _ = oracle.exhaustive(base)
        grouped = defaultdict(list)
        for (s, t, _, _), probability in base_joint.items():
            grouped[(s[1], t[1], s[5])].append(probability)
        weights = {k: math.fsum(terms) for k, terms in grouped.items()}
        self.assertEqual(len(base_joint), 10000)
        with closing(db.RevisionJournal.initialize(self.path, base)) as journal:
            token = journal.snapshot()[1]
            for i, exposure in enumerate(SCALES, 1):
                with self.subTest(exposure=exposure):
                    event = opportunity(exposure)
                    token = journal.apply(f"count-{i}", "C:0:A", i, "INSERT" if i == 1 else "CORRECT",
                                          event, token)
                    expected_z, expected = reweight(exposure, base_z, weights)
                    report, joint = law.run(case_with(event))
                    self.assertEqual(joint.keys(), base_joint.keys())
                    self.assertTrue(math.isclose(report["evidence_density"], expected_z,
                                                 rel_tol=1e-12, abs_tol=0.))
                    checked = journal.prepare_verified(token)
                    self.assertEqual(checked["report"], report)
                    self.assertEqual(checked["joint_sha"], journal._joint_digest(joint))
                    self.assertEqual(report["implementation_sha256"], db.N29_MODULE_SHA)
                    self.assertEqual(checked["review"]["oracle_sha256"], db.N29_ORACLE_SHA)
                    original = journal.commit_verified(checked)
                    verified = checkpoint.commit_checkpoint(journal, token)
                    self.assertEqual(verified["receipt"]["receipt_sha256"], original["receipt_sha256"])
                    self.assertEqual(verified["full_joint_entries"], len(base_joint))
                    observed = verified["functionals"]["field"]
                    self.assertEqual(observed.keys(), expected.keys())
                    tv = .5 * math.fsum(abs(mass - observed[k]) for k, mass in expected.items())
                    self.assertLess(tv, 1e-12)
        with closing(db.RevisionJournal(self.path)) as reopened:
            self.assertTrue(checkpoint.verify_checkpoint(reopened, token, verified))
            self.assertEqual(offline.check_full_posterior(self.path, report, joint, token["head"])["entries"], 10000)

    def test_underflow_is_not_committed(self):
        for event, exposure, reason in (("SINGLE", 1e-300, "lost or subnormal joint path mass"),
                                        ("OVERFLOW_2PLUS", 1e-150, "lost or subnormal joint path mass"),
                                        ("OVERFLOW_2PLUS", 1e-300, "unresolved censored count tail")):
            case = case_with(opportunity(exposure, event))
            with self.subTest(event=event, exposure=exposure):
                with self.assertRaisesRegex(law.Refusal, reason):
                    law.run(case)
                with self.assertRaises(ValueError):
                    oracle.exhaustive(case)
                path = self.path.with_name(f"{event}-{exposure}.sqlite")
                with closing(db.RevisionJournal.initialize(path, case)) as journal:
                    token = journal.snapshot()[1]
                    with self.assertRaisesRegex(db.Refusal, reason):
                        journal.prepare_verified(token)
                    with self.assertRaisesRegex(db.Refusal, reason):
                        checkpoint.commit_checkpoint(journal, token)
                    self.assertIsNone(journal.latest_receipt())

    def test_single_and_empty_at_tiny_exposure(self):
        for event in ("SINGLE", "EMPTY"):
            with self.subTest(event=event):
                case = case_with(opportunity(1e-16, event))
                report, joint = law.run(case)
                self.assertEqual(len(joint), 10000)
                self.assertEqual(oracle.review(case, report, joint)["result"], "PASS_SCOPED_ONLY")

    def test_common_scale_bias_detected_even_if_joint_is_unchanged(self):
        case = case_with(opportunity(1e-16))
        original = law._p2plus
        with closing(db.RevisionJournal.initialize(self.path, case)) as journal:
            token = journal.snapshot()[1]
            with patch.object(law, "_p2plus", side_effect=lambda r: (2 if r < 1e-14 else 1) * original(r)):
                with self.assertRaisesRegex(db.Refusal, "independent N29 verification failed"):
                    journal.prepare_verified(token)
                with self.assertRaisesRegex(db.Refusal, "unresolved censored count tail"):
                    checkpoint.commit_checkpoint(journal, token)
                self.assertIsNone(journal.latest_receipt())

    def test_repeat_commit_requires_complete_stored_receipt(self):
        with closing(db.RevisionJournal.initialize(self.path, case_with(opportunity(.65)))) as journal:
            work = journal.prepare_verified(journal.snapshot()[1])
            original = journal.commit_verified(work)
            self.assertEqual(journal.commit_verified(work), original)
            report = dict(work["report"], evidence_density=2 * work["report"]["evidence_density"])
            # Preserve the original checksum and both valid version fields.
            journal.db.execute("UPDATE verified_receipts SET report_json=?", (db.canonical(report),))
            changes = journal.db.total_changes
            with self.assertRaisesRegex(db.JournalCorrupt, "receipt generation conflicts"):
                journal.commit_verified(work)
            self.assertFalse(journal.db.in_transaction)
            self.assertEqual(journal.db.total_changes, changes)
            with self.assertRaisesRegex(db.JournalCorrupt, "stored receipt corrupted"):
                journal.latest_receipt()

    def test_failed_sqlite_setup_closes_connection(self):
        self.path.write_bytes(b"not a database" * 100)
        connect = sqlite3.connect
        opened = []

        def tracked(*args, **kwargs):
            handle = connect(*args, **kwargs)
            self.addCleanup(handle.close)
            opened.append(handle)
            return handle

        with patch.object(sqlite3, "connect", tracked), self.assertRaises(sqlite3.DatabaseError):
            db.RevisionJournal(self.path)
        self.assertEqual(len(opened), 1)
        with self.assertRaisesRegex(sqlite3.ProgrammingError, "closed"):
            opened[0].execute("SELECT 1")

    def test_reject_legacy_source_identity_and_kernel_substitution(self):
        with closing(db.RevisionJournal.initialize(self.path, case_with(opportunity(.65)))) as journal:
            with patch.object(law.dev61_count, "__file__", str(Path(law.__file__))):
                with self.assertRaisesRegex(law.Refusal, "count kernel source mismatch"):
                    journal.snapshot()
            journal.db.execute("UPDATE journal_meta SET source_sha = ?", (LEGACY_N29,))
        with self.assertRaisesRegex(db.JournalCorrupt, "matching historical edition"):
            db.RevisionJournal(self.path)
        with self.assertRaisesRegex(ValueError, "matching N29 source"):
            offline.replay(self.path)

    def test_reject_legacy_receipt_even_if_journal_metadata_is_current(self):
        with closing(db.RevisionJournal.initialize(self.path, case_with(opportunity(.65)))) as journal:
            checkpoint.commit_checkpoint(journal, journal.snapshot()[1])
            row = journal.db.execute("SELECT generation,head,case_sha,report_json,oracle_json,joint_sha "
                                     "FROM verified_receipts").fetchone()
            keys = ("generation", "head", "case_sha", "report_json", "oracle_json", "joint_sha")
            receipt = dict(zip(keys, row, strict=True))
            report = json.loads(receipt["report_json"])
            del report["implementation_sha256"]
            receipt["report_json"] = db.canonical(report)
            journal.db.execute("UPDATE verified_receipts SET report_json=?,receipt_sha=?",
                               (receipt["report_json"], db.digest(receipt)))
            with self.assertRaisesRegex(db.JournalCorrupt, "unversioned"):
                journal.latest_receipt()
        with self.assertRaisesRegex(ValueError, "matching producer and oracle"):
            offline.replay(self.path)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux-only inherited worker dependencies")
    def test_fresh_governed_commit_and_retained_coordinates(self):
        # Retain every handle. A leaked connection must fail this check even
        # on interpreters that close unreachable databases during collection.
        opened = []
        connect = sqlite3.connect

        def tracked(*args, **kwargs):
            handle = connect(*args, **kwargs)
            self.addCleanup(handle.close)
            opened.append(handle)
            return handle

        with patch.object(sqlite3, "connect", tracked):
            self._governed_commit()
        self.assertTrue(opened)
        for handle in opened:
            with self.assertRaisesRegex(sqlite3.ProgrammingError, "closed"):
                handle.execute("SELECT 1")

    def _governed_commit(self):
        # Exercise the direct local path with temporary synthetic credentials.
        # This does not claim an isolated worker or reproduce a sealed campaign.
        from ffbbp import n31_governed_worker as worker, n32_trust_boundary as boundary
        from ffbbp import n33_broker_boundary as broker, n34_atomic_commit as atomic
        from ffbbp_research_reference.n31_independent_audit import independent_audit
        from ffbbp_research_reference.n34_independent_commit_review import audit

        store = broker.provision_keys(self.path.parent / "test")
        root = broker.trust_root(store)
        journal = atomic.N34GovernedJournal.initialize(self.path, case_with(opportunity(.65)),
                                                      root, store.load("coordinator"))
        with closing(journal):
            activation = journal.activation_receipt()
            broker.source_correct(journal, store, "C:0:A", "tiny_exposure", opportunity(1e-16))
            job = "count_tail_check"
            grant = broker.create_grant(journal, store, job)
            prepared, measured = journal.compute_measured(job)
            result = {"schema": "N31_SIGNED_WORKER_RESULT_V1", "job_id": job, "claim": "SOFT_ONLY",
                      "generation": grant["generation"], "head": grant["head"],
                      "prepared_sha256": worker.digest(prepared), "measurements": measured}
            signature = boundary.sign(store.load("broker_attestation"), result)
            committed = journal.commit_result(job, prepared, measured, result, signature)
            self.assertEqual(committed["full_posterior_size"], 10000)
            anchor = journal.anchor()
        verified = independent_audit(self.path, root, anchor, review_all_posteriors=True)
        self.assertEqual(verified["signed_verified_posterior_commits"], 1)
        self.assertEqual(verified["past_independent_full_joint"][0]["posterior_entries"], 10000)
        self.assertEqual(audit(self.path, root, anchor, activation)["full_joint_coordinates_checked"], 10000)

    def test_versioned_reporting_and_calibration_owners(self):
        from ffbbp import p1p2_r5_dispatch as dispatch
        source = case_with(opportunity(1e-16))
        for name in (dispatch.R1_PROFILE, dispatch.R4_PROFILE):
            with self.subTest(name=name):
                spec = dispatch.profile(name)
                case = spec.model.make_case(source["H"], source["C"], source["O"])
                with closing(dispatch.Broker.initialize(self.path.with_name(name + ".sqlite"), case, name)) as broker:
                    broker.run(broker.token())
                    review = broker.verify(broker.anchor())
                    self.assertEqual(review["full_discrete_coordinates_recomputed"], 40000)
                    self.assertEqual(review["r5_registry_identity_sha256"], spec.identity)
                    self.assertFalse(review["real_source_qualified"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux-only inherited worker dependencies")
    def test_live_profile_locks(self):
        from ffbbp import p1_n29_contract_bridge as bridge, p1_c1_six_profile_v2, p1_c2_contracts
        self.assertEqual(bridge._model_profile().model_source_sha256, db.N29_MODULE_SHA)
        release = Path(law.__file__).resolve().parents[1] / "release"
        self.assertEqual(p1_c1_six_profile_v2.build_matrix(),
                         json.loads((release / "P1_C1_CAPABILITY_MATRIX_R91_V2.json").read_bytes()))
        self.assertEqual(p1_c2_contracts.build_portfolio(),
                         json.loads((release / "P1_C2_PORTFOLIO_CONTRACT.json").read_bytes()))


if __name__ == "__main__":
    unittest.main()
