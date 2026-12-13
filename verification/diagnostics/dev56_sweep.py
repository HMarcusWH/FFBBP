"""Reconcile every public DEV56 sweep artifact against the frozen test inventory.

The public copy removes machine labels and environment excerpts. Its export
record binds the original unsanitized inputs, which stay outside the checkout.
A successful check validates the evidence, including failed and absent cases.
"""
from __future__ import annotations

import argparse
from collections import Counter
import io
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_regression as runner
from dev55_recovery import digest, file_digest, parse, require
from dev56_profiles import inputs, MANIFEST

EVIDENCE = HERE.parent / "evidence"
ARCHIVE = EVIDENCE / "DEV56_SWEEP.zip"
PREVIOUS = EVIDENCE / "DEV54_SOURCE_SWEEP.zip"
PRIOR_SHA = "0b7e3c59ae109d76d0e72beb33b6f4bf8321794939dcdd3afdfec1ec273ea4e5"
ORIGINALS_SHA = "3233ad090145f85c5d093ca5cd98842eefbe0a252e80209e5109b82c1ec76bda"
ARCHIVE_SHA = "ea8ba8db7fd9074feb2172b58a13bf9093afbbdd8b6789b9115581eec1bab307"
EXPORT = "public-export.json"
U01 = "tests/test_u01_branch_integration.py"
SUFFIXES = (".collection.json", ".xml", ".log")
REDACTIONS = (
    (rb'hostname="[^"]+"', b'hostname="public-sweep"'),
    (rb'environ\(\{[^{}\r\n]*\}\)', b'environ([omitted])'),
    (rb'/opt/(?:[\w.-]+/)+lib/python3\.12/', b'/python/lib/python3.12/'),
    (rb'/workspace/scratch/[\w-]+/[\w-]+/bin/python', b'/venv/bin/python'),
    (rb'/tmp/pytest-of-[\w-]+/', b'/tmp/pytest/'),
)
POLICY = "Machine hostname, interpreter paths, pytest user directory and environment excerpts normalized"


def normalize(raw):
    for pattern, replacement in REDACTIONS:
        raw = re.sub(pattern, replacement, raw)
    require(not re.search(rb'/workspace/|/opt/|/home/|environ\(\{|/tmp/pytest-of-', raw),
            "unreviewed environment reference")
    return raw


def junit(raw):
    """Independent interpretation of the pytest JUnit shape in this campaign."""
    require(b"<!DOCTYPE" not in raw and b"<!ENTITY" not in raw, "unexpected XML declaration")
    root = ET.fromstring(raw)
    require(root.tag == "testsuites" and len(root) == 1 and root[0].tag == "testsuite",
            "wrong XML structure")
    suite, outcomes = root[0], {}
    states = {"failure": "failed", "error": "error", "skipped": "skipped"}
    for case in suite:
        require(case.tag == "testcase" and len(case) <= 1, "unexpected JUnit entry")
        key = case.attrib["classname"] + "::" + case.attrib["name"]
        require(key not in outcomes, "duplicate JUnit identity")
        status, detail = "passed", ""
        if len(case):
            require(case[0].tag in states and not len(case[0]), "ambiguous JUnit verdict")
            status = states[case[0].tag]
            detail = " ".join(case[0].get("message", "").split())[:500]
        outcomes[key] = {"outcome": status, "detail": detail}
    counts = Counter(item["outcome"] for item in outcomes.values())
    require(suite.get("tests") == str(len(outcomes)) and
            all(suite.get(field) == str(counts[state]) for field, state in
                (("errors", "error"), ("failures", "failed"), ("skipped", "skipped"))),
            "wrong JUnit totals")
    return outcomes


