"""Map DEV59 engineering evidence to all 74 unchanged programme requirements.

This inventory is not an acceptance authority. The default command requires
every core record and exact agreement with committed outputs. An explicit
--write --allow-incomplete mode renders a clearly incomplete development map.
"""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import programme_paths
import dev59_source

RECORD = ROOT / "verification/register/DEV59_PROGRAMME_ASSESSMENT.json"
DOCUMENT = ROOT / "verification/DEV59_PROGRAMME.md"
INPUT_PINS = {
    "runtime/records/programme.json": "0d6169dc92f51481373779907d8b2a2f13e56f2229312c3be8f3e05d3f6f8620",
    "verification/register/DEV54_PROGRAMME_ASSESSMENT.json": "c47c850270b32f57227f80ba28f477cdcb6e190b0adb7b5615143df055526614",
    "verification/register/PROGRAMME_PUBLIC_PATHS_DEV57.csv": "fc8704b55c6c779c5c35c0dcee111ae3164aab38bb718115dfa5d2d9be6f59ea",
}
REQUIRED_IDS = frozenset({f"B{i:03}" for i in range(1, 69)} | {f"F{i:03}" for i in range(1, 7)})
EVIDENCE_RECORDS = {
    "historical_identity_union": "verification/evidence/DEV59_REGRESSION.json",
    "baseline_artifacts": "verification/evidence/DEV59_BASELINE_ARTIFACTS.json",
    "mathematics": "verification/evidence/DEV59_MATHEMATICS.json",
    "mathematics_archive": "verification/evidence/DEV59_MATHEMATICS.zip",
    "correspondence": "verification/evidence/DEV59_CORRESPONDENCE.json",
    "numerical": "verification/evidence/DEV59_NUMERICAL.json",
    "benchmark": "verification/evidence/DEV59_BENCHMARK.json",
    "portability": "verification/evidence/DEV59_PORTABILITY.json",
    "native": "verification/evidence/DEV59_NATIVE.json",
    "distribution": "verification/evidence/DEV59_DISTRIBUTION.json",
    "current_campaigns": "verification/evidence/DEV59_CAMPAIGNS.json",
    "current_campaigns_archive": "verification/evidence/DEV59_CAMPAIGNS.zip",
}
OPTIONAL_RECORDS = {"portability_python313": "verification/evidence/DEV59_PORTABILITY_PY313.json"}

