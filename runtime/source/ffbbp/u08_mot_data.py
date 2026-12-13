"""Bounded MOT17 artifact intake; pixels and local track IDs are NOT latent evidence.

The public-detection worker view never includes evaluator labels or tracker outputs.
Filesystem separation is a data-flow contract, not hostile-worker OS confinement.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path, PurePosixPath
import configparser, csv, hashlib, io, json, math, os, re, stat, zipfile
from ffbbp.common import Refusal, BudgetExceeded, digest, write_json

PROFILE = 'U08_MOT17_RESEARCH_EVALUATION_V1'
ROLES = ('PUBLIC_DETECTIONS', 'REFERENCE_TRACKS', 'EVALUATOR_TRUTH')
NAME = re.compile(r'^MOT17-(?:0[1-9]|1[0-4])-(?:DPM|FRCNN|SDP)$')


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require_sha(value: str) -> str:
    if type(value) is not str or re.fullmatch('[0-9a-f]{64}', value) is None:
        raise Refusal('an externally supplied SHA256 is required')
    return value


def _integer(v: str | float, name: str, minimum: int, maximum: int) -> int:
    try:
        x = float(v)
    except (TypeError, ValueError, OverflowError) as exc:
        raise Refusal(name + ': invalid integer') from exc
    if not math.isfinite(x) or x != int(x) or not minimum <= x <= maximum:
        raise Refusal(name + ': integer out of admitted range')
    return int(x)


@dataclass(frozen=True)
class Sequence:
    name: str
    frames: int
    width: int
    height: int
    nominal_fps: int

    def __post_init__(self):
        if type(self.name) is not str or NAME.fullmatch(self.name) is None:
            raise Refusal('unsupported or unsafe MOT17 sequence name')
        for key, maximum in [('frames',10000), ('width',20000), ('height',20000), ('nominal_fps',1000)]:
            value=getattr(self,key)
            if type(value) is not int or not 1 <= value <= maximum:
                raise Refusal(key + ': outside bounded sequence contract')

    @classmethod
    def from_ini(cls, raw: bytes, expected_name: str) -> 'Sequence':
        if len(raw)>16384: raise BudgetExceeded('sequence metadata byte limit')
        try:
            ini=configparser.ConfigParser(interpolation=None,strict=True)
            ini.read_string(raw.decode('utf-8-sig'))
            s=ini['Sequence']
            if s['name']!=expected_name or s.get('imDir')!='img1' or s.get('imExt')!='.jpg':
                raise Refusal('sequence identity or image-layout mismatch')
            return cls(s['name'],_integer(s['seqLength'],'frames',1,10000),
                _integer(s['imWidth'],'width',1,20000),_integer(s['imHeight'],'height',1,20000),
                _integer(s['frameRate'],'fps',1,1000))
        except (KeyError,UnicodeError,configparser.Error) as exc:
            raise Refusal('invalid sequence metadata') from exc

    @property
    def physical_sequence(self) -> str:
        return self.name.rsplit('-',1)[0]


@dataclass(frozen=True)
class MOTTable:
    role: str
    sequence: Sequence
    raw_sha256: str
    rows: tuple[tuple[float,...],...]

    def worker_view(self) -> dict:
        if self.role!='PUBLIC_DETECTIONS':
            raise Refusal('truth and reference-track roles may not enter a detector/association worker')
        frames=[[] for _ in range(self.sequence.frames)]
        for row in self.rows:
            # 1-based top-left -> 0-based half-open XYXY; no clipping/+1 area.
            x,y,w,h=row[2:6]; frame=int(row[0])
            frames[frame-1].append({'xyxy':[x-1,y-1,x-1+w,y-1+h], 'detector_score':row[6]})
        result={'schema':'U08_PUBLIC_DETECTION_VIEW_V1','profile':PROFILE,
            'role':self.role,'sequence':asdict(self.sequence),'source_sha256':self.raw_sha256,
            'coordinate_system':'ZERO_BASED_HALF_OPEN_PIXEL_XYXY',
            'frames':[{'frame':i+1,'nominal_time_seconds':i/self.sequence.nominal_fps,
                       'detections':ds} for i,ds in enumerate(frames)],
            'scope':{'truth_included':False,'global_entity_ids_created':False,
                'detector_score_is_probability':False,'clock_calibrated':False,
                'raw_images_present':False,'posterior_evidence_admitted':False,
                'source_independence_established':False,'production_authorized':False}}
        result['content_digest']=digest(result)
        return result


def parse_table(raw: bytes, sequence: Sequence, role: str, *, expected_sha256: str,
                max_rows: int=1000000, max_bytes: int=100000000) -> MOTTable:
    if role not in ROLES: raise Refusal('unknown artifact role')
    if type(max_rows)is not int or max_rows<1 or type(max_bytes)is not int or max_bytes<1:
        raise Refusal('invalid input budgets')
    if type(raw)is not bytes: raise Refusal('raw bytes required')
    if len(raw)>max_bytes: raise BudgetExceeded('input byte limit')
    if sha256(raw)!=require_sha(expected_sha256): raise Refusal('artifact byte identity changed')
    columns=(9,) if role=='EVALUATOR_TRUTH' else ((7,10) if role=='PUBLIC_DETECTIONS' else (10,))
    rows=[]; seen=set()
    try:
        text=raw.decode('utf-8-sig')
        for line in csv.reader(io.StringIO(text)):
            if not line or all(not s.strip() for s in line):continue
            if len(rows)>=max_rows:raise BudgetExceeded('row limit')
            if len(line) not in columns:raise Refusal('role-specific column count')
            row=tuple(float(s.strip()) for s in line)
            if not all(math.isfinite(v) for v in row):raise Refusal('nonfinite table entry')
            frame=_integer(row[0],'frame',1,sequence.frames)
            # MOT ground-truth files may be identity-major. Preserve byte/row order;
            # worker views group by the explicit frame number, never row position.
            if any(abs(v)>1e7 for v in row[2:6]) or row[4]<=0 or row[5]<=0:
                raise Refusal('invalid or unbounded bounding box')
            if role=='PUBLIC_DETECTIONS':
                if row[1]!=-1:raise Refusal('detections cannot supply entity identities')
            else:
                # Archived reference outputs use ID zero; treat all nonnegative IDs as
                # opaque sequence-local labels, exactly as the retained native reader.
                entity=_integer(row[1],'sequence-local identity',0,10000000)
                if (frame,entity) in seen:raise Refusal('duplicate frame/identity')
                seen.add((frame,entity))
            if role=='EVALUATOR_TRUTH':
                if row[6] not in (0.,1.):raise Refusal('invalid truth inclusion flag')
                _integer(row[7],'truth class',1,13)
                if not 0<=row[8]<=1:raise Refusal('invalid truth visibility')
            elif len(row)==10 and row[7:]!=(-1.,-1.,-1.):
                raise Refusal('this 2D profile does not admit supplied 3D coordinates')
            rows.append(row)
    except (ValueError,OverflowError,UnicodeError,csv.Error) as exc:
        if isinstance(exc,Refusal):raise
        raise Refusal('invalid numeric MOT table') from exc
    return MOTTable(role,sequence,expected_sha256,tuple(rows))


class CheckedArchive:
    """Read-only, size-bounded ZIP view. Never extracts arbitrary archive paths."""
    def __init__(self,path: str|Path,expected_sha256: str, *, max_bytes:int=100000000,
                 max_member_bytes:int=100000000,max_total_bytes:int=500000000):
        self.path=Path(path)
        if self.path.is_symlink() or not self.path.is_file():raise Refusal('regular archive file required')
        if self.path.stat().st_size>max_bytes:raise BudgetExceeded('archive byte limit')
        self.raw=self.path.read_bytes()
        if sha256(self.raw)!=require_sha(expected_sha256):raise Refusal('archive identity mismatch')
        self.z=zipfile.ZipFile(io.BytesIO(self.raw));self.pin=expected_sha256
        names=self.z.namelist()
        if len(names)>50000 or len(set(names))!=len(names):raise Refusal('duplicate/excessive archive entries')
        if sum(i.file_size for i in self.z.infolist())>max_total_bytes:raise BudgetExceeded('expanded byte limit')
        for info in self.z.infolist():
            n=info.filename;p=PurePosixPath(n)
            if p.is_absolute() or '..' in p.parts or '\\' in n or ':' in n or '\x00' in n:
                raise Refusal('unsafe archive member path')
            if stat.S_ISLNK(info.external_attr>>16):raise Refusal('archive symlink refused')
            if info.file_size>max_member_bytes:raise BudgetExceeded('expanded member limit')
            if info.flag_bits&1:raise Refusal('encrypted archive member')
        self.names=set(names)

    def read(self,member:str)->bytes:
        if member not in self.names:raise Refusal('required source member absent: '+member)
        return self.z.read(member)


def prepare_mot17(labels: CheckedArchive, tracks: CheckedArchive, sequences: list[str],
                  output: str|Path, *, data_kind: str='ARCHIVED_THIRD_PARTY_MOT17_OUTPUTS') -> dict:
    """Prepare DEVELOPMENT/evaluation-only materials; never a held-out test claim.

    The labels archive contains test metadata but no test truth. Only training
    sequences with actual truth and independently supplied tracker outputs pass.
    """
    if data_kind not in ('ARCHIVED_THIRD_PARTY_MOT17_OUTPUTS','SYNTHETIC_CONTRACT_FIXTURE'):
        raise Refusal('unadmitted data origin')
    if not sequences or len(sequences)>21 or len(set(sequences))!=len(sequences):
        raise Refusal('bounded unique training sequence selection required')
    root=Path(output)
    if root.exists():raise Refusal('output must be a new directory')
    entries=[];files={};views={}
    # Validate every input before writing anything. Output has no copied images.
    for name in sequences:
        if NAME.fullmatch(name) is None:raise Refusal('unsafe sequence')
        ini=labels.read(f'train/{name}/seqinfo.ini');seq=Sequence.from_ini(ini,name)
        gt=labels.read(f'train/{name}/gt/gt.txt')
        det=labels.read(f'train/{name}/det/det.txt');pred=tracks.read(name+'.txt')
        tables={r:parse_table(b,seq,r,expected_sha256=sha256(b)) for r,b in
                [('PUBLIC_DETECTIONS',det),('REFERENCE_TRACKS',pred),('EVALUATOR_TRUTH',gt)]}
        views[name]=tables['PUBLIC_DETECTIONS'].worker_view()
        assets={f'worker_input/{name}/seqinfo.ini':(ini,'SEQUENCE_METADATA'),
                f'worker_input/{name}/det.txt':(det,'PUBLIC_DETECTIONS'),
                f'evaluator_only/gt/{name}/seqinfo.ini':(ini,'SEQUENCE_METADATA'),
                f'evaluator_only/gt/{name}/gt/gt.txt':(gt,'EVALUATOR_TRUTH'),
                f'evaluator_only/trackers/ARCHIVED_REFERENCE/data/{name}.txt':(pred,'REFERENCE_TRACKS')}
        for rel,(raw,role) in assets.items():files[rel]=(raw,role)
        entries.append({'sequence':asdict(seq),'physical_sequence':seq.physical_sequence,
                        'rows':{r:len(t.rows) for r,t in tables.items()},
                        'hashes':{r:t.raw_sha256 for r,t in tables.items()}})
    for name,view in views.items():
        raw=(json.dumps(view,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
        files[f'worker_input/{name}/frames.json']=(raw,'PUBLIC_DETECTION_VIEW')
    root.mkdir(parents=True)
    for rel,(raw,_) in files.items():
        q=root/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(raw)
    manifest={'schema':'U08_MOT_BUNDLE_V1','profile':PROFILE,'data_use':'DEVELOPMENT_REPLAY_ONLY',
        'sequences':entries,'archives':{'labels':labels.pin,'reference_tracks':tracks.pin},
        'data_kind':data_kind,
        'files':{rel:{'sha256':sha256(raw),'role':role,'bytes':len(raw)} for rel,(raw,role) in files.items()},
        'rights':{'local_user_supplied_review':True,'commercial_use_authorized':False,
                  'sequence_specific_rights_independently_accepted':False,'dataset_redistribution_authorized':False},
        'scope':{'held_out_scientific_confirmation':False,'raw_image_detector_execution':False,
                 'new_tracker_execution':False,'hostile_worker_isolation':False,
                 'source_measurement_calibration':False,'programme_release':'DENY_FULL_RELEASE'}}
    manifest['content_digest']=digest(manifest);write_json(root/'bundle.json',manifest)
    return manifest


def verify_bundle(root: str|Path, expected_digest: str) -> dict:
    root=Path(root)
    try: m=json.loads((root/'bundle.json').read_text())
    except (OSError,ValueError) as exc:raise Refusal('invalid bundle') from exc
    saved=m.pop('content_digest',None)
    if saved!=expected_digest or digest(m)!=saved:raise Refusal('bundle manifest identity changed')
    m['content_digest']=saved
    if m.get('profile')!=PROFILE or m.get('data_use')!='DEVELOPMENT_REPLAY_ONLY':raise Refusal('unadmitted bundle profile')
    actual={str(p.relative_to(root)).replace(os.sep,'/') for p in root.rglob('*') if p.is_file()}
    if actual != set(m['files']) | {'bundle.json'}:raise Refusal('bundle file membership changed')
    if m.get('data_kind') not in ('ARCHIVED_THIRD_PARTY_MOT17_OUTPUTS','SYNTHETIC_CONTRACT_FIXTURE'):
        raise Refusal('unadmitted data origin')
    if m.get('rights',{}).get('commercial_use_authorized') is not False or m.get('scope',{}).get('programme_release')!='DENY_FULL_RELEASE':
        raise Refusal('unaccepted rights or release promotion')
    for rel,entry in m['files'].items():
        parts=PurePosixPath(rel)
        if parts.is_absolute() or '..' in parts.parts or '\\' in rel:raise Refusal('unsafe bundle path')
        path=root/rel
        if any(p.is_symlink() for p in [path,*path.parents] if p!=root.parent):raise Refusal('bundle symlink refused')
        if not path.is_file() or path.stat().st_size!=entry['bytes'] or sha256(path.read_bytes())!=entry['sha256']:
            raise Refusal('bundle input changed: '+rel)
        role=entry['role']
        if rel.startswith('worker_input/') and role not in ('PUBLIC_DETECTIONS','PUBLIC_DETECTION_VIEW','SEQUENCE_METADATA'):
            raise Refusal('evaluator material in worker input')
    return m
