"""Replay the DEV54 exact finite budgets and compare a preserved result file."""
from __future__ import annotations

import argparse
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "source"))
from ffbbp.dev54_finite_bounds import (  # noqa: E402
    FiniteBoundRefusal, INPUT_SCHEMA, UnresolvedEvidence, compose_finite_budget,
)


def example():
    return {
        "schema": INPUT_SCHEMA,
        "labels": ["a", "b", "c"],
        "initial": {"target_lower": [1, 2, 1], "target_upper": [1, 2, 1],
                    "approximate_weights": [1, 1, 1]},
        "steps": [
            {"kind": "transition",
             "target_kernel": [["19/20", "1/25", "1/100"],
                               ["9/10", "9/100", "1/100"],
                               ["17/20", "7/50", "1/100"]],
             "approximate_kernel": [["949/1000", "41/1000", "1/100"],
                                    ["899/1000", "91/1000", "1/100"],
                                    ["849/1000", "141/1000", "1/100"]]},
            {"kind": "likelihood", "target_lower": [2, 3, 4],
             "target_upper": [2, 3, 4], "approximate": ["2001/1000", "2999/1000", 4]},
            {"kind": "prune", "keep": [True, True, False]},
        ],
        "events": [{"name": "first", "members": ["a"]},
                   {"name": "removed", "members": ["c"]},
                   {"name": "all", "members": ["a", "b", "c"]},
                   {"name": "empty", "members": []}],
    }


def _normalize(values):
    total = sum(values)
    return tuple(F(x) / total for x in values)


def _exact_target(data, initial, likelihood):
    # Independent direct finite arithmetic; no budget helper is called here.
    law = _normalize(initial)
    for step in data["steps"]:
        if step["kind"] == "transition":
            matrix = [[F(x) for x in row] for row in step["target_kernel"]]
            law = tuple(sum(law[i] * matrix[i][j] for i in range(len(law)))
                        for j in range(len(law)))
        elif step["kind"] == "likelihood":
            law = _normalize([x * F(y) for x, y in zip(law, likelihood)])
        elif step["kind"] != "prune":
            raise RuntimeError("unknown exact fixture step")
        # A prune step changes the approximation only; the target is retained.
    return law


def _check_fixture(data, target_laws):
    report = compose_finite_budget(data)
    approximate = tuple(map(F, report["final_approximate_law"]))
    observed = []
    for law in target_laws:
        distance = sum(abs(p-q) for p, q in zip(law, approximate)) / 2
        if distance > F(report["final_tv_upper"]):
            raise RuntimeError("independent target exceeds finite TV bound")
        for event in report["events"]:
            value = sum(p for p, label in zip(law, data["labels"]) if label in event["members"])
            low, high = map(F, event["target_probability_interval"])
            if not low <= value <= high:
                raise RuntimeError("independent target exceeds event bounds")
        observed.append(str(distance))
    return {"input": data, "report": report,
            "independent_exact_targets": len(observed),
            "independent_target_tv": observed,
            "largest_checked_target_tv": str(max(map(F, observed)))}


def replay():
    point = example()
    exact_case = _check_fixture(point, [_exact_target(point, (1, 2, 1), (2, 3, 4))])
    interval = deepcopy(point)
    interval["initial"]["target_lower"] = ["9/10", "19/10", "9/10"]
    interval["initial"]["target_upper"] = ["11/10", "21/10", "11/10"]
    interval["initial"]["approximate_weights"] = [1, 2, 1]
    interval["steps"][1]["target_lower"] = ["199/100", "299/100", "399/100"]
    interval["steps"][1]["target_upper"] = ["201/100", "301/100", "401/100"]
    from itertools import product
    weight_corners = list(product(*zip(interval["initial"]["target_lower"], interval["initial"]["target_upper"])))
    likelihood_corners = list(product(*zip(interval["steps"][1]["target_lower"],
                                          interval["steps"][1]["target_upper"])))
    targets = [_exact_target(interval, tuple(map(F, w)), tuple(map(F, g)))
               for w, g in product(weight_corners, likelihood_corners)]
    interval_case = _check_fixture(interval, targets)
    low_evidence = example()
    low_evidence["initial"]["target_lower"] = [1, 0, 0]
    low_evidence["initial"]["target_upper"] = [1, 0, 0]
    low_evidence["steps"] = [{"kind": "likelihood", "target_lower": [0, 0, 1],
                              "target_upper": [0, 0, 1], "approximate": [0, 0, 1]}]
    try:
        compose_finite_budget(low_evidence)
    except UnresolvedEvidence as exc:
        refusal = {"input": low_evidence, "type": type(exc).__name__, "reason": str(exc)}
    else:
        raise RuntimeError("zero target evidence was not refused")
    return {
        "schema": "FFBBP_DEV54_MATHEMATICAL_REPLAY_V1",
        "historical_baseline": "00dd28cdaa278ef1e995b5d5fbd971af6a27081a",
        "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in (
            "runtime/source/ffbbp/dev54_finite_bounds.py",
            "runtime/tests/test_dev54_finite_bounds.py",
            "verification/diagnostics/dev54_math.py")},
        "cases": {"point_inputs": exact_case, "interval_inputs": interval_case},
        "expected_refusal": refusal,
        "finite_input_bounds_only": True,
        "lean_verification_of_new_python_implementation": False,
        "historical_certificates_reclassified": False,
        "upstream_continuous_error_certificate": False,
        "independent_acceptances_added": 0,
        "release_authorized": False,
    }


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise FiniteBoundRefusal("duplicate JSON key " + key)
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    except (ValueError, OverflowError) as exc:
        raise FiniteBoundRefusal("invalid or duplicate-key JSON record") from exc


def canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          allow_nan=False, ensure_ascii=True).encode("ascii")
    except (ValueError, TypeError, OverflowError) as exc:
        raise FiniteBoundRefusal("record is not finite canonical JSON") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Calculate a supplied finite input instead of the two demonstrations")
    parser.add_argument("--check", type=Path, help="Require complete canonical agreement with an existing result")
    parser.add_argument("--output", type=Path, help="Write a new result; existing paths are never overwritten")
    options = parser.parse_args()
    try:
        result = compose_finite_budget(read_json(options.input)) if options.input else replay()
        # Python equality identifies False with 0 and 1 with 1.0. Evidence
        # identity must preserve JSON types, so compare canonical bytes.
        if options.check and canonical(read_json(options.check)) != canonical(result):
            raise FiniteBoundRefusal("record differs from the fresh complete result")
        text = json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
        if options.output:
            with options.output.open("x", encoding="utf-8") as destination:
                destination.write(text)
            print(json.dumps({"status": "WRITTEN", "output": str(options.output),
                              "sha256": sha256(text.encode()).hexdigest()}))
        elif options.check:
            print(json.dumps({"status": "EXACT_MATCH", "record": str(options.check),
                              "sha256": sha256(options.check.read_bytes()).hexdigest()}))
        else:
            print(text, end="")
    except (FiniteBoundRefusal, UnresolvedEvidence, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