# Generated assessment outputs and the final verification narrative are not
# inputs to this assessment, avoiding a document/hash cycle.
PACKAGES = (
    ("W01", "Evidence consolidation", ("B001", "B064", "F001", "F003", "F005"),
     "Reconstruct the dated 8,028-identity census and the 7,989 distinct observed-pass union; retain 39 original nonpasses and the exact source/profile of each observation.",
     ("verification/diagnostics/dev59_artifacts.py", "verification/diagnostics/dev59_reconcile.py"),
     ("historical_identity_union", "baseline_artifacts")),
    ("W02", "Sharp Dobrushin contraction", ("B015", "B028", "B063"),
     "Kernel-check actual finite-law contraction with the computed row-TV coefficient and an approximate-law-weighted kernel perturbation.",
     ("verification/diagnostics/Dev59Contraction.lean.in", "verification/DEV59_MATHEMATICS.md"),
     ("mathematics", "mathematics_archive")),
    ("W03", "Perturbed likelihood normalization", ("B028", "B063"),
     "Kernel-check signed-surplus normalization with unequal positive evidence, explicit evidence bounds and the larger-normalizer denominator.",
     ("verification/diagnostics/Dev59Normalization.lean.in", "verification/DEV59_MATHEMATICS.md"),
     ("mathematics", "mathematics_archive")),
    ("W04", "Finite operation composition", ("B015", "B016", "B028", "B063"),
     "Compose finite transition, likelihood and approximate-only pruning inequalities for current marginals with all hypotheses retained.",
     ("verification/diagnostics/Dev59Composition.lean.in", "verification/DEV59_MATHEMATICS.md"),
     ("mathematics", "mathematics_archive")),
    ("W05", "Implementation correspondence", ("B001", "B028", "B063", "F006"),
     "Map rational representations, formulas, outward rounding and refusal contracts to checked witnesses; do not identify differential testing with a formal Python proof.",
     ("verification/DEV59_IMPLEMENTATION.md", "verification/DEV59_CORRESPONDENCE.md", "verification/diagnostics/dev59_math_correspondence.py",
      "runtime/tests/test_dev59_certified_inference.py"), ("correspondence", "numerical")),
    ("W06", "Adaptive certified integration", ("B028", "B063", "B064"),
     "Compute rational Bernstein cell bounds for supported compact polynomial models; adapt cells and precision with deterministic accounting and explicit unresolved outcomes.",
     ("runtime/source/ffbbp/dev59_certified_inference.py", "verification/DEV59_NUMERICAL.md",
      "verification/diagnostics/dev59_numerical.py"), ("numerical",)),
    ("W07", "Multi-epoch conditional certification", ("B016", "B018", "B028", "B063"),
     "Check finite rectangular transitions, uncertain likelihoods, missing observations, pruning and low evidence; independently derive cell semantics for a constructed continuous reset model.",
     ("runtime/source/ffbbp/dev59_certified_inference.py", "verification/DEV59_NUMERICAL.md",
      "verification/diagnostics/dev59_numerical.py"), ("numerical",)),
    ("W08", "Profiling and optimization", ("B026", "B027", "B048", "B051"),
     "Measure actual costs and add a bounded exact-input cache; preserve checked results, startup costs and physical/logical evaluation accounting.",
     ("runtime/source/ffbbp/dev59_budget.py", "verification/diagnostics/dev59_benchmark.py",
      "verification/DEV59_PERFORMANCE.md"), ("benchmark",)),
    ("W09", "Resource-matched comparison", ("B026", "B027", "B048", "B051", "B052", "B058", "B064"),
     "Compare separately declared evaluation, wall-deadline and observed RSS ceilings under a frozen synthetic protocol; retain every timeout, refusal and failed trial.",
     ("verification/diagnostics/dev59_benchmark_protocol.json", "verification/diagnostics/dev59_benchmark.py",
      "verification/DEV59_PERFORMANCE.md"), ("benchmark",)),
    ("W10", "Adaptive computational allocation", ("B047", "B051", "B058"),
     "Allocate fixed logical budgets to finite queries and verify the full selection/observation transcript without changing the target or awarding scientific authority.",
     ("runtime/source/ffbbp/dev59_budget.py", "runtime/tests/test_dev59_budget.py",
      "verification/DEV59_PERFORMANCE.md"), ("benchmark",)),
    ("W11", "Native and portability observations", ("B003", "B025", "B026", "B027", "B040", "B061", "B067"),
     "Record actual native and Python/platform profiles, fresh-process replay and offline wheel probes; keep numerical equivalence separate from historical exact admission.",
     ("verification/diagnostics/dev59_portability.py", "verification/diagnostics/dev59_native.py",
      "verification/DEV59_PORTABILITY.md"), ("portability", "native", "distribution")),
    ("W12", "Mathematical edition consolidation", ("B028", "B063", "F001"),
     "Assemble the explicit review edition and compare every inherited constant, type, owner, direct dependency and axiom record; default edition adoption remains separate.",
     ("verification/diagnostics/dev59_mathematics.py", "verification/DEV59_EDITION.md"),
     ("mathematics", "mathematics_archive")),
    ("W13", "Full integration and regression accounting", ("B001", "B003", "B058", "B067", "F003", "F005", "F006"),
     "Attempt the complete public source census and restored/native contexts, retain every disposition and bind current observations separately from the historical union.",
     ("verification/diagnostics/dev59_full_regression.py", "verification/diagnostics/dev59_hosted_regression.py",
      "verification/diagnostics/test_dev59_hosted_regression.py", "verification/DEV59_HOSTED_SWEEP_REPAIR.md",
      "verification/diagnostics/dev59_replay.py", "verification/diagnostics/dev59_campaigns.py", ".github/workflows/engineering.yml",
      ".github/workflows/runtime.yml", ".github/workflows/host.yml"),
     ("current_campaigns", "current_campaigns_archive", "native", "distribution")),
    ("W14", "Programme reconciliation and publication preparation", ("B001", "B061", "B062", "B063", "B064", "B065", "B066", "B068", "F001", "F005"),
     "Account for all 74 original requirements and prepare receipt-derived manuscript inputs while preserving rights, independent study, editorial and release gates.",
     ("verification/DEV59_PLAN.md", "verification/DEV60_PUBLICATION_INPUTS.md", "governance/PUBLICATION_SCOPE.md"),
     ("historical_identity_union", "mathematics", "correspondence", "numerical", "benchmark", "portability", "current_campaigns")),
)

