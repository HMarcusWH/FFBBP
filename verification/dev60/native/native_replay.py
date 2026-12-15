"""Private-input DEV60 synthetic native replay. Read archived sources only by explicit opt-in."""
from __future__ import annotations

import argparse
from importlib import util
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import zipfile

import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ocsort_probe import (CONFIG, SOURCE, campaign, raw_bytes, require, scenes, sha)
from ffbbp.u08_mot_data import CheckedArchive, prepare_mot17
from ffbbp.u08_native_eval import run_native_job
from ffbbp_research_reference.u08_metric_oracle import tiny_oracle

LOCK = SOURCE / "release/U08_TRACKEVAL_SOURCE_LOCK.json"
PINS = json.loads((HERE / "archive_pins.json").read_bytes())
OC = "OC_SORT-master.zip"
TE = "TrackEval-master.zip"
FUNCTIONS = {
    "mmdetection-main.zip": "mmdet/evaluation/functional/bbox_overlaps.py",
    "mmpose-main.zip": "mmpose/structures/keypoint/transforms.py",
    "fast-reid-master.zip": "fastreid/evaluation/rank.py",
    "BoT-SORT-main.zip": "tracker/kalman_filter.py",
}
EXPECTED = {
    "occlusion": [[1], [1], [], [], [1], [1]],
    "expired": [[1], [1], [], [], [], [], [2]],
    "empty": [[], [], [], []],
    "threshold": [[], [], [1], [1], []],
    "irregular_observations": [[1], [1], [], [1], [], [1], [1]],
    "two_boxes": [[2, 1]] * 4,
}


def encoded(data):
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def archive(folder, name):
    """Only parse the exact private ZIP. The digest covers names and member bytes."""
    path = folder / name
    pin = PINS["archives"][name]
    require(not path.is_symlink() and path.is_file() and path.stat().st_size == pin["zip_bytes"],
            "missing or wrong-size source " + name)
    raw = path.read_bytes()
    require(sha(raw) == pin["zip_sha256"], "changed source " + name)
    return zipfile.ZipFile(io.BytesIO(raw))


def verify_census(folder):
    for name, pin in PINS["archives"].items():
        with archive(folder, name) as z:
            members = [x for x in z.infolist() if not x.is_dir()]
            manifest = {x.filename: sha(z.read(x)) for x in members}
            require(len(members) == len(manifest) == pin["files"] and
                    z.comment.decode() == pin["reported_commit"] and
                    sha(encoded(manifest)) == pin["member_map_sha256"] and
                    manifest.get(name[:-4] + "/LICENSE") == pin["root_license_sha256"],
                    "member inventory differs " + name)


def native_class(folder, filterpy, stage):
    for name, digest in PINS["filterpy"]["members"].items():
        raw = (filterpy / name).read_bytes()
        require(sha(raw) == digest, "changed FilterPy member")
        dst = stage / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
    with archive(folder, OC) as z:
        for module in ("ocsort", "association", "kalmanfilter"):
            rel = f"trackers/ocsort_tracker/{module}.py"
            dst = stage / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(z.read(OC[:-4] + "/" + rel))
    require(util.find_spec("lap") is None, "profile requires upstream SciPy assignment fallback")
    sys.path.insert(0, str(stage))
    from trackers.ocsort_tracker.ocsort import OCSort
    for name, module in sys.modules.items():
        if name.startswith(("filterpy", "trackers.")) and getattr(module, "__file__", None):
            require(Path(module.__file__).resolve().is_relative_to(stage), "foreign native import")
    return OCSort


