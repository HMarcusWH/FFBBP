"""Strict calibrated scan protocol and finite-set canonicalization.

An empty *active* scan contributes missed-detection and clutter-void likelihood.
An inactive scan means no measurement opportunity, not an empty detection set.
Epochs are discrete calibrated transitions, not arbitrary wall-clock durations.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
import math, csv, json
from pathlib import Path
import numpy as np
from .common import Refusal,digest

@dataclass(frozen=True)
class Scan:
    epoch:int
    event_time:float
    source_id:str
    event_id:str
    marks:tuple[tuple[float,...],...]
    active:bool=True
    partition:str='EXPERIMENT'
    calibration_id:str='synthetic-v1'
    detection_scale:float=1.
    clutter_scale:float=1.
    extra_covariance:tuple[tuple[float,...],...]|None=None
    revision:int=0
    clock_uncertainty:float=0.
    units:str='calibrated'
    def __post_init__(self):
        if type(self.epoch) is not int or self.epoch<0 or type(self.revision) is not int or self.revision<0:raise Refusal('epoch/revision')
        if not all(math.isfinite(float(v)) for v in (self.event_time,self.clock_uncertainty,self.detection_scale,self.clutter_scale)):raise Refusal('nonfinite metadata')
        if self.clock_uncertainty<0 or not 0<=self.detection_scale<=1 or self.clutter_scale<0:raise Refusal('metadata range')
        if type(self.active) is not bool or (not self.active and self.marks):raise Refusal('inactive scan cannot contain observations')
        if self.partition not in ('TRAIN','SELECT','CONFIRM','AUDIT','EXPERIMENT'):raise Refusal('partition')
        for s in (self.source_id,self.event_id,self.calibration_id,self.units):
            if not isinstance(s,str) or not s or len(s)>256:raise Refusal('missing/oversized provenance')
        rows=tuple(tuple(float(v) for v in row) for row in self.marks)
        if any(not r or any(not math.isfinite(v) for v in r) for r in rows):raise Refusal('invalid mark')
        if rows and len({len(r) for r in rows})!=1:raise Refusal('inconsistent mark dimension')
        # Coincident numeric marks can be separate events; no identity is inferred.
        object.__setattr__(self,'marks',tuple(sorted(rows)))
        if self.extra_covariance is not None:
            a=np.asarray(self.extra_covariance,float)
            if a.ndim!=2 or a.shape[0]!=a.shape[1] or not np.all(np.isfinite(a)) or not np.allclose(a,a.T) or np.linalg.eigvalsh(a).min() < -1e-12:raise Refusal('extra covariance must be PSD')
            if rows and a.shape[0]!=len(rows[0]):raise Refusal('covariance dimension')
            object.__setattr__(self,'extra_covariance',tuple(map(tuple,a)))
    @property
    def digest(self):return digest(asdict(self))
    def to_dict(self):return asdict(self)
    @classmethod
    def from_dict(cls,d):
        if not isinstance(d,dict):raise Refusal('scan must be an object')
        try:return cls(**d)
        except (TypeError,ValueError) as e:raise Refusal('invalid scan: '+str(e)) from e


def validate_sequence(scans,model):
    if not scans:raise Refusal('empty observation sequence')
    events=set();source_epochs=set();last=-math.inf
    for t,s in enumerate(scans):
        if s.epoch!=t:raise Refusal('epochs must be contiguous from zero; insert explicit inactive scans for outages')
        if s.event_time<last:raise Refusal('event times must be chronological')
        if t and s.event_time==last:raise Refusal('same-time reports cannot be flattened into separate physical epochs; use PhysicalEpoch / multisensor_group')
        if t and s.source_id!=scans[t-1].source_id:
            previous=scans[t-1]
            if s.event_time-s.clock_uncertainty <= previous.event_time+previous.clock_uncertainty:
                raise Refusal('overlapping cross-source clock uncertainty requires a qualified PhysicalEpoch time model')
        if s.event_id in events:raise Refusal('duplicate event id')
        if any(len(y)!=model.M for y in s.marks):raise Refusal('mark dimension does not match model')
        if s.extra_covariance is not None and np.shape(s.extra_covariance)!=(model.M,model.M):raise Refusal('covariance dimension')
        events.add(s.event_id);last=s.event_time
    if len(model.birth)>1 and len(model.birth)!=len(scans):raise Refusal('explicit birth schedule horizon mismatch')


def load_jsonl(path):
    out=[]
    with Path(path).open() as f:
        for line in f:
            if line.strip():out.append(Scan.from_dict(json.loads(line)))
    return out

def write_jsonl(path,scans):
    Path(path).write_text(''.join(json.dumps(s.to_dict(),sort_keys=True,allow_nan=False)+'\n' for s in scans))


def calibrated_csv(path,calibration:dict):
    """Real CSV measurement adapter: known affine calibration and noise law.

Rows describe scan opportunities, including empty/inactive scans. marks is a JSON
list, not flattened identities. Calibration must be from TRAIN/independent lab,
with hashes and units explicitly supplied. Data authenticity remains external.
"""
    needed={'id','source_id','input_units','output_units','matrix','offset','covariance','clock_offset','clock_uncertainty','max_clock_uncertainty','source_sha256','partition'}
    if set(calibration)!=needed or calibration['partition']!='TRAIN':raise Refusal('calibration must be frozen TRAIN-only with complete schema')
    import hashlib
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=calibration['source_sha256']:raise Refusal('CSV source hash mismatch')
    A=np.asarray(calibration['matrix'],float);b=np.asarray(calibration['offset'],float);C=np.asarray(calibration['covariance'],float)
    if A.ndim!=2 or b.shape!=(A.shape[0],) or C.shape!=(A.shape[1],A.shape[1]) or not np.all(np.isfinite(A)) or not np.all(np.isfinite(b)) or not np.allclose(C,C.T) or np.linalg.eigvalsh(C).min()<-1e-12:raise Refusal('calibration dimensions/covariance')
    if float(calibration['clock_uncertainty'])>float(calibration['max_clock_uncertainty']):raise Refusal('clock uncertainty exceeds epoch admission')
    result=[]
    for row in csv.DictReader(raw.decode().splitlines()):
        if row['units']!=calibration['input_units']:raise Refusal('input units')
        if row['active'] not in ('true','false'):raise Refusal('active must be true or false')
        marks=json.loads(row['marks']);output=[]
        for y in marks:
            y=np.asarray(y,float)
            if y.shape!=(A.shape[1],):raise Refusal('raw mark dimension')
            output.append(tuple(A@y+b))
        result.append(Scan(int(row['epoch']),float(row['event_time'])+float(calibration['clock_offset']),calibration['source_id'],row['event_id'],tuple(output),active=row['active']=='true',partition=row['partition'],calibration_id=calibration['id'],extra_covariance=tuple(map(tuple,A@C@A.T)),clock_uncertainty=float(calibration['clock_uncertainty']),units=calibration['output_units']))
    return sorted(result,key=lambda x:(x.epoch,x.event_id))