RESIDUALS = {
    "B001": "DEV59 binds the unchanged runtime baseline, its two opt-in additions and named evidence. Final rights, complete historical payload reconstruction and independent final-candidate provenance remain open.",
    "B003": "The records qualify only their explicitly executed Python/native profiles and scoped offline wheel probe. Full dependency-complete cold installation, every advertised ABI/accelerator and independent worker qualification remain open.",
    "B015": "Finite current-marginal bounds and Q-only pruning do not supply general association-branch/global loss or full-smoother guarantees. Upstream truncation bounds and the intended compute envelope still require separate evidence.",
    "B016": "Finite changing-state and cardinality examples exercise normalized rectangular transitions. Full advertised interacting-group birth/death/split-merge behavior and external domain qualification remain open.",
    "B018": "Exact finite histories and a continuous polynomial reset reference check selected cell marginals. They do not establish every entity/group/field joint marginal or general continuous-response oracle parity.",
    "B025": "Native GP observations are restricted to their recorded synthetic CPU environment. The intended temporal objective, calibrated production range, real data and independent scientific qualification remain open.",
    "B026": "DEV59 records finite graph/bootstrap comparisons, observed RSS, setup costs and native parity. General reset/support behavior, accelerator/ABI coverage and independently measured workload gains remain open.",
    "B027": "Corrected finite proposals and resource comparisons do not close full joint-target ancestry, rejuvenation or large-population qualification. Preserve failures and target-specific limitations in every comparison.",
    "B028": "The mathematical candidate, rational finite histories and compact polynomial enclosures have explicit scope. General upstream TV, unrestricted discretization, formal Python/implementation equivalence and external review remain open; the historical B15 failure is retained.",
    "B040": "Current-source native tracker observations retain the admitted synthetic cases and immutable inputs. Independently qualify final-worker reset, score handling, real sequence coverage and every advertised platform.",
    "B047": "The finite-query budget router preserves target identity and explicit costs. It is not a general work-grant or scientific-acceptance authority; wider supervisor, worker and domain integration remains open.",
    "B048": "Logical ceilings, observed whole-process RSS and measured solver deadlines are recorded separately. They do not establish hard delegated-host CPU/GPU/memory reservation, concurrent enforcement or production latency guarantees.",
    "B051": "The finite portfolio compares fixed and adaptive allocation under frozen logical budgets. Optimal allocation, calibrated domain utility, broad OOD behavior and independently administered workload gains remain open.",
    "B052": "The frozen DEV59 synthetic benchmark protocol separates pilot configuration from measured fixtures. Independent operators, unseen alternatives, blinded external seeds and prospective scientific study administration remain open.",
    "B058": "Current source, guest/host and resource observations keep their actual environment and incomplete dispositions. Independent delegated-host concurrency, fault injection, deadline enforcement, replay and broad OOD stress remain open.",
    "B061": "The inventories and wheel observations identify actual payloads. Project licensing, transitive redistribution rights, independently attested binaries and complete final dependency rights remain open.",
    "B062": "DEV60 publication inputs map the new mathematical, numerical and performance scope to named receipts. Final abstract/paper claims still need exact source pins, scientific study qualification and external review.",
    "B063": "DEV59 supplies an explicit mathematical candidate, finite composition and executable correspondence record. Complete H/G/C/O algorithms, the full finite-group correspondence and final publication figures remain separate obligations.",
    "B064": "Tables can be regenerated from the named source-bound receipts, retaining budget failures and historical nonpasses. Independently sealed scientific study evidence and the complete final publication result set remain open.",
    "B065": "The publication-input map is prepared. The planned 31-section manuscript, complete primary bibliography, cross-references, terminology and final editorial audit remain open.",
    "B066": "DEV59 prepares inputs for the next manuscript. A complete canonical modular/standalone LuaLaTeX+Biber source, clean PDF build and page-by-page visual audit remain open.",
    "B067": "Current reproducible-package and scoped offline wheel evidence does not establish a dependency-complete final worker installation on every advertised environment. Independent final installation qualification remains open.",
    "B068": "All 74 programme requirements retain OPEN_UNQUALIFIED and zero independent acceptances. A final release needs the original acceptance decisions, explicit profile scope, rights and independently confirmed archive.",
    "F001": "The new work preserves the dated source lineage and explicit parallel candidate profiles. Independent reconstruction of the complete final scope and source rights remains open.",
    "F003": "The 7,989/8,028 historical union is dated cumulative coverage, with 39 retained original nonpasses. Current DEV59 sweep/restored/native/guest/host records have separate source bindings and may contain explicit incomplete contexts. Final independent cold reproduction and disposition of every required test remain open.",
    "F005": "The original 68 build requirements and six closure requirements, exits, dependencies and statuses remain immutable. Engineering evidence does not self-grant the mandatory independent acceptances or full-release permission.",
    "F006": "New source-body reviews and explicit test coverage are local engineering evidence. Complete critical vendor/component semantic review, authorized raw-scene acquisition and independent measurement-quality coverage remain open.",
}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False)+"\n").encode("utf-8")


