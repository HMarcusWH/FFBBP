"""Explicit admission and fresh replay of a separate native research profile.

Reuses only an already hash-verified DEV57 asset cache. Vendor assets and
checkpoints remain external. The new current-source owner is copied to a new
private directory; choosing this profile never edits historical/default locks.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from importlib import metadata
import io
import json
import os
from pathlib import Path
import platform
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_regression as sweep
import dev57_native as previous
import dev57_source
from dev55_recovery import require

PROFILE = "FFBBP_DEV59_NATIVE_RESEARCH_V1"
SAVED = HERE.parent / "evidence/DEV59_NATIVE.json"
PARENT_RECEIPT_SHA = "15a17771ab91c69d111dc19a9b1ff1bcf193e9f9018d2fd7f4d7d6efe9d1ed4b"
PARENT_SOURCE_SHA = "8eaf93484a791bf4f91ee2bf7c092dc1376213797fc98c97a24afa42ac828be0"
ADDED_PATHS = {"ffbbp/dev58_certified_inference.py", "ffbbp/dev59_certified_inference.py", "ffbbp/dev59_budget.py"}


def parent():
    raw = (HERE.parent / "evidence/DEV57_NATIVE.json").read_bytes()
    require(sweep.sha(raw) == PARENT_RECEIPT_SHA, "DEV57 native evidence changed")
    return json.loads(raw)


def current_source():
    raw = (HERE.parent / "evidence/DEV57_SOURCE.json").read_bytes()
    require(sweep.sha(raw) == PARENT_SOURCE_SHA, "DEV57 source inventory changed")
    old = json.loads(raw)
    actual = sweep.inventory(sweep.SOURCE)
    require(actual.keys() - old.keys() == ADDED_PATHS and old.keys() <= actual.keys(),
            "unreviewed current source additions or removals")
    require(all(actual[path] == digest for path, digest in old.items()), "existing runtime source changed")
    return actual


def fixtures(root, *, derived):
    # Construct paths from the verified cache root, never from archived host
    # environment strings. Membership and every asset hash are checked first.
    graph = {"U08B_PYG_ROOT": str(root / "graph"), "U08B_XXHASH_ROOT": str(root / "graph")}
    tracker = {"U08C_" + name.upper() + "_ROOT": str(root / "tracker" / name)
               for name in ("bbox", "bytetrack", "lap", "thop")}
    tracker.update(U08C_NATIVE_PROCESS="1", U08C_RUNTIME_ARCHIVE=str(root / ("tracker-dev57.zip" if derived else "tracker.zip")))
    detector = dict(R02_NATIVE_ROOT=str(root / "detector"), R02_CHECKPOINT=str(root / "model.pth"),
                    R02_IMAGE_ROOT=str(root / "images"))
    return graph, tracker, tracker, detector, tracker | detector


def admitted_locks(cache, source, selected_profile):
    require(selected_profile == PROFILE, "explicit versioned research profile selection required")
    digests = {}
    for name in ("R02_DETECTOR_LOCK.json", "U08C_BYTETRACK_NATIVE_LOCK.json"):
        raw = (cache / "source/release" / name).read_bytes()
        require(sweep.sha(raw) == previous.EXPECTED_DERIVATION["locks"][name]["after"],
                "unreviewed compatibility lock")
        lock = json.loads(raw)
        require(lock["default_runtime_admission"] is False and
                lock["dev57_compatibility_profile"] == previous.PROFILE, "unreviewed parent admission")
        lock.update(dev59_explicit_research_profile=PROFILE,
                    admitted_use="EXPLICIT_SYNTHETIC_RESEARCH_REPLAY",
                    parent_compatibility_lock_sha256=sweep.sha(raw))
        destination = source / "release" / name
        destination.write_bytes(sweep.canonical(lock))
        digests[name] = sweep.sha(destination.read_bytes())
    return digests


def validate(report):
    old = parent()
    actual = current_source()
    require(report["schema"] == PROFILE and report["selected_profile"] == PROFILE,
            "wrong explicit native profile")
    require(report["parent_receipt_sha256"] == PARENT_RECEIPT_SHA and
            report["source_inventory_sha256"] == sweep.sha(sweep.canonical(actual)), "native source lineage mismatch")
    require(report["runner_sha256"] == sweep.sha(Path(__file__).read_bytes()) and
            report["reused_runner_sha256"] == sweep.sha(Path(previous.__file__).read_bytes()) and
            report["sweep_sha256"] == sweep.RUNNER_SHA256, "native executor mismatch")
    require(report["python"] == old["python"] and report["packages"] == old["packages"],
            "unreviewed native environment")
    require(report["fixture_inventory_sha256"] == old["fixture_inventory_sha256"] and
            report["derived_fixture_inventory_sha256"] == old["derived_fixture_inventory_sha256"],
            "native asset identity mismatch")
    require(report["admitted_use"] == "EXPLICIT_SYNTHETIC_RESEARCH_REPLAY" and
            report["explicit_profile_admitted"] is True and
            all(report[k] is False for k in ("default_runtime_admission", "host_qualified", "independent_acceptance",
                                            "release_authorized", "universal_input_equivalence")),
            "native scope promotion")
    require(report["source_unchanged_observed"] is True and report["assets_unchanged_observed"] is True,
            "missing post-execution observation")
    ledger_path = HERE.parent / "evidence/DEV54_SWEEP_IDENTITIES.csv"
    require(sweep.sha(ledger_path.read_bytes()) == previous.historical.LEDGER, "changed identity ledger")
    ledger = list(csv.DictReader(io.StringIO(ledger_path.read_text())))
    require(set(report["campaigns"]) == {"original", "explicit_profile_strict"}, "wrong campaign set")
    for campaign in report["campaigns"].values():
        previous.historical.selected(ledger, campaign)
        require(sum(len(m["outcomes"]) for m in campaign.values()) == 272 and
                all(m["returncode"] == 0 and not m["details"] and
                    set(m["outcomes"].values()) == {"passed"} for m in campaign.values()),
                "native campaign did not pass completely")
    expected_locks = {}
    for name in ("R02_DETECTOR_LOCK.json", "U08C_BYTETRACK_NATIVE_LOCK.json"):
        # Derive the admitted metadata directly from the unchanged public lock,
        # reproducing DEV57's precise two source changes and explicit lineage.
        raw = (sweep.SOURCE / "release" / name).read_bytes()
        lock = json.loads(raw)
        if name.startswith("R02"):
            lock["runtime_members"][previous.PLATFORM_MEMBER] = previous.EXPECTED_DERIVATION["vendor_changes"][previous.PLATFORM_MEMBER]["after"]
        else:
            lock["root_manifests"]["thop"][previous.THOP_MEMBER] = previous.EXPECTED_DERIVATION["vendor_changes"]["thop/" + previous.THOP_MEMBER]["after"]
            lock["runtime_archive_sha256"] = previous.EXPECTED_DERIVATION["tracker_archive_sha256"]
        lock.update(dev57_compatibility_profile=previous.PROFILE, historical_lock_sha256=sweep.sha(raw), default_runtime_admission=False)
        parent_lock = sweep.sha(sweep.canonical(lock))
        require(parent_lock == previous.EXPECTED_DERIVATION["locks"][name]["after"], "parent lock derivation changed")
        lock.update(dev59_explicit_research_profile=PROFILE, admitted_use="EXPLICIT_SYNTHETIC_RESEARCH_REPLAY",
                    parent_compatibility_lock_sha256=parent_lock)
        expected_locks[name] = sweep.sha(sweep.canonical(lock))
    require(report["admitted_lock_sha256"] == expected_locks, "unreviewed admitted locks")
    derived = dict(actual)
    for name, digest in expected_locks.items():
        derived["release/" + name] = digest
    require(report["derived_source_inventory_sha256"] == sweep.sha(sweep.canonical(derived)), "derived source mismatch")
    require(report["exact_numerical_match"] is True and report["numerical_comparison"] == old["numerical_comparison"] and
            report["compatibility_controls"] == old["compatibility_controls"], "native parity or controls changed")
    for mode in report["campaigns"]:
        for kind in ("tracker", "detector"):
            require(report["probe_artifacts"][mode][kind][".json"] == sweep.sha(sweep.canonical(report["numerical_comparison"][kind])),
                    "native numerical transcript mismatch")
    require(report["probe_artifacts"]["explicit_profile_strict"]["refusals"][".json"] ==
            sweep.sha(sweep.canonical(report["compatibility_controls"])), "missing explicit refusal observation")
    return {"explicit_profile_admitted": True, "ordinary_passed": 272, "strict_passed": 272,
            "default_runtime_admission": False, "release_authorized": False,
            "fresh_execution_in_check": False}


def replay(cache, out, selected_profile):
    require(selected_profile == PROFILE, "explicit versioned research profile selection required")
    old = parent()
    require(platform.python_version() == "3.13.5" and sys.platform == "linux" and platform.machine() == "x86_64",
            "native research profile requires CPython3.13.5 Linux x86_64")
    packages = {d.name: d.version for d in metadata.distributions()}
    require(packages == old["packages"], "native dependency versions changed")
    cache, out = cache.resolve(), out.resolve()
    require(sweep.sha((cache / "report.json").read_bytes()) == PARENT_RECEIPT_SHA, "cache receipt mismatch")
    original, derived = cache / "original-fixtures", cache / "derived-fixtures"
    before = sweep.inventory(original), sweep.inventory(derived)
    require(sweep.sha(sweep.canonical(before[0])) == old["fixture_inventory_sha256"] and
            sweep.sha(sweep.canonical(before[1])) == old["derived_fixture_inventory_sha256"], "cache membership/bytes changed")
    actual = current_source()
    require(not out.exists() and not out.is_relative_to(sweep.ROOT) and not out.is_relative_to(cache), "new external private output required")
    out.mkdir(parents=True, mode=0o700)
    source = out / "source"
    shutil.copytree(sweep.SOURCE, source, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    require(sweep.inventory(source) == actual, "source changed during copying")
    os.environ.clear()
    os.environ.update(dev57_source.sanitized_environment({"PATH": os.defpath}))
    campaigns, comparisons, artifacts = {}, {}, {}
    for mode, root, strict in (("original", original, False), ("explicit_profile_strict", derived, True)):
        if strict:
            locks = admitted_locks(cache, source, selected_profile)
        source_map = sweep.inventory(source)
        environments = fixtures(root, derived=strict)
        folder = out / mode
        folder.mkdir()
        campaigns[mode] = {name: previous.execute(name, env, source, source_map, folder, strict)
                           for name, env in zip(previous.historical.MODULES, environments, strict=True)}
        comparisons[mode], artifacts[mode] = {}, {}
        for kind, env in (("tracker", environments[1]), ("detector", environments[3])):
            comparisons[mode][kind], artifacts[mode][kind] = previous.probe(kind, source, env, folder, strict)
        if strict:
            controls, artifacts[mode]["refusals"] = previous.probe("refusals", source,
                                                                  environments[1] | environments[3], folder, True)
        require(sweep.inventory(source) == source_map, "native campaign changed copied source")
    require(comparisons["original"] == comparisons["explicit_profile_strict"], "native numerical outputs differ")
    require(before == (sweep.inventory(original), sweep.inventory(derived)) and current_source() == actual,
            "native campaign changed original inputs")
    report = dict(schema=PROFILE, selected_profile=PROFILE, parent_receipt_sha256=PARENT_RECEIPT_SHA,
                  admitted_use="EXPLICIT_SYNTHETIC_RESEARCH_REPLAY", explicit_profile_admitted=True,
                  source_inventory_sha256=sweep.sha(sweep.canonical(actual)),
                  derived_source_inventory_sha256=sweep.sha(sweep.canonical(source_map)),
                  admitted_lock_sha256=locks, runner_sha256=sweep.sha(Path(__file__).read_bytes()),
                  reused_runner_sha256=sweep.sha(Path(previous.__file__).read_bytes()), sweep_sha256=sweep.RUNNER_SHA256,
                  python=platform.python_version(), packages=packages,
                  fixture_inventory_sha256=old["fixture_inventory_sha256"],
                  derived_fixture_inventory_sha256=old["derived_fixture_inventory_sha256"],
                  campaigns=campaigns, numerical_comparison=comparisons["original"], probe_artifacts=artifacts,
                  compatibility_controls=controls, exact_numerical_match=True,
                  source_unchanged_observed=True, assets_unchanged_observed=True,
                  default_runtime_admission=False, host_qualified=False, independent_acceptance=False,
                  release_authorized=False, universal_input_equivalence=False)
    validate(report)
    (out / "report.json").write_bytes(sweep.canonical(report))
    (out / "source-map.json").write_bytes(sweep.canonical(actual))
    (out / "derived-source-map.json").write_bytes(sweep.canonical(source_map))
    return validate(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--profile")
    args = parser.parse_args()
    if args.check:
        result = validate(json.loads(SAVED.read_bytes()))
    else:
        require(args.cache is not None and args.out is not None, "cache and new external output required")
        result = replay(args.cache, args.out, args.profile)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
