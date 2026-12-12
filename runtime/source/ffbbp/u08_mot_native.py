"""U08 native MOT comparator/evaluator port.

Only public detections enter the comparator. Ground truth is an evaluator-only
input. Track identities are local comparator labels, not physical identity
assertions or FFBBP posterior authority. Pixel noise is configured, not calibrated.
No source-native detector/checkpoint or malicious-worker confinement is implied.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import configparser, csv, hashlib, importlib, io, json, math, re, sys
import numpy as np
from .common import Refusal, BudgetExceeded, digest, plain

SCHEMA = 'FFBBP_U08_MOT_NATIVE_COMPARATOR_V1'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class SequenceInfo:
    name: str
    frames: int
    width: int
    height: int
    fps: float

    def __post_init__(self):
        if not isinstance(self.name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}', self.name):
            raise Refusal('invalid sequence name')
        if any(type(v) is not int or not 1 <= v <= 10000 for v in (self.frames, self.width, self.height)):
            raise Refusal('sequence range')
        if type(self.fps) not in (int, float) or not math.isfinite(self.fps) or not 0 < self.fps <= 240:
            raise Refusal('nominal frame rate')

    @classmethod
    def parse(cls, raw: bytes):
        c = configparser.ConfigParser()
        try:
            c.read_string(raw.decode('utf-8-sig')); s = c['Sequence']
            return cls(s['name'], int(s['seqLength']), int(s['imWidth']), int(s['imHeight']), float(s['frameRate']))
        except (ValueError, KeyError, configparser.Error, UnicodeError) as exc:
            raise Refusal('invalid seqinfo') from exc


def public_detections(raw: bytes, info: SequenceInfo, expected_sha256: str,
                      *, max_rows: int = 200000):
    """Validate complete MOT public detections; keep empty frames and source row IDs."""
    if sha256(raw) != expected_sha256:
        raise Refusal('detection input identity mismatch')
    if len(raw) > 64_000_000 or type(max_rows) is not int or max_rows < 1:
        raise BudgetExceeded('detection input budget')
    frames = [[] for _ in range(info.frames)]
    try:
        reader = csv.reader(io.StringIO(raw.decode('utf-8-sig')))
        for row_number, row in enumerate(reader, 1):
            if not row or all(not s.strip() for s in row):
                continue
            if row_number > max_rows:
                raise BudgetExceeded('detection row budget')
            if len(row) not in (7, 10):
                raise Refusal('expected public detection format, not truth or tracker rows')
            vals = [float(v) for v in row]
            if not all(math.isfinite(v) for v in vals):
                raise Refusal('nonfinite detection row')
            f, identity, left, top, width, height, score = vals[:7]
            if not f.is_integer() or not 1 <= f <= info.frames or identity != -1:
                raise Refusal('public detection frame/id; ground truth is not admitted')
            if width <= 0 or height <= 0 or max(abs(left), abs(top), width, height) > 1e6:
                raise Refusal('invalid pixel box')
            frames[int(f)-1].append({'source_row': row_number, 'tlwh': [left, top, width, height], 'score': score})
    except Refusal:
        raise
    except (ValueError, UnicodeError, csv.Error) as exc:
        raise Refusal('malformed public detection file') from exc
    return frames


@dataclass(frozen=True)
class ComparatorConfig:
    minimum_score: float = 0.5
    position_variance: float = 25.0
    velocity_variance: float = 100.0
    diffusion: float = 1.0
    missed_distance: float = 5.0
    maximum_missed_frames: int = 15
    maximum_active_tracks: int = 256
    maximum_frame_pairs: int = 65536

    def __post_init__(self):
        for name in ('minimum_score', 'position_variance', 'velocity_variance', 'diffusion', 'missed_distance'):
            v = getattr(self, name)
            if type(v) not in (int, float) or not math.isfinite(v):
                raise Refusal('invalid comparator parameter')
            if name != 'minimum_score' and not 0 < v <= 1e6:
                raise Refusal('positive bounded comparator parameter required')
        for name in ('maximum_missed_frames', 'maximum_active_tracks', 'maximum_frame_pairs'):
            v = getattr(self, name)
            if type(v) is not int or not 1 <= v <= 100000:
                raise Refusal('invalid comparator budget')


def native_root(root, package: str, expected_manifest: dict[str, str]):
    """Reject changed or extra native Python source before adding the pinned root."""
    root = Path(root).resolve()
    actual = {p.relative_to(root).as_posix(): sha256(p.read_bytes())
              for p in root.rglob('*.py') if p.is_file() and not p.is_symlink()}
    if not expected_manifest or actual != expected_manifest or any(p.is_symlink() for p in root.rglob('*')):
        raise Refusal('native source tree not equal to frozen manifest')
    if not (root/package/'__init__.py').is_file():
        raise Refusal('native package root')
    if package in sys.modules:
        located = Path(sys.modules[package].__file__).resolve()
        if located != root/package/'__init__.py':
            raise Refusal('different native module already imported')
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    mod = importlib.import_module(package)
    if Path(mod.__file__).resolve() != root/package/'__init__.py':
        raise Refusal('native import substitution')
    return mod


def run_stonesoup(frames, info: SequenceInfo, config: ComparatorConfig,
                  native_path, native_manifest):
    """Actual Stone Soup prediction, update and global assignment on immutable boxes."""
    if len(frames) != info.frames:
        raise Refusal('one observation opportunity per declared frame required')
    native_root(native_path, 'stonesoup', native_manifest)
    from stonesoup.predictor.kalman import KalmanPredictor
    from stonesoup.updater.kalman import KalmanUpdater
    from stonesoup.hypothesiser.distance import DistanceHypothesiser
    from stonesoup.dataassociator.neighbour import GNNWith2DAssignment
    from stonesoup.measures import Mahalanobis
    from stonesoup.models.transition.linear import CombinedLinearGaussianTransitionModel, ConstantVelocity
    from stonesoup.models.measurement.linear import LinearGaussian
    from stonesoup.types.detection import Detection
    from stonesoup.types.state import GaussianState
    from stonesoup.types.track import Track

    transition = CombinedLinearGaussianTransitionModel([ConstantVelocity(config.diffusion), ConstantVelocity(config.diffusion)])
    measurement = LinearGaussian(ndim_state=4, mapping=(0, 2), noise_covar=np.eye(2)*config.position_variance)
    predictor = KalmanPredictor(transition)
    updater = KalmanUpdater(measurement)
    associator = GNNWith2DAssignment(DistanceHypothesiser(predictor, updater, Mahalanobis(), missed_distance=config.missed_distance))
    epoch = datetime(2000, 1, 1, tzinfo=timezone.utc)  # arbitrary origin; NOT a physical timestamp
    active = {}; missed = {}; next_id = 1; output = []; trace = []
    for frame_index, records in enumerate(frames, 1):
        timestamp = epoch + timedelta(seconds=(frame_index-1)/info.fps)
        selected = [r for r in records if r['score'] >= config.minimum_score]
        if len(active)*len(selected) > config.maximum_frame_pairs or len(active)+len(selected) > 2*config.maximum_active_tracks:
            raise BudgetExceeded('native comparator frame support budget; no partial output accepted')
        ds = []
        for r in selected:
            x,y,w,h = r['tlwh']
            ds.append(Detection([x+w/2, y+h/2], timestamp=timestamp, measurement_model=measurement, metadata=r))
        tracks = [active[k] for k in sorted(active)]
        hypotheses = associator.associate(tracks, ds, timestamp) if tracks else {}
        assigned = set(); created = 0; retired = 0
        for tr in tracks:
            hypothesis = hypotheses[tr]; tid = int(tr.id)
            if hypothesis:
                tr.append(updater.update(hypothesis)); assigned.add(hypothesis.measurement)
                missed[tid] = 0; r = hypothesis.measurement.metadata; w,h = r['tlwh'][2:]
                cx,cy = float(tr.state_vector[0,0]),float(tr.state_vector[2,0])
                output.append([frame_index,tid,cx-w/2,cy-h/2,w,h,r['score'],-1,-1,-1])
            else:
                tr.append(hypothesis.prediction); missed[tid] += 1
                if missed[tid] > config.maximum_missed_frames:
                    del active[tid];del missed[tid];retired += 1
        for det in ds:
            if det in assigned:continue
            if len(active) >= config.maximum_active_tracks:
                raise BudgetExceeded('active track budget; no partial output accepted')
            r = det.metadata; x,y,w,h = r['tlwh']; tid = next_id; next_id += 1
            state = GaussianState([x+w/2,0.,y+h/2,0.],np.diag([config.position_variance,config.velocity_variance,config.position_variance,config.velocity_variance]),timestamp=timestamp)
            active[tid] = Track([state], id=str(tid)); missed[tid]=0;created+=1
            output.append([frame_index,tid,x,y,w,h,r['score'],-1,-1,-1])
        trace.append({'frame':frame_index,'input_detections':len(records),'admitted_detections':len(ds),
                      'associations':len(assigned),'births':created,'retired':retired,'active_tracks':len(active),
                      'empty_observation':not records})
    output.sort(key=lambda r:(r[0],r[1]))
    return {'schema':SCHEMA,'sequence':asdict(info),'config':asdict(config),'config_digest':digest(asdict(config)),
            'output_rows':output,'frame_trace':trace,'native':'STONE_SOUP_KALMAN_GNN',
            'scope':{'role':'COMPARATOR_ONLY','ground_truth_used':False,'detector_executed':False,
             'checkpoint_used':False,'units':'pixels','clock':'NOMINAL_SEQINFO_RATE_ARBITRARY_ORIGIN',
             'measurement_noise_calibrated':False,'posterior_owner_authority':False,
             'programme_release':'DENY_FULL_RELEASE'}}


def mot_result_bytes(rows, info: SequenceInfo):
    seen=set(); result=[]
    for row in rows:
        if len(row)!=10 or not all(type(v) in (int,float) and math.isfinite(v) for v in row):
            raise Refusal('invalid tracker output')
        f,tid,x,y,w,h,*_=row
        if int(f)!=f or not 1<=f<=info.frames or int(tid)!=tid or tid<1 or w<=0 or h<=0 or (f,tid) in seen:
            raise Refusal('invalid or duplicate tracker frame/id')
        seen.add((f,tid))
        result.append(','.join(str(int(v)) if i in (0,1,7,8,9) else format(v,'.12g') for i,v in enumerate(row)))
    return ('\n'.join(result)+ ('\n' if result else '')).encode()


@contextmanager
def numpy_legacy_dtypes():
    """Legacy pinned TrackEval uses removed dtype spellings; no metric math altered.

    Run in an isolated evaluator process, not in a concurrent shared interpreter.
    """
    added={}
    for name,value in (('float',float),('int',int)):
        if name not in np.__dict__:added[name]=value;setattr(np,name,value)
    try:yield
    finally:
        for name in added:delattr(np,name)


def evaluate_trackeval(native_path,native_manifest,gt_root,trackers_root,sequence_info,
                       *,tracker_name='stonesoup',do_preproc=True):
    if type(do_preproc) is not bool or not re.fullmatch(r'[A-Za-z0-9_-]+',tracker_name):
        raise Refusal('evaluator configuration')
    native_root(native_path,'trackeval',native_manifest)
    from trackeval.datasets import MotChallenge2DBox
    from trackeval.metrics import HOTA, CLEAR, Identity
    seqs={s.name:s.frames for s in sequence_info}
    if len(seqs)!=len(sequence_info) or not seqs:raise Refusal('evaluation sequence identities')
    with numpy_legacy_dtypes():
        data=MotChallenge2DBox({'GT_FOLDER':str(gt_root),'TRACKERS_FOLDER':str(trackers_root),
            'TRACKERS_TO_EVAL':[tracker_name],'BENCHMARK':'MOT17','SPLIT_TO_EVAL':'train',
            'SEQ_INFO':seqs,'SKIP_SPLIT_FOL':True,'PRINT_CONFIG':False,'DO_PREPROC':do_preproc})
        methods=[HOTA(),CLEAR({'PRINT_CONFIG':False}),Identity({'PRINT_CONFIG':False})]
        per={}; counts={}
        for seq in seqs:
            raw=data.get_raw_seq_data(tracker_name,seq)
            clean=data.get_preprocessed_seq_data(raw,'pedestrian')
            per[seq]={m.get_name():m.eval_sequence(clean) for m in methods}
            counts[seq]={k:int(clean[k]) for k in ('num_timesteps','num_gt_dets','num_tracker_dets','num_gt_ids','num_tracker_ids')}
        combined={m.get_name():plain(m.combine_sequences({s:per[s][m.get_name()] for s in seqs})) for m in methods}
    return {'schema':'U08_NATIVE_TRACKEVAL_RESULT_V1','sequences':plain(per),'counts':counts,'combined':combined,
            'do_preproc':do_preproc,'compatibility':'REMOVED_NUMPY_FLOAT_INT_NAMES_ONLY_IN_EVALUATOR_PROCESS',
            'scope':'NATIVE_BENCHMARK_EVALUATION_NOT_FFBBP_POSTERIOR_OR_SCIENTIFIC_ACCEPTANCE'}