def validate_programme(raw):
    require(digest(raw) == INPUT_PINS["runtime/records/programme.json"], "immutable programme bytes changed")
    programme = json.loads(raw)
    tasks = programme["tasks"]
    require(len(tasks) == 74 and {t["id"] for t in tasks} == REQUIRED_IDS, "programme task census changed")
    require(programme["independent_acceptances"] == 0 and all(
        t["status"] == "OPEN_UNQUALIFIED" and t["independent_acceptance"] is False for t in tasks),
        "historical acceptance boundary changed")
    return programme


def validate_package_map(packages=PACKAGES):
    require([entry[0] for entry in packages] == [f"W{i:02}" for i in range(1, 15)], "work-package census or order changed")
    for package, title, ids, scope, paths, records in packages:
        require(bool(title) and bool(scope) and ids and len(ids) == len(set(ids)) and set(ids) <= REQUIRED_IDS,
                "unknown or duplicate requirement in " + package)
        require(paths and len(paths) == len(set(paths)) and all(
            type(path) is str and not Path(path).is_absolute() and ".." not in Path(path).parts for path in paths),
            "invalid package source path")
        require(set(records) <= EVIDENCE_RECORDS.keys(), "unknown package evidence record")
    return True


def file_record(name, *, required=True):
    path = ROOT / name
    require(not path.is_symlink() and path.resolve().is_relative_to(ROOT.resolve()), "redirected assessment input: " + name)
    if not path.exists():
        return {"path": name, "required": required, "availability": "NOT_YET_RECORDED", "sha256": None}
    require(path.is_file(), "assessment input is not a regular file: " + name)
    return {"path": name, "required": required, "availability": "PRESENT", "sha256": digest(path.read_bytes())}


