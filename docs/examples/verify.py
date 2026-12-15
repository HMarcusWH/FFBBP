"""Reproduce the installed FFBBP research examples with generated data only.

Copy this file outside the repository and run python -I -B verify.py -v.
Every case gets fresh local storage. No listener or download is required.
"""
import base64
from contextlib import closing
from collections import defaultdict
from fractions import Fraction
import hashlib
from importlib.metadata import distribution
import json
import math
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import sysconfig
import tempfile
import time
import unittest

VERSION = "2.0.0.post2.dev61+build20261215.1"


def check_installation():
    """Reject editable/shadow installations and changed imported package files."""
    dist = distribution("ffbbp-runtime")
    if dist.version != VERSION:
        raise RuntimeError(f"Expected ffbbp-runtime {VERSION}, found {dist.version}")
    records = {Path(item.locate()).resolve(): item.hash for item in dist.files or []}
    root = Path(sysconfig.get_path("purelib")).resolve()
    for name in ("ffbbp", "ffbbp_research_reference"):
        package = __import__(name)
        if Path(package.__file__).resolve() != root / name / "__init__.py":
            raise RuntimeError(f"{name} must come from the installed wheel")
    for name, module in tuple(sys.modules.items()):
        if name.split(".")[0] not in ("ffbbp", "ffbbp_research_reference"):
            continue
        path = Path(module.__file__).resolve()
        record = records.get(path)
        if not path.is_relative_to(root) or not record or record.mode != "sha256":
            raise RuntimeError(f"Unrecorded package file for {name}")
        actual = base64.urlsafe_b64encode(hashlib.sha256(path.read_bytes()).digest())
        if actual.rstrip(b"=").decode() != record.value:
            raise RuntimeError(f"Installed file differs from RECORD for {name}")


def two_epochs(marks):
    """One persistent, initially uncertain emitter. None means no scan."""
    def stage(name, kernel):
        return {
            "name": name,
            "transition": {
                "states": [{"label": "absent", "cardinality": 0},
                           {"label": "present", "cardinality": 1}],
                "target_kernel": kernel, "approximate_kernel": kernel,
            },
            "observation": {"kind": "missing"}, "prune": None,
            "events": [{"name": "live", "members": ["present"]}],
        }

    history = {
        "schema": "FFBBP_DEV59_FINITE_HISTORY_V1",
        "target": {"model": "one-emitter", "history": "fixed-clock"},
        "precision_bits": 80,
        "states": [{"label": "start", "cardinality": 0}],
        "initial": {"target_lower": [1], "target_upper": [1], "approximate_weights": [1]},
        "epochs": [stage("early", [["1/2", "1/2"]]), stage("late", [[1, 0], [0, 1]])],
    }
    clutter = {"clutter_count": ["1/2", "1/2"], "clutter_mark": [1]}
    emitter = {"id": "i", "detection": "3/4", "mark": [1]}
    scan = {"id": "x", "sensor": "A", "arrival": 2, "alphabet": 1, "marks": marks,
            "models": {"late": {"absent": dict(clutter, objects=[]),
                                "present": dict(clutter, objects=[emitter])}}}
    return {
        "schema": "FFBBP_DEV61_ASSOCIATION_HISTORY_V1", "history": history,
        "scans": [] if marks is None else [scan],
        "clocks": [{"name": "fixed", "probability": 1,
                    "acquisitions": {} if marks is None else {"x": "late"}}],
    }


