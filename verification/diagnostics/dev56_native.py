"""Reproduce the private CP313 native runs. Keep raw test artifacts private."""
from __future__ import annotations

import argparse
from collections import Counter
from importlib import metadata
import io
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dev55_recovery import safe_path, file_digest, require
from dev56_profiles import inputs, sweep, MANIFEST, LEDGER

PROTOCOL = "eeeae9793da38b62e934409dbc2c3122344575eee71587b552fa4e30130b6810"
MODULES = ("tests/test_u08b_native_graph.py", "tests/test_u08c_bytetrack.py",
           "tests/test_r01_mot_intake_bridge.py", "tests/test_r02_detector_core.py",
           "tests/test_r03_scene_pipeline.py")


def read(archive, name, expected):
    require(archive.namelist().count(name) == 1 and archive.getinfo(name).file_size < 150_000_000,
            "unexpected archive member")
    data = archive.read(name)
    require(sweep.sha(data) == expected, "unrecognized member")
    return data


def stage(base, args):
    sys.path.insert(0, str(sweep.SOURCE))
    from scripts.u08c_stage_dependencies import stage as tracker_stage
    from ffbbp.r02_detector_core import load_lock, validate_checkpoint, validate_runtime
    from ffbbp.u08b_native_graph import LOCK, checked_tree
    from ffbbp.u08c_bytetrack import LOCK_PATH

    graph = json.loads(LOCK.read_bytes())
    with ZipFile(args.u08b) as z:
        pyg = read(z, "DEPENDENCIES/pytorch_geometric-master.zip", graph["pyg_archive_sha256"])
        origin = graph["xxhash_origin"]
        wheels = read(z, "DEPENDENCIES/xxhash_master_20e59a86459e_manylinux_wheels.zip",
                      origin["artifact_sha256"])
    with ZipFile(io.BytesIO(wheels)) as z:
        xxhash = read(z, origin["wheel"], origin["wheel_sha256"])
    for package, data, prefix in (("torch_geometric", pyg, "pytorch_geometric-master/"),
                                  ("xxhash", xxhash, "")):
        mapping = graph["packages"][package]
        with ZipFile(io.BytesIO(data)) as z:
            for name, expected in mapping.items():
                path = base / "graph" / safe_path(name)
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(read(z, prefix + name, expected))
        checked_tree(base / "graph", mapping)
    graph_env = dict(U08B_PYG_ROOT=str(base / "graph"), U08B_XXHASH_ROOT=str(base / "graph"))

    tracker = json.loads(LOCK_PATH.read_bytes())
    archive = base / "tracker.zip"
    with ZipFile(args.r01) as z:
        archive.write_bytes(read(z, "DEPENDENCIES/U08C_NATIVE_RUNTIME.zip", tracker["runtime_archive_sha256"]))
    track_env = tracker_stage(archive, base / "tracker")["environment"]
    track_env["U08C_RUNTIME_ARCHIVE"] = str(archive)

    detector = load_lock()
    images = base / "images"
    images.mkdir()
    with ZipFile(args.r02) as z:
        vendor = read(z, "DEPENDENCIES/rfdetr_32f70faa_dist.zip", detector["vendor_artifact_sha256"])
        checkpoint = read(z, "DEPENDENCIES/rfdetr_upstream_checkpoint_v1_8_run43029288897.zip",
                          detector["checkpoint_artifact_sha256"])
        protocol = json.loads(read(z, "METADATA/IMAGE_PROTOCOL.json", PROTOCOL))
        for item in protocol["images"]:
            name = safe_path(item["filename"])
            (images / name).write_bytes(read(z, "IMAGES/" + name, item["sha256"]))
    with ZipFile(io.BytesIO(vendor)) as z:
        wheel, = [name for name in z.namelist() if name.endswith(".whl")]
        data = read(z, wheel, detector["wheel_sha256"])
    with ZipFile(io.BytesIO(data)) as z:
        require({m.filename for m in z.infolist() if not m.is_dir()} == detector["runtime_members"].keys(),
                "vendor wheel membership")
        for name, expected in detector["runtime_members"].items():
            path = base / "detector" / safe_path(name)
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(read(z, name, expected))
    with ZipFile(io.BytesIO(checkpoint)) as z:
        require(z.namelist() == ["checkpoint_v1.8.pth"], "checkpoint membership")
        (base / "model.pth").write_bytes(read(z, "checkpoint_v1.8.pth", detector["checkpoint_sha256"]))
    validate_runtime(base / "detector", detector)
    validate_checkpoint(base / "model.pth", detector)
    image_env = dict(R02_NATIVE_ROOT=str(base / "detector"), R02_CHECKPOINT=str(base / "model.pth"),
                     R02_IMAGE_ROOT=str(images))
    return (graph_env, track_env, track_env, image_env, track_env | image_env)