def record_summary(key, body, source_context):
    """Map a compact scope summary; dedicated validators check complete bodies."""
    if key == "historical_identity_union":
        require(body["counts"] == {"frozen_identities": 8028, "cumulative_distinct_passes": 7989,
                                    "remaining_common_owner": 35, "remaining_other_owner": 4,
                                    "new_derived_tests_counted_as_original_passes": 0}, "historical union scope changed")
        require(body["full_dev59_suite_executed"] is False and body["full_original_suite_passed"] is False
                and body["independent_acceptances"] == 0 and body["release_authorized"] is False,
                "historical union promoted to current execution")
        return {"kind": "DATED_DISTINCT_IDENTITY_UNION", "counts": body["counts"], "current_candidate_execution": False}
    if key == "mathematics":
        require(body["schema"] == "FFBBP_DEV59_MATHEMATICAL_EDITION_V1" and body["native"] is True
                and body["native_exit_code"] == 0, "mathematical record is not an executed native receipt")
        for flag in ("independent_acceptance", "release_authorized", "python_implementation_proved", "strict_default_replaced"):
            require(body[flag] is False, "mathematical scope promoted: " + flag)
        return {"kind": "NATIVE_REVIEW_EDITION", "candidate_modules": body["candidate_modules"],
                "native_constants": body["native_constants"], "new_native_constants": body["new_native_constants"],
                "candidate_source_map_sha256": body["candidate_source_map_sha256"],
                "strict_native_constants": body["strict_native_constants"],
                "inherited_native_constants": body["inherited_native_constants"], "default_edition_adopted": False}
    if key == "numerical":
        require(body["schema"] == "FFBBP_DEV59_NUMERICAL_CAMPAIGN_V1", "wrong numerical receipt")
        require(body["producer_sha256"] == digest((ROOT / "runtime/source/ffbbp/dev59_certified_inference.py").read_bytes())
                and body["checker_sha256"] == digest((HERE / "dev59_numerical.py").read_bytes()), "stale numerical source binding")
        require(body["qualification"]["independent_external_review"] is False
                and body["qualification"]["release_authorized"] is False, "numerical scope promoted")
        return {"kind": "SOURCE_BOUND_SYNTHETIC_CERTIFICATES", "reported_summary": body["summary"]}
    if key == "correspondence":
        require(body["schema"] == "FFBBP_DEV59_SEMANTIC_CORRESPONDENCE_V1"
                and body["status"] == "PASS_EXACT_WITNESSES", "correspondence witnesses are incomplete")
        for path, expected in body["source_sha256"].items():
            require(type(path) is str and not Path(path).is_absolute() and ".." not in Path(path).parts,
                    "invalid correspondence source path")
            require(digest((ROOT / path).read_bytes()) == expected, "stale correspondence source: " + path)
        require(all(body[flag] is False for flag in ("formal_python_equivalence", "independent_acceptance",
                                                    "continuous_model_generalized", "release_authorized")),
                "correspondence scope promoted")
        return {"kind": "EXACT_EXECUTABLE_CORRESPONDENCE_WITNESSES", "counts": body["counts"],
                "candidate_source_map_sha256": body["candidate_source_map_sha256"],
                "formal_python_equivalence": False}
    if key == "benchmark":
        require(body["schema"] == "FFBBP_DEV59_BENCHMARK_V1" and body["all_planned_sections_executed"] is True,
                "benchmark is missing a planned section")
        expected_paths = {
            "runtime/source/ffbbp/dev59_budget.py", "runtime/source/ffbbp/dev59_certified_inference.py",
            "runtime/source/ffbbp/dev58_certified_inference.py", "runtime/source/ffbbp/dev54_finite_bounds.py",
            "runtime/source/ffbbp/advance_dynamic.py", "runtime/source/ffbbp_research_reference/advance_dynamic_oracle.py",
            "runtime/source/scripts/advance_dynamic_benchmark.py", "verification/diagnostics/dev59_benchmark.py"}
        require(set(body["source_sha256"]) == expected_paths, "benchmark source census differs")
        for path, expected in body["source_sha256"].items():
            require(digest((ROOT / path).read_bytes()) == expected, "stale benchmark input: " + path)
        require(body["limits"]["independent_study"] is False and body["limits"]["release_authorized"] is False,
                "benchmark scope promoted")
        return {"kind": "FROZEN_PROTOCOL_LOCAL_BENCHMARK", "protocol_sha256": body["protocol_sha256"],
                "sections": sorted(body["sections"]), "measurement_environment": body["measurement_environment"],
                "dynamic_status_counts": body["sections"]["dynamic"]["status_counts"],
                "polynomial_comparisons": body["sections"]["polynomial"]["outcomes"],
                "independently_administered_study": False}
    if key.startswith("portability"):
        require(body["schema"] == "FFBBP_DEV59_PORTABILITY_V1" and body["required_profiles_executed"] is True,
                "required portability profile was not executed")
        require(body["runner_sha256"] == digest((HERE / "dev59_portability.py").read_bytes()), "stale portability runner")
        require(body["independent_acceptance"] is False and body["release_authorized"] is False
                and body["exact_acceptance_replaced_by_tolerance"] is False, "portability scope promoted")
        return {"kind": "ACTUALLY_OBSERVED_PROFILE", "profiles": [p["result"]["environment"] for p in body["probes"]],
                "required_profiles": body["required_profiles"], "cold_install_status": body["cold_install"]["status"],
                "fresh_process_comparison": body["fresh_process_comparison"], "independent_administration": False}
    if key == "native":
        require(body["source_inventory_sha256"] == source_context["source_sha256"], "native record belongs to different current source")
        require(body["independent_acceptance"] is False and body["release_authorized"] is False
                and body["default_runtime_admission"] is False, "native scope promoted")
        return {"kind": "EXPLICIT_NATIVE_RESEARCH_PROFILE", "profile": body["selected_profile"],
                "python": body["python"], "exact_numerical_match": body["exact_numerical_match"],
                "source_sha256": body["source_inventory_sha256"], "default_runtime_admission": False}
    if key == "distribution":
        require(body["schema"] == "FFBBP_DEV54_DISTRIBUTION_CHECK_V1"
                and body["source_sha256"] == source_context["source_sha256"], "distribution source differs")
        require(all(body[flag] is True for flag in ("byte_reproducible_after_mtime_and_mode_changes",
                                                   "direct_and_sdist_wheels_identical", "sdist_round_trip_identical",
                                                   "wheel_record_verified")), "distribution observations incomplete")
        require(body["distribution_rights_approved"] is False and body["release_authorized"] is False,
                "distribution scope promoted")
        return {"kind": "REPRODUCIBLE_CURRENT_SOURCE_PACKAGE", "source_files": body["source_files"],
                "source_sha256": body["source_sha256"], "wheel_sha256": body["wheel_sha256"],
                "sdist_sha256": body["sdist_sha256"], "wheel_members": body["wheel_members"],
                "rights_granted": False}
    if key == "current_campaigns":
        require(body["schema"] == "FFBBP_DEV59_CAMPAIGNS_EXPORT_V1"
                and all(body.get(field) == value for field, value in source_context.items()),
                "current campaign source differs")
        require(body["archive_sha256"] == digest((ROOT / EVIDENCE_RECORDS["current_campaigns_archive"]).read_bytes())
                and body["exporter_sha256"] == digest((HERE / "dev59_campaigns.py").read_bytes()),
                "stale current campaign export")
        result = body["reconciliation"]
        require(result["independent_acceptance"] is False and result["release_authorized"] is False
                and result["historical_passes_promoted_to_current"] == 0
                and result["new_tests_counted_as_original_passes"] == 0,
                "current campaigns claim acceptance or historical pass promotion")
        return {"kind": "CURRENT_SOURCE_CAMPAIGN_EXPORT", "schema": body["schema"],
                "source_sha256": body["source_sha256"],
                "reported_summary": {key: value for key, value in result.items() if key != "remaining_identity_sha256"},
                "guest_host_contexts": "CONSULT_SOURCE_BOUND_CAMPAIGN_RECORD_AND_EXACT_PR_CHECKS",
                "historical_union_reused_as_current_passes": False}
    return {"kind": "BOUND_SUPPORTING_RECORD", "schema": body.get("schema"), "status": body.get("status"),
            "dedicated_checker_remains_required": True}