class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check_installation()

    @classmethod
    def tearDownClass(cls):
        check_installation()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_epoch_cli(self):
        """Generate, infer again from JSON, compare all issued bytes and scope."""
        from ffbbp.common import digest

        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env.update(PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
        command = Path(sysconfig.get_path("scripts")) / "ffbbp"

        def run(*args):
            return subprocess.run([command, *args], cwd=self.root, env=env, check=True,
                                  text=True, stdout=subprocess.PIPE, timeout=120).stdout

        self.assertEqual(json.loads(run("doctor"))["runtime"], "LOCAL_RESEARCH")
        run("epoch-demo", "--epochs", "2", "--out", "epoch")
        run("epoch-infer", "--model", "epoch/model.json", "--epochs-json", "epoch/epochs.json",
            "--algorithm", "A", "--out", "replay")
        case = self.root / "epoch"
        for name in ("model.json", "epochs.json", "posterior.json", "run.json"):
            self.assertEqual((case / name).read_bytes(), (self.root / "replay" / name).read_bytes())
        receipt = json.loads((case / "run.json").read_bytes())
        self.assertEqual(receipt["claim"], "SOFT_ONLY")
        for field in ("model", "epochs", "posterior"):
            data = json.loads((case / f"{field}.json").read_bytes())
            self.assertEqual(digest(data), receipt[f"{field}_digest"])
        p = json.loads((case / "posterior.json").read_bytes())
        self.assertEqual((p["physical_epochs"], p["sensor_opportunities"], p["posterior_states"]),
                         (2, 4, 26))
        self.assertEqual(p["status"], "FINITE_JOINT_ENUMERATION_BINARY64")
        self.assertEqual(p["numeric_certification"], "NOT_INTERVAL_CERTIFIED")
        self.assertFalse(p["assurance"]["real_world_calibration"])
        self.assertFalse(any(p["assurance"].values()))
        pair, = p["pairwise_group"]
        conditional = pair["p_exist_and_cogroup"] / pair["p_both_exist"]
        self.assertAlmostEqual(conditional, pair["p_cogroup_given_both_exist"], places=12)
        self.assertAlmostEqual(conditional, 0.3891894497851618, places=12)

    def test_count_tail(self):
        """At small rates the first surviving Poisson term is r²/2."""
        from ffbbp.dev61_count import poisson_two_or_more

        self.assertTrue(math.isclose(poisson_two_or_more(1e-16), 5e-33, rel_tol=1e-15))
        with self.assertRaisesRegex(ValueError, "invalid count rate"):
            poisson_two_or_more(0.0)
        with self.assertRaisesRegex(ValueError, "unresolved censored count tail"):
            poisson_two_or_more(1e-200)

    def test_grant(self):
        """Reserve one synthetic reference check, settle once and retire the generation."""
        from ffbbp import BudgetExceeded, Refusal
        from ffbbp.common import digest
        from ffbbp.work_control import BudgetLedger, WorkProposal
        from ffbbp import n29_variable_hgco as law
        from ffbbp_research_reference.n29_independent_generator import generate

        case, *_ = generate(index=0, seed=5)
        _, factors = law.validate(case)
        proposal = WorkProposal(
            capability="REFERENCE_CHECK", target_digest=digest(case["model_id"]),
            model_digest=case["model_sha256"], source_digest=case["case_sha256"],
            generation=0, input_digest=digest(case), worker_profile="synthetic-local",
            native_unit="verification_cases", native_limit=1,
            cpu_budget_ms=5000, gpu_budget_ms=0, memory_budget_bytes=128_000_000,
            deadline_ms=10000, factor_digests=tuple(f["factor_id"] for f in factors),
        )
        source = hashlib.sha256(Path(law.__file__).read_bytes()).hexdigest()
        ledger = BudgetLedger(cpu_total_ms=5000, source_lock_digest=source)
        grant = ledger.admit(proposal)
        self.assertEqual(grant.authority, "RESOURCE_ONLY")
        with self.assertRaisesRegex(BudgetExceeded, "shared envelope"):
            ledger.admit(proposal)
        start = time.process_time_ns()
        report, _ = law.run(case)
        used = (time.process_time_ns() - start) / 1e6
        ledger.settle(grant, measured_cpu_ms=used, output_digest=digest(report))
        self.assertEqual(ledger.snapshot()["reserved"], 0)
        self.assertEqual(ledger.journal[-1]["authority"], "NONE")
        with self.assertRaisesRegex(Refusal, "already settled"):
            ledger.settle(grant, measured_cpu_ms=used)
        ledger.supersede()
        with self.assertRaisesRegex(Refusal, "stale generation"):
            ledger.admit(proposal)

    def test_revision(self):
        """Commit a complete posterior, correct the first epoch and replay both."""
        from ffbbp import dev61_posterior as post
        from ffbbp import n29_variable_hgco as law
        from ffbbp import n30_durable_replay as db
        from ffbbp_research_reference.n29_independent_generator import generate
        from ffbbp_research_reference.n29_independent_variable_oracle import exhaustive

        case, *_ = generate(index=0, seed=5)
        with self.assertRaisesRegex(law.Refusal, "source role or claim promotion"):
            law.validate(dict(case, claim="OPERATIONAL"))
        bad = dict(case["derived_proposals"][0], not_evidence=False)
        with self.assertRaisesRegex(law.Refusal, "double-count"):
            law.validate(law.make_case(case["H"], case["C"], case["O"], [bad]))

        path = self.root / "generated.sqlite"
        with closing(db.RevisionJournal.initialize(path, case)) as journal:
            _, first = journal.snapshot()
            before = post.commit_posterior(journal, first)
            self.assertEqual(before["full_joint_entries"], 10_000)
            self.assertEqual(len(before["conditional_operator"]), 4)
            self.assertFalse(before["release_authorized"])
            # Physical time 100 arrives as a correction after time 101 is already observed.
            new = law.make_op("H", 0, "A", "ACTIVE", "SINGLE", mark=0.15)
            now = journal.apply("late-H", "H:0:A", 1, "CORRECT", new, first)
            with self.assertRaises(db.StaleGeneration):
                post.replay_posterior(journal, first)
            with self.assertRaisesRegex(db.Refusal, "no committed"):
                post.replay_posterior(journal, now)
            current = post.commit_posterior(journal, now)
            self.assertEqual(current["physical_times"], [100.0, 101.0])
            self.assertNotEqual(before["path_law"], current["path_law"])
            self.assertAlmostEqual(math.fsum(p for row in current["path_law"]["probabilities"]
                                             for p in row), 1.0, places=12)
            bound = post.association_bounds(journal, now, retain=2, factor_ppm=10_000)
            self.assertEqual(bound["origin_histories"], 3)
            # Sum the reference paths by their *joint* origin history. The
            # smallest history is exactly the one omitted when retaining two.
            revised_case, _ = journal.snapshot()
            _, paths, _ = exhaustive(revised_case)
            self.assertEqual(len(paths), 26_800)
            mass = defaultdict(Fraction)
            for (_, _, a, b), probability in paths.items():
                mass[a, b] += Fraction(probability)
            self.assertEqual(len(mass), 3)
            expected_tv = min(mass.values()) / sum(mass.values())
            self.assertAlmostEqual(float(Fraction(bound["nominal_joint_tv"])),
                                   float(expected_tv), delta=1e-12)
            self.assertLessEqual(Fraction(bound["nominal_joint_tv"]),
                                 Fraction(bound["target_joint_tv_upper"]))
            self.assertFalse(bound["upstream_radius_verified"])

        with closing(db.RevisionJournal(path)) as journal:
            self.assertTrue(journal.verify_external_anchor(now))
            self.assertEqual(post.replay_archived(journal, now, first), before)
            self.assertEqual(post.replay_posterior(journal, now), current)
            external = json.loads(json.dumps(current))
            self.assertTrue(post.verify_posterior(journal, now, external))
            external["path_law"]["probabilities"][0][0] += 0.001
            with self.assertRaisesRegex(db.Refusal, "full posterior differs"):
                post.verify_posterior(journal, now, external)

    def test_smoothing(self):
        """Check exact fractions by hand before trying a restricted path budget."""
        from ffbbp.dev61_bounds import association_smoothing, CertificationRefusal

        missing = association_smoothing(two_epochs(None))
        empty = association_smoothing(two_epochs([]))
        self.assertEqual(missing["smoothing"][1]["target_intervals"][1], ["1/2", "1/2"])
        self.assertEqual(empty["smoothing"][1]["target_intervals"][1], ["1/5", "1/5"])
        exact = association_smoothing(two_epochs([0]))
        self.assertEqual(exact["joint_tv_upper"], "0")
        self.assertEqual(sorted(Fraction(p["approximate_probability"]) for p in exact["paths"]),
                         [Fraction(1, 8), Fraction(3, 8), Fraction(1, 2)])
        small = association_smoothing(two_epochs([0]), association_width=1, beam_width=1)
        self.assertEqual(small["omitted_association_probability_interval"], ["1/8", "1/8"])
        self.assertEqual(small["omitted_target_probability_interval"], ["1/2", "1/2"])
        self.assertEqual(small["joint_tv_upper"], "1/2")
        with self.assertRaisesRegex(CertificationRefusal, "work budget exceeded"):
            association_smoothing(two_epochs([0]), max_work=1)
        future = two_epochs([0])
        future["scans"][0]["arrival"] = 1
        with self.assertRaisesRegex(CertificationRefusal, "future acquisition"):
            association_smoothing(future)

    def test_local_operations(self):
        """Exercise a local research service in-process and restore a verified snapshot."""
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from fastapi.testclient import TestClient
        from ffbbp import example_model, Refusal
        from ffbbp.api import create_app, token_digest
        from ffbbp.field import InferenceConfig
        from ffbbp.observations import Scan
        from ffbbp.runtime import LocalRuntime
        from ffbbp.security import CustodyKeys, source_signature, verify_signed
        from ffbbp.store import EventStore

        origin = Ed25519PrivateKey.generate()
        public = origin.public_key().public_bytes_raw()
        scan = Scan(0, 0.0, "sensor", "event0", ((0.2,),))
        keys = CustodyKeys.generate()
        path = self.root / "events.sqlite"
        with closing(EventStore(path, keys)) as store:
            runtime = LocalRuntime(example_model(), store, InferenceConfig(engine="finite"))
            auth = {token_digest(secrets.token_urlsafe()): {"role": "auditor"}}
            app = create_app(runtime, auth, {"sensor": public})
            with TestClient(app) as client:
                self.assertEqual(client.get("/v1/health").json(),
                                 {"status": "UP", "mode": "PRIVATE_RESEARCH_SOFT_ONLY"})
                runtime.ingest(scan, source_signature(scan, origin), public)
                _, signed = runtime.replay()
                expected = verify_signed(signed, keys.public_bytes())
                self.assertEqual(expected["decision"]["status"], "SOFT_ONLY")
            pin = store.head()
            self.assertTrue(store.verify(pin)["replay_available"])
            backup = self.root / "snapshot.sqlite"
            with closing(sqlite3.connect(backup)) as copy:
                store.db.backup(copy)

        with closing(EventStore(backup, keys)) as restored:
            self.assertEqual(restored.verify(pin)["status"], "PASS")
            self.assertEqual(restored.scans(), [scan])
            self.assertEqual(verify_signed(restored.load_checkpoint("latest-receipt"),
                                           keys.public_bytes()), expected)

        # A separate key starts a fresh store. No implicit migration of prior records.
        fresh = CustodyKeys.generate()
        with closing(EventStore(self.root / "new.sqlite", fresh)) as store:
            self.assertEqual(store.head()["seq"], 0)
            with self.assertRaisesRegex(Refusal, "untrusted signature key"):
                verify_signed(signed, fresh.public_bytes())
            with self.assertRaisesRegex(Refusal, "externally pinned head mismatch"):
                store.verify(pin)


if __name__ == "__main__":
    unittest.main()