def components(folder, stage):
    """Exercise exact upstream modules. No ML checkpoint or model wrapper is imported."""
    def load(name):
        rel = FUNCTIONS[name]
        path = stage / Path(rel).name
        with archive(folder, name) as z:
            path.write_bytes(z.read(name[:-4] + "/" + rel))
        spec = util.spec_from_file_location("probe_" + path.stem, path)
        mod = util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    overlap = load("mmdetection-main.zip").bbox_overlaps
    boxes = np.array([[0, 0, 4, 4], [4, 0, 8, 4]])
    other = np.array([[2, 0, 6, 4]])
    np.testing.assert_array_equal(overlap(boxes, other), np.full((2, 1), 1/3, dtype=np.float32))
    np.testing.assert_array_equal(overlap(boxes, other, mode="iof"), [[0.5], [0.5]])
    require(overlap(boxes[:0], other).shape == (0, 1), "empty MMDetection shape")

    flip = load("mmpose-main.zip").flip_keypoints
    points = np.array([[[1, 2], [4, 5]]])
    visible = np.array([[True, False]])
    a, b = flip(points, visible, (8, 8), [1, 0])
    np.testing.assert_array_equal(a, [[[3, 5], [6, 2]]])
    np.testing.assert_array_equal(b, [[False, True]])
    aa, bb = flip(a, b, (8, 8), [1, 0])
    np.testing.assert_array_equal(aa, points)
    np.testing.assert_array_equal(bb, visible)
    require(flip(points[:0], visible[:0], (8, 8), [1, 0])[0].shape == (0, 2, 2),
            "empty keypoint transform")

    rank = load("fast-reid-master.zip").eval_market1501
    cmc, ap, inp = rank(np.array([[0., .1, .2]]), np.array([1]), np.array([1, 2, 1]),
                       np.array([1]), np.array([1, 1, 2]), 2)
    np.testing.assert_array_equal(cmc, [0., 1.])
    require(ap == [0.5] and inp == [0.5], "FastReID same-camera exclusion")

    kf = load("BoT-SORT-main.zip").KalmanFilter()
    measurement = np.array([30., 10., 8., 4.])
    mean, cov = kf.initiate(measurement)
    mean[4] = 2.
    predicted, spread = kf.predict(mean, cov)
    np.testing.assert_array_equal(predicted, [32., 10., 8., 4., 2., 0., 0., 0.])
    require(np.all(np.linalg.eigvalsh(spread) > 0), "indefinite motion covariance")
    batched, matrices = kf.multi_predict(mean[None, :], cov[None, :, :])
    np.testing.assert_array_equal(batched[0], predicted)
    np.testing.assert_array_equal(matrices[0], spread)
    return FUNCTIONS


def worker(mode, folder, filterpy):
    with tempfile.TemporaryDirectory() as tmp:
        if mode == "components":
            return components(folder, Path(tmp))
        cls = native_class(folder, filterpy, Path(tmp))
        traces, timings = campaign(cls, mode)
        return {"scenes": traces, "elapsed_ns": timings}


def checked_zip(path, contents):
    with zipfile.ZipFile(path, "x") as z:
        for name, raw in sorted(contents.items()):
            member = zipfile.ZipInfo(name)
            member.create_system = 3
            z.writestr(member, raw)
    return CheckedArchive(path, sha(path.read_bytes()))


def evaluate(folder, out, observations):
    """Only the scorer constructs synthetic truth, after both tracking workers finish."""
    lock = json.loads(LOCK.read_bytes())
    labels, tracks, expected = {}, {}, {}
    for i, (name, (count, rows)) in enumerate(scenes().items(), 1):
        seq = f"MOT17-{i:02}-SDP"  # format placeholders, no real MOT data
        root = f"train/{seq}/"
        ini = (f"[Sequence]\nname={seq}\nimDir=img1\nframeRate=30\nseqLength={count}\n"
               "imWidth=96\nimHeight=64\nimExt=.jpg\n")
        labels[root + "seqinfo.ini"] = ini.encode()
        labels[root + "det/det.txt"] = raw_bytes(rows)
        truth = [(f, j, 5+f if name == "irregular_observations" else x, 5, 8, 8)
                 for f in range(1, count+1) if name != "empty"
                 for j, x in enumerate((5, 48) if name == "two_boxes" else (5,), 1)]
        labels[root + "gt/gt.txt"] = "".join(",".join(map(str, r)) + ",1,1,1\n"
                                             for r in truth).encode()
        pred = [(step["frame"], int(t), x+1, y+1, u-x, v-y)
                for step in observations[name]["trace"] for x, y, u, v, t in step["tracks"]]
        tracks[seq + ".txt"] = "".join(",".join(map(str, r)) + ",1,-1,-1,-1\n"
                                        for r in pred).encode()
        expected[seq] = tiny_oracle(truth, pred, count)
    bundle = out / "bundle"
    data = prepare_mot17(checked_zip(out/"truth.zip", labels), checked_zip(out/"tracks.zip", tracks),
                         list(expected), bundle, data_kind="SYNTHETIC_CONTRACT_FIXTURE")
    with tempfile.TemporaryDirectory() as tmp:
        with archive(folder, TE) as z:
            for rel, digest in lock["members"].items():
                raw = z.read(TE[:-4] + "/" + rel)
                require(sha(raw) == digest, "TrackEval lock mismatch")
                dest = Path(tmp) / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
        r = run_native_job(SOURCE, bundle, data["content_digest"], tmp, LOCK,
                           out / "score", timeout_seconds=45)
    for seq, oracle in expected.items():
        measured = r["metrics"][seq]["pedestrian"]
        for key, value in oracle.items():
            group = "Identity" if key.startswith("ID") else "HOTA"
            np.testing.assert_allclose(measured[group][key], value, atol=1e-12, rtol=0, equal_nan=False)
    return {"bundle_sha256": data["content_digest"], "metric_sha256": sha(encoded(r["metrics"])),
            "sequences": len(expected), "oracle_fields": sorted(next(iter(expected.values()))),
            "native_archive_sha256": r["native_archive_sha256"]}