def assessment(*, allow_incomplete=False):
    validate_package_map()
    historical = {}
    for name, expected in INPUT_PINS.items():
        entry = file_record(name)
        require(entry["sha256"] == expected, "dated assessment input changed: " + name)
        historical[name] = entry
    programme = validate_programme((ROOT / "runtime/records/programme.json").read_bytes())
    prior = json.loads((ROOT / "verification/register/DEV54_PROGRAMME_ASSESSMENT.json").read_bytes())
    require(len(prior["tasks"]) == 74 and {t["id"] for t in prior["tasks"]} == REQUIRED_IDS
            and prior["summary"]["independent_acceptances"] == 0, "dated assessment scope changed")
    live, availability = programme_paths.reconcile(programme)
    require(live == programme_paths.TABLE.read_bytes(), "current programme path table changed")
    path_rows = {r["runtime_path"]: r for r in csv.DictReader(io.StringIO(live.decode()))}
    context = dev59_source.check_current()
    inputs = {path: file_record(path) for package in PACKAGES for path in package[4]}
    records = {}
    for key, name in sorted((EVIDENCE_RECORDS | OPTIONAL_RECORDS).items()):
        entry = file_record(name, required=key in EVIDENCE_RECORDS)
        if entry["availability"] == "PRESENT" and name.endswith(".json"):
            entry["recorded_scope"] = record_summary(key, json.loads((ROOT/name).read_bytes()), context)
        records[key] = entry
    missing = sorted({entry["path"] for entry in [*inputs.values(), *records.values()]
                      if entry["required"] and entry["availability"] != "PRESENT"})
    require(allow_incomplete or not missing, "DEV59 assessment lacks required inputs: " + ", ".join(missing))
    packages = []
    for key, title, ids, scope, paths, required_records in PACKAGES:
        material = [inputs[path] for path in paths] + [records[name] for name in required_records]
        unavailable = sorted(entry["path"] for entry in material if entry["availability"] != "PRESENT")
        packages.append({"id": key, "title": title, "requirements": list(ids), "scope": scope,
                         "source_paths": list(paths), "evidence_records": list(required_records),
                         "input_sha256": {e["path"]: e["sha256"] for e in material if e["sha256"] is not None},
                         "unrecorded_inputs": unavailable,
                         "evidence_inventory_status": "INCOMPLETE_EVIDENCE" if unavailable else "SOURCE_BOUND_INPUTS_PRESENT",
                         "independent_acceptance": False})
    previous = {t["id"]: t for t in prior["tasks"]}
    tasks = []
    for task in programme["tasks"]:
        related = [p for p in packages if task["id"] in p["requirements"]]
        tasks.append({"id": task["id"], "title": task["title"], "historical_task_sha256": digest(canonical(task)),
                      "original_exit": task["original_exit"], "original_dependencies": task["original_dependencies"],
                      "additional_dependencies": task["additional_dependencies"], "original_gates": task["gates"],
                      "original_math_obligations": task["math"], "owner": task["owner"],
                      "historical_scope_and_gap": task["current_scope_and_gap"],
                      "dated_dev54_changes": previous[task["id"]]["current_changes"],
                      "dev59_work_packages": [p["id"] for p in related],
                      "dev59_evidence_records": sorted({r for p in related for r in p["evidence_records"]}),
                      "remaining": RESIDUALS.get(task["id"], previous[task["id"]]["remaining"]),
                      "historical_reference_availability": {path: path_rows[path]["status"] for path in task["evidence_paths"]},
                      "status": "OPEN_UNQUALIFIED", "independent_acceptance": False})
    return {"schema": "FFBBP_DEV59_PROGRAMME_ASSESSMENT_V1", "date": "2026-12-14",
            "baseline_commit": dev59_source.BASE_COMMIT, "baseline_tree": dev59_source.BASE_TREE,
            "source_context": context, "builder_sha256": digest(Path(__file__).read_bytes()),
            "historical_inputs": historical, "historical_programme_as_of": programme["as_of"],
            "current_reference_table_sha256": digest(live), "historical_reference_summary": availability,
            "meaning": "Source-bound engineering mapping. Dedicated receipt validators retain execution authority. No independent programme acceptance, merge decision or release authority is granted.",
            "evidence_inventory_status": "INCOMPLETE_EVIDENCE" if missing else "SOURCE_BOUND_INPUTS_PRESENT",
            "missing_required_inputs": missing, "evidence_records": records, "packages": packages, "tasks": tasks,
            "summary": {"requirements": len(tasks), "requirements_with_dev59_mapping": sum(bool(t["dev59_work_packages"]) for t in tasks),
                        "work_packages": len(packages), "packages_with_all_inputs": sum(not p["unrecorded_inputs"] for p in packages),
                        "open_qualification_requirements": 74, "independent_acceptances": 0},
            "exact_pr_ci_decision": "CONSULT_CURRENT_HEAD_CHECKS; NOT_ISSUED_BY_THIS_ASSESSMENT",
            "independent_acceptance": False, "default_edition_adopted": False,
            "default_runtime_admission_changed": False, "release_authorized": False}


