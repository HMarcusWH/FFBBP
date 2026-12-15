"""Finite DEV60 OC-SORT comparator probe. No image/model inputs or posterior interface."""
from __future__ import annotations

import hashlib
from pathlib import Path
import sys
import time

import numpy as np

SOURCE = Path(__file__).resolve().parents[3] / "runtime/source"
sys.path.insert(0, str(SOURCE))
from ffbbp.common import Refusal
from ffbbp.u08_mot_data import Sequence, parse_table

IMAGE = (64, 96)  # height, width
RESIZED = (128, 192)
CONFIG = dict(det_thresh=0.5, max_age=2, min_hits=1, iou_threshold=0.3,
              delta_t=3, asso_func="iou", inertia=0.2, use_byte=False)


def require(ok, message):
    if not ok:
        raise Refusal(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_frames(raw, expected_sha, count):
    """Convert 1-origin public MOT detections to zero-origin native detector pixels."""
    require(type(count) is int and 1 <= count <= 64, "frame budget")
    seq = Sequence("MOT17-02-SDP", count, IMAGE[1], IMAGE[0], 30)
    table = parse_table(raw, seq, "PUBLIC_DETECTIONS", expected_sha256=expected_sha,
                        max_rows=256, max_bytes=65536)
    stream = []
    for frame in table.worker_view()["frames"]:
        detections = frame["detections"]
        arr = np.empty((len(detections), 5), dtype=np.float64)
        for i, d in enumerate(detections):
            arr[i, :4] = np.asarray(d["xyxy"]) * 2
            arr[i, 4] = d["detector_score"]
        arr.setflags(write=False)
        stream.append((frame["frame"], arr))
    return tuple(stream)


def validate(arr):
    require(type(arr) is np.ndarray and arr.dtype == np.float64 and arr.ndim == 2
            and arr.shape[1] == 5 and len(arr) <= 16 and arr.flags.c_contiguous
            and arr.flags.owndata and not arr.flags.writeable, "immutable owned float64[N,5]")
    require(np.isfinite(arr).all() and (arr >= 0).all() and (arr[:, 4] <= 1).all()
            and (arr[:, 2] <= RESIZED[1]).all() and (arr[:, 3] <= RESIZED[0]).all()
            and (arr[:, 2:4] - arr[:, :2] >= 1).all(), "unsupported geometry or score")


def snapshot(tracker, out):
    require(type(out) is np.ndarray and out.ndim == 2 and out.shape[1] == 5
            and out.dtype == np.float64 and np.isfinite(out).all()
            and np.all(out[:, 2:4] > out[:, :2]), "malformed native output")
    ids = out[:, 4]
    require(np.all(ids == np.floor(ids)) and np.all((ids >= 1) & (ids <= 256))
            and np.unique(ids).size == len(ids), "invalid or duplicate local track ID")
    return {"frame": tracker.frame_count, "tracks": out.tolist(),
            "state": [[t.id + 1, t.age, t.time_since_update] for t in tracker.trackers]}


def compare_one(factory, stream, count):
    """Single-sequence adapter. The caller runs one serial worker per process."""
    require(type(stream) is tuple and type(count) is int and 1 <= count <= 64
            and len(stream) == count, "incomplete frame sequence")
    hashes = []
    for expected, item in enumerate(stream, 1):
        require(type(item) is tuple and len(item) == 2 and type(item[0]) is int
                and item[0] == expected, "frame missing or out of order")
        validate(item[1])
        hashes.append(sha(item[1].tobytes()))
    require(sum(len(arr) for _, arr in stream) <= 256, "scene detection budget")
    tracker = factory(**CONFIG)
    require(tracker.frame_count == 0 and not tracker.trackers, "stale sequence")
    result = []
    for number, arr in stream:
        # Upstream rescales boxes in place. Never pass the retained array itself.
        out = tracker.update(arr.copy(), IMAGE, RESIZED)
        require(tracker.frame_count == number, "native frame clock did not advance")
        result.append(snapshot(tracker, out))
    for (_, arr), digest in zip(stream, hashes, strict=True):
        validate(arr)
        require(sha(arr.tobytes()) == digest, "input changed during replay")
    return result


# Ground truth is created by the evaluator after both comparator workers exit.
# Detection rows have (one-based frame, left, top, width, height, score).
def scenes():
    def row(frame, x=5, score=0.875):
        return (frame, x, 5, 8, 8, score)

    return {
        "occlusion": (6, [row(i) for i in (1, 2, 5, 6)]),
        "expired": (7, [row(i) for i in (1, 2, 6, 7)]),
        "empty": (4, []),
        "threshold": (5, [row(1, score=0.5), row(2, score=0.51), row(3), row(4)]),
        "irregular_observations": (7, [row(i, 5 + i) for i in (1, 2, 4, 6, 7)]),
        "two_boxes": (4, [row(i, x) for i in range(1, 5) for x in (5, 48)]),
    }


def raw_bytes(rows):
    return "".join(f"{i},-1,{x},{y},{w},{h},{s}\n" for i, x, y, w, h, s in rows).encode()


def direct(factory, rows, count):
    """Reference upstream calls from the fixture tuples, bypassing MOT parsing."""
    tracker = factory(**CONFIG)
    result = []
    for number in range(1, count + 1):
        data = [[(x-1)*2, (y-1)*2, (x+w-1)*2, (y+h-1)*2, score]
                for i, x, y, w, h, score in rows if i == number]
        arr = np.array(data, dtype=np.float64).reshape(-1, 5)
        result.append(snapshot(tracker, tracker.update(arr, IMAGE, RESIZED)))
    return result


def campaign(factory, mode):
    require(mode in ("wrapped", "direct"), "unknown experiment")
    control = factory(**CONFIG)
    control.update(None, IMAGE, RESIZED)
    require(control.frame_count == 0, "upstream None semantics changed")
    control.update(np.empty((0, 5)), IMAGE, RESIZED)
    require(control.frame_count == 1, "empty-array semantics changed")
    results = {}
    durations = {}
    for name, (count, rows) in scenes().items():
        raw = raw_bytes(rows)
        stream = read_frames(raw, sha(raw), count)
        start = time.perf_counter_ns()
        if mode == "wrapped":
            trace = compare_one(factory, stream, count)
        else:
            trace = direct(factory, rows, count)
        durations[name] = time.perf_counter_ns() - start
        results[name] = {"detections_sha256": sha(raw), "trace": trace}
    return results, durations
