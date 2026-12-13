"""Build and measure a separate native compatibility profile from verified inputs.

The historical locks and vendor archives remain immutable. Derived locks exist
only in an external source copy and carry explicit lineage. Raw assets and logs
stay private. This profile is not the default runtime admission or host approval.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
from importlib import metadata
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_regression as sweep
import dev56_native as historical
import dev57_source
from dev55_recovery import require

PROFILE = "FFBBP_DEV57_NATIVE_COMPAT_V1"
THOP_MEMBER = "thop/profile.py"
PLATFORM_MEMBER = "rfdetr/platform/__init__.py"
THOP_OLD = "from distutils.version import LooseVersion"
THOP_NEW = "from packaging.version import Version as LooseVersion"
PLATFORM_OLD = '''if not _IS_RFDETR_PLUS_AVAILABLE:
    warnings.warn(
        _INSTALL_MSG.format(name="platform model downloads"),
        ImportWarning,
        stacklevel=2,
    )
'''
PLATFORM_NEW = '''# FFBBP DEV57 offline-core profile: absence of the optional platform
# extension is diagnosed when its API is requested. The original access-time
# ImportError in platform.models and empty platform download registry remain.
'''
SAVED = HERE.parent / "evidence/DEV57_NATIVE.json"
EXPECTED_DERIVATION = {
    "locks": {
        "R02_DETECTOR_LOCK.json": {"after": "138ce73af2129a3590396dbbb1e408661f0bcc5b297b2b3ff9eff9ec9ec870a4",
                                   "before": "602956644eebe63758cc4713734760849aee0a13593a1e17a170773401ee2b6e"},
        "U08C_BYTETRACK_NATIVE_LOCK.json": {"after": "1e6a1a9e5c80f210c1215b72392a3fd171ab23bad3113ab65321905761be6dc9",
                                          "before": "06e94a6365680adfce5da0426a2b4d0d52ed9ca7580800e8b79b9ee9e8f0db58"}},
    "tracker_archive_sha256": "86fa4b0bde91939a5d024c90eccd77fdd73fad9b713c9e50d11591052e406b6f",
    "vendor_changes": {
        "rfdetr/platform/__init__.py": {"after": "b5537b089b6b608a2ec1777de0c638ef64d17b5ff946c15f5f736cea9ca4a1af",
                                        "before": "a973958cef01a8c495eff9b9f7cfd01d9f8076bbaf891fb37c3fad7292239efe"},
        "thop/thop/profile.py": {"after": "73ff4d25e205913b7101d8328812e288b60bc86dd8f537408eb180731d2a9d22",
                                 "before": "5b214200e0fea0d1d000fc5b42b7ce4c79c92aa3656a88503f91b8903f9c34c2"}},
}

PROBE = r'''
import hashlib, json, os
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
kind, output = sys.argv[2], Path(sys.argv[3])
def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
if kind == "tracker":
    from ffbbp.u08c_bytetrack import run_bytetrack, ByteTrackConfig
    from ffbbp.u08_mot_native import SequenceInfo
    cases = []
    for length in (1, 3, 5):
        for tracks in (0, 1, 2):
            frames = []
            for frame in range(length):
                frames.append([dict(source_row=frame * max(1, tracks) + i + 1,
                                    tlwh=[float(10 + 60 * i + frame), 10., 20., 40.],
                                    score=.9 if frame != 2 else .35) for i in range(tracks)])
            result = run_bytetrack(frames, SequenceInfo("dev57_synthetic", length, 640, 480, 30.),
                                  ByteTrackConfig(), allow_native_research=True)
            cases.append(dict(length=length, tracks=tracks, rows=len(result["output_rows"]),
                              output_sha256=digest(result["output_rows"]),
                              trace_sha256=digest(result["frame_trace"])))
    report = {"kind": kind, "cases": cases}
elif kind == "detector":
    from PIL import Image
    from ffbbp.r02_detector_core import DetectorCore, ImageRequest
    core = DetectorCore(os.environ["R02_NATIVE_ROOT"], os.environ["R02_CHECKPOINT"])
    cases = []
    for name in ("chelsea.png", "coffee.png", "astronaut.png", "camera.png"):
        path = Path(os.environ["R02_IMAGE_ROOT"]) / name
        with Image.open(path) as im: width, height = im.size
        result = core.predict(path, ImageRequest(name, hashlib.sha256(path.read_bytes()).hexdigest(), width, height))
        cases.append(dict(name=name, detections=len(result["detections"]),
                          detections_sha256=digest(result["detections"]),
                          **{k: result[k] for k in ("preprocessed_sha256", "raw_logits_sha256", "raw_boxes_sha256")}))
    report = {"kind": kind, "loaded_state_sha256": core.state_identity(), "cases": cases}
elif kind == "refusals":
    from ffbbp.common import Refusal as TrackerRefusal
    from ffbbp.u08c_bytetrack import check_native_tree
    from ffbbp.r02_detector_core import validate_runtime, Refusal as DetectorRefusal, _bootstrap_core
    from scripts.u08c_stage_dependencies import stage
    original = Path(sys.argv[4])
    track_lock = original / "release/U08C_BYTETRACK_NATIVE_LOCK.json"
    tracker = json.loads(track_lock.read_bytes())
    detector = json.loads((original / "release/R02_DETECTOR_LOCK.json").read_bytes())
    outcomes = {}
    try: check_native_tree(os.environ["U08C_THOP_ROOT"], tracker["root_manifests"]["thop"])
    except TrackerRefusal as exc:
        assert str(exc) == "U08C_DEPENDENCY_IDENTITY"
        outcomes["historical_tracker_lock"] = str(exc)
    else: raise AssertionError("historical tracker lock admitted compatibility files")
    try: validate_runtime(os.environ["R02_NATIVE_ROOT"], detector)
    except DetectorRefusal as exc:
        assert str(exc) == "RUNTIME_MEMBERSHIP_OR_BYTES"
        outcomes["historical_detector_lock"] = str(exc)
    else: raise AssertionError("historical detector lock admitted compatibility files")
    try: stage(os.environ["U08C_RUNTIME_ARCHIVE"], output.parent / "refused-stage", track_lock)
    except ValueError as exc:
        assert str(exc) == "native runtime archive identity mismatch"
        outcomes["historical_tracker_archive"] = str(exc)
    else: raise AssertionError("historical archive lock admitted compatibility archive")
    _bootstrap_core(Path(os.environ["R02_NATIVE_ROOT"]))
    import rfdetr.platform as platform_module
    import rfdetr.platform.models as models
    from rfdetr.platform.downloads import PLATFORM_MODELS
    assert platform_module._IS_RFDETR_PLUS_AVAILABLE is False and PLATFORM_MODELS == {}
    assert len(platform_module._PLUS_EXPORTS) == 5
    for name in sorted(platform_module._PLUS_EXPORTS):
        try: getattr(models, name)
        except ImportError as exc:
            assert str(exc) == platform_module._INSTALL_MSG.format(name="platform model downloads")
        else: raise AssertionError("unavailable optional platform model was exposed")
    from packaging.version import Version
    import torch
    assert torch.__version__ == "2.10.0+cpu"
    assert Version(torch.__version__) >= Version("1.0.0") and Version(torch.__version__) >= Version("1.1.0")
    report = {"kind": kind, "refusals": outcomes, "optional_platform_exports_refused": 5,
              "optional_platform_registry_empty": True, "actual_torch_version_branches": [True, True]}
else: raise ValueError("unsupported probe")
output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def patched_text(data, before, after):
    text = data.decode("utf-8")
    require(text.count(before) == 1, "unrecognized compatibility patch input")
    return text.replace(before, after, 1).encode("utf-8")


def patch_vendor(path, expected, before, after):
    data = path.read_bytes()
    require(sha(data) == expected, "vendor input differs from historical lock")
    changed = patched_text(data, before, after)
    path.write_bytes(changed)
    return {"before": expected, "after": sha(changed)}


def derived_zip(archive, output, member, expected, changed):
    """Repack the same member sequence deterministically, changing one member."""
    with ZipFile(archive) as source, ZipFile(output, "x", ZIP_DEFLATED, compresslevel=9) as target:
        records = source.infolist()
        require(len({i.filename for i in records}) == len(records), "duplicate original archive member")
        require(sum(i.filename == member for i in records) == 1, "missing patch member")
        for item in records:
            data = source.read(item)
            if item.filename == member:
                require(sha(data) == expected, "wrong original archive patch member")
                data = changed
            copied = ZipInfo(item.filename, date_time=(1980, 1, 1, 0, 0, 0))
            copied.compress_type = ZIP_DEFLATED
            copied.external_attr = item.external_attr
            copied.create_system = item.create_system
            target.writestr(copied, data)


def derive(source, fixtures):
    """Only a new copied owner may use the two changed vendor source files."""
    tracker_lock_path = source / "release/U08C_BYTETRACK_NATIVE_LOCK.json"
    detector_lock_path = source / "release/R02_DETECTOR_LOCK.json"
    original_tracker = tracker_lock_path.read_bytes()
    original_detector = detector_lock_path.read_bytes()
    tracker = json.loads(original_tracker)
    detector = json.loads(original_detector)
    thop = Path(fixtures[1]["U08C_THOP_ROOT"]) / THOP_MEMBER
    platform_path = Path(fixtures[3]["R02_NATIVE_ROOT"]) / PLATFORM_MEMBER
    changes = {
        "thop/" + THOP_MEMBER: patch_vendor(thop, tracker["root_manifests"]["thop"][THOP_MEMBER], THOP_OLD, THOP_NEW),
        PLATFORM_MEMBER: patch_vendor(platform_path, detector["runtime_members"][PLATFORM_MEMBER], PLATFORM_OLD, PLATFORM_NEW),
    }
    tracker["root_manifests"]["thop"][THOP_MEMBER] = changes["thop/" + THOP_MEMBER]["after"]
    detector["runtime_members"][PLATFORM_MEMBER] = changes[PLATFORM_MEMBER]["after"]
    old_archive = Path(fixtures[1]["U08C_RUNTIME_ARCHIVE"])
    new_archive = old_archive.with_name("tracker-dev57.zip")
    derived_zip(old_archive, new_archive, "thop/" + THOP_MEMBER,
                changes["thop/" + THOP_MEMBER]["before"], thop.read_bytes())
    tracker["runtime_archive_sha256"] = sha(new_archive.read_bytes())
    for env in fixtures:
        if "U08C_RUNTIME_ARCHIVE" in env:
            env["U08C_RUNTIME_ARCHIVE"] = str(new_archive)
    for data, original, path in ((tracker, original_tracker, tracker_lock_path),
                                  (detector, original_detector, detector_lock_path)):
        data["dev57_compatibility_profile"] = PROFILE
        data["historical_lock_sha256"] = sha(original)
        data["default_runtime_admission"] = False
        path.write_bytes(sweep.canonical(data))
    return dict(vendor_changes=changes, tracker_archive_sha256=tracker["runtime_archive_sha256"],
                locks={p.name: {"before": sha(old), "after": sha(p.read_bytes())}
                       for p, old in ((tracker_lock_path, original_tracker), (detector_lock_path, original_detector))})


def execute(name, env, source, source_map, out, strict):
    old_allowlist = sweep.FIXTURE_ENVIRONMENT
    old_execution = sweep.EXECUTION_ENVIRONMENT
    old_values = {key: os.environ.get(key) for key in env}
    sweep.FIXTURE_ENVIRONMENT = old_allowlist | frozenset(env)
    sweep.EXECUTION_ENVIRONMENT = dev57_source.ENVIRONMENT_NAMES | {
        "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"}
    os.environ.update(env)
    try:
        run = sweep.run_module(name, source, source_map, out, 360, strict)
    finally:
        sweep.FIXTURE_ENVIRONMENT = old_allowlist
        sweep.EXECUTION_ENVIRONMENT = old_execution
        for key, value in old_values.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    require(run["receipt_valid"], "invalid or incomplete native module receipt")
    outcomes = {sha(key.encode()): value["outcome"] for key, value in run["outcomes"].items()}
    print(out.name, name, dict(Counter(outcomes.values())), flush=True)
    return dict(outcomes=outcomes, returncode=run["returncode"], files=run["files"],
                details={sha(key.encode()): value["detail"] for key, value in run["outcomes"].items()
                         if value["outcome"] != "passed"})


def probe(kind, source, fixtures, folder, strict):
    effective = dev57_source.sanitized_environment()
    for key in ("OPENBLAS_CORETYPE", "NPY_DISABLE_CPU_FEATURES", "MKL_CBWR"):
        effective.pop(key, None)
    effective.update(fixtures)
    destination = folder / (kind + ".json")
    argv = [sys.executable, "-I", "-B"] + (["-W", "error"] if strict else [])
    argv += ["-c", PROBE, str(source), kind, str(destination), str(sweep.SOURCE)]
    process = subprocess.run(argv, env=effective, capture_output=True, timeout=360)
    (folder / (kind + ".stdout")).write_bytes(process.stdout)
    (folder / (kind + ".stderr")).write_bytes(process.stderr)
    require(process.returncode == 0, "native " + kind + " probe failed; inspect private stderr")
    value = json.loads(destination.read_bytes())
    return value, {suffix: sha((folder / (kind + suffix)).read_bytes())
                   for suffix in (".json", ".stdout", ".stderr")}


def host_inventory():
    """Read prerequisites only; never change user identities or host settings."""
    root = Path("/sys/fs/cgroup")
    ledger_path = HERE.parent / "evidence/DEV54_SWEEP_IDENTITIES.csv"
    require(sha(ledger_path.read_bytes()) == historical.LEDGER, "changed historical identity ledger")
    ledger = list(csv.DictReader(io.StringIO(ledger_path.read_text())))
    replay_raw = (HERE.parent / "evidence/DEV56_REPLAY.json").read_bytes()
    require(sha(replay_raw) == "54253b0b743333cef5b25bcbfa96672fbc5a35e7000b815f0676c4f74efb1974",
            "changed historical replay")
    skipped = {key for key, value in json.loads(replay_raw)["legacy"]["outcomes"].items() if value == "skipped"}
    pending = {row["frozen_identity_sha256"]: row["historical_identity"] for row in ledger
               if row["reason_key"] == "HOST_QUALIFICATION" or row["frozen_identity_sha256"] in skipped}
    require(len(pending) == 11 and len(skipped) == 1, "unexpected host obligation set")
    return {"platform": sys.platform, "machine": platform.machine(),
            "privileged_linux_test_environment": sys.platform == "linux" and os.geteuid() == 0,
            "cgroup_v2_mounted": (root / "cgroup.controllers").is_file(),
            "cgroup_root_writeable": root.is_dir() and os.access(root, os.W_OK),
            "host_qualified": False, "kernel_tests_executed": False, "pending_identities": pending,
            "reason": "Read-only prerequisite inventory; requires a separately delegated Linux qualification host."}


def validate(report):
    current = dev57_source.check_current()
    require(report["schema"] == PROFILE and report["host_qualified"] is False
            and report["independent_acceptance"] is False
            and report["release_authorized"] is False and report["default_runtime_admission"] is False,
            "unexpected native profile authority")
    require(report["source_inventory_sha256"] == current["source_sha256"]
            and report["runner_sha256"] == sha(Path(__file__).read_bytes())
            and report["sweep_sha256"] == sweep.RUNNER_SHA256,
            "native profile source or runner mismatch")
    old_raw = (HERE.parent / "evidence/dev56_profiles/native/report.json").read_bytes()
    require(sha(old_raw) == "7861ef9ff5a1b028dfb74fa38604367da8dea4c7086898ddca3142bbada4c64d",
            "changed historical native receipt")
    old = json.loads(old_raw)
    require(report["packages"] == old["packages"] and report["python"] == "3.13.5",
            "unqualified native package profile")
    ledger_path = HERE.parent / "evidence/DEV54_SWEEP_IDENTITIES.csv"
    require(sha(ledger_path.read_bytes()) == historical.LEDGER, "changed historical identity ledger")
    ledger = list(csv.DictReader(io.StringIO(ledger_path.read_text())))
    for name in ("historical_dependencies", "compatibility_warnings_error"):
        historical.selected(ledger, report["campaigns"][name])
        require(all(value == "passed" for module in report["campaigns"][name].values()
                    for value in module["outcomes"].values()), "native compatibility qualification incomplete")
        for module_name, module in report["campaigns"][name].items():
            require(type(module["returncode"]) is int and module["returncode"] == 0
                    and module["details"] == {}, "unsuccessful native module process")
            tag = module_name.removesuffix(".py").replace("/", ".")
            require(set(module["files"]) == {tag + suffix for suffix in (".xml", ".log", ".collection.json")}
                    and all(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value)
                            for value in module["files"].values()), "invalid native artifact bindings")
    require(set(report["campaigns"]) == {"historical_dependencies", "compatibility_warnings_error"},
            "unexpected native campaign set")
    require(report["derivation"] == EXPECTED_DERIVATION, "changed compatibility derivation")
    require(report["source_delta"] == ["release/R02_DETECTOR_LOCK.json", "release/U08C_BYTETRACK_NATIVE_LOCK.json"],
            "unexpected derived source changes")
    derived_map = dev57_source.current_inventory()
    for path in report["source_delta"]:
        derived_map[path] = EXPECTED_DERIVATION["locks"][Path(path).name]["after"]
    require(report["derived_source_inventory_sha256"] == sha(sweep.canonical(derived_map)),
            "wrong derived source identity")
    require(report["exact_numerical_match"] is True, "missing numerical equivalence")
    for kind, count in (("tracker", 9), ("detector", 4)):
        measured = report["numerical_comparison"][kind]
        require(measured["kind"] == kind and len(measured["cases"]) == count, "incomplete numerical probe")
        encoded = sweep.canonical(measured)
        for campaign in report["campaigns"]:
            require(report["probe_artifacts"][campaign][kind][".json"] == sha(encoded),
                    "numerical transcript mismatch")
    controls = report["compatibility_controls"]
    require(controls == {"kind": "refusals", "refusals": {
        "historical_tracker_lock": "U08C_DEPENDENCY_IDENTITY",
        "historical_detector_lock": "RUNTIME_MEMBERSHIP_OR_BYTES",
        "historical_tracker_archive": "native runtime archive identity mismatch"},
        "optional_platform_exports_refused": 5, "optional_platform_registry_empty": True,
        "actual_torch_version_branches": [True, True]}, "incomplete compatibility controls")
    require(report["probe_artifacts"]["compatibility_warnings_error"]["refusals"][".json"] == sha(sweep.canonical(controls)),
            "compatibility-control transcript mismatch")
    require(report["host_prerequisites"]["pending_identities"] == host_inventory()["pending_identities"]
            and report["host_prerequisites"]["kernel_tests_executed"] is False
            and report["host_prerequisites"]["host_qualified"] is False, "unverified host promotion")
    return {name: dict(Counter(v for m in report["campaigns"][name].values() for v in m["outcomes"].values()))
            for name in report["campaigns"]}


def replay(args):
    require(platform.python_version() == "3.13.5" and sys.platform == "linux" and platform.machine() == "x86_64",
            "requires CPython 3.13.5 Linux x86_64")
    require(metadata.version("packaging") == "26.4", "unqualified packaging version")
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(sweep.ROOT), "new external private output required")
    out.mkdir(parents=True, mode=0o700)
    source = out / "source"
    dev57_source.check_current()
    current_map = dev57_source.current_inventory()
    shutil.copytree(sweep.SOURCE, source, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    require(sweep.inventory(source) == current_map, "source changed while copying")
    for key in sweep.FIXTURE_ENVIRONMENT | {"NPY_DISABLE_CPU_FEATURES", "OPENBLAS_CORETYPE", "MKL_CBWR"}:
        os.environ.pop(key, None)
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    originals = out / "original-fixtures"
    originals.mkdir()
    fixtures = historical.stage(originals, args)
    original_files = sweep.inventory(originals)
    campaigns = {}
    (out / "historical_dependencies").mkdir()
    campaigns["historical_dependencies"] = {
        name: execute(name, env, source, current_map, out / "historical_dependencies", False)
        for name, env in zip(historical.MODULES, fixtures, strict=True)}
    baseline_numerics = {}
    probe_files = {"historical_dependencies": {}, "compatibility_warnings_error": {}}
    for kind, env in (("tracker", fixtures[1]), ("detector", fixtures[3])):
        value, files = probe(kind, source, env, out / "historical_dependencies", False)
        baseline_numerics[kind] = value
        probe_files["historical_dependencies"][kind] = files
    require(sweep.inventory(source) == current_map and sweep.inventory(originals) == original_files,
            "historical dependency campaign changed inputs")
    derived = out / "derived-fixtures"
    shutil.copytree(originals, derived)
    changed_fixtures = [{key: value.replace(str(originals), str(derived), 1)
                         if value.startswith(str(originals) + "/") else value for key, value in env.items()}
                        for env in fixtures]
    derivation = derive(source, changed_fixtures)
    derived_map = sweep.inventory(source)
    source_delta = sorted(k for k in derived_map if derived_map[k] != current_map[k])
    derived_files = sweep.inventory(derived)
    (out / "compatibility_warnings_error").mkdir()
    campaigns["compatibility_warnings_error"] = {
        name: execute(name, env, source, derived_map, out / "compatibility_warnings_error", True)
        for name, env in zip(historical.MODULES, changed_fixtures, strict=True)}
    candidate_numerics = {}
    for kind, env in (("tracker", changed_fixtures[1]), ("detector", changed_fixtures[3])):
        value, files = probe(kind, source, env, out / "compatibility_warnings_error", True)
        candidate_numerics[kind] = value
        probe_files["compatibility_warnings_error"][kind] = files
    require(baseline_numerics == candidate_numerics, "native numerical outputs changed")
    refusals, files = probe("refusals", source, changed_fixtures[1] | changed_fixtures[3],
                           out / "compatibility_warnings_error", True)
    probe_files["compatibility_warnings_error"]["refusals"] = files
    require(sweep.inventory(source) == derived_map and sweep.inventory(derived) == derived_files
            and sweep.inventory(originals) == original_files and sweep.inventory(sweep.SOURCE) == current_map,
            "native campaign changed source or fixture inputs")
    report = dict(schema=PROFILE, source_inventory_sha256=sha(sweep.canonical(current_map)),
                  derived_source_inventory_sha256=sha(sweep.canonical(derived_map)), source_delta=source_delta,
                  runner_sha256=sha(Path(__file__).read_bytes()), sweep_sha256=sweep.RUNNER_SHA256,
                  python=platform.python_version(), packages={d.name: d.version for d in metadata.distributions()},
                  fixture_inventory_sha256=sha(sweep.canonical(original_files)),
                  derived_fixture_inventory_sha256=sha(sweep.canonical(derived_files)),
                  derivation=derivation, campaigns=campaigns, host_prerequisites=host_inventory(),
                  numerical_comparison=baseline_numerics, exact_numerical_match=True,
                  compatibility_controls=refusals, probe_artifacts=probe_files,
                  host_qualified=False, independent_acceptance=False, release_authorized=False,
                  default_runtime_admission=False)
    validate(report)
    (out / "source-map.json").write_bytes(sweep.canonical(current_map))
    (out / "derived-source-map.json").write_bytes(sweep.canonical(derived_map))
    (out / "report.json").write_bytes(sweep.canonical(report))
    return int(any(v != "passed" for c in campaigns.values() for m in c.values() for v in m["outcomes"].values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    for key in ("u08b", "r01", "r02", "out"):
        parser.add_argument("--" + key, type=Path)
    args = parser.parse_args()
    if args.check:
        print(json.dumps(validate(json.loads(SAVED.read_bytes())), sort_keys=True))
        return 0
    require(all(getattr(args, key) is not None for key in ("u08b", "r01", "r02", "out")), "all input paths required")
    return replay(args)


if __name__ == "__main__":
    raise SystemExit(main())
