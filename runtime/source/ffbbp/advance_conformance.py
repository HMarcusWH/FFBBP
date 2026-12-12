"""Offline U08 interface checks. Only the bundled geometric fixtures are in scope."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np

from .common import Refusal, digest
from .u08_mot_native import SequenceInfo, public_detections, mot_result_bytes
from .u08c_bytetrack import ByteTrackConfig, validate_frames

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'release/FULL_BACKLOG_CANONICAL.json': '6766bd1b3507e4e67e5ce59b28f0f0233e8a9ae134e64b50ef04a74e1f0a00a9',
    'ffbbp/u08_mot_native.py': '29ec481691d8ff57111c67006b869997ba4d7b15ef5f01164ca7f73f2798d944',
    'ffbbp/u08c_bytetrack.py': '336e68db129138c397d12c4e6c0cd9ade22559ddbb084233be5bff5271865bea',
}
BACKENDS = {'B036': 'MMDetection', 'B037': 'FastReID', 'B038': 'MMPose',
            'B041': 'BoT-SORT', 'B042': 'OC-SORT'}
# No vendor, checkpoint or permission record is admitted in this build.
ROLE = {'B036': 'DEPENDENT_CANDIDATE', 'B037': 'DEPENDENT_FEATURE',
        'B038': 'DEPENDENT_FEATURE', 'B041': 'COMPARATOR', 'B042': 'COMPARATOR'}
RAW = b'1,-1,1,1,2,2,0.875\n4,-1,2,1,2,2,0.25\n'
INFO = SequenceInfo('abstract_tiles', 4, 4, 4, 10.0)
ATOL = 1e-12


def require(ok, reason):
    if not ok:
        raise Refusal(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def contracts():
    source = Path(__file__).resolve().parents[1]
    for path, target in PINS.items():
        require(sha((source / path).read_bytes()) == target, 'changed conformance input')
    tasks = json.loads((source / 'release/FULL_BACKLOG_CANONICAL.json').read_bytes())['tasks']
    rows = {r['id']: r['proposed_execution'] for r in tasks if r['id'] in BACKENDS}
    require(rows.keys() == BACKENDS.keys(), 'missing backlog entry')
    return {k: {'backend': BACKENDS[k], 'role': ROLE[k],
                'task_contract_digest': digest(row),
                'evidence_required': row['completion_evidence_required'],
                'subtasks': [step['id'] for step in row['subtasks']],
                'native_execution': False, 'native_parity': 'UNVERIFIED',
                'qualification': 'REFUSED_MISSING_AUTHENTIC_EVIDENCE'} for k, row in rows.items()}


def request_native(task):
    require(task in BACKENDS, 'unknown backend')
    raise Refusal(f'{task} requires reviewed source, rights, environment and direct native evidence')


def array(a, shape, dtype):
    require(type(a) is np.ndarray and a.shape == shape and a.dtype == np.dtype(dtype)
            and a.flags.c_contiguous and np.isfinite(a).all(), 'tensor shape, dtype or values')
    return a


def parity(actual, expected):
    require(type(expected) is np.ndarray and expected.dtype in (np.float64, np.uint8, np.bool_),
            'untyped oracle')
    for a in (actual, expected):
        array(a, expected.shape, expected.dtype)
    if expected.dtype == np.float64:
        require(np.allclose(actual, expected, rtol=0, atol=ATOL), 'numeric parity')
    else:
        require(np.array_equal(actual, expected), 'discrete parity')
    return {'shape': list(expected.shape), 'dtype': expected.dtype.name,
            'reference_sha256': sha(expected.tobytes()), 'matched': True}


def tile():
    # An artificial 4 x 4 colour chart in BGR order. No image inputs.
    return np.arange(48, dtype=np.uint8).reshape((4, 4, 3))


@dataclass(frozen=True)
class Parent:
    revision: int
    xyxy: tuple
    image_sha: str

    def __post_init__(self):
        require(type(self.revision) is int and self.revision >= 0, 'parent revision')
        require(type(self.xyxy) is tuple and len(self.xyxy) == 4 and
                all(type(v) is int for v in self.xyxy), 'crop coordinates')
        x, y, u, v = self.xyxy
        require(0 <= x < u <= 4 and 0 <= y < v <= 4, 'empty or clipped crop outside fixture')
        require(self.image_sha == sha(tile().tobytes()), 'foreign input')

    def key(self):
        return digest({'source': self.image_sha, 'revision': self.revision, 'box': self.xyxy,
                       'coordinate': 'xyxy_exclusive', 'model': 'SYNTHETIC_TILES_V1'})


def candidate(data):
    require(type(data) is dict and set(data) == {'scale', 'boxes', 'masks', 'classes', 'scores'},
            'candidate fields')
    require(type(data['scale']) is int and data['scale'] == 2, 'scale')
    names = data['classes']
    require(type(names) is tuple and names in ((), ('tile',)), 'taxonomy or duplicate row')
    n = len(names)
    boxes = array(data['boxes'], (n, 4), np.float64) / 2
    masks = array(data['masks'], (n, 8, 8), np.bool_)
    scores = array(data['scores'], (n,), np.float64)
    require(((0 <= scores) & (scores <= 1)).all(), 'candidate score')
    small = np.ascontiguousarray(masks[:, ::2, ::2])
    require(np.array_equal(masks, small.repeat(2, 1).repeat(2, 2)), 'ambiguous mask resampling')
    if not n:
        return None, small
    require(((0 <= boxes) & (boxes <= 4)).all() and (boxes == np.floor(boxes)).all(), 'grid')
    parent = Parent(0, tuple(map(int, boxes[0])), sha(tile().tobytes()))
    x, y, u, v = parent.xyxy
    require(small.sum() == small[0, y:v, x:u].sum(), 'mask outside parent')
    return parent, small


def feature(parent, expected_parent, rgb_order, vector):
    require(type(parent) is Parent and parent.key() == expected_parent, 'stale feature')
    require(rgb_order == 'RGB', 'wrong colour order')
    x, y, u, v = parent.xyxy
    crop = tile()[y:v, x:u, ::-1].copy()
    raw = array(vector, (2,), np.float64)
    norm = np.linalg.norm(raw)
    require(np.isfinite(norm) and norm > 0, 'zero or unresolved norm')
    return crop, raw / norm


def pose(parent, expected_parent, points, visible, skeleton, covariance=None):
    require(covariance is None, 'no calibration permits covariance')
    require(skeleton == ('corner', 'centre'), 'unsupported landmark order')
    n = int(parent is not None)
    a = array(points, (n, 2, 2), np.float64)
    present = array(visible, (n, 2), np.bool_)
    if not n:
        require(expected_parent is None, 'orphan pose')
        return []
    require(type(parent) is Parent and parent.key() == expected_parent, 'stale pose')
    x, y, u, v = parent.xyxy
    result = []
    for point, seen in zip(a[0], present[0]):
        if not seen:
            require((point == 0).all(), 'unavailable coordinates must be masked')
            result.append(None)
            continue
        xy = point / 2 + [x, y]
        require(x <= xy[0] < u and y <= xy[1] < v, 'outside parent')
        result.append(xy.tolist())
    return result


class ComparatorTrace:
    """Check a wrapper transcript against synthetic frame inputs, without creating predictions."""
    def __init__(self, task, *, reid=False):
        require(task in ('B041', 'B042') and reid is False, 'unsupported mode or absent ReID assets')
        self.task = task
        self.scene = None
        self.frames = []
        self.closed = set()

    def reset(self, scene):
        require(scene in ('motion', 'empty') and scene not in self.closed and
                self.scene is None, 'scene reset or replay')
        self.frames = []
        self.scene = scene

    def update(self, frame, rows, gmc=None):
        require(self.scene is not None and type(frame) is int and
                frame == len(self.frames) + 1 and frame <= INFO.frames, 'frame order or reset')
        require(type(rows) is np.ndarray and rows.ndim == 2 and rows.shape[0] <= 1,
                'typed empty frame required')
        array(rows, (len(rows), 5), np.float64)
        require(not rows.flags.writeable and rows.flags.owndata, 'mutable or aliased input')
        active = self.scene == 'motion' and frame in (1, 4)
        boxes = {1: [1., 1., 3., 3., .875], 4: [2., 1., 4., 3., .25]}
        expected = np.array([boxes[frame]]) if active else np.empty((0, 5), dtype=np.float64)
        check = parity(rows, expected)
        if self.task == 'B041':
            offset = int(self.scene == 'motion' and frame == 4)
            parity(gmc, np.array([[1., 0., offset], [0., 1., 0.]]))
        else:
            require(gmc is None, 'unexpected extra channel')
        self.frames.append({'frame': frame, 'input': check, 'gmc': None if gmc is None else gmc.tolist()})

    def close(self):
        require(self.scene is not None and len(self.frames) == INFO.frames, 'partial sequence')
        self.closed.add(self.scene)
        out = {'scene': self.scene, 'trace': self.frames}
        self.scene = None
        self.frames = []
        return out


def stream(raw):
    frames = public_detections(raw, INFO, sha(raw))
    before = validate_frames(frames, INFO, ByteTrackConfig())
    result = []
    for frame in frames:
        a = np.empty((len(frame), 5), dtype=np.float64)
        for i, record in enumerate(frame):
            x, y, w, h = record['tlwh']
            a[i] = x, y, x + w, y + h, record['score']
        a.flags.writeable = False
        result.append(a)
    require(before == digest(frames), 'mutated input')
    return result


def demo_sample():
    mask = np.zeros((1, 8, 8), dtype=bool)
    mask[:, 2:6, 2:6] = True
    return {'scale': 2, 'boxes': np.array([[2., 2., 6., 6.]]), 'masks': mask,
            'classes': ('tile',), 'scores': np.array([.875])}


def run():
    report = contracts()
    parent, mask = candidate(demo_sample())
    require(parent.xyxy == (1, 1, 3, 3), 'inverse scaling')
    report['B036']['mask'] = parity(mask, np.array([[[0,0,0,0],[0,1,1,0],[0,1,1,0],[0,0,0,0]]], bool))
    crop, unit = feature(parent, parent.key(), 'RGB', np.array([3., 4.]))
    report['B037']['crop'] = parity(crop, np.array([[[17,16,15],[20,19,18]],[[29,28,27],[32,31,30]]], np.uint8))
    report['B037']['vector'] = parity(unit, np.array([.6, .8]))
    skeleton = ('corner', 'centre')
    landmarks = pose(parent, parent.key(), np.array([[[2.,2.],[0.,0.]]]),
                     np.array([[True,False]]), skeleton)
    require(landmarks == [[2.,2.], None], 'landmark inversion')
    require(pose(None, None, np.empty((0,2,2)), np.empty((0,2), bool), skeleton) == [], 'empty pose')
    report['B038'].update(visible_and_missing=landmarks, empty_outputs=0, covariance=None)
    for task in ('B041', 'B042'):
        trace = ComparatorTrace(task)
        scenes = []
        for scene, raw in (('motion', RAW), ('empty', b'')):
            trace.reset(scene)
            for i, rows in enumerate(stream(raw), 1):
                gmc = None
                if task == 'B041':
                    gmc = np.eye(2, 3)
                    gmc[0, 2] = int(scene == 'motion' and i == 4)
                trace.update(i, rows, gmc)
            scenes.append(trace.close())
        report[task].update(scenes=scenes, reid=False)
    # This is an explicit serialization golden row, unrelated to model predictions.
    row = mot_result_bytes([[1, 1, 1., 1., 2., 2., .875, -1, -1, -1]], INFO)
    require(row == b'1,1,1,1,2,2,0.875,-1,-1,-1\n', 'MOT serialization')
    return {'schema': 'FFBBP_OFFLINE_TILE_CHECK_1', 'scope': 'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE',
            'sources': PINS, 'tasks': report, 'fixture_sha256': sha(RAW), 'absolute_tolerance': ATOL,
            'candidate_root': parent.key(), 'mot_format_control': sha(row),
            'executed_local': ['public_detections', 'validate_frames', 'mot_result_bytes'],
            'native_backends_executed': [], 'posterior_factors': 0, 'native_qualified': 0}
