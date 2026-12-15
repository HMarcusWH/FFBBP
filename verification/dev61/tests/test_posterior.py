"""Full-law and correction tests on generated observations only."""
from collections import defaultdict
from fractions import Fraction as F
import itertools
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

if "FFBBP_DEV61_SOURCE" in os.environ:
    sys.path.insert(0, os.environ["FFBBP_DEV61_SOURCE"])
from ffbbp import dev61_posterior as api
from ffbbp import n29_variable_hgco as law, n30_durable_replay as db
from ffbbp_research_reference.n29_independent_generator import generate


def unpack(posterior):
    table = posterior["path_law"]
    return {(tuple(x["state"]), tuple(y["state"]), x["origins"], y["origins"]): p
            for x, row in zip(table["rows"], table["probabilities"], strict=True)
            for y, p in zip(table["columns"], row, strict=True)}


class Posterior(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "generated.sqlite"
        self.case = generate(index=0, seed=5)[0]
        self.db = db.RevisionJournal.initialize(self.path, self.case)
        self.addCleanup(lambda: self.db.close())
        self.pin = self.db.snapshot()[1]

    def test_complete_reconstruction_and_operator_mixture(self):
        with self.assertRaisesRegex(db.Refusal, "no committed"):
            api.replay_posterior(self.db, self.pin)
        original = api.commit_posterior(self.db, self.pin)
        self.db.close()
        self.db = db.RevisionJournal(self.path)
        before = self.db.db.total_changes
        replay = api.replay_posterior(self.db, self.pin)
        self.assertEqual(replay, json.loads(json.dumps(original)))
        self.assertTrue(api.verify_posterior(self.db, self.pin, replay))
        self.assertEqual(self.db.db.total_changes, before)
        report, joint = law.run(self.case)
        self.assertEqual(len(joint), 10_000)
        self.assertEqual(unpack(replay), joint)
        self.assertEqual(self.db._joint_digest(joint), replay["receipt"]["joint_sha"])
        # Reconstruct the Gaussian mixture moments using all terminal states.
        classes = defaultdict(list)
        for (_, t, _, _), p in joint.items():
            classes[t[1], t[5]].append(p)
        mean, second = np.zeros(2), np.zeros((2, 2))
        self.assertEqual(len(replay["conditional_operator"]), 4)
        for c in replay["conditional_operator"]:
            weight = math.fsum(classes[c["field"], c["nuisance"]])
            mu, cov = np.array(c["mean"]), np.array(c["covariance"])
            self.assertGreater(np.linalg.eigvalsh(cov).min(), 0.)
            mean += weight * mu
            second += weight * (cov + np.outer(mu, mu))
        np.testing.assert_allclose(mean, report["operator_mean"], atol=1e-12, rtol=0)
        np.testing.assert_allclose(second - np.outer(mean, mean),
                                   report["operator_covariance"], atol=1e-12, rtol=0)

    def test_dependence_tampering_with_same_marginals(self):
        result = api.commit_posterior(self.db, self.pin)
        matrix = result["path_law"]["probabilities"]
        # The first two states vary only in nuisance. A checker restricted
        # to smoothed marginals or the five DEV60 projections misses this.
        before = [row[:2] for row in matrix[:2]]
        delta = min(map(min, before)) / 4
        for i, j in itertools.product(range(2), repeat=2):
            matrix[i][j] += delta if i == j else -delta
        for i in range(2):
            self.assertAlmostEqual(sum(before[i]), sum(matrix[i][:2]), places=15)
            self.assertAlmostEqual(sum(row[i] for row in before),
                                   sum(row[i] for row in matrix[:2]), places=15)
        with self.assertRaisesRegex(db.Refusal, "full posterior differs"):
            api.verify_posterior(self.db, self.pin, result)
        matrix[0][:2], matrix[1][:2] = before
        result["conditional_operator"][0]["mean"][0] += 0.01
        with self.assertRaisesRegex(db.Refusal, "full posterior differs"):
            api.verify_posterior(self.db, self.pin, result)

    def test_revisions_and_late_data(self):
        baseline = api.commit_posterior(self.db, self.pin)
        withdrawn = self.db.apply("remove-H", "H:1:A", 1, "WITHDRAW", None, self.pin)
        with self.assertRaises(db.StaleGeneration):
            api.replay_posterior(self.db, self.pin)
        self.assertIsNone(self.db.latest_receipt())
        updated = api.commit_posterior(self.db, withdrawn)
        self.assertEqual(updated["ancestry"]["proposal_count"], 0)
        self.assertEqual(updated["ancestry"]["factor_count"], 4)
        # A first-epoch correction arriving after the later withdrawal.
        obs = law.make_op("H", 0, "A", "ACTIVE", "SINGLE", mark=0.15)
        late = self.db.apply("correct-H", "H:0:A", 1, "CORRECT", obs, withdrawn)
        result = api.commit_posterior(self.db, late)
        self.assertEqual(result["physical_times"], [100., 101.])
        self.assertGreater(result["full_joint_entries"], updated["full_joint_entries"])
        case, _ = self.db.snapshot()
        self.assertEqual(unpack(result), law.run(case)[1])
        self.assertNotEqual(baseline["path_law"], result["path_law"])
        with self.assertRaisesRegex(db.Refusal, "full posterior differs"):
            api.verify_posterior(self.db, late, updated)

    def test_historical_replay_requires_two_pins_and_real_receipt(self):
        initial = api.commit_posterior(self.db, self.pin)
        earlier = self.db.apply("remove-H", "H:1:A", 1, "WITHDRAW", None, self.pin)
        revised = api.commit_posterior(self.db, earlier)
        bare = self.db.apply("remove-C", "C:1:A", 1, "WITHDRAW", None, earlier)
        op = law.make_op("C", 1, "A", "ACTIVE", "EMPTY", exposure=0.11)
        now = self.db.apply("insert-C", "C:1:A", 2, "INSERT", op, bare)
        self.db.close()
        self.db = db.RevisionJournal(self.path)
        self.db.db.execute("PRAGMA query_only=ON")
        self.assertEqual(api.replay_archived(self.db, now, self.pin), initial)
        self.assertEqual(api.replay_archived(self.db, now, earlier), revised)
        with self.assertRaisesRegex(db.Refusal, "no committed posterior"):
            api.replay_archived(self.db, now, bare)
        with self.assertRaisesRegex(db.Refusal, "strictly earlier"):
            api.replay_archived(self.db, now, now)
        with self.assertRaises(db.StaleGeneration):
            api.replay_archived(self.db, bare, earlier)
        with self.assertRaisesRegex(db.StaleGeneration, "not a prefix"):
            api.replay_archived(self.db, now, dict(earlier, revisions=now["revisions"]))
        self.assertEqual(self.db.db.total_changes, 0)
        self.assertEqual(self.db.snapshot()[1], now)
        self.assertIsNone(self.db.latest_receipt())
        self.db.db.execute("PRAGMA query_only=OFF")
        report = json.loads(self.db.db.execute(
            "SELECT report_json FROM verified_receipts WHERE generation=1").fetchone()[0])
        report["evidence_density"] *= 2
        self.db.db.execute("UPDATE verified_receipts SET report_json = ? WHERE generation=1",
                           (db.canonical(report),))
        with self.assertRaisesRegex(db.JournalCorrupt, "prior receipt differs"):
            api.replay_archived(self.db, now, earlier)
        self.db.db.execute("UPDATE verified_receipts SET report_json = '{}' WHERE generation=1")
        with self.assertRaisesRegex(db.JournalCorrupt, "unversioned or malformed receipt"):
            api.replay_archived(self.db, now, earlier)

    def test_no_write_on_disagreement(self):
        prepare = api.checkpoint._prepare

        def disturbed(*args, **kwargs):
            # Leave every projected marginal and the full path table intact.
            result = prepare(*args, **kwargs)
            operators = result[-1]
            operators[-1, -1][1][0] += 0.5
            return result

        with patch.object(api.checkpoint, "_prepare", disturbed):
            with self.assertRaisesRegex(db.Refusal, "conditional operator disagreement"):
                api.commit_posterior(self.db, self.pin)
        self.assertIsNone(self.db.latest_receipt())

    def test_lost_and_distorted_rare_paths(self):
        s, t = law.h.STATES[:2]
        masses = {(s, s, "A", "B"): 1., (s, t, "A", "B"): 1e-100}
        with self.assertRaisesRegex(db.Refusal, "relative path mass"):
            api._path_matrix(masses, {**masses, (s, t, "A", "B"): 1e-101})
        partial = {(s, s, "A", "B"): 0.5, (t, t, "A", "B"): 0.5}
        with self.assertRaisesRegex(db.Refusal, "incomplete joint"):
            api._path_matrix(partial, partial)

    def test_association_perturbation_vertices(self):
        obs = law.make_op("H", 1, "A", "ACTIVE", "SINGLE", mark=0.25)
        token = self.db.apply("marked-H", "H:1:A", 1, "CORRECT", obs, self.pin)
        result = api.commit_posterior(self.db, token)
        masses = defaultdict(F)
        for (_, _, a, b), p in unpack(result).items():
            masses[a, b] += F(p)
        self.assertEqual(len(masses), 3)
        query = api.association_bounds(self.db, token, retain=2, factor_ppm=10_000)
        q = {tuple(v["origins"]): F(v["probability"]) for v in query["retained"]}
        self.assertEqual(set(q), set(sorted(masses, key=masses.get, reverse=True)[:2]))
        self.assertEqual(sum(q.values()), 1)
        self.assertEqual(F(query["nominal_joint_tv"]), min(masses.values()) / sum(masses.values()))
        n = query["active_bundles"]
        omissions = []
        for ratios in itertools.product((F(99, 100)**n, F(101, 100)**n), repeat=3):
            perturbed = {k: masses[k] * r for k, r in zip(masses, ratios)}
            total = sum(perturbed.values())
            omissions.append(sum(perturbed[k] for k in masses if k not in q) / total)
            tv = sum(abs(v / total - q.get(k, 0)) for k, v in perturbed.items()) / 2
            self.assertLessEqual(tv, F(query["target_joint_tv_upper"]))
        self.assertEqual(list(map(F, query["target_omission_interval"])),
                         [min(omissions), max(omissions)])
        exact = api.association_bounds(self.db, token, retain=3)
        self.assertEqual(exact["target_joint_tv_upper"], "0")
        self.assertEqual(exact["target_omission_interval"], ["0", "0"])

    def test_refuse_unusable_sensitivity_requests(self):
        for keep, radius in ((0, 0), (82, 0), (True, 1), (2, -1), (2, 1_000_000), (2, 1.0)):
            with self.subTest(keep=keep, radius=radius), self.assertRaises(db.Refusal):
                api.association_bounds(self.db, self.pin, retain=keep, factor_ppm=radius)


if __name__ == "__main__":
    unittest.main()