def markdown(report):
    summary = report["summary"]
    lines = ["# DEV59 programme assessment", "",
             f"**All {summary['requirements']} original requirements are accounted for. {summary['requirements_with_dev59_mapping']} have a DEV59 engineering mapping. All 74 remain OPEN_UNQUALIFIED; independent acceptances remain zero.**", "",
             "This assessment binds the current source, evidence inventory and remaining work. It preserves the immutable original exits, dependencies and mathematical obligations. A source-bound input or successful local test is not an independent programme acceptance.", "",
             f"Evidence inventory: **{report['evidence_inventory_status']}**. Work packages with every named input present: **{summary['packages_with_all_inputs']}/14**.", "",
             "The [machine-readable assessment](register/DEV59_PROGRAMME_ASSESSMENT.json) contains every input hash. The [DEV54 assessment](register/DEV54_PROGRAMME_ASSESSMENT.json) remains a dated prior record. The existing [programme path table](register/PROGRAMME_PUBLIC_PATHS_DEV57.csv) is unchanged.", "",
             "## Current source and evidence scope", "",
             f"Runtime source map: `{report['source_context']['source_sha256']}`. Existing runtime paths are unchanged; the two opt-in DEV59 modules have separate source identities.", "",
             "The historical 7,989/8,028 observed-pass union is cumulative, dated evidence. It retains 35 common-owner and four other-owner discrepancies. Current DEV59 source, restored, native, guest and host observations have their own records; a historical pass is never counted as a fresh candidate execution.", "",
             "Mathematical edition adoption, independent scientific qualification, rights and final release are separate decisions. The exact PR head's checks remain authoritative for CI readiness. This mapping never infers CI completion from a committed receipt.", "",
             "## Fourteen work packages", "", "| Package | Requirements | Evidence inventory | Scope |", "| --- | --- | --- | --- |"]
    for package in report["packages"]:
        lines.append("| "+" | ".join((package["id"]+" — "+package["title"], ", ".join(package["requirements"]),
                                         package["evidence_inventory_status"], package["scope"]))+" |")
    if report["missing_required_inputs"]:
        lines += ["", "### Inputs still awaiting recording", ""]
        lines += ["- `"+path+"`" for path in report["missing_required_inputs"]]
        lines += ["", "This development rendering cannot pass the default programme check until those inputs are present and validated."]
    lines += ["", "## All 74 remaining qualification criteria", "",
              "For an unmapped requirement, the dated remaining criterion is retained. It does not imply that an existing implementation disappeared. Each original exit remains verbatim in the JSON record, alongside unchanged dependencies and gates.", "",
              "| Requirement | Title | DEV59 packages | Remaining work |", "| --- | --- | --- | --- |"]
    for task in report["tasks"]:
        values = (task["id"], task["title"], ", ".join(task["dev59_work_packages"]) or "No new mapping", task["remaining"])
        lines.append("| "+" | ".join(value.replace("|", "\\|").replace("\n", " ") for value in values)+" |")
    lines += ["", "## Reproduction and publication handoff", "",
              "Run `python -I -B verification/diagnostics/dev59_programme.py` from a full clone. It checks the immutable programme and dated prior, preserves the current public path table, binds every declared DEV59 input and requires exact agreement with both committed outputs.", "",
              "`--write` renews the assessment after an intentional reviewed input change. During development only, `--write --allow-incomplete` produces an explicitly incomplete inventory; the default check refuses that state. Neither mode edits the historical programme, grants acceptance or authorizes release.", "",
              "[DEV60_PUBLICATION_INPUTS.md](DEV60_PUBLICATION_INPUTS.md) identifies receipt fields, tables, figures, reproduction commands and remaining manuscript gates. The final [DEV59 verification record](DEV59_VERIFICATION.md) records actual integrated executions and any pending CI contexts.", ""]
    return "\n".join(lines).encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--allow-incomplete", action="store_true", help="development rendering only; requires --write")
    args = parser.parse_args(argv)
    require(not args.allow_incomplete or args.write, "incomplete mode is only permitted for explicit development writes")
    result = assessment(allow_incomplete=args.allow_incomplete)
    for path, raw in ((RECORD, canonical(result)), (DOCUMENT, markdown(result))):
        if args.write:
            path.write_bytes(raw)
        else:
            require(path.read_bytes() == raw, "current assessment is stale: "+str(path.relative_to(ROOT)))
    print(json.dumps({"evidence_inventory_status": result["evidence_inventory_status"], **result["summary"],
                      "release_authorized": False}, sort_keys=True))


if __name__ == "__main__":
    main()
