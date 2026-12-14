"""Exercise the optional partition API on the four admitted DEV56 B017 cases.

This is a fixed-field, one-newborn, no-survivor epoch-one calculation. The
source envelope premises remain conditional. The subsequent finite-cell budget
has no transition steps; it is not a two-epoch or full-posterior certificate.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
from hashlib import sha256
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
sys.path[:0] = [str(HERE), str(SOURCE)]

import dev56_bounds as original
from dev55_partition_bounds import posterior_bounds
from dev56_certificate import verify_bounds
from ffbbp.dev58_certified_inference import (
    INPUT_SCHEMA, MAX_CELLS, certify_partition_inference, verify_partition_result,
)

SAVED = ROOT / "verification/evidence/DEV58_B017.json"
REFERENCE = ROOT / "verification/evidence/DEV56_BOUNDS.json"
REFERENCE_SHA = "c555630edd1c27eb0f40d4a5e82dc7a11b5d6d91197f5bbe0bca9a8c7d7ade16"
LEVELS = (2, 4, 8)
EVENT = "newborn_y_ge_one_half"
FLAGS = {
    "upstream_enclosure_provenance_verified": False,
    "continuous_to_atomic_tv_certified": False,
    "scientific_qualification": False,
    "release_authorized": False,
    "default_runtime_route_changed": False,
    "whole_b017_posterior_certified": False,
    "two_epoch_history_certified": False,
}


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def exact_json_digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                     allow_nan=False).encode("ascii")
    return sha256(raw).hexdigest()


def runtime_manifest():
    result = {}
    for path in sorted(SOURCE.rglob("*")):
        rel = path.relative_to(SOURCE)
        if "__pycache__" in rel.parts or ".pytest_cache" in rel.parts:
            continue
        require(not path.is_symlink(), "linked source input")
        if path.is_file():
            result[rel.as_posix()] = digest(path)
        else:
            require(path.is_dir(), "special source input")
    require(result, "empty source tree")
    return result


def inspected_sources():
    paths = {Path(__file__).resolve(), HERE / "dev56_bounds.py",
             HERE / "dev55_partition_bounds.py", HERE / "dev56_certificate.py",
             original.PROTOCOL, REFERENCE}
    for name, module in tuple(sys.modules.items()):
        if name == "ffbbp" or name.startswith(("ffbbp.", "ffbbp_research_reference")):
            path = Path(module.__file__).resolve()
            require(path.is_relative_to(SOURCE), "unexpected runtime import owner")
            paths.add(path)
    return {path.relative_to(ROOT).as_posix(): digest(path) for path in sorted(paths)}


def reference():
    require(digest(REFERENCE) == REFERENCE_SHA, "original DEV56 evidence changed")
    document = json.loads(REFERENCE.read_bytes())
    return {(r["case"], r["field"], level["cells"]): level
            for r in document["results"] for level in r["continuous"]}


def build_input(case, field, subdivisions):
    """Use unchanged source envelopes and real route-A midpoint likelihoods."""
    require(type(field) is int and field in (0, 1), "field must be 0 or 1")
    require(type(subdivisions) is int and subdivisions in LEVELS,
            "new API campaign supports only 4, 16 or 64 cells")
    require(subdivisions**2 <= MAX_CELLS, "runtime cell limit")
    _, model, profile, epochs = original.admitted_case(original.PROTOCOL, case)
    require(model.group.influence_shapes(None, 0) == original.SHAPES, "changed newborn prior")
    epoch = epochs[1]
    cells, weights, members, points = [], [], [], []
    boxes, masses, indicators = zip(*original.partition(subdivisions))
    likes = []
    geometry = []
    for index, (box, mass, event) in enumerate(zip(boxes, masses, indicators, strict=True)):
        label = f"x{index // subdivisions:02d}_y{index % subdivisions:02d}"
        likelihood = original.cell_epoch_envelope(model, profile, epoch, field, (box,), False)
        likes.append(likelihood)
        midpoint = tuple((lo + hi) / 2 for lo, hi in box)
        native_point = tuple(map(float, midpoint))
        require(tuple(map(F, native_point)) == midpoint, "midpoint not exactly representable")
        actual = original.runtime_likelihood(model, profile, epoch, field, native_point, "A")
        require(type(actual) is float and math.isfinite(actual) and actual >= 0,
                "invalid route-A midpoint likelihood")
        exact_likelihood = F(actual)
        require(likelihood[0] <= exact_likelihood <= likelihood[1],
                "computed midpoint likelihood outside its source envelope")
        representative_mass = (mass[0] + mass[1]) / 2
        weight = representative_mass * exact_likelihood
        require(mass[0] * likelihood[0] <= weight <= mass[1] * likelihood[1],
                "midpoint weight outside rectangular relaxation")
        cells.append({"label": label, "prior_mass": list(map(str, mass)),
                      "likelihood": list(map(str, likelihood))})
        weights.append(str(weight))
        if event:
            members.append(label)
        geometry.append({"label": label, "box": [list(map(str, axis)) for axis in box],
                         "event": bool(event)})
        points.append({"label": label, "coordinates": list(map(str, midpoint)),
                       "route_a_likelihood_hex": actual.hex(),
                       "route_a_likelihood_exact": str(exact_likelihood),
                       "representative_prior_mass": str(representative_mass)})
    partition_sha = sha256(canonical(geometry)).hexdigest()
    payload = {
        "schema": INPUT_SCHEMA,
        "target": {
            "model": f"model_sha256:{original.MODEL};profile_sha256:{original.PROFILE};field={field};one_newborn_no_survivors",
            "observation": f"{case};sha256:{original.CASE_SHAS[case]};epoch=1",
            "partition": f"uniform_{subdivisions}x{subdivisions};sha256:{partition_sha}",
        },
        "cells": cells, "approximate_weights": weights, "steps": [],
        "events": [{"name": EVENT, "members": members}],
    }
    return payload, {"geometry": geometry, "partition_sha256": partition_sha,
                     "point_evaluations": points}, (masses, likes, [(i, i) for i in indicators])


def verify_api_result(payload, mathematical_inputs, result, old_level):
    """Cross-check against the original calculator, pivot checker and receipt."""
    require(result["input_sha256"] == exact_json_digest(payload), "API input digest mismatch")
    require(result["implementation_sha256"] == digest(SOURCE / "ffbbp/dev58_certified_inference.py"),
            "API implementation binding mismatch")
    require(result["target"] == payload["target"] and result["labels"] == [c["label"] for c in payload["cells"]],
            "API target or cell identity mismatch")
    for name in ("upstream_enclosure_provenance_verified", "cell_kernel_semantics_verified",
                 "continuous_to_atomic_tv_certified", "default_runtime_route_changed",
                 "scientific_qualification", "release_authorized"):
        require(result[name] is False, "API scope promotion: " + name)
    require(result["scope"] == "CONDITIONAL_SUPPLIED_PARTITION_AND_FINITE_CELL_KERNELS",
            "unexpected API scope")
    require(len(result["initial_partition_events"]) == 1, "unexpected direct event count")
    event = result["initial_partition_events"][0]
    require(event["name"] == EVENT and event["members"] == payload["events"][0]["members"], "event identity mismatch")
    pair = {key: tuple(map(F, event[key])) for key in ("evidence", "posterior")}
    legacy = posterior_bounds(*mathematical_inputs)
    verify_bounds(*mathematical_inputs, pair)
    verify_partition_result(*mathematical_inputs, pair)
    for name in ("evidence", "posterior"):
        require(pair[name] == legacy[name] == tuple(map(F, old_level[name])),
                "direct runtime bound differs from original DEV55/56: " + name)
    budget = result["finite_cell_budget"]
    require(budget["steps"] == [], "unexpected later-epoch budget step")
    require(budget["implementation_sha256"] == digest(SOURCE / "ffbbp/dev54_finite_bounds.py"),
            "finite implementation binding mismatch")
    require(budget["upstream_enclosure_provenance_verified"] is False
            and budget["continuous_to_atomic_tv_certified"] is False
            and budget["scientific_qualification"] is False
            and budget["programme_release"] == "DENY_FULL_RELEASE", "finite scope promotion")
    bridge = result["finite_rectangle_bridge"]
    require(bridge["precision_bits"] == 16 and bridge["rounding"] == "LOWER_DOWN_UPPER_UP"
            and bridge["outward_rounded"] is True and bridge["common_scale_preserves_normalized_laws"] is True
            and bridge["rounded_rectangle_is_relaxation"] is True
            and bridge["direct_partition_intervals_rounded"] is False, "finite bridge policy mismatch")
    raw_lower = [F(c["prior_mass"][0]) * F(c["likelihood"][0]) for c in payload["cells"]]
    raw_upper = [F(c["prior_mass"][1]) * F(c["likelihood"][1]) for c in payload["cells"]]
    scale = F(bridge["common_positive_scale"])
    require(scale == sum(raw_upper) and scale > 0, "finite bridge scale mismatch")
    lower, upper = list(map(F, bridge["target_lower"])), list(map(F, bridge["target_upper"]))
    require(len(lower) == len(upper) == len(raw_lower), "finite bridge dimension mismatch")
    for lo, hi, raw_lo, raw_hi in zip(lower, upper, raw_lower, raw_upper, strict=True):
        require(lo == F(math.floor(raw_lo / scale * (1 << 16)), 1 << 16)
                and hi == F(math.ceil(raw_hi / scale * (1 << 16)), 1 << 16),
                "finite bridge directed rounding mismatch")
        require(0 <= lo <= raw_lo / scale <= raw_hi / scale <= hi <= 1,
                "finite bridge does not contain original interval")
    require(sum(lower) > 0, "finite bridge rounded floor unavailable")
    finite_input = {"schema": "FFBBP_DEV54_FINITE_BUDGET_INPUT_V1", "labels": result["labels"],
                    "initial": {"target_lower": bridge["target_lower"], "target_upper": bridge["target_upper"],
                                "approximate_weights": payload["approximate_weights"]},
                    "steps": [], "events": payload["events"]}
    require(budget["input_sha256"] == exact_json_digest(finite_input), "finite bridge input binding mismatch")
    require(F(budget["initial"]["evidence_lower"]) == sum(lower)
            and F(budget["initial"]["evidence_upper"]) == sum(upper), "finite bridge evidence mismatch")
    exact_weights = list(map(F, payload["approximate_weights"]))
    total = sum(exact_weights)
    require(total > 0, "nonpositive midpoint approximation")
    q = [w / total for w in exact_weights]
    require(q == list(map(F, budget["final_approximate_law"])), "finite normalization mismatch")
    mask = {name for name in payload["events"][0]["members"]}
    probability = sum(value for cell, value in zip(payload["cells"], q, strict=True) if cell["label"] in mask)
    require(budget["events"][0]["name"] == EVENT
            and budget["events"][0]["members"] == payload["events"][0]["members"]
            and F(budget["events"][0]["approximate_probability"]) == probability,
            "finite event projection mismatch")
    require(0 <= F(budget["final_tv_upper"]) <= 1, "invalid finite-cell TV budget")
    return {"direct_intervals_match_original_calculator": True,
            "original_pivot_checker_passed": True, "runtime_pivot_checker_passed": True,
            "direct_intervals_match_original_receipt": True,
            "finite_initialization_normalization_checked": True,
            "finite_rectangle_outward_rounding_checked": True,
            "approximate_event_probability": str(probability)}


def evaluate(case, field, subdivisions, old=None):
    payload, geometry, mathematical_inputs = build_input(case, field, subdivisions)
    result = certify_partition_inference(payload)
    old_level = (old or reference())[(case, field, subdivisions**2)]
    checked = verify_api_result(payload, mathematical_inputs, result, old_level)
    return {"case": case, "field": field, "epoch": 1, "cells": subdivisions**2,
            "payload": payload, **geometry, "api_result": result, "checks": checked}


def campaign():
    source_before = runtime_manifest()
    direct_before = inspected_sources()
    old = reference()
    rows = [evaluate(case, field, n, old) for case in sorted(original.CASE_SHAS)
            for field in (0, 1) for n in LEVELS]
    require(len(rows) == 12, "incorrect B017 API campaign count")
    sources = inspected_sources()
    require(all(sources[name] == value for name, value in direct_before.items()), "inspected source changed")
    require(runtime_manifest() == source_before, "runtime source changed during execution")
    return {
        "schema": "FFBBP_DEV58_B017_RUNTIME_BRIDGE_V1",
        "scope": "B017 epoch 1; fixed field; exactly one newborn; no survivors; Y >= 1/2",
        "protocol_sha256": original.PROTOCOL_SHA, "model_digest": original.MODEL,
        "profile_digest": original.PROFILE, "observation_digests": original.CASE_SHAS,
        "original_DEV56_receipt_sha256": REFERENCE_SHA,
        "source_sha256": sources,
        "runtime_source_files": len(source_before),
        "runtime_source_manifest_sha256": sha256(canonical(source_before)).hexdigest(),
        "source_unchanged_observed": True,
        "environment": {"python": platform.python_version(), "platform": sys.platform,
                        "machine": platform.machine(), "libc": list(platform.libc_ver()),
                        "packages": {name: metadata.version(name) for name in ("numpy", "scipy")},
                        "dispatch": {name: os.environ.get(name) for name in (
                            "OPENBLAS_CORETYPE", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                            "NPY_DISABLE_CPU_FEATURES")}},
        "api_calls_executed": len(rows),
        "midpoint_likelihood_evaluations": sum(row["cells"] for row in rows),
        "runtime_cell_limit": MAX_CELLS, "measured_cell_counts": [4, 16, 64],
        "previous_256_cell_reference_reexecuted_through_new_api": False,
        "approximation": "cell-mass interval midpoint times exact dyadic value of route-A binary64 midpoint likelihood",
        "native_point_values_checked_against_cell_envelopes": True,
        "conditional_on_source_envelopes": True,
        "subsequent_budget_steps_executed": 0,
        "results": rows, **FLAGS,
    }


def comparison(report):
    """Environment descriptions may differ; numerical evidence must not."""
    return {key: value for key, value in report.items() if key != "environment"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", type=Path)
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = campaign()
    if args.check:
        saved = json.loads(SAVED.read_bytes())
        require(comparison(saved) == comparison(report), "fresh B017 API campaign differs from saved numerical evidence")
    else:
        with args.run.open("xb") as stream:
            stream.write(canonical(report))
    print(json.dumps({"actual_api_calls": report["api_calls_executed"],
                      "midpoint_likelihood_evaluations": report["midpoint_likelihood_evaluations"],
                      "all_original_intervals_matched": True,
                      "cell_counts": report["measured_cell_counts"], **FLAGS}, sort_keys=True))


if __name__ == "__main__":
    main()
