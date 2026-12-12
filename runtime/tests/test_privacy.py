"""Private checks. Signed fixtures are generated locally and discarded in memory."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import secrets
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ffbbp import advance_privacy as counts, advance_privacy_r97 as intake
from ffbbp.common import BudgetExceeded, Refusal
from ffbbp.p1_external_enrollment_v1 import canonical, sha
from scripts.advance_privacy import recall_control

BASE = Path(__file__).resolve().parents[1]
CONTRACT = (BASE/"records"/"privacy_r97_requirements.json").read_bytes()


class IntegerMass(unittest.TestCase):
    def test_explicit_probabilities(self):
        self.assertEqual(counts.mass_row(1, 2), (4, 4, 4))
        self.assertEqual(counts.mass_row(0, 3), (16, 4, 2, 2))
        self.assertEqual(counts.mass_row(1, 1), (2, 4))

    def test_ratios_normalization_and_expected_loss(self):
        for cap in (1, 2, 3, 16, 256):
            result = counts.verify_mass_table(cap)
            self.assertEqual(result["directed_atom_checks"], 2 * cap * (cap + 1))
            self.assertLess(3 * result["max_expected_absolute_noise_numerator"],
                            4 * result["denominator"])

    def test_every_ticket_small_caps(self):
        for cap in range(1, 5):
            for true in range(cap + 3):
                bits = {str(i): True for i in range(true)}
                bits["excluded"] = False
                seen = [0] * (cap + 1)
                for ticket in range(3 << cap):
                    with patch.object(counts.secrets, "randbelow", return_value=ticket) as rng:
                        seen[counts._sample(bits, cap)] += 1
                        rng.assert_called_once_with(3 << cap)
                self.assertEqual(tuple(seen), counts.mass_row(min(true, cap), cap))

    def test_domain(self):
        for cap in (0, 257, False, 4.0):
            with self.assertRaises(Refusal):
                counts.mass_row(0, cap)
        for bits in ({1: True}, {"a": 1}, {"": False}, []):
            with self.assertRaises(Refusal):
                counts._sample(bits, 4)


class Ledger(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"study.db"
        self.key = secrets.token_bytes(32)
        self.policy = counts.CountPolicy("PublicRoster", 12, 2)
        self.ledger = counts.CountLedger(self.path, self.policy, self.key)
        self.h = self.ledger.initialize()

    def draw(self, name, head, bits=None):
        return self.ledger.draw({} if bits is None else bits, request=name, expected_head=head)

    def test_sequence_and_budget(self):
        first = self.draw("Q1", self.h, {"PRIVATE_ENTITY_ID": True})
        self.assertNotIn(b"PRIVATE_ENTITY_ID", self.path.read_bytes())
        self.ledger = counts.CountLedger(self.path, self.policy, self.key)
        with patch.object(counts.secrets, "randbelow", side_effect=AssertionError):
            self.assertEqual(self.draw("Q1", self.h), first)
        second = self.draw("Q2", first["controller_head"])
        self.assertEqual(second["composed_ln2_units"], 2)
        with self.assertRaises(BudgetExceeded):
            self.draw("Q3", second["controller_head"])
        recovered = self.draw("Q1", second["controller_head"])
        self.assertEqual(recovered["value"], first["value"])
        self.assertEqual(recovered["composed_ln2_units"], 2)
        self.assertFalse(recovered["full_release_authorized"])

    def test_invalid_input_and_precommit_failure_no_debit(self):
        with self.assertRaises(Refusal):
            self.draw("bad", self.h, {"x": 1})
        with patch.object(counts.secrets, "randbelow", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.draw("Q1", self.h)
        self.assertEqual(self.draw("Q2", self.h)["composed_ln2_units"], 1)

    def test_head_fences_and_rollback(self):
        old = self.path.read_bytes()
        first = self.draw("Q1", self.h)
        with self.assertRaises(Refusal):
            self.draw("Q2", self.h)
        self.path.write_bytes(old)
        with self.assertRaises(Refusal):
            self.draw("Q2", first["controller_head"])

    def test_modified_output(self):
        first = self.draw("Q1", self.h)
        db = sqlite3.connect(self.path)
        with db:
            db.execute("UPDATE draws SET output=(output+1)%13")
        db.close()
        with self.assertRaises(Refusal):
            self.draw("Q1", first["controller_head"])

    def test_policy_key_and_reinitialization(self):
        with self.assertRaises(Refusal):
            self.ledger.initialize()
        for policy, key in [(counts.CountPolicy("PublicRoster", 12, 3), self.key),
                            (self.policy, secrets.token_bytes(32))]:
            with self.assertRaises(Refusal):
                counts.CountLedger(self.path, policy, key).draw({}, request="Q1", expected_head=self.h)

    def test_concurrent_distinct_requests_charge_once(self):
        def run(name):
            try:
                return self.draw(name, self.h)
            except Refusal:
                return None
        with ThreadPoolExecutor(2) as pool:
            result = list(pool.map(run, ("Q1", "Q2")))
        self.assertEqual(result.count(None), 1)
        self.assertEqual(next(r for r in result if r)["composed_ln2_units"], 1)

    def test_concurrent_identical_requests_return_one_receipt(self):
        with ThreadPoolExecutor(4) as pool:
            result = list(pool.map(lambda _: self.draw("Q1", self.h), range(4)))
        self.assertTrue(all(x == result[0] for x in result))
        self.assertEqual(result[0]["composed_ln2_units"], 1)


class Intake(unittest.TestCase):
    def setUp(self):
        self.keys = {role: Ed25519PrivateKey.generate() for role in intake.ROLES}
        self.trust = {"keys": {k: v.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
            for k, v in self.keys.items()}, "schema": intake.SCHEMA, "valid_from_ns": 10,
            "expires_ns": 20, "revoked": []}
        self.scope = {"schema": intake.SCHEMA, "requirements_sha256": intake.REQUIREMENTS_SHA256,
                      "checkpoint_sha256": intake.CHECKPOINT_SHA256}
        for item in ("candidate", "population", "protocol", "prior_head", "challenge"):
            self.scope[item + "_sha256"] = sha(["SYNTHETIC", item])
        self.files = {}
        self.packet = {"scope": self.scope, "tracks": {}}

    def add(self, gate, decision="PASS"):
        a = {}
        if decision == "PASS":
            n = len(intake.requirements(CONTRACT)[gate]["required_return"])
            for index in range(1, n + 1):
                slot = f"{gate}.{index:02}"
                raw = ("SYNTHETIC TEST BYTES " + slot).encode()
                self.files[slot] = raw
                a[slot] = sha256(raw).hexdigest()
        signatures = {}
        for role in intake.ROLE_MAP[gate]:
            message = intake.signed_message(sha(self.scope), sha(self.trust), gate, role, decision, a)
            signatures[role] = self.keys[role].sign(message).hex()
        self.packet["tracks"][gate] = {"decision": decision, "attachments": a,
                                        "signatures": signatures}

    def verify(self, now=11, scope_pin=None, trust_pin=None):
        return intake.assess(CONTRACT, canonical(self.packet), canonical(self.trust), self.files,
                             expected_scope_sha256=scope_pin or sha(self.scope),
                             expected_trust_sha256=trust_pin or sha(self.trust), now_ns=now)

    def test_original_contract_and_local_posture(self):
        initial = intake.empty_report(CONTRACT)
        self.assertEqual(sum(r["required_slots"] for r in initial["tracks"].values()), 24)
        self.assertTrue(all(r["status"] == "NOT_SUPPLIED" for r in initial["tracks"].values()))
        self.assertFalse(intake.local_preflight(BASE/"source")["host_admitted"])
        with self.assertRaises(ValueError):
            intake.empty_report(CONTRACT + b" ")

    def test_all_ten_signatures_never_grant(self):
        for group in intake.ROLE_MAP:
            self.add(group)
        report = self.verify()
        self.assertEqual(report["status"], "COMPLETE_ENVELOPES_AWAIT_INDEPENDENT_REVIEW")
        self.assertEqual(sum(x["verified_signatures"] for x in report["tracks"].values()), 10)
        for key in ("full_release_authorized", "host_admitted", "independence_established",
                    "real_sources_authorized", "protected_evaluation_accepted"):
            self.assertIs(report[key], False)

    def test_unknown_and_fail_remain_blocked(self):
        self.add("science", "UNKNOWN")
        self.add("publisher", "FAIL")
        report = self.verify()
        self.assertEqual(report["tracks"]["science"]["issuer_claim"], "UNKNOWN")
        self.assertEqual(report["tracks"]["publisher"]["issuer_claim"], "FAIL")
        self.assertEqual(report["status"], "BLOCKED_EXTERNAL_DEPENDENCIES")

    def test_changed_evidence(self):
        self.add("host")
        self.files["host.01"] += b"mutation"
        with self.assertRaises(ValueError):
            self.verify()
        del self.files["host.01"]
        with self.assertRaises(ValueError):
            self.verify()

    def test_decision_tampering(self):
        self.add("host", "FAIL")
        self.packet["tracks"]["host"]["decision"] = "UNKNOWN"
        with self.assertRaisesRegex(ValueError, "SIGNATURE"):
            self.verify()

    def test_context_substitution(self):
        self.add("science")
        self.scope["population_sha256"] = sha(["another population"])
        with self.assertRaisesRegex(ValueError, "SIGNATURE"):
            self.verify()
        self.scope["checkpoint_sha256"] = sha(["another checkpoint"])
        with self.assertRaisesRegex(ValueError, "SCOPE"):
            self.verify()

    def test_pins_expiry_and_revocation(self):
        self.add("publisher")
        for kwargs in ({"now": 9}, {"now": 20}, {"trust_pin": sha("untrusted")},
                       {"scope_pin": sha("other scope")}):
            with self.assertRaises(ValueError):
                self.verify(**kwargs)
        self.trust["revoked"].append(self.trust["keys"]["lineage_reviewer"])
        with self.assertRaisesRegex(ValueError, "REVOKED"):
            self.verify()

    def test_role_collapse_and_incomplete_quorum(self):
        self.add("custodians")
        del self.packet["tracks"]["custodians"]["signatures"]["custodian_b"]
        with self.assertRaisesRegex(ValueError, "QUORUM"):
            self.verify()
        self.trust["keys"]["custodian_b"] = self.trust["keys"]["custodian_a"]
        with self.assertRaisesRegex(ValueError, "REUSED"):
            self.verify()

    def test_unbound_bytes_and_incomplete_claims(self):
        self.add("science")
        self.files["wrong"] = b"extra"
        with self.assertRaisesRegex(ValueError, "UNBOUND"):
            self.verify()
        del self.packet["tracks"]["science"]["attachments"]["science.07"]
        with self.assertRaisesRegex(ValueError, "INCOMPLETE"):
            self.verify()

    def test_duplicate_json_field(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE"):
            intake.assess(CONTRACT, b'{"scope":{},"scope":{}}', canonical(self.trust), {},
                          expected_trust_sha256=sha(self.trust),
                          expected_scope_sha256=sha(self.scope), now_ns=11)


class Recall(unittest.TestCase):
    def test_plaintext_comparison_and_leakage(self):
        audit = recall_control()
        self.assertEqual(audit["checked_distance_values"], 8)
        self.assertEqual(audit["signs_recoverable_from_disclosed_top1"], 4)
        self.assertEqual(audit["query_replays_denied"], 4)
        self.assertEqual(audit["response_replays_denied"], 4)


if __name__ == "__main__":
    unittest.main()