def log_check(raw, xml_name, counts):
    lines = raw.decode("utf-8").splitlines()
    require(sum("generated xml file:" in line and xml_name in line for line in lines) == 1,
            "wrong log association " + xml_name)
    match = re.fullmatch(r"(.+) in [0-9.]+s(?: \(\d+:\d+:\d+\))?", lines[-1])
    require(match, "missing pytest termination " + xml_name)
    expected = []
    for outcome in ("failed", "passed", "skipped", "error"):
        n = counts[outcome]
        if n:
            expected.append(f"{n} {outcome}" + ("s" if outcome == "error" and n > 1 else ""))
    require(match[1] == ", ".join(expected), "log/JUnit count mismatch " + xml_name)


def reconstruct(files, *, export=False):
    """Rebuild all run and identity rows from collection, XML and process evidence."""
    source, ledger = inputs()
    require(file_digest(PREVIOUS) == PRIOR_SHA, "changed reference campaign")
    with zipfile.ZipFile(PREVIOUS) as z:
        require(set(files) == set(z.namelist()) and len(files) == 735, "wrong sweep file set")
        prior = parse(z.read("report.json"))
        plan = parse(z.read("plan.json"))
        for name in files:
            if name.endswith(".collection.json"):
                require(files[name] == z.read(name), "collection drift " + name)
    require(files["source-manifest.json"] == runner.canonical(source), "wrong source bytes")
    plan["source_sha256"] = MANIFEST
    modules = sorted(k for k in source if k.startswith(("tests/test_", "tests_subset/test_"))
                     and k.endswith(".py"))
    require(plan["selected_modules"] == modules and len(modules) == 244
            and files["plan.json"] == runner.canonical(plan), "wrong test plan")
    require(prior["runner_sha256"] == runner.RUNNER_SHA256 and
            prior["r8_identities_sha256"] == file_digest(runner.R8 / "identities.csv") and
            prior["strict_plan_sha256"] == file_digest(runner.ROOT / "ci18/plan.json"),
            "runner or historical selection changed")
    report = parse(files["report.json"])
    require(set(report["runs"]) == set(modules), "missing or added run")
    runs, observations = {}, {}
    for module in modules:
        tag = module[:-3].replace("/", ".")
        collection, xml, log = [tag + ext for ext in SUFFIXES]
        selected = parse(files[collection])
        ordered = []
        for item in selected["collected"]:
            path, *parts = item["nodeid"].split("::")
            address = ".".join([tag, *parts[:-1]]) + "::" + parts[-1]
            require(path == module and address == item["identity"], "wrong node " + module)
            ordered.append(address)
        results = junit(files[xml])
        # The only incomplete module is a collection error. Its pseudo-case
        # cannot substitute for any of the 26 unobserved frozen identities.
        valid = module != U01
        if valid:
            require(selected["collection_errors"] == 0 and ordered and ordered == list(results),
                    "collection/JUnit disagreement " + module)
        else:
            require(not ordered and selected["collection_errors"] == 1 and
                    results == {"::" + tag: {"detail": "collection failure", "outcome": "error"}},
                    "unrecognized collection failure")
        counts = Counter(v["outcome"] for v in results.values())
        log_check(files[log], xml, counts)
        seconds = report["runs"][module]["seconds"]
        require(type(seconds) in (int, float) and math.isfinite(seconds) and seconds > 0,
                "invalid duration")
        rc = int(bool(counts["failed"] or counts["error"]))
        runs[module] = dict(
            module=module, returncode=rc, receipt_valid=valid, complete=valid,
            source_unchanged=True, timed_out=False, seconds=seconds,
            all_passed=valid and counts["passed"] == len(results),
            files={k: digest(files[k]) for k in (collection, xml, log)}, outcomes=results, **selected)
        for identity, outcome in results.items():
            key = digest(identity.encode())
            require(key not in observations, "duplicate test")
            observations[key] = dict(identity=identity, receipt_valid=valid, module=module, **outcome)

    strict = runner.strict_identities()
    history, passed, changes = [], set(), {}
    for row, previous in zip(ledger, prior["historical_identities"], strict=True):
        key = row["frozen_identity_sha256"]
        require(key == previous["frozen_identity_sha256"] and
                row["historical_identity"] == previous["historical_identity"] and
                previous["strict_guest_qualification_required"] is (key in strict),
                "frozen identity drift")
        found = observations.pop(key, None)
        if found:
            require(found["module"] == row["source_module"] and found["receipt_valid"],
                    "observation in wrong or incomplete module")
            outcome = found["outcome"]
            if outcome == "passed" and key not in strict:
                passed.add(key)
        else:
            require(row["source_module"] in ("", U01), "lost historical observation")
            outcome = "unobserved" if row["source_module"] else "historical_overlay_inputs_required"
        if previous["current_outcome"] != outcome:
            changes[key] = [previous["current_outcome"], outcome]
        history.append(dict(previous, current_outcome=outcome,
                            observed_identity=found["identity"] if found else None,
                            observed_outcome=found["outcome"] if found else None,
                            detail=found["detail"] if found else ""))
    extras = [observations[k] for k in sorted(observations)]
    require([v["identity"] for v in extras] ==
            [v["identity"] for v in prior["new_or_unmatched_observations"]], "unmatched inventory")
    require(len(history) == 8028 and len(strict) == 18, "incomplete historical plan")
    counts = Counter(r["current_outcome"] for r in history)
    rebuilt = dict(prior, source_sha256=MANIFEST, runs=runs, historical_identities=history,
                   historical_counts=counts, new_or_unmatched_observations=extras)
    # Comparing canonical bytes checks all flags, individual process exit
    # codes, file hashes, profile, nonhistorical observations and field types.
    encoded = runner.canonical(rebuilt)
    if export:
        files["report.json"] = encoded
    else:
        require(files["report.json"] == encoded, "inconsistent public sweep report")
    return passed, dict(historical_counts=counts, changed_outcomes=changes,
                        completed_modules=len(runs), collection_errors=1,
                        nonhistorical_collected=len(extras) - 1, strict_guests_excluded=len(strict),
                        verified_non_strict=len(passed), independent_acceptance=False,
                        release_authorized=False)


