"""Renew N21/N22 and N23 using the measured DEV57 numerical premises.

Fresh original D4 execution, three fresh producers and three separate arithmetic
checkers run in a separate source tree. Historical source and fixtures remain
unchanged. Saved checking verifies provenance and observations, not arithmetic
re-execution. Inherited N15--N20 computations remain explicitly DEV57 evidence.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
DATA = HERE.parent / "evidence"
sys.path.insert(0, str(HERE))
import dev57_certificates as predecessor
import dev54_math_historical_replay as history
import dev55_recovery as recovery

SCHEMA = "FFBBP_DEV58_N21_N22_N23_RENEWAL_V1"
PARENT_REPORT_SHA = "54884f111e2cf775cabc08cc2a985eb54e9c49fb4fc1c174731f4514fbe42cd5"
PARENT_BUNDLE_SHA = "d14ebe56b4fb427194bfbe53f89fae64dee12f6ecfd5e7258a19fc13edae7122"
BASE_MAP_SHA = "8eaf93484a791bf4f91ee2bf7c092dc1376213797fc98c97a24afa42ac828be0"
INDEX_SHA = "df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5"
ORIGINAL_NATIVE_SHA = "b280cd353f561faaf48cce26d6dec10883d622fa923450eb960c2263f43d37e8"
INDEX_NAME = "regression/fixtures/FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_ADD_ONLY_2026-10-24.zip"
NATIVE = "evidence/b017_n21/N21_ORIGINAL_D4_NATIVE_REPLAY.json"
STEPS = (
    ("N21", "b017_native_d4_n21", "verify_b017_n21_independent", "independent_review",
     "evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json",
     "evidence/b017_n21/N21_INDEPENDENT_DYADIC_REVIEW.json"),
    ("N22", "b017_native_d4_n22", "verify_b017_n22_independent", "verify",
     "evidence/b017_n22/N22_NATIVE_D4_FIRST_LIVE_W_CERTIFICATE.json",
     "evidence/b017_n22/N22_INDEPENDENT_FRACTION_REVIEW.json"),
    ("N23", "b017_n23_issued_ideal", "verify_b017_n23_independent", "review",
     "evidence/b017_n23/N23_SOURCE_ISSUED_TO_IDEAL_Q2_CERTIFICATE.json", None),
)
MODULES = tuple("tests/test_" + row[1] + ".py" for row in STEPS)
canonical = predecessor.canonical
require = predecessor.require
digest = predecessor.digest


def baseline():
    require(digest(DATA / "DEV57_SOURCE.json") == BASE_MAP_SHA, "DEV57 source map changed")
    rows = json.loads((DATA / "DEV57_SOURCE.json").read_bytes())
    # New DEV58 modules have their own integration inventory. No previously
    # pinned numerical input may change, and they are never copied implicitly.
    for path, expected in rows.items():
        require((SOURCE / path).is_file() and not (SOURCE / path).is_symlink()
                and digest(SOURCE / path) == expected, "existing source input changed: " + path)
    require(len(rows) == 1690, "baseline source census")
    return rows


def parent_evidence(originals):
    require(digest(DATA / "DEV57_CERTIFICATES.json") == PARENT_REPORT_SHA,
            "predecessor receipt changed")
    require(digest(DATA / "DEV57_CERTIFICATES.zip") == PARENT_BUNDLE_SHA,
            "predecessor bundle changed")
    report = json.loads((DATA / "DEV57_CERTIFICATES.json").read_bytes())
    require(report["source_inputs"] == originals and report["status"] ==
            "PASS_DERIVED_CURRENT_SOURCE_COUNTERPARTS", "predecessor source/status")
    with zipfile.ZipFile(DATA / "DEV57_CERTIFICATES.zip") as z:
        require(len(z.namelist()) == len(set(z.namelist())) and
                set(z.namelist()) == report["members"].keys(), "predecessor membership")
        members = {name: z.read(name) for name in z.namelist()}
    require({name: sha256(raw).hexdigest() for name, raw in members.items()} == report["members"],
            "predecessor member integrity")
    bindings = {predecessor.COMMON_OLD: predecessor.COMMON_CURRENT}
    selected = {}
    for spec, result in zip(predecessor.STEPS[:6], report["steps"][:6], strict=True):
        label, producer, checker, entry, cert, review = spec
        require(result["label"] == label and result["positive_control"] == "PASS_SCOPED_ONLY",
                "predecessor positive control")
        for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
            raw, _ = predecessor.derive((SOURCE / path).read_bytes(), bindings)
            require(raw == members["source/" + path], "predecessor numerical derivation")
            selected[path] = raw
            bindings[originals[path]] = sha256(raw).hexdigest()
        path = "evidence/" + cert
        raw = members["source/" + path]
        require(result["certificate_sha256"] == sha256(raw).hexdigest(), "predecessor certificate")
        selected[path] = raw
        bindings[originals[path]] = sha256(raw).hexdigest()
        if review:
            path = "evidence/" + review
            selected[path] = members["source/" + path]
            bindings[originals[path]] = sha256(selected[path]).hexdigest()
    return selected, bindings


def recover(r6, destination):
    require(recovery.file_digest(r6) == recovery.R6_SHA, "R6 archive identity changed")
    # Validate exactly the required objects against the existing signed-off
    # content digests; no private package or unrelated fixture is extracted.
    with zipfile.ZipFile(r6) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "duplicate recovery archive member")
        for suffix, expected, target in (
            (INDEX_NAME, INDEX_SHA, destination / "index.zip"),
            ("source/" + NATIVE, ORIGINAL_NATIVE_SHA, destination / "historical-native.json"),
        ):
            matches = [name for name in names if name.endswith("/" + suffix)]
            require(len(matches) == 1, "missing or ambiguous original input")
            raw = z.read(matches[0])
            require(sha256(raw).hexdigest() == expected, "recovered input digest changed")
            target.write_bytes(raw)
    return {"archive_sha256": recovery.R6_SHA, "index_sha256": INDEX_SHA,
            "historical_native_sha256": ORIGINAL_NATIVE_SHA}


def expected_causes():
    a = "tests/test_b017_native_d4_n21.py::"
    b = "tests/test_b017_native_d4_n22.py::"
    c = "tests/test_b017_n23_issued_ideal.py::"
    result = {
        a + "test_n21_wrong_original_native_evidence_refused": "N21 original D4 source float evidence differs from indexed original",
        a + "test_n21_wrong_native_case_refused": "N21 original executable native audit missing",
        a + "test_n21_forced_false_claim_reviewer_refused": "N21 false unsupported claim promotion continuous_Beta_integration_certified",
        a + "test_n21_wrong_bound_reviewer_refused": "N21 error budget algebra invalid",
        a + "test_n21_source_hash_mismatch_refused": "N21 inherited mathematical source drift: ffbbp/e7_e3g_d4_two_epoch_reference.py",
        a + "test_n21_wrong_external_index_archive_refused": "N21 source-index archive SHA changed",
        b + "test_n22_source_hash_drift_refused": "N22 frozen inherited source drift: ffbbp/e7_e3g_population_quadrature.py",
        b + "test_n22_wrong_index_refused": "N22 original indexed ZIP SHA mismatch",
        c + "test_false_continuous_W_claim_rejected": "N23 forbidden claim promotion continuous_Beta_vs_finite_q2_certified",
        c + "test_new_source_or_parent_mutation_refused": "N23 source/model/evidence source SHA mismatch ffbbp/continuous_influence.py",
        # read_canonical deliberately translates the duplicate-key exception.
        # Require this exact ordered chain; arbitrary multiple causes still fail.
        c + "test_duplicate_json_key_refused": ("N23 duplicate JSON key", "N23 malformed certificate"),
        c + "test_noncanonical_serialization_refused": "N23 noncanonical certificate",
    }
    for field in ("continuous_Beta_integration_certified", "full_joint_posterior_TV_certified",
                  "q2_ideal_vs_issued_Beta_node_error_composed"):
        result[b + "test_n22_false_claims_refused_without_expensive_replay[" + field + "-True]"] = (
            "N22 false unsupported claim: " + field)
    result[b + "test_n22_false_claims_refused_without_expensive_replay[classification-PUBLIC]"] = "N22 false source claim or certificate status"
    result[b + "test_n22_false_claims_refused_without_expensive_replay[first_live_W_mean_certified_under_frozen_model_and_issued_nodes-False]"] = "N22 false source-conditional W scope"
    result.update({k: v for k, v in predecessor.expected_reasons().items() if k.startswith(c)})
    require(len(result) == 23, "refusal expectation census")
    return result


def expected_observations():
    return {key: list(value) if isinstance(value, tuple) else [value]
            for key, value in expected_causes().items()}


def validate_causes(observed):
    expected = expected_observations()
    require(observed.keys() == expected.keys(), "refusal selector census")
    for key, reasons in expected.items():
        require(observed[key] == reasons, "wrong or ambiguous intended refusal: " + key)


def frozen_identities():
    path = DATA / "DEV54_SWEEP_IDENTITIES.csv"
    require(digest(path) == "016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18",
            "frozen identity ledger changed")
    with path.open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["source_module"] in MODULES]
    # Display labels hide some parameter values. The frozen hash still names
    # the complete original pytest identity and is the correspondence key.
    identities = {r["frozen_identity_sha256"] for r in rows}
    require(len(identities) == 66, "original module identity census")
    return identities


def check_native(fresh, original):
    require(fresh["schema"] == original["schema"] and
            fresh["source_sha256"] == original["source_sha256"], "native source identity drift")
    require(fresh["cases"] == original["cases"] and len(fresh["cases"]) == 2,
            "fresh native D4 differs from the frozen source outputs")
    require(all(v["native"]["full_transition_arcs"] == 1153156 and
                v["native"]["no_path_pruning_or_partial_result"] is True
                for v in fresh["cases"].values()), "native path census")


def child(label, mode, destination, index):
    sys.path.insert(0, str(Path.cwd()))
    if label == "D4":
        from scripts.run_b017_native_d4_n21 import native_run
        result = native_run(Path.cwd())
        destination.write_bytes(canonical(result))
        return
    _, producer, checker, entry, cert, review = next(row for row in STEPS if row[0] == label)
    if mode == "produce":
        module = importlib.import_module("ffbbp." + producer)
        if label == "N21":
            result = module.make(Path.cwd(), index, Path.cwd() / NATIVE)
        elif label == "N22":
            result = module.make(Path.cwd(), index)
        else:
            result = module.produce(Path.cwd())
        (Path.cwd() / cert).write_bytes(canonical(result))
        print(json.dumps({"label": label, "certificate_sha256": digest(Path.cwd() / cert)}))
    else:
        function = getattr(importlib.import_module("tools." + checker), entry)
        result = (function(Path.cwd(), Path.cwd() / cert) if label == "N23" else
                  function(Path.cwd(), index, Path.cwd() / cert))
        require(result.get("result", result.get("status")) == "PASS_SCOPED_ONLY", "arithmetic review refused")
        destination.write_bytes(canonical(result))
        if review:
            (Path.cwd() / review).write_bytes(canonical(result))
        print(json.dumps({"label": label, "review_sha256": digest(destination)}))


def trace(destination, index):
    sys.path.insert(0, str(Path.cwd()))
    os.environ.update(N21_INDEXED_ARCHIVE=str(index), N22_INDEXED_ARCHIVE=str(index))
    import pytest
    causes = {}
    monitor = sys.monitoring
    tool = monitor.PROFILER_ID
    monitor.use_tool_id(tool, "DEV58 intended refusal observation")

    def raised(code, offset, exc):
        message = str(exc)
        if type(exc).__name__ != "Refusal" and not (type(exc) is ValueError and message.startswith(("N21", "N22", "N23"))):
            return
        selector = os.environ.get("PYTEST_CURRENT_TEST", "")
        if not selector.endswith(" (call)"):
            return
        rows = causes.setdefault(selector.removesuffix(" (call)"), [])
        if message not in rows:
            rows.append(message)

    monitor.register_callback(tool, monitor.events.RAISE, raised)
    monitor.set_events(tool, monitor.events.RAISE)
    try:
        status = pytest.main(["-q", "-W", "error", "-p", "no:cacheprovider", "--color=no", "--tb=short",
                              "--junitxml=" + str(destination / "tests.xml"), *MODULES])
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.RAISE, None)
        monitor.free_tool_id(tool)
    (destination / "refusals.json").write_bytes(canonical(causes))
    return status


def execute(command, stage, env, destination, label, timeout=1800):
    logpath = destination / (label + ".log")
    runner_sha = digest(Path(__file__))
    started = time.monotonic()
    with logpath.open("xb") as log:
        result = subprocess.run(command, cwd=stage, env=env, stdout=log,
                                stderr=subprocess.STDOUT, timeout=timeout)
    require(digest(Path(__file__)) == runner_sha, "execution harness changed during process")
    row = {"label": label, "returncode": result.returncode, "runner_sha256": runner_sha,
           "elapsed_seconds": round(time.monotonic() - started, 6), "log_sha256": digest(logpath)}
    (destination / (label + ".process.json")).write_bytes(canonical(row))
    require(result.returncode == 0, "process failed; retained logs: " + label)
    return row


def run(python, r6, destination):
    destination = destination.resolve()
    require(not destination.is_relative_to(ROOT), "output must be outside repository")
    destination.mkdir(parents=True, mode=0o700)
    runner_sha = digest(Path(__file__))
    originals = baseline()
    inherited, bindings = parent_evidence(originals)
    inputs = recover(r6, destination)
    stage = destination / "source"
    stage.mkdir()
    for path in originals:
        target = stage / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / path, target)
    for path, raw in inherited.items():
        (stage / path).write_bytes(raw)
    env = predecessor.clean_environment()
    profile = json.loads(subprocess.check_output([python, "-I", "-B", "-c", history.PROBE], env=env, timeout=30))
    command = [python, "-I", "-B", str(Path(__file__).resolve())]
    index = destination / "index.zip"
    processes = []
    freshpath = stage / NATIVE
    print("D4 fresh original source execution", flush=True)
    processes.append(execute([*command, "--child", "D4", "--mode", "produce", "--out", str(freshpath)],
                             stage, env, destination, "D4.native"))
    original_native = json.loads((destination / "historical-native.json").read_bytes())
    fresh = json.loads(freshpath.read_bytes())
    check_native(fresh, original_native)
    bindings[ORIGINAL_NATIVE_SHA] = digest(freshpath)
    transformations = {}
    steps = []
    for label, producer, checker, entry, cert, review in STEPS:
        print(label + " fresh production and separate arithmetic check", flush=True)
        for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
            raw, replaced = predecessor.derive((SOURCE / path).read_bytes(), bindings)
            require(raw != (SOURCE / path).read_bytes(), "missing new source binding")
            (stage / path).write_bytes(raw)
            new_sha = sha256(raw).hexdigest()
            bindings[originals[path]] = new_sha
            transformations[path] = {"original_sha256": originals[path], "derived_sha256": new_sha,
                                     "sha_literal_replacements": replaced, "numerical_ast_preserved": True}
        reviewpath = destination / (label + ".review.json")
        args = ["--child", label, "--index", str(index), "--out", str(reviewpath)]
        processes.append(execute([*command, *args, "--mode", "produce"], stage, env, destination, label + ".producer"))
        bindings[originals[cert]] = digest(stage / cert)
        processes.append(execute([*command, *args, "--mode", "review"], stage, env, destination, label + ".review"))
        if review:
            bindings[originals[review]] = digest(stage / review)
        steps.append({"label": label, "certificate": cert, "certificate_sha256": digest(stage / cert),
                      "review": json.loads(reviewpath.read_bytes()), "positive_control": "PASS_SCOPED_ONLY"})
    staged = history.inventory(stage)
    print("66 unchanged original test bodies, intended rejection monitoring", flush=True)
    processes.append(execute([*command, "--trace", "--index", str(index), "--out", str(destination)],
                             stage, env, destination, "pytest"))
    require(staged == history.inventory(stage), "derived source changed during controls")
    require(originals == baseline(), "original source changed during campaign")
    cases = list(ET.parse(destination / "tests.xml").iter("testcase"))
    identities = [x.attrib["classname"] + "::" + x.attrib["name"] for x in cases]
    require({sha256(key.encode()).hexdigest() for key in identities} == frozen_identities()
            and len(identities) == 66, "test identity drift")
    require(all(not len(x) for x in cases), "test failures/skips/errors")
    causes = json.loads((destination / "refusals.json").read_bytes())
    selected = {key: causes.get(key, []) for key in expected_causes()}
    validate_causes(selected)
    require(digest(Path(__file__)) == runner_sha, "execution harness changed during campaign")
    report = {"schema": SCHEMA, "status": "PASS_DERIVED_CURRENT_SOURCE_CHAIN",
              "profile": profile, "original_source_map_sha256": BASE_MAP_SHA,
              "source_inputs": originals, "source_scope": "1690 unchanged DEV57 paths; new DEV58 paths outside this computation",
              "runner_sha256": runner_sha,
              "runner_helpers": {name: digest(HERE / name) for name in
                                 ("dev57_certificates.py", "dev54_math_historical_replay.py", "dev55_recovery.py")},
              "predecessor_receipt_sha256": PARENT_REPORT_SHA, "predecessor_bundle_sha256": PARENT_BUNDLE_SHA,
              "inherited_certificates": ["N15", "N16", "N17", "N18", "N19", "N20"],
              "inherited_certificates_reexecuted_in_DEV58": False,
              "inputs": inputs, "fresh_original_D4_source_execution": True,
              "fresh_native_sha256": digest(freshpath), "fresh_native_outputs_equal_frozen_outputs": True,
              "fresh_D4_cases": 2, "fresh_D4_total_transition_arcs": 2306312,
              "transformations": transformations, "steps": steps, "processes": processes,
              "staged_source_inventory_sha256": sha256(history.canonical(staged)).hexdigest(),
              "test_identities": identities, "test_outcomes": {"passed": 66}, "pytest_exit_code": 0,
              "intended_refusal_controls": selected, "original_test_bodies_unchanged": True,
              "numerical_program_bodies_unchanged": True, "original_source_and_certificates_unchanged": True,
              "N21_N22_and_N23_freshly_recomputed": True,
              "historical_ledger_additional_passes": 0, "continuous_to_atomic_TV_certified": False,
              "independent_scientific_acceptance": False, "release_authorized": False}
    (destination / "report.json").write_bytes(canonical(report))
    print(json.dumps({"status": report["status"], "tests_passed": 66, "intended_causes": 23}), flush=True)
    return report


def archive_members():
    names = {"source/" + NATIVE, "historical-native.json", "observations/tests.xml", "observations/refusals.json",
             "observations/D4.native.log", "observations/pytest.log"}
    for label, producer, checker, entry, cert, review in STEPS:
        names.update({"source/ffbbp/" + producer + ".py", "source/tools/" + checker + ".py",
                      "source/" + cert, "reviews/" + label + ".json",
                      "observations/" + label + ".producer.log", "observations/" + label + ".review.log"})
        if review:
            names.add("source/" + review)
    return names


def pack(destination):
    report = json.loads((destination / "report.json").read_bytes())
    require(report["status"] == "PASS_DERIVED_CURRENT_SOURCE_CHAIN" and
            report["runner_sha256"] == digest(Path(__file__)), "unfinished or changed campaign")
    members = {}
    for name in sorted(archive_members()):
        if name.startswith("source/") or name == "historical-native.json":
            members[name] = (destination / name).read_bytes()
        elif name.startswith("reviews/"):
            members[name] = (destination / (Path(name).stem + ".review.json")).read_bytes()
        else:
            members[name] = (destination / Path(name).name).read_bytes()
    tree = ET.fromstring(members["observations/tests.xml"])
    for node in tree.iter():
        if "hostname" in node.attrib:
            node.set("hostname", "dev58-qualification")
    members["observations/tests.xml"] = ET.tostring(tree, encoding="utf-8", xml_declaration=True)
    # Test summary contains temporary local paths. Preserve the private digest;
    # the public display copy replaces only the exact disposable output root.
    members["observations/pytest.log"] = members["observations/pytest.log"].replace(
        str(destination).encode(), b"<dev58-output>")
    report["private_original_observation_sha256"] = {
        name: digest(destination / name) for name in ("tests.xml", "pytest.log", "refusals.json")}
    report["public_JUnit_hostname_normalized"] = True
    report["public_pytest_log_output_path_normalized"] = True
    report["members"] = {name: sha256(raw).hexdigest() for name, raw in members.items()}
    bundle = DATA / "DEV58_CERTIFICATES.zip"
    require(not bundle.exists(), "refuse replacing a versioned witness bundle")
    with zipfile.ZipFile(bundle, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
        for name, raw in sorted(members.items()):
            item = zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            output.writestr(item, raw)
    report["bundle_sha256"] = digest(bundle)
    (DATA / "DEV58_CERTIFICATES.json").write_bytes(canonical(report))
    return check()


def validate_report(report, members, originals):
    require(report["schema"] == SCHEMA and report["status"] == "PASS_DERIVED_CURRENT_SOURCE_CHAIN", "renewal scope/status")
    require(report["runner_sha256"] == digest(Path(__file__)) and
            report["runner_helpers"] == {name: digest(HERE / name) for name in
            ("dev57_certificates.py", "dev54_math_historical_replay.py", "dev55_recovery.py")}, "execution harness changed")
    require(report["source_inputs"] == originals and report["original_source_map_sha256"] == BASE_MAP_SHA,
            "source input identity")
    require(report["predecessor_receipt_sha256"] == PARENT_REPORT_SHA and
            report["predecessor_bundle_sha256"] == PARENT_BUNDLE_SHA and
            report["inherited_certificates"] == ["N15", "N16", "N17", "N18", "N19", "N20"] and
            report["inherited_certificates_reexecuted_in_DEV58"] is False, "inherited computation relabelled")
    require(report["inputs"] == {"archive_sha256": recovery.R6_SHA, "index_sha256": INDEX_SHA,
                                "historical_native_sha256": ORIGINAL_NATIVE_SHA}, "frozen input provenance")
    for flag in ("fresh_original_D4_source_execution", "fresh_native_outputs_equal_frozen_outputs",
                 "original_test_bodies_unchanged", "numerical_program_bodies_unchanged",
                 "original_source_and_certificates_unchanged", "N21_N22_and_N23_freshly_recomputed"):
        require(report[flag] is True, "missing execution assertion: " + flag)
    require(report["historical_ledger_additional_passes"] == 0 and
            report["continuous_to_atomic_TV_certified"] is False and
            report["independent_scientific_acceptance"] is False and report["release_authorized"] is False,
            "unsupported scope promotion")
    require(set(members) == archive_members() == report["members"].keys() and
            {name: sha256(raw).hexdigest() for name, raw in members.items()} == report["members"],
            "bundle member identity")
    inherited, bindings = parent_evidence(originals)
    staged = dict(originals)
    staged.update({name: sha256(raw).hexdigest() for name, raw in inherited.items()})
    oldraw, newraw = members["historical-native.json"], members["source/" + NATIVE]
    require(sha256(oldraw).hexdigest() == ORIGINAL_NATIVE_SHA and
            sha256(newraw).hexdigest() == report["fresh_native_sha256"], "native replay binding")
    old, new = json.loads(oldraw), json.loads(newraw)
    require(newraw == canonical(new), "noncanonical fresh native replay")
    check_native(new, old)
    require(report["fresh_D4_cases"] == 2 and report["fresh_D4_total_transition_arcs"] == 2306312,
            "native execution extent")
    bindings[ORIGINAL_NATIVE_SHA] = staged[NATIVE] = sha256(newraw).hexdigest()
    transformations = {}
    require([row["label"] for row in report["steps"]] == [row[0] for row in STEPS], "chain step census")
    for spec, result in zip(STEPS, report["steps"], strict=True):
        label, producer, checker, entry, cert, review = spec
        for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
            raw, replaced = predecessor.derive((SOURCE / path).read_bytes(), bindings)
            require(raw == members["source/" + path], "undeclared numerical body change")
            value = sha256(raw).hexdigest()
            bindings[originals[path]] = staged[path] = value
            transformations[path] = {"original_sha256": originals[path], "derived_sha256": value,
                                     "sha_literal_replacements": replaced, "numerical_ast_preserved": True}
        raw = members["source/" + cert]
        doc = json.loads(raw)
        require(raw == canonical(doc), "noncanonical new certificate")
        value = sha256(raw).hexdigest()
        require(result["certificate"] == cert and result["certificate_sha256"] == value,
                "new certificate identity")
        bindings[originals[cert]] = staged[cert] = value
        reviewraw = members["reviews/" + label + ".json"]
        reviewed = json.loads(reviewraw)
        require(reviewraw == canonical(reviewed) and result["review"] == reviewed and
                result["positive_control"] == reviewed.get("result", reviewed.get("status")) == "PASS_SCOPED_ONLY",
                "separate checker receipt")
        require(json.loads(members["observations/" + label + ".producer.log"]) ==
                {"label": label, "certificate_sha256": value}, "producer process output")
        require(json.loads(members["observations/" + label + ".review.log"]) ==
                {"label": label, "review_sha256": sha256(reviewraw).hexdigest()}, "checker process output")
        if review:
            require(members["source/" + review] == reviewraw, "persisted review mismatch")
            bindings[originals[review]] = staged[review] = sha256(reviewraw).hexdigest()
    require(transformations == report["transformations"] and
            sha256(history.canonical(staged)).hexdigest() == report["staged_source_inventory_sha256"],
            "derived source transformation changed")
    require(report["steps"][0]["review"]["total_independent_indexed_branch_records"] == 2306312 and
            report["steps"][1]["review"]["total_path_records"] == 2306312 and
            report["steps"][2]["review"]["event_marginal_count"] == 8 and
            report["steps"][2]["review"]["first_live_W_mean_count"] == 4, "arithmetic coverage changed")
    labels = ["D4.native", "N21.producer", "N21.review", "N22.producer", "N22.review",
              "N23.producer", "N23.review", "pytest"]
    require([row["label"] for row in report["processes"]] == labels, "process sequence changed")
    for row in report["processes"]:
        require(row["runner_sha256"] == report["runner_sha256"] and
                row["returncode"] == 0 and type(row["elapsed_seconds"]) in (int, float) and
                0 <= row["elapsed_seconds"] <= 1800, "failed or invalid observed process")
        raw = members["observations/" + row["label"] + ".log"]
        expected = report["private_original_observation_sha256"]["pytest.log"] if row["label"] == "pytest" else sha256(raw).hexdigest()
        require(row["log_sha256"] == expected, "process/log binding")
    xml = members["observations/tests.xml"]
    require(b"<!DOCTYPE" not in xml.upper() and b"<!ENTITY" not in xml.upper(), "unsupported JUnit declaration")
    cases = list(ET.fromstring(xml).iter("testcase"))
    identities = [x.attrib["classname"] + "::" + x.attrib["name"] for x in cases]
    require(identities == report["test_identities"] and len(identities) == 66 and
            {sha256(key.encode()).hexdigest() for key in identities} == frozen_identities()
            and all(not len(x) for x in cases) and
            report["test_outcomes"] == {"passed": 66} and report["pytest_exit_code"] == 0,
            "original test observation census")
    observed = json.loads(members["observations/refusals.json"])
    selected = {key: observed.get(key, []) for key in expected_causes()}
    require(selected == report["intended_refusal_controls"], "recorded causes changed")
    validate_causes(selected)
    require(report["profile"] == json.loads((DATA / "DEV57_CERTIFICATES.json").read_bytes())["profile"],
            "numerical profile changed")


def check():
    originals = baseline()
    raw = (DATA / "DEV58_CERTIFICATES.json").read_bytes()
    report = json.loads(raw)
    require(raw == canonical(report), "noncanonical DEV58 report")
    bundle = DATA / "DEV58_CERTIFICATES.zip"
    require(digest(bundle) == report["bundle_sha256"], "DEV58 witness archive changed")
    with zipfile.ZipFile(bundle) as z:
        entries = z.infolist()
        require(len(entries) == len({row.filename for row in entries}) and
                sum(row.file_size for row in entries) < 8 * 1024 * 1024, "unsafe witness archive")
        members = {row.filename: z.read(row) for row in entries}
    validate_report(report, members, originals)
    return {"status": "PASS_SAVED_DEV58_CHAIN_AND_OBSERVATIONS", "fresh_numerical_pairs_recorded": 3,
            "original_D4_cases_recorded": 2, "derived_tests_passed": 66, "intended_rejection_reasons_checked": 23,
            "historical_ledger_additional_passes": 0,
            "full_numerical_recomputation_performed_by_this_check": False,
            "N21_N22_N23_renewal_evidence_checked": True,
            "independent_scientific_acceptance": False, "release_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--python")
    parser.add_argument("--r6", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--child", choices=["D4", "N21", "N22", "N23"])
    parser.add_argument("--mode", choices=["produce", "review"])
    parser.add_argument("--index", type=Path)
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--pack", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.child:
        child(args.child, args.mode, args.out, args.index)
    elif args.trace:
        return trace(args.out, args.index)
    elif args.run:
        require(args.python and args.r6 and args.out, "run needs --python --r6 --out")
        run(args.python, args.r6, args.out)
    elif args.pack:
        require(args.out is not None, "pack needs --out")
        print(json.dumps(pack(args.out.resolve()), sort_keys=True))
    elif args.check:
        print(json.dumps(check(), sort_keys=True))
    else:
        parser.error("select --run, --pack or --check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
