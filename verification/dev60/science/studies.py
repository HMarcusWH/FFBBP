"""Prospective study preparation. Hash consistency cannot establish authorization."""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re


# B056 requires both C and O. Each has a separate calibrated observation law,
# population, comparison, endpoint family and preregistration.
DESIGNS = {
    "B053": {
        "arms": ["ffbbp", "bytetrack", "botsort", "ocsort", "pda", "jpda"],
        "strata": ["complete_scene", "occlusion", "unavailable_inputs"],
        "endpoints": ["HOTA", "IDF1", "CLEAR", "existence_brier", "association_brier"],
        "bindings": ["raw_frame_manifest", "detector_conditions", "trackeval",
                     "stone_soup_parity", "clock_and_preprocessing"],
    },
    "B054": {
        "arms": ["ffbbp", "independent_entities", "interaction_only"],
        "strata": ["null", "ambiguous", "strong_coupling", "simultaneous_events", "cap_stress"],
        "endpoints": ["pair_brier", "partition", "split_timing", "merge_timing",
                      "birth_death", "lineage", "overlap_coverage"],
        "bindings": ["raw_scene_manifest", "group_construct", "lineage_adjudication"],
    },
    "B055": {
        "arms": ["ffbbp", "field", "sensor", "common_nuisance", "independent",
                 "interaction", "hybrid"],
        "strata": ["distinguishable", "equivalent", "weak_probe", "miscalibrated",
                   "null", "out_of_bank"],
        "endpoints": ["predictive_brier", "false_claim", "power", "abstention"],
        "bindings": ["blinded_generators", "equivalence_classes", "selection_law",
                     "rival_priors", "probe_calibration", "distinguishability"],
    },
    "B056-C": {
        "arms": ["ffbbp_marked_poisson", "rate_only"],
        "strata": ["time_transfer", "source_transfer", "censored", "overdispersion"],
        "endpoints": ["count_log_score", "mark_score", "rate_coverage", "residuals"],
        "bindings": ["event_stream", "exposure_history", "units", "opportunity_law"],
    },
    "B056-O": {
        "arms": ["ffbbp_linear_gaussian", "reference_inversion"],
        "strata": ["time_transfer", "source_transfer", "ill_conditioned", "calibration_shift"],
        "endpoints": ["operator_log_score", "predictive_coverage", "residuals"],
        "bindings": ["operator_measurements", "operator_calibration", "units", "noise_law"],
    },
}

ROLES = ("protocol_owner", "exposure_reviewer", "source_custodian",
         "inference_operator", "evaluator", "independent_reviewer")
COMMON = ("rights", "checkpoint_exposure", "target_population", "label_quarantine",
          "preprocessing", "model_and_environment", "selection_and_stopping",
          "cluster_dependence", "multiplicity_and_power", "b057_calibration_plan",
          "failure_event_and_thresholds", "compute_accounting", "external_protocol")
OUTCOMES = ("scored", "timeout", "refused", "unavailable", "error", "over_budget")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact_keys(obj, keys, message):
    require(type(obj) is dict and obj.keys() == set(keys), message)


def digest(value):
    wire = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(wire.encode()).hexdigest()


def check_hash(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)
            and value != "0" * 64, "expected a nonzero SHA-256 reference")


def template(profile):
    """Blank fields require commitments from study administrators before freezing."""
    design = DESIGNS[profile]
    return {
        "schema": "DEV60_STUDY_V1",
        "profile": profile,
        "design_sha256": digest(design),
        "roles": dict.fromkeys(ROLES),
        "bindings": dict.fromkeys((*COMMON, *design["bindings"])),
        "model_sha256": dict.fromkeys(design["arms"]),
        "endpoints": dict.fromkeys(design["endpoints"]),
        "excluded_roots": [],
        "budget_ms": None,
        "seeds": [],
        "roster": [],
    }


def freeze(plan):
    """Validate a proposal. Sampling units are whole, opaque dependence clusters."""
    require(isinstance(plan, dict) and isinstance(plan.get("profile"), str)
            and plan["profile"] in DESIGNS, "unknown study profile")
    profile = plan["profile"]
    design = DESIGNS[profile]
    skeleton = template(profile)
    exact_keys(plan, skeleton, "plan fields")
    for key in ("schema", "design_sha256"):
        require(plan[key] == skeleton[key], "protocol revision mismatch")
    for key in ("roles", "bindings", "model_sha256", "endpoints"):
        exact_keys(plan[key], skeleton[key], f"{key} fields")
        for value in plan[key].values():
            check_hash(value)
    require(len(set(plan["roles"].values())) == len(ROLES), "overlapping role commitments")
    require(type(plan["budget_ms"]) is int and plan["budget_ms"] > 0, "missing matched budget")
    seeds = plan["seeds"]
    require(type(seeds) is list and seeds and all(type(s) is int and s >= 0 for s in seeds)
            and len(set(seeds)) == len(seeds), "invalid seed roster")
    excluded = plan["excluded_roots"]
    require(type(excluded) is list and excluded, "development/calibration exclusions required")
    for root in excluded:
        check_hash(root)
    seen = set(excluded)
    require(len(seen) == len(excluded), "duplicate excluded root")
    require(type(plan["roster"]) is list, "roster must be a list")
    strata = set()
    for unit in plan["roster"]:
        exact_keys(unit, ("cluster_sha256", "stratum", "raw_sha256", "label_seal_sha256"),
                   "unexpected roster fields")
        for key in ("cluster_sha256", "raw_sha256", "label_seal_sha256"):
            check_hash(unit[key])
            require(unit[key] not in seen, "overlap with another unit or exposed root")
            seen.add(unit[key])
        require(unit["stratum"] in design["strata"], "invalid stratum")
        strata.add(unit["stratum"])
    require(strata == set(design["strata"]), "missing required stratum")
    return digest(plan)