def package(folder, output):
    entries = list(folder.iterdir())
    require(all(f.is_file() and not f.is_symlink() for f in entries), "unexpected sweep path")
    raw = {p.name: p.read_bytes() for p in entries}
    originals = {name: digest(body) for name, body in raw.items()}
    require(digest(runner.canonical(originals)) == ORIGINALS_SHA, "wrong raw sweep")
    observed = reconstruct(raw)
    files = {k: normalize(v) if k.endswith((".log", ".xml")) else v for k, v in raw.items()}
    require(observed == reconstruct(files, export=True) == reconstruct(files), "outcome drift on export")
    files[EXPORT] = runner.canonical({"normalization": POLICY, "original_sha256": originals})
    with zipfile.ZipFile(output, "x") as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 13, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return file_digest(output)


def check():
    raw = ARCHIVE.read_bytes()
    require(digest(raw) == ARCHIVE_SHA, "public sweep ZIP identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(z.namelist()) == len(set(z.namelist())) == 736, "wrong ZIP census")
        files = {name: z.read(name) for name in z.namelist()}
    meta = parse(files.pop(EXPORT))
    require(meta["normalization"] == POLICY and set(meta["original_sha256"]) == set(files) and
            digest(runner.canonical(meta["original_sha256"])) == ORIGINALS_SHA, "wrong raw bindings")
    require(all(normalize(data) == data for data in files.values()), "non-normalized evidence")
    return reconstruct(files)


def verified_passes():
    """Return frozen digests only. Strict guests are always reconciled separately."""
    return check()[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--pack", nargs=2, type=Path, metavar=("RAW_DIRECTORY", "NEW_ZIP"))
    args = parser.parse_args()
    if args.pack:
        print(package(*args.pack))
    else:
        print(json.dumps(check()[1], sort_keys=True))