def selected(ledger, modules):
    expected = {r["frozen_identity_sha256"]: r for r in ledger if r["source_module"] in MODULES}
    require(set(modules) == set(MODULES), "missing module")
    for name, result in modules.items():
        outcomes = result["outcomes"]
        require(outcomes.keys() == {k for k, r in expected.items() if r["source_module"] == name},
                "inexact identity coverage")
        require(set(outcomes.values()) <= {"passed", "failed", "error", "skipped"}
                and int(any(v in {"failed", "error"} for v in outcomes.values())) == result["returncode"],
                "unexpected outcomes")
    return sorted(k for k, r in expected.items() if r["reason_key"] != "CURRENT_PASS"
                  and modules[r["source_module"]]["outcomes"][k] == "passed")


def execute(name, env, out, source, strict):
    # Only verified fixture locations may extend the sweep worker allowlist.
    old = sweep.FIXTURE_ENVIRONMENT
    sweep.FIXTURE_ENVIRONMENT = old | frozenset(env)
    os.environ.update(env)
    try:
        run = sweep.run_module(name, sweep.SOURCE, source, out, 360, strict)
    finally:
        sweep.FIXTURE_ENVIRONMENT = old
        for key in env:
            os.environ.pop(key, None)
    require(run["receipt_valid"], "invalid or incomplete module receipt")
    (out / (Path(name).stem + ".json")).write_bytes(sweep.canonical(run))
    outcomes = {sweep.sha(k.encode()): v["outcome"] for k, v in run["outcomes"].items()}
    print(out.name, name, dict(Counter(outcomes.values())), flush=True)
    return dict(outcomes=outcomes, returncode=run["returncode"], files=run["files"])


def replay(args):
    source, ledger = inputs()
    require(platform.python_version() == "3.13.5" and platform.machine() == "x86_64" and sys.platform == "linux",
            "native profile requires Python 3.13.5 Linux x86_64")
    out = args.out.resolve()
    require(not out.is_relative_to(sweep.ROOT), "keep private output outside repository")
    out.mkdir(mode=0o700, parents=True)
    for key in sweep.FIXTURE_ENVIRONMENT | {"NPY_DISABLE_CPU_FEATURES", "OPENBLAS_CORETYPE", "MKL_CBWR"}:
        os.environ.pop(key, None)
    with tempfile.TemporaryDirectory(prefix="dev56-native-") as tmp:
        fixtures = stage(Path(tmp), args)
        before = sweep.inventory(Path(tmp))
        campaigns = {}
        for mode in ("native", "warnings_error"):
            (out / mode).mkdir()
            campaigns[mode] = {name: execute(name, env, out / mode, source, mode == "warnings_error")
                               for name, env in zip(MODULES, fixtures, strict=True)}
            require(sweep.inventory(Path(tmp)) == before and sweep.inventory(sweep.SOURCE) == source,
                    "source or fixture changed")
    passed = selected(ledger, campaigns["native"])
    reasons = {row["frozen_identity_sha256"]: row["classification"] for row in ledger}
    report = dict(schema="FFBBP_DEV56_NATIVE_V1", source_inventory_sha256=MANIFEST, sweep_ledger_sha256=LEDGER,
                  runner_sha256=file_digest(__file__), sweep_sha256=sweep.RUNNER_SHA256,
                  python=platform.python_version(), packages={d.name: d.version for d in metadata.distributions()},
                  fixture_inventory_sha256=sweep.sha(sweep.canonical(before)), image_protocol_sha256=PROTOCOL,
                  campaigns=campaigns, host_qualified=False, release_authorized=False,
                  passed_sha256=[k for k in passed if reasons[k] == "DEPENDENCY_PROFILE"],
                  native_passed_sha256=[k for k in passed if reasons[k] == "MISSING_ORIGINAL_INPUTS"],
                  warnings_error_passed_sha256=selected(ledger, campaigns["warnings_error"]))
    (out / "report.json").write_bytes(sweep.canonical(report))
    return int(any(v != "passed" for campaign in campaigns.values()
                   for m in campaign.values() for v in m["outcomes"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("u08b", "r01", "r02", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    sys.exit(replay(parser.parse_args()))
