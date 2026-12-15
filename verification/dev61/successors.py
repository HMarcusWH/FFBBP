"""Reissue only the six R1/R5 test pins that name the previous executable.

Derive the expected identities from historical contracts, synthetic inputs
and reviewed source digests, before importing any staged implementation.
Run disposable test copies. Neither edition's tests are edited in place.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / "runtime/source"
R1 = "tests/test_p1p2_r1_shared_reporting.py"
R5 = "tests/test_p1p2_r5_dispatch.py"
CASES = tuple(f"research_cases/{prefix}CASE_{name}.json"
              for prefix in ("", "R4_") for name in ("A", "B"))


def checked(source, path, digest):
    raw = (source / path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"unreviewed input {path}")
    return raw


def historical_templates():
    # A separate interpreter reads only the original contract descriptions.
    code = """
import dataclasses, json, sys
sys.path.insert(0,sys.argv[1])
from ffbbp import p1_f001_contracts as p1, p1p2_r5_dispatch as r5
records=[]
for ident in (r5.R1_PROFILE,r5.R4_PROFILE):
    route=r5.profile(ident)
    card={"schema":p1.SCHEMA,"profile":dataclasses.asdict(route.model.profile())}
    records.append((route.model.model_contract(),card,route.identity_record()))
print(json.dumps(records,allow_nan=False))
"""
    return json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-c", code, str(ARCHIVE)]))


def digest(record):
    # P1 frames all binary64 values as exact hex strings. R5 routing records
    # are ordinary canonical JSON with no floating-point fields.
    def encode(value):
        if type(value) is float:
            return {"$float64": value.hex()}
        if type(value) is list:
            return [encode(v) for v in value]
        if type(value) is dict:
            return {k: encode(v) for k, v in value.items()}
        return value

    raw = json.dumps(encode(record), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(raw.encode()).hexdigest()


def derive(templates, inventory):
    r1, r5 = [], []
    for index, (model, card, route) in enumerate(templates):
        for sources in (model["source_hashes"], route["source_sha256"]):
            sources.update({path: inventory[path] for path in sources})
        route["model_sha256"] = card["profile"]["model_source_sha256"] = digest(model)
        route["native_profile_sha256"] = digest(card)
        r5.append(digest(route))
        if index == 0:
            r1.extend((digest(model), digest(card)))
            for path in CASES[:2]:
                case = json.loads((ARCHIVE / path).read_bytes())
                del case["case_sha256"]
                case["model_sha256"] = digest(model)
                r1.append(digest(case))
    return {R1: r1, R5: r5}


def issue(source, destination):
    destination.mkdir()  # Never rewrite an existing stage or checkout.
    baseline = json.loads(checked(HERE.parent, "evidence/DEV59_SOURCE.json",
                                  "a9169892186d49c8b33961d545a91a01411db3f0ffc982aacf96d97403cad5c6"))
    manifest = json.loads((HERE / "source.json").read_bytes())
    current = baseline | manifest["additions"] | {k: v["after"] for k, v in manifest["changed"].items()}
    package = ("ffbbp/", "ffbbp_research_reference/")
    for path in baseline:
        if path.startswith(package) or path in CASES:
            checked(ARCHIVE, path, baseline[path])
    templates = historical_templates()
    original = derive(templates, baseline)
    expected = derive(templates, current)
    for path, digest_sha in current.items():
        if not (path.startswith(package) or path in (*CASES, R1, R5, "scripts/p1p2_r5_cli.py")):
            continue
        data = checked(source, path, digest_sha)
        if path in original:
            if data != checked(ARCHIVE, path, baseline[path]):
                raise ValueError("test differs from the original edition")
            for old, new in zip(original[path], expected[path], strict=True):
                literal = f"'{old}'".encode()
                if old == new or data.count(literal) != 1:
                    raise ValueError(f"unexpected test pin {path} {old}")
                data = data.replace(literal, f"'{new}'".encode())
                print(path, old, "->", new, flush=True)
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="already materialized DEV61 runtime")
    parser.add_argument("--junitxml", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        source = args.source
        if source is None:
            sys.path.insert(0, str(HERE))
            from edition import materialize
            source = Path(work) / "stage"
            materialize(source)
        tests = Path(work) / "successors"
        issue(source, tests)
        command = [sys.executable, "-I", "-B", "-c",
                   "import sys; sys.path.insert(0,sys.argv.pop(1)); import pytest; sys.exit(pytest.main())",
                   str(tests), "-p", "no:cacheprovider", "--tb=short", "-q", R1, R5]
        if args.junitxml:
            command.append(f"--junitxml={args.junitxml.absolute()}")
        return subprocess.run(command, cwd=tests).returncode


if __name__ == "__main__":
    sys.exit(main())
