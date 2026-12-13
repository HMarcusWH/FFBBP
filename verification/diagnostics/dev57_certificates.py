"""Reissue a finite numerical witness chain in a separate DEV57 qualification tree.

The production tree and the historical certificate files are never changed.
Only SHA-256 string literals naming a measured predecessor may change in a
derived producer/reviewer. Every numerical body is retained, every producer is
executed anew, and every reviewer separately recomputes its mathematical check.
These are new counterparts, not passes of the old source-owned test campaign.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tokenize
import io
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
DATA = HERE.parent / "evidence"
sys.path.insert(0, str(HERE))
import dev54_math_historical_replay as history

SCHEMA = "FFBBP_DEV57_NUMERICAL_WITNESS_RENEWAL_V1"
COMMON_OLD = "743bb3c251324041042b3d057fade5d1685fd98066322a988e3b8401829fda84"
COMMON_CURRENT = "41ab8395e307f9fc8516688d7aec99e1bf6408ba168b0f1656c43d08780988f3"
BASE_MAP_SHA = "cf02ebd5177b86277ca54ad7b6cd33a23d0d3f5b47e87ca74254d92d04da6416"
OWNER_SHA = "e7da4075ad1796eec6c8cc6d2051d9ebc637529288c4d1085dc0be11d7f52e00"
# label, producer, independent arithmetic checker, entry point, certificate,
# existing persisted independent-review file (when the old tests require it).
STEPS = (
    ("N15", "b017_native_exp15", "verify_b017_native_exp15_independent", "check",
     "b017_native_exp15/NATIVE_EXP15_RATE_ENCLOSURE.json",
     "b017_native_exp15/NATIVE_EXP15_INDEPENDENT_REVIEW.json"),
    ("N16", "b017_native_beta_n16", "verify_b017_n16_independent", "review",
     "b017_n16/N16_BETA_INVERSION_CERTIFICATE.json", None),
    ("N17", "b017_native_beta_gamma_n17", "verify_b017_n17_independent", "run",
     "b017_n17/N17_NATIVE_LOGPDF_POISSON_CERTIFICATE.json", None),
    ("N18", "b017_native_population_n18", "verify_b017_n18_independent", "review",
     "b017_n18/N18_GIBBS_POPULATION_FINITE_ROW_CERTIFICATE.json", None),
    ("N19", "b017_native_transition_n19", "verify_b017_n19_independent", "review",
     "b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json",
     "b017_n19/N19_INDEPENDENT_RATIONAL_REVIEW.json"),
    ("N20", "b017_native_emission_n20", "verify_b017_n20_independent", "review",
     "b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json",
     "b017_n20/N20_INDEPENDENT_INTEGER_REVIEW.json"),
    ("N23", "b017_n23_issued_ideal", "verify_b017_n23_independent", "review",
     "b017_n23/N23_SOURCE_ISSUED_TO_IDEAL_Q2_CERTIFICATE.json", None),
)
HEX = re.compile(r"[0-9a-f]{64}\Z")


def expected_reasons():
    """Reviewed against each original mutation and the check it must reach.

    These expectations are independent of the observation receipt. In the one
    spatial interval case the numeric diagnostics are retained after a fixed
    cause prefix; they depend on the precise interval being deliberately broken.
    """
    groups = {
        "b017_native_exp15": {
            "test_artificial_beta_node_refused": "unexpected rate combination",
            "test_duplicate_record_refused": "duplicated source rate combination",
            "test_forged_small_error_bound_refused": "native rate error arithmetic mismatch",
            "test_invalid_claim_refused": "unsupported claim promotion",
            "test_omitted_source_rate_refused": "full rate grid is missing",
            "test_unsupported_promotion_flag_refused": "unsupported claim promotion",
        },
        "b017_native_beta_n16": {
            "test_mutated_certificate_refused[" + name + "]": reason
            for name, reason in {
                "cdf_claim": "claimed MPFR-directed certificate endpoint or strict margin forged",
                "fake_margin": "claimed MPFR-directed certificate endpoint or strict margin forged",
                "missing_parent_dependent_shapes": "parent shape rectangle incomplete",
                "node_hex": "node/source-u float bytes mismatch",
                "reordered_rows": "reordered/misidentified node",
                "row_duplicated": "missing or extra source beta inverse rows",
                "row_removed": "missing or extra source beta inverse rows",
                "source_sha": "source-lock ledger drift",
                "source_shape_hex": "actual binary64 scipy shape mismatch",
                "strengthened_claim": "full numerical/operational claim promotion",
                "survivor_parent_hex": "source parent W mismatch",
                "uniform_node_hex": "node/source-u float bytes mismatch",
                "upper_radius": "source node radius claim wrong",
                "wrong_observation": "frozen source/case identities changed",
            }.items()
        },
        "b017_native_beta_gamma_n17": {
            "test_mutation_fails_closed[bad4]": "error envelope was altered",
            "test_tampered_math_or_source_refused[corrupt_poisson_rate]": "native Poisson index/rate mismatch",
            "test_tampered_math_or_source_refused[corrupt_source_beta]": "source Beta logpdf changed",
            "test_tampered_math_or_source_refused[missing_beta]": "incomplete N17 rows",
        },
        "b017_native_population_n18": {
            "test_mathematical_forgery_refused[" + name + "]": reason
            for name, reason in {
                "delete_branch": "N18 dropped outcome",
                "delete_parent": "N18 missing first-source-world coverage",
                "extra_parent": "N18 missing first-source-world coverage",
                "fake_zero_mass_defect": "N18 hidden source-row mass defect",
                "false_error": "N18 falsely narrow source row error",
                "false_gibbs_denominator": "N18 unsupported Gibbs denominator",
                "false_total": "N18 missing source branch, incorrect maxima or false positive floor",
                "source_hex": "N18 wrong source output branch",
                "wrong_primitive": "N18 wrong source output branch",
            }.items()
        },
        "b017_native_transition_n19": {
            "test_error_budget_forgery_refused": "N19 false uniform spatial error",
            "test_extent_component_mutation_refused": "N19 extent source row replaced",
            "test_field_marginal_mutation_refused": "N19 field comparator wrong",
            "test_group_defect_concealment_refused": "N19 group row defect concealed",
            "test_group_event_relabel_refused": "N19 group events/weights inaccurate",
            "test_model_digest_switch_refused": "N19 wrong frozen model/protocol/observation identity",
            "test_spatial_evidence_removal_refused": "N19 dropped reachable spatial call",
            "test_spatial_interval_narrowing_refused": "N19 spatial interval conflict key=",
            "test_spatial_issued_probability_mutation_refused": "N19 wrong native softmax output",
        },
        "b017_native_emission_n20": {
            "test_review_missing_case_refused": "N20 reviewer missing case",
            "test_review_source_hash_forgery_refused": "N20 reviewer substituted source manifest",
        },
        "b017_n23_issued_ideal": {
            "test_dropping_event_refused": "N23 derived event/first-live mean target missing",
            "test_forged_evidence_floor_rejected": "N23 independent bound/denominator mismatch: ideal_q2_evidence_strict_positive_floor_exact",
            "test_forged_first_live_W_bound_rejected": "N23 mathematical W transport incorrect",
            "test_forged_numeric_bound_rejected": "N23 independent bound/denominator mismatch: normalized_issued_to_ideal_q2_test_function_bound_exact",
            "test_observation_identity_swap_rejected": "N23 result case identity wrong",
            "test_wrong_node_radius_rejected": "N23 node coverage/radius forged",
        },
    }
    return {"tests/test_" + module + ".py::" + name: reason
            for module, tests in groups.items() for name, reason in tests.items()}


def check_refusals(selected):
    expected = expected_reasons()
    require(len(selected) == 50 and selected.keys() == expected.keys(), "refusal control census changed")
    for selector, reason in expected.items():
        observed = selected[selector]
        require(len(observed) == 1, "missing or ambiguous refusal cause: " + selector)
        if reason == "N19 spatial interval conflict key=":
            require(observed[0].startswith(reason), "wrong spatial interval cause")
        else:
            require(observed == [reason], "wrong intended cause: " + selector)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def normalized_ast(raw):
    """Erase only hexadecimal digest literal values, retaining all other AST."""
    tree = ast.parse(raw)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and HEX.fullmatch(node.value):
            node.value = "<SHA256>"
    return ast.dump(tree, include_attributes=False)


def derive(raw, bindings):
    """Change only whole quoted SHA literals from the measured binding map."""
    text = raw.decode("utf-8")
    rows = text.splitlines(keepends=True)
    starts = [0]
    for row in rows:
        starts.append(starts[-1] + len(row))
    edits = []
    replaced = Counter()
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.STRING:
            continue
        value = ast.literal_eval(token.string)
        if not isinstance(value, str) or value not in bindings:
            continue
        replacement = bindings[value]
        require(HEX.fullmatch(value) and HEX.fullmatch(replacement), "non-SHA binding")
        # Source files use simple ASCII quote-delimited hashes. Reject a future
        # formatting change instead of broadly rewriting Python code.
        require(token.string in (repr(value), '"' + value + '"'), "unsupported digest literal")
        start = starts[token.start[0] - 1] + token.start[1]
        end = starts[token.end[0] - 1] + token.end[1]
        edits.append((start, end, token.string[0] + replacement + token.string[0]))
        replaced[value] += 1
    for start, end, replacement in reversed(edits):
        text = text[:start] + replacement + text[end:]
    result = text.encode("utf-8")
    require(normalized_ast(raw) == normalized_ast(result), "numerical program changed")
    return result, dict(sorted(replaced.items()))


def clean_environment():
    """Only process essentials and an explicit numerical profile are inherited."""
    allowed = ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "WINDIR")
    env = {key: os.environ[key] for key in allowed if key in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", OPENBLAS_NUM_THREADS="1",
               OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_CORETYPE="SkylakeX")
    return env


def pinned_inputs():
    raw = (DATA / "DEV56_SOURCE.json").read_bytes()
    require(sha256(raw).hexdigest() == BASE_MAP_SHA, "DEV56 input map changed")
    originals = json.loads(raw)
    require(digest(DATA / "DEV56_OWNER.json") == OWNER_SHA, "DEV56 owner receipt changed")
    return originals, json.loads((DATA / "DEV56_OWNER.json").read_bytes())


def child(label, mode, destination):
    """Each producer and reviewer starts in its own fresh Python process."""
    sys.path.insert(0, str(Path.cwd()))
    row = next(item for item in STEPS if item[0] == label)
    _, producer, checker, entry, cert, review = row
    certificate = Path.cwd() / "evidence" / cert
    if mode == "produce":
        result = importlib.import_module("ffbbp." + producer).produce(Path.cwd())
        certificate.write_bytes(canonical(result))
        print(json.dumps({"label": label, "certificate_sha256": digest(certificate)}))
    else:
        result = getattr(importlib.import_module("tools." + checker), entry)(Path.cwd(), certificate)
        require(result.get("result", result.get("status")) == "PASS_SCOPED_ONLY", "review refused")
        if review:
            (Path.cwd() / "evidence" / review).write_bytes(canonical(result))
        destination.write_bytes(canonical(result))
        print(json.dumps({"label": label, "review_sha256": digest(destination)}))


def trace_tests(destination):
    """Observe the exact exception causes without replacing tests or checkers."""
    sys.path.insert(0, str(Path.cwd()))
    import pytest
    monitor = sys.monitoring
    tool = monitor.PROFILER_ID
    monitor.use_tool_id(tool, "DEV57 refusal observation")
    causes = {}

    def raised(code, offset, exc):
        if type(exc).__name__ != "Refusal":
            return
        selector = os.environ.get("PYTEST_CURRENT_TEST", "")
        if not selector.endswith(" (call)"):
            return
        selector = selector.removesuffix(" (call)")
        message = str(exc)
        rows = causes.setdefault(selector, [])
        if message not in rows:
            rows.append(message)

    monitor.register_callback(tool, monitor.events.RAISE, raised)
    monitor.set_events(tool, monitor.events.RAISE)
    try:
        status = pytest.main(["-q", "-W", "error", "-p", "no:cacheprovider", "--color=no", "--tb=short",
                              "--junitxml=" + str(destination / "tests.xml"), *history.MODULES])
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.RAISE, None)
        monitor.free_tool_id(tool)
    (destination / "refusals.json").write_bytes(canonical(causes))
    return status


def run(python, destination):
    destination = destination.resolve()
    require(not destination.is_relative_to(ROOT), "qualification output must be outside repository")
    destination.mkdir(parents=True, mode=0o700)
    originals, owner = pinned_inputs()
    current = history.inventory(SOURCE)
    require(set(current) == set(originals), "unexpected current source paths")
    # These process/warning tests are being hardened separately in DEV57.
    # No numerical implementation or selected control change is admitted.
    differences = {p for p in current if current[p] != originals[p]}
    require(differences <= {"tests/test_n31_governed_worker.py", "tests/test_u08c_bytetrack.py"},
            "unsupported current numerical source drift")
    require(current["ffbbp/common.py"] == COMMON_CURRENT, "unexpected current common owner")
    require(json.loads((DATA / "DEV57_SOURCE.json").read_bytes()) == current, "DEV57 source map mismatch")
    env = clean_environment()
    profile = json.loads(subprocess.check_output([python, "-I", "-B", "-c", history.PROBE],
                                                env=env, timeout=30))
    stage = destination / "source"
    shutil.copytree(SOURCE, stage)
    bindings = {COMMON_OLD: COMMON_CURRENT}
    transformations = {}
    results = []
    command = [python, "-I", "-B", str(Path(__file__).resolve())]
    for label, producer, checker, entry, cert, review in STEPS:
        print(label + " deriving and recomputing", flush=True)
        for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
            old = (SOURCE / path).read_bytes()
            require(sha256(old).hexdigest() == originals[path], "qualification implementation changed")
            new, replaced = derive(old, bindings)
            require(new != old, "expected a distinct current-source implementation")
            (stage / path).write_bytes(new)
            new_sha = sha256(new).hexdigest()
            bindings[originals[path]] = new_sha
            transformations[path] = {"original_sha256": originals[path], "derived_sha256": new_sha,
                                     "sha_literal_replacements": replaced,
                                     "numerical_ast_preserved": True}
        certpath = "evidence/" + cert
        reviewpath = destination / (label + ".review.json")
        with (destination / (label + ".producer.log")).open("xb") as log:
            subprocess.run([*command, "--child", label, "--mode", "produce", "--out", str(reviewpath)],
                           cwd=stage, env=env, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=1200)
        bindings[originals[certpath]] = digest(stage / certpath)
        with (destination / (label + ".review.log")).open("xb") as log:
            subprocess.run([*command, "--child", label, "--mode", "review", "--out", str(reviewpath)],
                           cwd=stage, env=env, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=1200)
        if review:
            bindings[originals["evidence/" + review]] = digest(stage / "evidence" / review)
        results.append({"label": label, "certificate": certpath,
                        "certificate_sha256": digest(stage / certpath),
                        "review": json.loads(reviewpath.read_bytes()), "positive_control": "PASS_SCOPED_ONLY"})
        (destination / "steps.json").write_bytes(canonical(results))
    staged_before = history.inventory(stage)
    with (destination / "pytest.log").open("xb") as log:
        outcome = subprocess.run([*command, "--trace", "--out", str(destination)], cwd=stage, env=env,
                                 stdout=log, stderr=subprocess.STDOUT, timeout=1800)
    require(staged_before == history.inventory(stage), "qualification source changed during controls")
    require(current == history.inventory(SOURCE), "production source changed during campaign")
    cases = list(ET.parse(destination / "tests.xml").iter("testcase"))
    identities = [x.attrib["classname"].replace(".", "/") + ".py::" + x.attrib["name"] for x in cases]
    reference = json.loads((DATA / "DEV54_HISTORICAL_NUMERICS.json").read_bytes())
    require(identities == reference["original_test_identities"], "qualification selector census drift")
    outcomes = Counter("passed" if not len(row) else row[0].tag for row in cases)
    causes = json.loads((destination / "refusals.json").read_bytes())
    flagged = owner["historical_profile"]["current"]["passed_with_owner_refusal_during_call"]
    selected = {name: causes.get(name, []) for name in flagged}
    check_refusals(selected)
    report = {"schema": SCHEMA, "status": "PASS_DERIVED_CURRENT_SOURCE_COUNTERPARTS" if outcome.returncode == 0 else "FAIL",
              "profile": profile, "original_current_source_inventory_sha256": sha256(history.canonical(current)).hexdigest(),
              "current_source_manifest_sha256": digest(DATA / "DEV57_SOURCE.json"),
              "source_inputs": current, "source_difference_from_dev56": sorted(differences),
              "staged_source_inventory_sha256": sha256(history.canonical(staged_before)).hexdigest(),
              "transformations": transformations, "steps": results, "pytest_exit_code": outcome.returncode,
              "test_outcomes": dict(outcomes), "test_identities": identities,
              "intended_refusal_controls": selected, "original_runtime_and_historical_certificates_unchanged": True,
              "numerical_implementation_bodies_unchanged": True,
              "historical_tests_unmodified": all(staged_before[p] == originals[p] for p in history.MODULES),
              "historical_ledger_additional_passes": 0,
              "N23_historical_N21_N22_dependencies_renewed": False,
              "independent_scientific_acceptance": False, "release_authorized": False}
    (destination / "report.json").write_bytes(canonical(report))
    require(outcome.returncode == 0 and outcomes == {"passed": 175}, "derived controls failed; inspect retained logs")
    print(json.dumps({"status": report["status"], "tests": dict(outcomes), "flagged_refusals": len(selected)}), flush=True)
    return report


def archive_members():
    result = {"observations/tests.xml", "observations/refusals.json"}
    for label, producer, checker, entry, cert, review in STEPS:
        result.update({"source/ffbbp/" + producer + ".py", "source/tools/" + checker + ".py",
                       "source/evidence/" + cert, "reviews/" + label + ".json",
                       "observations/" + label + ".producer.log", "observations/" + label + ".review.log"})
        if review:
            result.add("source/evidence/" + review)
    return result


def pack(destination):
    """Publish only project-owned derived witnesses and normalized observations."""
    destination = destination.resolve()
    report = json.loads((destination / "report.json").read_bytes())
    require(report["status"] == "PASS_DERIVED_CURRENT_SOURCE_COUNTERPARTS", "unfinished campaign")
    members = {}
    for name in sorted(archive_members()):
        if name.startswith("source/"):
            members[name] = (destination / name).read_bytes()
        elif name.startswith("reviews/"):
            members[name] = (destination / (Path(name).stem + ".review.json")).read_bytes()
        else:
            members[name] = (destination / Path(name).name).read_bytes()
    # Keep private original bytes and their digests; only a labelled display
    # copy removes the machine hostname. Neither outcome nor identity changes.
    tree = ET.fromstring(members["observations/tests.xml"])
    for element in tree.iter():
        if "hostname" in element.attrib:
            element.set("hostname", "dev57-qualification")
    members["observations/tests.xml"] = ET.tostring(tree, encoding="utf-8", xml_declaration=True)
    report["private_original_observation_sha256"] = {
        name: digest(destination / name) for name in ("tests.xml", "refusals.json", "pytest.log")}
    report["public_JUnit_hostname_normalized"] = True
    report["archive_historical_provenance_fields_preserved"] = True
    report["revision_lineage_authority"] = "DEV57 envelope and measured certificate bindings; archived ZIP labels retain historical algorithm provenance"
    report["members"] = {name: sha256(raw).hexdigest() for name, raw in sorted(members.items())}
    bundle = DATA / "DEV57_CERTIFICATES.zip"
    require(not bundle.exists(), "refuse replacing a published versioned witness bundle")
    with zipfile.ZipFile(bundle, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
        for name, raw in sorted(members.items()):
            item = zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            output.writestr(item, raw)
    report["bundle_sha256"] = digest(bundle)
    (DATA / "DEV57_CERTIFICATES.json").write_bytes(canonical(report))
    return check()


def check():
    """Check saved evidence and reconstruct every permitted derivation.

    This public mode verifies recorded evidence. It does not claim to rerun
    MPFR, historical Python or the 26,470-case numerical computation.
    """
    originals, owner = pinned_inputs()
    path = DATA / "DEV57_CERTIFICATES.json"
    report = json.loads(path.read_bytes())
    require(path.read_bytes() == canonical(report), "noncanonical renewal report")
    require(report["schema"] == SCHEMA and report["status"] == "PASS_DERIVED_CURRENT_SOURCE_COUNTERPARTS", "renewal status")
    require(report["pytest_exit_code"] == 0 and report["test_outcomes"] == {"passed": 175}, "counterpart outcome drift")
    require(report["historical_ledger_additional_passes"] == 0 and
            report["N23_historical_N21_N22_dependencies_renewed"] is False and
            report["independent_scientific_acceptance"] is False and report["release_authorized"] is False,
            "scope promotion")
    require(report["original_runtime_and_historical_certificates_unchanged"] is True and
            report["numerical_implementation_bodies_unchanged"] is True and
            report["historical_tests_unmodified"] is True, "source assertions changed")
    current = history.inventory(SOURCE)
    require(report["source_inputs"] == current, "saved witness source differs from checkout")
    differences = sorted(p for p in current if current[p] != originals[p])
    require(differences == report["source_difference_from_dev56"] and
            set(differences) <= {"tests/test_n31_governed_worker.py", "tests/test_u08c_bytetrack.py"},
            "unreviewed current-source change")
    require(report["current_source_manifest_sha256"] == digest(DATA / "DEV57_SOURCE.json") and
            json.loads((DATA / "DEV57_SOURCE.json").read_bytes()) == current, "source manifest identity changed")
    require(report["original_current_source_inventory_sha256"] == sha256(history.canonical(current)).hexdigest(),
            "source map digest changed")
    bundle = DATA / "DEV57_CERTIFICATES.zip"
    require(digest(bundle) == report["bundle_sha256"], "renewal bundle hash mismatch")
    with zipfile.ZipFile(bundle) as archive:
        entries = archive.infolist()
        require(len(entries) == len({row.filename for row in entries}), "duplicate bundle member")
        require({row.filename for row in entries} == archive_members() == report["members"].keys(), "bundle member census")
        require(sum(row.file_size for row in entries) < 64 * 1024 * 1024, "bundle size cap")
        members = {row.filename: archive.read(row) for row in entries}
    require({name: sha256(raw).hexdigest() for name, raw in members.items()} == report["members"], "bundle member digest")
    bindings = {COMMON_OLD: COMMON_CURRENT}
    staged = dict(current)
    transformations = {}
    require([row["label"] for row in report["steps"]] == [row[0] for row in STEPS], "numerical step census")
    for spec, result in zip(STEPS, report["steps"], strict=True):
        label, producer, checker, entry, cert, review = spec
        for relative in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
            original = (SOURCE / relative).read_bytes()
            require(sha256(original).hexdigest() == originals[relative], "original implementation changed")
            derived, replaced = derive(original, bindings)
            require(derived == members["source/" + relative], "undeclared implementation change")
            new_sha = sha256(derived).hexdigest()
            staged[relative] = new_sha
            bindings[originals[relative]] = new_sha
            transformations[relative] = {"original_sha256": originals[relative], "derived_sha256": new_sha,
                                         "sha_literal_replacements": replaced, "numerical_ast_preserved": True}
        relative = "evidence/" + cert
        certificate = members["source/" + relative]
        cert_sha = sha256(certificate).hexdigest()
        require(result["certificate"] == relative and result["certificate_sha256"] == cert_sha,
                "certificate binding mismatch")
        doc = json.loads(certificate)
        require(certificate == canonical(doc), "noncanonical renewed certificate")
        staged[relative] = cert_sha
        bindings[originals[relative]] = cert_sha
        review_bytes = members["reviews/" + label + ".json"]
        reviewed = json.loads(review_bytes)
        require(review_bytes == canonical(reviewed) and result["review"] == reviewed and
                result["positive_control"] == reviewed.get("result", reviewed.get("status")) == "PASS_SCOPED_ONLY",
                "positive review missing or changed")
        for key in ("certificate_digest_sha256", "certificate_sha256", "producer_certificate_sha256"):
            if key in reviewed:
                require(reviewed[key] == cert_sha, "review checks another certificate")
        produced_log = json.loads(members["observations/" + label + ".producer.log"])
        reviewed_log = json.loads(members["observations/" + label + ".review.log"])
        require(produced_log == {"label": label, "certificate_sha256": cert_sha}, "producer process receipt")
        require(reviewed_log == {"label": label, "review_sha256": sha256(review_bytes).hexdigest()}, "review process receipt")
        if review:
            relative = "evidence/" + review
            require(members["source/" + relative] == review_bytes, "persisted reviewer result differs")
            staged[relative] = sha256(review_bytes).hexdigest()
            bindings[originals[relative]] = staged[relative]
    require(transformations == report["transformations"], "transformation record mismatch")
    require(sha256(history.canonical(staged)).hexdigest() == report["staged_source_inventory_sha256"], "derived tree mismatch")
    xml = members["observations/tests.xml"]
    require(b"<!DOCTYPE" not in xml.upper() and b"<!ENTITY" not in xml.upper(), "unsupported JUnit declaration")
    cases = list(ET.fromstring(xml).iter("testcase"))
    identities = [x.attrib["classname"].replace(".", "/") + ".py::" + x.attrib["name"] for x in cases]
    reference = json.loads((DATA / "DEV54_HISTORICAL_NUMERICS.json").read_bytes())
    require(report["profile"] == reference["profile"], "numerical runtime profile changed")
    require(identities == report["test_identities"] == reference["original_test_identities"] and
            len(identities) == len(set(identities)) == 175 and all(not len(case) for case in cases),
            "counterpart JUnit identities/outcomes mismatch")
    causes = json.loads(members["observations/refusals.json"])
    flagged = owner["historical_profile"]["current"]["passed_with_owner_refusal_during_call"]
    selected = {name: causes.get(name, []) for name in flagged}
    require(selected == report["intended_refusal_controls"], "refusal observations mismatch")
    check_refusals(selected)
    refused = owner["historical_profile"]["current"]["refused"]
    counterparts = {name.split("::")[0].replace(".", "/") + ".py::" + name.split("::", 1)[1] for name in refused}
    require(len(counterparts) == 35 and counterparts <= set(identities), "owner counterpart correspondence changed")
    return {"status": "PASS_SAVED_DERIVATION_AND_RECEIPTS", "numerical_pairs": 7,
            "derived_counterparts_passed": 175, "owner_refusal_counterparts_passed": 35,
            "intended_rejection_reasons_checked": 50, "historical_ledger_additional_passes": 0,
            "full_numerical_recomputation_performed_by_this_check": False,
            "N23_historical_N21_N22_dependencies_renewed": False,
            "independent_scientific_acceptance": False, "release_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--python")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--child", choices=[row[0] for row in STEPS])
    parser.add_argument("--mode", choices=("produce", "review"))
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--pack", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        print(json.dumps(check(), sort_keys=True))
    elif args.pack:
        require(args.out is not None, "select campaign --out")
        print(json.dumps(pack(args.out), sort_keys=True))
    elif args.child:
        child(args.child, args.mode, args.out)
    elif args.trace:
        raise SystemExit(trace_tests(args.out))
    else:
        require(args.run and args.python and args.out, "select --run --python with a new --out directory")
        run(args.python, args.out)


if __name__ == "__main__":
    main()
