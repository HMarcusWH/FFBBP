"""Pinned native ByteTrack public-detection comparator, not a posterior owner.

The original YOLOX package initializer, BYTETracker, Kalman filter, compiled
cython_bbox and LAPJV execute. Only legacy NumPy dtype spellings are restored
in a dedicated process. No detector/checkpoint, calibrated noise or security
qualification is implied by this adapter.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
from types import SimpleNamespace
import hashlib, importlib, json, math, os, platform, sys, threading
import numpy as np
from .common import Refusal, BudgetExceeded, digest
from .u08_mot_native import SequenceInfo, numpy_legacy_dtypes, mot_result_bytes

LOCK_PATH = Path(__file__).resolve().parents[1] / 'release/U08C_BYTETRACK_NATIVE_LOCK.json'
SCHEMA = 'FFBBP_U08C_NATIVE_BYTETRACK_PUBLIC_DETECTIONS_V1'


def _file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_native_tree(root, expected):
    root = Path(root)
    if not root.is_dir() or root.is_symlink() or not expected:
        raise Refusal('U08C_DEPENDENCY_ROOT')
    if any(p.is_symlink() for p in root.rglob('*')) or any(p.is_symlink() for p in root.parents):
        raise Refusal('U08C_DEPENDENCY_SYMLINK')
    found = {p.relative_to(root).as_posix(): _file_hash(p) for p in root.rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    if found != expected:
        raise Refusal('U08C_DEPENDENCY_IDENTITY')
    return digest(found)


def admit_bytetrack(*, allow_native_research=False):
    if allow_native_research is not True:
        raise Refusal('U08C_EXPLICIT_NATIVE_RESEARCH_ADMISSION')
    if os.environ.get('U08C_NATIVE_PROCESS') != '1' or threading.current_thread() is not threading.main_thread():
        raise Refusal('U08C_DEDICATED_SEQUENTIAL_PROCESS_REQUIRED')
    lock = json.loads(LOCK_PATH.read_text())
    import torch
    if (f'{sys.version_info.major}.{sys.version_info.minor}' != lock['python_minor']
            or platform.machine() != lock['machine'] or torch.__version__ != lock['torch_version']
            or np.__version__ != lock['numpy_version']):
        raise Refusal('U08C_NATIVE_RUNTIME_LOCK')
    roots = {}
    for key in ('bytetrack', 'lap', 'thop', 'bbox'):
        value = os.environ.get('U08C_' + key.upper() + '_ROOT')
        if not value:
            raise Refusal('U08C_NATIVE_ENVIRONMENT_REQUIRED')
        roots[key] = Path(value).absolute()
    hashes = {key: check_native_tree(root, lock['root_manifests'][key]) for key, root in roots.items()}
    packages = {'yolox': 'bytetrack', 'lap': 'lap', 'thop': 'thop', 'cython_bbox': 'bbox'}
    # Every loaded vendor submodule must originate in its admitted root, not just __init__.
    for name, module in list(sys.modules.items()):
        top = name.split('.')[0]
        if top in packages and module is not None:
            f = getattr(module, '__file__', None)
            vendor_root = roots[packages[top]].resolve()
            if f is None:
                # The original yolox.tracker is a genuine namespace package.
                # Admit only its exact pinned directory, not arbitrary fileless modules.
                expected_dir = vendor_root.joinpath(*name.split('.'))
                search = getattr(module, '__path__', None)
                spec = getattr(module, '__spec__', None)
                prefix = '/'.join(name.split('.')) + '/'
                valid_namespace = (search is not None and spec is not None
                    and spec.origin is None and spec.name == name
                    and isinstance(getattr(module, '__loader__', None), importlib.machinery.NamespaceLoader)
                    and [Path(p).resolve() for p in search] == [expected_dir]
                    and expected_dir.is_dir() and not (expected_dir / '__init__.py').exists()
                    and any(p.startswith(prefix) for p in lock['root_manifests'][packages[top]]))
                if not valid_namespace:
                    raise Refusal('U08C_PRELOADED_NATIVE_SUBSTITUTION')
            elif not Path(f).resolve().is_relative_to(vendor_root):
                raise Refusal('U08C_PRELOADED_NATIVE_SUBSTITUTION')
    for root in reversed(list(roots.values())):
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
    for package in packages:
        importlib.import_module(package)
    from yolox.tracker.byte_tracker import BYTETracker
    from yolox.tracker import matching
    from yolox.tracker.kalman_filter import KalmanFilter
    import lap, cython_bbox, thop
    paths = {
        'tracker': Path(sys.modules[BYTETracker.__module__].__file__).resolve(),
        'matching': Path(matching.__file__).resolve(),
        'kalman': Path(sys.modules[KalmanFilter.__module__].__file__).resolve(),
        'lap': Path(lap.__file__).resolve(),
        'cython_bbox': Path(cython_bbox.__file__).resolve(),
        'thop': Path(thop.__file__).resolve(),
    }
    for name, path in paths.items():
        root_key = {'tracker': 'bytetrack', 'matching': 'bytetrack', 'kalman': 'bytetrack',
                    'cython_bbox': 'bbox'}.get(name, name)
        if not path.is_relative_to(roots[root_key].resolve()):
            raise Refusal('U08C_IMPORTED_NATIVE_SUBSTITUTION')
    return {'schema': 'U08C_NATIVE_IMPORT_RECEIPT_V1', 'python': sys.version.split()[0],
            'torch': torch.__version__, 'numpy': np.__version__, 'lap': lap.__version__,
            'cython_bbox': cython_bbox.__version__, 'thop': thop.__version__,
            'source_map_digests': hashes, 'original_yolox_initializer_executed': True,
            'lap_origin': lock['lap_artifact'], 'overlap_extension': lock['bbox_build'],
            'dtype_compatibility': lock['legacy_dtype_alias'], 'runtime_hermetically_rebuilt': False,
            'native_tracker_executed': False, 'image_detector_executed': False,
            'trained_checkpoint': False, 'production_authorized': False}


@dataclass(frozen=True)
class ByteTrackConfig:
    track_thresh: float = 0.5
    track_buffer: int = 30
    match_thresh: float = 0.8
    minimum_box_area: float = 10.0
    maximum_aspect_ratio: float = 1.6
    max_detections_per_frame: int = 512
    max_track_pool: int = 1024
    max_frame_pair_budget: int = 2_000_000
    max_output_rows: int = 1_000_000

    def __post_init__(self):
        for key in ('track_thresh', 'match_thresh', 'minimum_box_area', 'maximum_aspect_ratio'):
            v = getattr(self, key)
            if type(v) not in (int, float) or not math.isfinite(v):
                raise Refusal('U08C_NONFINITE_CONFIGURATION')
        if not 0.1 < self.track_thresh <= 0.9 or not 0 < self.match_thresh <= 1:
            raise Refusal('U08C_SCORE_THRESHOLD')
        if not 0 <= self.minimum_box_area <= 1e6 or not 0 < self.maximum_aspect_ratio <= 100:
            raise Refusal('U08C_BOX_FILTER')
        for key, limit in (('track_buffer', 300), ('max_detections_per_frame', 4096),
                           ('max_track_pool', 8192), ('max_frame_pair_budget', 100_000_000),
                           ('max_output_rows', 10_000_000)):
            if type(getattr(self, key)) is not int or not 1 <= getattr(self, key) <= limit:
                raise Refusal('U08C_CONFIGURATION_BUDGET')


def validate_frames(frames, info: SequenceInfo, config: ByteTrackConfig):
    if type(info) is not SequenceInfo or type(config) is not ByteTrackConfig:
        raise Refusal('U08C_TYPED_SEQUENCE_AND_CONFIGURATION_REQUIRED')
    if type(frames) not in (list, tuple) or len(frames) != info.frames:
        raise Refusal('U08C_FRAME_OPPORTUNITIES')
    seen = set()
    for records in frames:
        if type(records) not in (list, tuple):
            raise Refusal('U08C_FRAME_RECORDS')
        if len(records) > config.max_detections_per_frame:
            raise BudgetExceeded('U08C_DETECTION_BUDGET')
        for record in records:
            if type(record) is not dict or set(record) != {'source_row', 'tlwh', 'score'}:
                raise Refusal('U08C_PUBLIC_DETECTION_FIELDS')
            row, box, score = record['source_row'], record['tlwh'], record['score']
            if type(row) is not int or row < 1 or row in seen:
                raise Refusal('U08C_DUPLICATE_SOURCE_ROW')
            seen.add(row)
            if type(box) not in (tuple, list) or len(box) != 4:
                raise Refusal('U08C_BOX_SHAPE')
            if any(type(v) not in (int, float) or not math.isfinite(v) for v in (*box, score)):
                raise Refusal('U08C_NONFINITE_OBSERVATION')
            if not 0 <= score <= 1 or box[2] <= 0 or box[3] <= 0 or max(abs(x) for x in box) > 1e6:
                raise Refusal('U08C_BOX_OR_PROBABILITY_SCORE')
    return digest(frames)


def run_bytetrack(frames, info: SequenceInfo, config: ByteTrackConfig,
                  *, allow_native_research=False):
    """Run one complete sequence; failures return no partial accepted result.

    The input's tlwh is converted to the unchanged native x1/y1/x2/y2 convention.
    A fresh mutable array prevents BYTETracker's in-place scale division from
    altering admitted observations. Every frame, including empties, is visited.
    """
    before = validate_frames(frames, info, config)
    runtime = admit_bytetrack(allow_native_research=allow_native_research)
    from yolox.tracker.byte_tracker import BYTETracker
    from yolox.tracker.basetrack import BaseTrack
    old_counter = BaseTrack._count
    output, trace = [], []
    try:
        BaseTrack._count = 0  # sequence-local IDs; sequential dedicated worker only
        args = SimpleNamespace(track_thresh=config.track_thresh, track_buffer=config.track_buffer,
                               match_thresh=config.match_thresh, mot20=False)
        with numpy_legacy_dtypes():
            tracker = BYTETracker(args, frame_rate=info.fps)
            for number, records in enumerate(frames, 1):
                pool = len(tracker.tracked_stracks) + len(tracker.lost_stracks)
                if pool > config.max_track_pool or (pool + len(records)) ** 2 > config.max_frame_pair_budget:
                    raise BudgetExceeded('U08C_NATIVE_SUPPORT_BUDGET')
                a = np.empty((len(records), 5), dtype=np.float64)
                for i, r in enumerate(records):
                    x, y, w, h = r['tlwh']
                    a[i] = x, y, x + w, y + h, r['score']
                tracks = tracker.update(a, (info.height, info.width), (info.height, info.width))
                if tracker.frame_id != number:
                    raise Refusal('U08C_NATIVE_FRAME_ORDER')
                if len(tracker.tracked_stracks) + len(tracker.lost_stracks) > config.max_track_pool:
                    raise BudgetExceeded('U08C_NATIVE_TRACK_POOL')
                emitted = 0
                for tr in tracks:
                    x, y, w, h = map(float, tr.tlwh)
                    if not all(math.isfinite(v) for v in (x, y, w, h, float(tr.score))) or w <= 0 or h <= 0:
                        raise Refusal('U08C_INVALID_NATIVE_OUTPUT')
                    if w * h <= config.minimum_box_area or w / h > config.maximum_aspect_ratio:
                        continue
                    if len(output) >= config.max_output_rows:
                        raise BudgetExceeded('U08C_NATIVE_OUTPUT_BUDGET')
                    output.append([number, int(tr.track_id), x, y, w, h, float(tr.score), -1, -1, -1])
                    emitted += 1
                trace.append({'frame': number, 'input_rows': len(records),
                              'high_score_rows': sum(r['score'] > config.track_thresh for r in records),
                              'low_score_rows': sum(0.1 < r['score'] < config.track_thresh for r in records),
                              'empty_observation': len(records) == 0, 'emitted_tracks': emitted,
                              'tracked': len(tracker.tracked_stracks), 'lost': len(tracker.lost_stracks),
                              'removed': len(tracker.removed_stracks)})
    finally:
        BaseTrack._count = old_counter
    if digest(frames) != before:
        raise Refusal('U08C_ADMITTED_OBSERVATIONS_MUTATED')
    output.sort(key=lambda r: (r[0], r[1]))
    mot_result_bytes(output, info)  # validate the complete output before acceptance
    runtime['native_tracker_executed'] = True
    return {'schema': SCHEMA, 'sequence': asdict(info), 'configuration': asdict(config),
            'configuration_digest': digest(asdict(config)), 'observation_digest': before,
            'output_rows': output, 'frame_trace': trace, 'runtime': runtime,
            'units': 'PIXELS_NATIVE_BYTETRACK_TLBR_AND_INCLUSIVE_IOU',
            'time': 'NOMINAL_FRAME_RATE_NOT_CALIBRATED_PHYSICAL_CLOCK',
            'identity': 'SEQUENCE_LOCAL_COMPARATOR_LABEL_NOT_PERSON_IDENTITY',
            'posterior_authority': False, 'programme_release': 'DENY_FULL_RELEASE'}