def reconcile(plan, expected_sha256, receipts):
    """Reconcile evaluator receipts. Repeated seeds are nested, never additional units."""
    require(freeze(plan) == expected_sha256, "plan changed after freeze")
    design = DESIGNS[plan["profile"]]
    require(type(receipts) is list, "expected a receipt array")
    units = {unit["cluster_sha256"]: unit for unit in plan["roster"]}
    remaining = {(cluster, seed, arm) for cluster in units
                 for seed in plan["seeds"] for arm in design["arms"]}
    failed = {arm: set() for arm in design["arms"]}
    counts, records = Counter(), set()
    for row in receipts:
        exact_keys(row, ("plan_sha256", "cluster_sha256", "seed", "arm", "raw_sha256",
                         "model_sha256", "label_seal_sha256", "receipt_sha256",
                         "elapsed_ms", "outcome", "prediction_seal_sha256",
                         "scores_sha256", "event_failed"), "receipt fields")
        require(row["plan_sha256"] == expected_sha256, "wrong study")
        cluster, seed, arm = row["cluster_sha256"], row["seed"], row["arm"]
        require(type(seed) is int and type(arm) is str and type(cluster) is str
                and (cluster, seed, arm) in remaining, "duplicate or unplanned observation")
        remaining.remove((cluster, seed, arm))
        require(row["model_sha256"] == plan["model_sha256"][arm], "wrong model")
        for key in ("raw_sha256", "label_seal_sha256"):
            require(row[key] == units[cluster][key], "mismatched source or label commitment")
        check_hash(row["receipt_sha256"])
        require(row["receipt_sha256"] not in records, "reused run receipt")
        records.add(row["receipt_sha256"])
        elapsed = row["elapsed_ms"]
        status = row["outcome"]
        require(type(elapsed) is int and elapsed >= 0 and status in OUTCOMES, "outcome fields")
        require(type(row["event_failed"]) is bool, "failure event must be Boolean")
        if status == "scored":
            require(elapsed <= plan["budget_ms"], "scored run exceeded matched budget")
            check_hash(row["prediction_seal_sha256"])
            exact_keys(row["scores_sha256"], design["endpoints"], "missing or extra endpoint")
            for value in row["scores_sha256"].values():
                check_hash(value)
        else:
            require(row["event_failed"] is True and row["scores_sha256"] is None,
                    "an unsuccessful run must count as failure")
            if status == "over_budget":
                require(elapsed > plan["budget_ms"], "budget violation inconsistent")
            if row["prediction_seal_sha256"] is not None:
                check_hash(row["prediction_seal_sha256"])
        counts[status] += 1
        if row["event_failed"]:
            failed[arm].add(cluster)
    require(not remaining, f"{len(remaining)} missing run receipts")
    by_group = {}
    for stratum in design["strata"]:
        group = {c for c, u in units.items() if u["stratum"] == stratum}
        by_group[stratum] = {
            "clusters": len(group),
            "failed_clusters": {arm: len(group & bad) for arm, bad in failed.items()},
        }
    return {
        "profile": plan["profile"], "plan_sha256": expected_sha256,
        "receipts_sha256": digest(receipts), "outcomes": dict(counts),
        "by_stratum": by_group, "scientific_acceptance": False,
        "external_custody_checked": False,
    }


def zero_failure_design(max_rate, family_alpha, comparisons):
    """Smallest n with (1-max_rate)^n <= family_alpha/comparisons.

    This is exact only for the zero-failure planning scenario with iid clusters
    in each comparison. It is not a power analysis or an interval for failed runs.
    """
    require(type(max_rate) is Fraction and type(family_alpha) is Fraction
            and 0 < max_rate < 1 and 0 < family_alpha < 1
            and type(comparisons) is int and comparisons > 0, "invalid design")
    limit = family_alpha / comparisons
    low, high = 0, 1
    while (1 - max_rate) ** high > limit:
        low, high = high, high * 2
    while low + 1 < high:
        n = (low + high) // 2
        if (1 - max_rate) ** n <= limit:
            high = n
        else:
            low = n
    return high


def no_duplicates(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate JSON key")
    return dict(pairs)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("template").add_argument("profile", choices=DESIGNS)
    commands.add_parser("freeze").add_argument("plan")
    audit = commands.add_parser("reconcile")
    audit.add_argument("plan")
    audit.add_argument("approved_digest")
    audit.add_argument("receipts")
    args = parser.parse_args()
    if args.action == "template":
        result = template(args.profile)
    elif args.action == "freeze":
        result = {"plan_sha256": freeze(read(args.plan)), "scientific_acceptance": False}
    else:
        result = reconcile(read(args.plan), args.approved_digest, read(args.receipts))
    print(json.dumps(result, indent=2, sort_keys=True))
