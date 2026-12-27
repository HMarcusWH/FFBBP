"""Profile-specific scalar projections from the unchanged public R80 oracle.

Reproduce both sets on an AVX512_SKX host with --check-skylakex. The public
Haswell job uses the original source in a separate process to verify all eight
exact pins before the corrected oracle is exercised in the staged tests.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dev61"))
from certificates import replay

FIXTURE = "research_cases/R83_SCALAR_COUNT_CERTIFICATION_FIXTURES.json"
PINS = HERE / "certificates/r83-haswell.json"
DISABLE = "AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR"


def components(core):
    import numpy as np
    if core == "SkylakeX":
        replay.require(np._core._multiarray_umath.__cpu_features__["AVX512_SKX"], "need AVX512_SKX")
    sys.path.insert(0, str(replay.SOURCE))
    from ffbbp_research_reference import p1p2_r80_oracle_b as oracle

    result = {}
    fixtures = json.loads((replay.SOURCE / FIXTURE).read_bytes())["fixtures"]
    pins = json.loads(PINS.read_bytes())
    for item in fixtures:
        raw = (replay.SOURCE / "research_cases" / item["source_case_file"]).read_bytes()
        replay.require(replay.sha(raw) == item["source_case_sha256"], "case source drift")
        case = json.loads(raw)
        output = oracle.solve(case)
        row, = [r for r in output["components"] if r["id"] == item["selected_component_id"]]
        raw = json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        b = np.zeros(len(row["gaussian_base_mean"]))
        c = case["c"]
        b[1], b[2], b[-1] = c["field_gain"], c["nuisance_gain"], c["operator_gain"]
        key = item["selected_component_sha256"]
        actual = dict(sha256=replay.sha(raw), mu=float(b @ row["gaussian_base_mean"]),
                      variance=float(b @ row["gaussian_base_covariance"] @ b))
        original = dict(sha256=key, mu=item["params"]["mu"], variance=item["params"]["variance"])
        replay.require(actual == (pins[key] if core == "Haswell" else original),
                       "R83 component or projection drift: " + key)
        result[key] = row
    replay.require(len(pins) == len(result) == len(fixtures) == 8 and result.keys() == pins.keys(),
                   "R83 component census")
    return result


def checked_components(core):
    env = replay.original.clean_environment()
    env["OPENBLAS_CORETYPE"] = core
    if core == "Haswell":
        env["NPY_DISABLE_CPU_FEATURES"] = DISABLE
    return json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", __file__, "--components", core], env=env, timeout=180))


def max_difference(a, b):
    """Report the measured difference after requiring both exact hashes."""
    replay.require(type(a) is type(b), "R83 type drift")
    if type(a) is float:
        return abs(a - b)
    if type(a) is dict:
        replay.require(a.keys() == b.keys(), "R83 field drift")
        return max((max_difference(v, b[k]) for k, v in a.items()), default=0)
    if type(a) is list:
        return max((max_difference(x, y) for x, y in zip(a, b, strict=True)), default=0)
    replay.require(a == b, "R83 discrete identity drift")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-skylakex", action="store_true")
    mode.add_argument("--components", choices=("Haswell", "SkylakeX"))
    args = parser.parse_args()
    if args.check_skylakex:
        replay.inputs()
        base = checked_components("SkylakeX")
        companion = checked_components("Haswell")
        print(json.dumps({"exact_pairs": len(base), "max_abs_difference": max_difference(base, companion)}))
    else:
        print(json.dumps(components(args.components), allow_nan=False))