def verify_trace(result):
    require(set(result) == set(EXPECTED), "incomplete replay")
    for name, items in result.items():
        count, rows = scenes()[name]
        trace = items["trace"]
        require(items["detections_sha256"] == sha(raw_bytes(rows)) and
                [t["frame"] for t in trace] == list(range(1, count+1)) and
                [[b[-1] for b in t["tracks"]] for t in trace] == EXPECTED[name],
                "unexpected tracking trace " + name)
    require([t["state"] for t in result["occlusion"]["trace"]][2:4] ==
            [[[1, 2, 1]], [[1, 3, 2]]], "missed frame aging")
    require(result["expired"]["trace"][4]["state"] == [], "stale track after expiration")
    require(result["threshold"]["trace"][0]["state"] == [], "non-strict score cutoff")


def replay(folder, filterpy, out):
    require(not out.exists() and not out.is_relative_to(HERE.parents[2]), "new external output only")
    out.mkdir(mode=0o700, parents=True)
    verify_census(folder)
    results = {}
    for mode in ("direct", "wrapped", "components"):
        cmd = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--archives", str(folder),
               "--filterpy", str(filterpy), "--worker", mode]
        env = dict(PATH=os.defpath, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
        start = time.monotonic_ns()
        with (out / (mode + ".stderr")).open("wb") as err:
            completed = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=err,
                                       env=env, cwd=out, timeout=45)
        results[mode] = json.loads(completed.stdout)
        (out / (mode + ".json")).write_bytes(encoded({
            "worker_ns": time.monotonic_ns() - start, "result": results[mode]}) + b"\n")
    traces = results["wrapped"]["scenes"]
    verify_trace(traces)
    require(encoded(traces) == encoded(results["direct"]["scenes"]), "direct and wrapped traces differ")
    scoring = evaluate(folder, out, traces)
    source = [HERE / "native_replay.py", HERE / "ocsort_probe.py", HERE / "archive_pins.json",
              SOURCE / "ffbbp/u08_mot_data.py", SOURCE / "ffbbp/u08_native_eval.py",
              SOURCE / "ffbbp/common.py", SOURCE / "scripts/u08_native_evaluator.py",
              SOURCE / "ffbbp_research_reference/u08_metric_oracle.py", LOCK]
    report = {"schema": "DEV60_SYNTHETIC_NATIVE_V1", "release_authorized": False,
              "native_portfolio_qualified": False, "independent_acceptance": False,
              "posterior_authority": False, "scientific_acceptance": False,
              "source": {f.relative_to(HERE.parents[2]).as_posix(): sha(f.read_bytes()) for f in source},
              "environment": [platform.python_version(), platform.system(), platform.machine(),
                              np.__version__, scipy.__version__],
              "archive_census": len(PINS["archives"]), "direct_wrapped_equal": True,
              "ocsort_config": CONFIG, "trace_sha256": sha(encoded(traces)),
              "cases": {k: {"frames": len(v["trace"]), "detections_sha256": v["detections_sha256"],
                            "tracks_per_frame": [len(t["tracks"]) for t in v["trace"]]}
                        for k, v in traces.items()},
              "component_functions_only": results["components"], "trackeval": scoring}
    (out / "receipt.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print("Verified 12 archive inventories, 6 OC-SORT traces, 6 TrackEval sequences and 4 component probes.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archives", type=Path, required=True)
    p.add_argument("--filterpy", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--worker", choices=["direct", "wrapped", "components"], help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.worker:
        print(encoded(worker(a.worker, a.archives, a.filterpy)).decode())
    elif a.out:
        replay(a.archives.resolve(), a.filterpy.resolve(), a.out.resolve())
    else:
        p.error("--out required")
