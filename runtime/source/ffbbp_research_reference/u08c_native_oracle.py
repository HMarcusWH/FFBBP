"""Independent numeric checks and direct native call path for U08C.

Overlap and assignment references do not use the compiled implementations under
check. The direct tracker reference deliberately uses the SAME native tracker;
it is an adapter parity check, not an independent tracking/scientific oracle.
"""
from __future__ import annotations
import itertools
import numpy as np


def inclusive_overlap(boxes, queries):
    out = np.zeros((len(boxes), len(queries)), dtype=float)
    for i, (x1, y1, x2, y2) in enumerate(boxes):
        for j, (u1, v1, u2, v2) in enumerate(queries):
            w = max(0., min(x2, u2) - max(x1, u1) + 1.)
            h = max(0., min(y2, v2) - max(y1, v1) + 1.)
            inter = w * h
            denom = (x2 - x1 + 1.) * (y2 - y1 + 1.) + (u2 - u1 + 1.) * (v2 - v1 + 1.) - inter
            out[i, j] = inter / denom if inter else 0.
    return out


def brute_assignment_objective(cost, limit):
    """Extended unmatched-row/column penalty: limit / 2 per unmatched endpoint."""
    a = np.asarray(cost, dtype=float)
    n, m = a.shape
    if max(n, m) > 5:
        raise ValueError('tiny exhaustive reference only')
    optimum = float('inf')
    for assignment in itertools.product(range(-1, m), repeat=n):
        used = [j for j in assignment if j >= 0]
        if len(used) != len(set(used)):
            continue
        value = sum(a[i, j] for i, j in enumerate(assignment) if j >= 0)
        value += (n + m - 2 * len(used)) * limit / 2.
        optimum = min(optimum, float(value))
    return optimum


def direct_tracker_rows(records_by_frame, info, config):
    """Independent data conversion/loop around the unchanged native update."""
    from types import SimpleNamespace
    from yolox.tracker.byte_tracker import BYTETracker
    from yolox.tracker.basetrack import BaseTrack
    # Dedicated process only. Preserve the caller's legacy aliases and counter.
    had_float = 'float' in np.__dict__
    old_counter = BaseTrack._count
    if not had_float:
        np.float = float
    try:
        BaseTrack._count = 0
        tr = BYTETracker(SimpleNamespace(track_thresh=config.track_thresh,
                                        track_buffer=config.track_buffer,
                                        match_thresh=config.match_thresh, mot20=False), frame_rate=info.fps)
        rows = []
        for frame, records in enumerate(records_by_frame, 1):
            raw = np.asarray([r['tlwh'] + [r['score']] for r in records], dtype=float).reshape(-1, 5)
            raw[:, 2:4] = raw[:, :2] + raw[:, 2:4]
            native = tr.update(raw, [info.height, info.width], [info.height, info.width])
            for t in native:
                box = t.tlwh
                if box[2] * box[3] > config.minimum_box_area and box[2] / box[3] <= config.maximum_aspect_ratio:
                    rows.append([frame, int(t.track_id), *[float(v) for v in box], float(t.score), -1, -1, -1])
        return sorted(rows, key=lambda r: (r[0], r[1]))
    finally:
        BaseTrack._count = old_counter
        if not had_float:
            delattr(np, 'float')
