"""Emit a synthetic privacy audit. No network, external key generation or grants."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile
import secrets

from ffbbp.common import Refusal, BudgetExceeded
from ffbbp.advance_privacy import CountLedger, CountPolicy, verify_mass_table
from ffbbp.advance_privacy_r97 import empty_report, local_preflight
from ffbbp.privacy import PaillierPrivate, EncryptedRecallClient, EncryptedRecallServer


def _check(ok):
    if not ok:
        raise Refusal("audit condition failed")


def _must_refuse(fn, error=Refusal):
    try:
        fn()
    except error:
        return
    raise Refusal("missing denial")


def recall_control():
    """A synthetic label is perfectly visible if the shortlist index is disclosed."""
    key = PaillierPrivate.generate(2048)
    client = EncryptedRecallClient(key, 2, scale=100, bound=4.0)
    bank = [(-2., 0.), (2., 0.)]
    server = EncryptedRecallServer(key.public, bank, scale=100, bound=4.0)
    observed = []
    for query in ((-3., 0.), (-1., 0.), (1., 0.), (3., 0.)):
        msg = client.query(query)
        reply = server.evaluate(msg)
        _must_refuse(lambda: server.evaluate(msg))
        result = client.decrypt_scores(reply, 2)
        _must_refuse(lambda: client.decrypt_scores(reply, 2))
        exact = [sum((x-y)**2 for x, y in zip(query, proto)) for proto in bank]
        _check(result["indices"] == sorted(range(2), key=lambda i: exact[i]) and
               result["squared_distances"] == sorted(exact))
        observed.append(result["indices"][0] == int(query[0] > 0))
    _check(all(observed))
    return {"scope": "one ephemeral local key, plaintext two-prototype bank, no key export",
            "checked_distance_values": 8, "query_replays_denied": 4,
            "response_replays_denied": 4, "signs_recoverable_from_disclosed_top1": sum(observed),
            "synthetic_queries": len(observed), "check": "keep shortlist and subsequent accesses private",
            "server_computation_authenticated": False, "independent_review": False}


def budget_control():
    with tempfile.TemporaryDirectory() as d:
        db = Path(d)/"budget.db"
        policy = CountPolicy("SyntheticCount", 16, 2)
        key = secrets.token_bytes(32)
        ledger = CountLedger(db, policy, key)
        h = ledger.initialize()
        first = ledger.draw({"alpha": True, "beta": False}, request="first", expected_head=h)
        restarted = CountLedger(db, policy, key)
        _check(restarted.draw({}, request="first", expected_head=h) == first)
        second = restarted.draw({}, request="second", expected_head=first["controller_head"])
        _must_refuse(lambda: restarted.draw({}, request="third",
                     expected_head=second["controller_head"]), BudgetExceeded)
        _check(second["composed_ln2_units"] == 2)
    return {"charged_draws": 2, "composed_epsilon": "2 ln(2)", "delta": 0,
            "lost_reply_recovered": True, "third_draw_refused": True,
            "raw_inputs_or_draws_in_report": False}


def audit(contract, root):
    return {"schema": "FFBBP_LOCAL_PRIVACY_REVIEW_V1",
            "paillier": recall_control(), "ckks": "UNQUALIFIED_NO_EXECUTION",
            "entity_count": verify_mass_table(16), "budget": budget_control(),
            "intake": empty_report(contract), "preflight": local_preflight(root),
            "full_release_authorized": False, "b060_exited": False}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requirements", type=Path,
                        default=root.parent/"records"/"privacy_r97_requirements.json")
    args = parser.parse_args()
    print(json.dumps(audit(args.requirements.read_bytes(), root), sort_keys=True, indent=2))
