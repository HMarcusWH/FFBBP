"""Compare every frozen Q2 factor-tape record with a fresh current-source call.

This verifies source-issued factors, categories, parent weights and source
ordinal order. It is an execution observation, not an integration-error bound.
No cache, producer replacement or monkeypatch changes the source calls.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev58_certificates as chain

SCHEMA = "FFBBP_DEV58_ALL_INDEXED_SOURCE_FACTORS_REPLAY_V1"
CASES = ("C06_B1_unavailable_unscheduled", "C08_B1_shift_minus025")
PREFIX = "evidence/b017_build3i3_indexed_q2/"
PROTOCOL = "evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json"
canonical, require, digest = chain.canonical, chain.require, chain.digest


def match_record(raw, category, factor):
    require(type(category) is int and 0 <= category < 12 and type(factor) is float
            and math.isfinite(factor) and factor >= 2.0**-1022, "invalid source factor/category")
    fresh = struct.pack("<Bd", category, factor)
    require(raw == fresh, "current source factor or category differs from sealed tape")
    return fresh


def compute():
    runner_sha = digest(Path(__file__))
    helper_sha = digest(HERE / "dev58_certificates.py")
    originals = chain.baseline()
    sys.path.insert(0, str(chain.SOURCE))
    from ffbbp.b017_build3_source_bounds import admitted_case
    from ffbbp.e7_e3g_population_quadrature import transition_row
    from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood

    rows = []
    for case in CASES:
        started = time.monotonic()
        manifest_path = chain.SOURCE / (PREFIX + case + ".indexed_q2_manifest.json")
        tape_path = chain.SOURCE / (PREFIX + case + ".indexed_q2.bin")
        manifest = json.loads(manifest_path.read_bytes())
        _, model, profile, epochs = admitted_case(chain.SOURCE / PROTOCOL, case)
        first = transition_row(model, None, 2)
        require(len(first) == len(manifest["rows"]) == manifest["first_worlds"] == 1058,
                "parent source census")
        require(manifest["case_id"] == case and manifest["model_sha256"] == model.model_digest,
                "model/case identity")
        seen, categories = 0, [0] * 12
        regenerated = sha256()
        with tape_path.open("rb") as tape:
            for i, (old, prior) in enumerate(first):
                p0 = prior * selected_epoch_likelihood(model, old, epochs[0], profile, "A")
                parent = manifest["rows"][i]
                require(type(p0) is float and math.isfinite(p0) and p0 >= 2.0**-1022
                        and p0.hex() == parent["p0_hex"], "current parent factor differs from sealed tape")
                children = transition_row(model, old, 2)
                require(parent["start"] == seen and parent["count"] == len(children), "source ordinal changed")
                for child, transition in children:
                    count = len(child[0][2])
                    group = int(any(len(group) == 2 for group in child[0][3]))
                    field = child[0][0]
                    category = 4 * count + 2 * group + field
                    factor = transition * selected_epoch_likelihood(model, child, epochs[1], profile, "A")
                    fresh = match_record(tape.read(9), category, factor)
                    regenerated.update(fresh)
                    categories[category] += 1
                    seen += 1
                require(seen <= 1153156, "source path budget exceeded")
            require(tape.read(1) == b"", "unmatched trailing source tape bytes")
        require(seen == manifest["arcs"] == 1153156, "incomplete source path comparison")
        require(regenerated.hexdigest() == manifest["data_sha256"] == digest(tape_path),
                "regenerated tape digest mismatch")
        rows.append({"case_id": case, "parent_factors_compared": 1058, "child_factors_compared": seen,
                     "ordinal_category_counts": categories, "source_ordinal_order_equal": True,
                     "every_parent_factor_hex_equal": True, "every_child_record_byte_equal": True,
                     "manifest_sha256": digest(manifest_path), "tape_sha256": digest(tape_path),
                     "regenerated_tape_sha256": regenerated.hexdigest(),
                     "elapsed_seconds": round(time.monotonic() - started, 6)})
        print(case + " all source factors matched: " + str(seen), flush=True)
    require(chain.baseline() == originals, "source changed during all-path comparison")
    require(digest(Path(__file__)) == runner_sha and
            digest(HERE / "dev58_certificates.py") == helper_sha, "all-path harness changed during execution")
    return {"schema": SCHEMA, "status": "PASS_ALL_CURRENT_SOURCE_FACTORS_MATCH",
            "source_map_sha256": chain.BASE_MAP_SHA, "runner_sha256": runner_sha,
            "certificate_helper_sha256": helper_sha,
            "numerical_profile_scope": "exact DEV57 historical arithmetic profile",
            "total_child_factors_compared": 2306312, "total_parent_factors_compared": 2116,
            "cases": rows, "fresh_current_source_factor_calls": True,
            "source_code_or_functions_replaced": False, "memoized_likelihood_calls": False,
            "historical_factor_tape_unchanged": True, "historical_ledger_additional_passes": 0,
            "continuous_integration_error_certified": False, "independent_scientific_acceptance": False,
            "release_authorized": False}


def run(python, out):
    out = out.resolve()
    require(not out.is_relative_to(chain.ROOT), "output must be outside repository")
    out.mkdir(parents=True, mode=0o700)
    env = chain.predecessor.clean_environment()
    profile = json.loads(subprocess.check_output([python, "-I", "-B", "-c", chain.history.PROBE],
                                                env=env, timeout=30))
    command = [python, "-I", "-B", str(Path(__file__).resolve()), "--child", "--out", str(out / "report.json")]
    started = time.monotonic()
    with (out / "replay.log").open("xb") as log:
        result = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
    process = {"returncode": result.returncode, "elapsed_seconds": round(time.monotonic() - started, 6),
               "log_sha256": digest(out / "replay.log")}
    (out / "process.json").write_bytes(canonical(process))
    require(result.returncode == 0, "all-path comparison failed; inspect retained log")
    report = json.loads((out / "report.json").read_bytes())
    report.update(process=process, profile=profile, process_log=(out / "replay.log").read_text())
    (out / "report.json").write_bytes(canonical(report))
    target = chain.DATA / "DEV58_TAPE_REPLAY.json"
    require(not target.exists(), "refuse replacing a versioned all-path observation")
    target.write_bytes(canonical(report))
    return check()


def validate(report, originals):
    require(report["schema"] == SCHEMA and report["status"] == "PASS_ALL_CURRENT_SOURCE_FACTORS_MATCH",
            "all-path scope/status")
    require(report["source_map_sha256"] == chain.BASE_MAP_SHA and
            report["runner_sha256"] == digest(Path(__file__)) and
            report["certificate_helper_sha256"] == digest(HERE / "dev58_certificates.py"), "all-path source/harness changed")
    require(report["total_child_factors_compared"] == 2306312 and report["total_parent_factors_compared"] == 2116,
            "incomplete source factor coverage")
    require([row["case_id"] for row in report["cases"]] == list(CASES), "all-path case census")
    for row in report["cases"]:
        case = row["case_id"]
        categories = Counter((chain.SOURCE / (PREFIX + case + ".indexed_q2.bin")).read_bytes()[::9])
        require(row["manifest_sha256"] == originals[PREFIX + case + ".indexed_q2_manifest.json"] and
                row["regenerated_tape_sha256"] == row["tape_sha256"] == originals[PREFIX + case + ".indexed_q2.bin"],
                "source tape not matched")
        require(row["parent_factors_compared"] == 1058 and row["child_factors_compared"] == 1153156 and
                len(row["ordinal_category_counts"]) == 12 and
                all(type(x) is int and x >= 0 for x in row["ordinal_category_counts"]) and
                row["ordinal_category_counts"] == [categories[k] for k in range(12)] and
                sum(row["ordinal_category_counts"]) == 1153156 and
                row["source_ordinal_order_equal"] is True and row["every_parent_factor_hex_equal"] is True and
                row["every_child_record_byte_equal"] is True, "incomplete case comparison")
    require(report["fresh_current_source_factor_calls"] is True and
            report["historical_factor_tape_unchanged"] is True and
            report["source_code_or_functions_replaced"] is False and report["memoized_likelihood_calls"] is False and
            report["historical_ledger_additional_passes"] == 0 and
            report["continuous_integration_error_certified"] is False and
            report["independent_scientific_acceptance"] is False and report["release_authorized"] is False,
            "all-path unsupported promotion")
    require(report["process"]["returncode"] == 0 and 0 <= report["process"]["elapsed_seconds"] <= 1800 and
            report["process"]["log_sha256"] == sha256(report["process_log"].encode()).hexdigest(), "all-path process evidence")
    require(report["process_log"].splitlines() == [case + " all source factors matched: 1153156" for case in CASES],
            "all-path observed progress changed")
    require(report["profile"] == json.loads((chain.DATA / "DEV57_CERTIFICATES.json").read_bytes())["profile"],
            "all-path arithmetic profile changed")


def check():
    originals = chain.baseline()
    raw = (chain.DATA / "DEV58_TAPE_REPLAY.json").read_bytes()
    report = json.loads(raw)
    require(raw == canonical(report), "noncanonical all-path report")
    validate(report, originals)
    return {"status": "PASS_SAVED_ALL_PATH_SOURCE_COMPARISON", "child_factors_compared_in_recorded_run": 2306312,
            "parent_factors_compared_in_recorded_run": 2116,
            "source_factors_reexecuted_by_this_check": False, "independent_scientific_acceptance": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--python")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.child:
        args.out.write_bytes(canonical(compute()))
    elif args.run:
        require(args.python and args.out, "run needs --python --out")
        print(json.dumps(run(args.python, args.out), sort_keys=True))
    elif args.check:
        print(json.dumps(check(), sort_keys=True))
    else:
        parser.error("select --run or --check")


if __name__ == "__main__":
    main()
