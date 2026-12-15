"""Reissue N15–N20 and N23 in a private copy of the canonical source.

The 35 owner comparisons and 52 negative controls run as part of the 175
unaltered tests. Derived results never replace historical observations.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / "diagnostics"
sys.path.insert(0, str(TOOLS))
import dev57_certificates as original
import dev58_certificates as successor
from dev57_certificates import DATA, ROOT, SOURCE, STEPS, canonical, digest, history, require

SOURCE_SHA = "a9169892186d49c8b33961d545a91a01411db3f0ffc982aacf96d97403cad5c6"
PINNED = {
    "DEV54_HISTORICAL_NUMERICS.json": "c0ec49c155dbb5049e28cb80487401894821adf203fbbced49b69207b9c886a8",
    "DEV56_SOURCE.json": original.BASE_MAP_SHA,
    "DEV56_OWNER.json": original.OWNER_SHA,
    "DEV57_SOURCE.json": successor.BASE_MAP_SHA,
    "DEV57_CERTIFICATES.json": successor.PARENT_REPORT_SHA,
    "DEV57_CERTIFICATES.zip": successor.PARENT_BUNDLE_SHA,
    "DEV59_SOURCE.json": SOURCE_SHA,
}
ADDITIONS = {"ffbbp/dev58_certified_inference.py", "ffbbp/dev59_budget.py", "ffbbp/dev59_certified_inference.py"}
N17 = "tests/test_b017_native_beta_gamma_n17.py::"
EXTRA_REASONS = {
    N17 + "test_mutation_fails_closed[bad3]": "parent or case identity mismatch",
    N17 + "test_tampered_math_or_source_refused[source_lock]": "unlocked source digest or new source",
}
COMMAND = [sys.executable, "-I", "-B", str(TOOLS / "dev57_certificates.py")]


def sha(raw):
    return sha256(raw).hexdigest()


def inputs():
    for name, expected in PINNED.items():
        require(digest(DATA / name) == expected, "changed input: " + name)
    base = json.loads((DATA / "DEV57_SOURCE.json").read_bytes())
    current = json.loads((DATA / "DEV59_SOURCE.json").read_bytes())
    require(len(base) == 1690 and current.keys() - base.keys() == ADDITIONS
            and all(current.get(k) == v for k, v in base.items()), "unreviewed additions or replacements")
    require(history.inventory(SOURCE) == current, "checkout differs from the 1,693 source bindings")
    return base, current


def stage_source(tmp, base, current, env):
    """Run the unchanged historical checker with exactly its declared inputs."""
    stage = tmp / "runtime/source"
    for rel in base:
        (stage / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / rel, stage / rel)
    script = Path("verification/diagnostics/dev57_certificates.py")
    for path in [script, script.with_name("dev54_math_historical_replay.py"),
                 *(Path("verification/evidence") / name for name in PINNED)]:
        (tmp / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, tmp / path)
    result = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script), "--check"],
                                                cwd=tmp, env=env, timeout=90))
    require(result["status"] == "PASS_SAVED_DERIVATION_AND_RECEIPTS", "historical check failed")
    for rel in ADDITIONS:
        shutil.copyfile(SOURCE / rel, stage / rel)
    require(history.inventory(stage) == current, "staged source drift")
    return stage


def source_hash(inventory):
    return sha((json.dumps(inventory, sort_keys=True, indent=2) + "\n").encode())


def select_source(tmp, base, current, expected, use_edition):
    """Select an exact source tree before deriving numerical counterparts."""
    if not use_edition:
        return base, current, {"edition": "canonical", "lock_sha256": SOURCE_SHA}
    sys.path.insert(0, str(HERE.parent))
    import edition
    tree = tmp / "dev61"
    lock = edition.materialize(tree)
    inventory = history.inventory(tree)
    require(source_hash(inventory) == lock["source_sha256"], "DEV61 edition inventory drift")
    protected = {p for p in expected if "/" in p} | set(history.MODULES) | {"ffbbp/common.py"}
    require(all(inventory.get(p) == current[p] for p in protected), "changed numerical input or control")
    return tree, inventory, {"edition": "DEV61", "lock_sha256": digest(edition.LOCK)}


def projected_witnesses(version):
    """Expected bytes from the frozen witness, independent of the fresh run.

    Update only the four interpreter fields, five dependent SHA fields and
    reviewer bindings. All other fields, including every number, must match.
    """
    require(version in ("3.12.16", "3.13.5"), "unsupported Python version")
    bindings = {original.COMMON_OLD: original.COMMON_CURRENT}
    baseline, _ = original.pinned_inputs()
    certificates = {}
    files = {}
    with zipfile.ZipFile(DATA / "DEV57_CERTIFICATES.zip") as archive:
        for label, producer, checker, _, cert, review in STEPS:
            for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
                raw = (SOURCE / path).read_bytes()
                require(sha(raw) == baseline[path], "changed implementation: " + path)
                derived, changes = original.derive(raw, bindings)
                require(derived != raw and changes, "no measured binding: " + path)
                files[path] = derived
                bindings[baseline[path]] = sha(derived)
            rel = "evidence/" + cert
            expected = json.loads(archive.read("source/" + rel))
            if label == "N17":
                expected["binary64_runtime"]["python"] = version
            elif label == "N18":
                expected["python_runtime"] = version
                parent = certificates["N17"]
                expected["N17_parent_certificate_sha256"] = sha(files[parent])
                expected["frozen_source_sha256"][parent] = sha(files[parent])
            elif label == "N19":
                expected["python_version"] = version
                parent = certificates["N18"]
                code = "ffbbp/b017_native_population_n18.py"
                expected["parent_N18_certificate_sha256"] = sha(files[parent])
                for path in (parent, code):
                    expected["source_sha256"][path] = sha(files[path])
            elif label == "N20":
                expected["python_version"] = version
            files[rel] = canonical(expected)
            certificates[label] = rel
            bindings[baseline[rel]] = sha(files[rel])
            checked = json.loads(archive.read("reviews/" + label + ".json"))
            require(checked.get("result", checked.get("status")) == "PASS_SCOPED_ONLY", "missing valid control")
            for key in ("certificate_digest_sha256", "certificate_sha256", "producer_certificate_sha256"):
                if key in checked:
                    checked[key] = sha(files[rel])
            files[label + ".review.json"] = canonical(checked)
            if review:
                path = "evidence/" + review
                files[path] = canonical(checked)
                bindings[baseline[path]] = sha(files[path])
    return files


def check_reasons(observed):
    expected = original.expected_reasons()
    original.check_refusals({name: observed.get(name, []) for name in expected})
    for name, reason in EXTRA_REASONS.items():
        require(observed.get(name) == [reason], "wrong intended N17 cause: " + name)
    with zipfile.ZipFile(DATA / "DEV57_CERTIFICATES.zip") as archive:
        reference = json.loads(archive.read("observations/refusals.json"))
    require(observed == reference, "refusal trace drift")
    return set(expected) | set(EXTRA_REASONS)


def check_observations(xml, observed):
    require(b"<!DOCTYPE" not in xml.upper() and b"<!ENTITY" not in xml.upper(), "unexpected XML declaration")
    root = ET.fromstring(xml)
    require(root.tag == "testsuites" and len(root) == 1 and root[0].tag == "testsuite", "suite drift")
    suite = root[0]
    cases = list(suite.findall("testcase"))
    require(len(cases) == len(suite), "unexpected JUnit result")
    ids = [row.attrib["classname"].replace(".", "/") + ".py::" + row.attrib["name"] for row in cases]
    reference = json.loads((DATA / "DEV54_HISTORICAL_NUMERICS.json").read_bytes())
    require(ids == reference["original_test_identities"] and len(set(ids)) == 175, "selector drift")
    require(suite.get("tests") == "175" and all(suite.get(k) == "0" for k in ("failures", "errors", "skipped"))
            and all(not len(case) for case in cases), "incomplete positive or negative controls")
    refused = original.pinned_inputs()[1]["historical_profile"]["current"]["refused"]
    owners = {name.split("::")[0].replace(".", "/") + ".py::" + name.split("::", 1)[1] for name in refused}
    controls = check_reasons(observed)
    require(len(owners) == 35 and len(controls) == 52 and not controls & owners
            and controls | owners <= set(ids), "comparison and rejection census")
    return {"passed": len(ids), "owner_counterparts_passed": len(owners), "intended_refusals": len(controls)}


def manifest(out, profile, expected, active, target):
    """Reconstruct the receipt from saved bytes without executing fresh arithmetic."""
    overlay = {name: sha(raw) for name, raw in expected.items() if "/" in name}
    require(history.inventory(out / "overlay") == overlay, "derived programs or certificates differ")
    for label, _, _, _, cert, _ in STEPS:
        review = label + ".review.json"
        require((out / review).read_bytes() == expected[review], "arithmetic review differs: " + label)
        for mode, field, artifact in [("produce", "certificate_sha256", "evidence/" + cert),
                                    ("review", "review_sha256", review)]:
            log = (out / f"{label}.{mode}.log").read_bytes()
            record = {"label": label, field: sha(expected[artifact])}
            require(log == (json.dumps(record) + "\n").encode(), "invalid process record: " + label)
    trace = (out / "refusals.json").read_bytes()
    require(trace == canonical(json.loads(trace)), "noncanonical refusal trace")
    stats = check_observations((out / "tests.xml").read_bytes(), json.loads(trace))
    observations = {k: digest(out / k) for k in ("refusals.json", "tests.xml", "pytest.log")}
    require(profile["glibc"] == "glibc 2.41" and profile["mpfr"] == "4.2.2", "recorded ABI drift")
    return {"schema": "FFBBP_DEV61_DERIVED_CERTIFICATES_V1", "profile": profile,
            "original_driver_sha256": digest(original.__file__),
            "script_sha256": digest(__file__), "inputs": PINNED, **target,
            "source_files": len(active), "source_sha256": source_hash(active),
            "staged_sha256": source_hash(active | overlay),
            "derived_files": overlay, "observations": observations,
            "positive_arithmetic_reviews": len(STEPS), "pytest_exit": 0, **stats,
            "historical_ledger_additional_passes": 0, "N21_N22_renewed": False,
            "independent_acceptance": False, "release_authorized": False}


def run(out, use_edition):
    require(not out.is_relative_to(ROOT), "select a fresh directory outside the checkout")
    base, current = inputs()
    version = platform.python_version()
    expected = projected_witnesses(version)
    import numpy
    import scipy
    import pytest
    library = ctypes.CDLL("libmpfr.so.6")
    library.mpfr_get_version.restype = ctypes.c_char_p
    env = original.clean_environment()
    env["TMPDIR"] = tempfile.gettempdir()
    env["OPENBLAS_CORETYPE"] = os.environ.get("OPENBLAS_CORETYPE", "Haswell")
    if "NPY_DISABLE_CPU_FEATURES" in os.environ:
        env["NPY_DISABLE_CPU_FEATURES"] = os.environ["NPY_DISABLE_CPU_FEATURES"]
    profile = {"python": version, "numpy": numpy.__version__, "scipy": scipy.__version__,
               "pytest": pytest.__version__, "glibc": " ".join(platform.libc_ver()),
               "mpfr": library.mpfr_get_version().decode(), "machine": platform.machine(),
               "openblas_requested": env["OPENBLAS_CORETYPE"], "disabled": env.get("NPY_DISABLE_CPU_FEATURES")}
    out.mkdir(mode=0o700, parents=True)
    with tempfile.TemporaryDirectory() as temp:
        archived = stage_source(Path(temp), base, current, env)
        stage, active, target = select_source(Path(temp), archived, current, expected, use_edition)
        for label, producer, checker, _, cert, _ in STEPS:
            print(label, "reissuing and independently checking", flush=True)
            for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
                (stage / path).write_bytes(expected[path])
            for mode in ("produce", "review"):
                review_file = label + ".review.json"
                with (out / f"{label}.{mode}.log").open("xb") as log:
                    subprocess.run([*COMMAND, "--child", label, "--mode", mode, "--out", str(out / review_file)],
                                   cwd=stage, env=env, stdout=log, check=True, timeout=1200)
                path = "evidence/" + cert if mode == "produce" else review_file
                actual = (stage if mode == "produce" else out) / path
                require(actual.read_bytes() == expected[path], "arithmetic or metadata drift: " + path)
        derived = {name: sha(raw) for name, raw in expected.items() if "/" in name}
        require(history.inventory(stage) == active | derived, "unreviewed staged change")
        for path in derived:
            (out / "overlay" / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(stage / path, out / "overlay" / path)
        with (out / "pytest.log").open("xb") as log:
            subprocess.run([*COMMAND, "--trace", "--out", str(out)], cwd=stage, env=env, check=True,
                           stdout=log, stderr=subprocess.STDOUT, timeout=1800)
        require(history.inventory(stage) == active | derived and history.inventory(SOURCE) == current,
                "source changed during replay")
    result = manifest(out, profile, expected, active, target)
    (out / "receipt.json").write_bytes(canonical(result))
    return result


def check(out, destination=None, require_edition=False):
    """Read back the receipt and optionally materialize its exact tested tree."""
    base, current = inputs()
    receipt = (out / "receipt.json").read_bytes()
    recorded = json.loads(receipt)
    use_edition = recorded["edition"] == "DEV61"
    require(use_edition or not require_edition, "expected a DEV61 replay")
    profile = recorded["profile"]
    expected = projected_witnesses(profile["python"])
    if destination:
        require(not destination.exists() and not destination.is_symlink()
                and not destination.resolve().is_relative_to(ROOT)
                and not destination.resolve().is_relative_to(out), "need an unused external stage")
    with tempfile.TemporaryDirectory(dir=destination.parent if destination else None) as temp:
        archived = stage_source(Path(temp), base, current, original.clean_environment())
        stage, active, target = select_source(Path(temp), archived, current, expected, use_edition)
        result = manifest(out, profile, expected, active, target)
        require(receipt == canonical(result), "receipt differs from reconstruction")
        if destination:
            for path in result["derived_files"]:
                shutil.copyfile(out / "overlay" / path, stage / path)
            require(source_hash(history.inventory(stage)) == result["staged_sha256"], "staging drift")
            stage.rename(destination)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--out", type=Path, help="execute a fresh campaign in a new external directory")
    modes.add_argument("--check", type=Path, help="verify a saved campaign without running the arithmetic")
    parser.add_argument("--edition", action="store_true", help="use or require the locked DEV61 edition")
    parser.add_argument("--stage", type=Path, help="materialize the checked tree in a fresh external directory")
    args = parser.parse_args()
    if args.stage and not args.check:
        parser.error("--stage requires --check")
    report = (run(args.out.resolve(), args.edition) if args.out
              else check(args.check.resolve(), args.stage, args.edition))
    print(json.dumps({k: v for k, v in report.items() if k != "derived_files"} |
                     {"fresh_execution": bool(args.out)}, sort_keys=True))
