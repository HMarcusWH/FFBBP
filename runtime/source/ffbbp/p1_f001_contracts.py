"""FFBBP F001/P1 scoped interface-contract *pilot* (NOT the final inference API).

This adds no probability law, posterior computation, scientific acceptance, or trust
root.  It provides strict, dependency-preserving boundary records for integrating
selected H/G/C/O reference families.  All source and model status must remain typed.

2026-10-28 | PRIVATE/SOFT_ONLY | additive to N34 + quarantined D24 research.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
import json
import math
import re
from typing import Optional


SCHEMA = 'FFBBP_P1_CONTRACT_V0_1'
FAMILIES = frozenset(('H', 'G', 'C', 'O', 'JOINT_HGCO'))
PROFILES = frozenset(('SCOPED_SYNTHETIC_REFERENCE', 'RESEARCH_ONLY', 'NOT_EVALUATED',
                     'QUALIFIED_REAL_PROFILE'))
PARTITIONS = frozenset(('TRAIN', 'SELECT', 'CONFIRM', 'EXTERNAL', 'ORACLE_ONLY', 'RESEARCH'))
OPPORTUNITY_STATES = frozenset(('UNAVAILABLE', 'SCHEDULED_MISSING',
     'UNKNOWN_AVAILABILITY', 'ACTIVE_EMPTY', 'ACTIVE_MARKED', 'ACTIVE_CENSORED'))


class Refusal(ValueError):
    """Typed fail-closed contract rejection, not a scientific classification."""
    def __init__(self, code: str, detail: str = ''):
        self.code = code
        super().__init__(f'{code}: {detail}' if detail else code)


def _nonempty(s, field):
    if type(s) is not str or not s or s.strip() != s or '\x00' in s:
        raise Refusal('INVALID_CONTRACT',field)
    return s


def _sha_digest(s, field):
    if type(s) is not str or re.fullmatch(r'[0-9a-f]{64}',s) is None:
        raise Refusal('INVALID_DIGEST', field)
    return s


def _nonnegative_int(x, field):
    if type(x) is not int or x < 0:
        raise Refusal('INVALID_CONTRACT',field)
    return x


def _canonical(value):
    """Deterministic, fail-closed source bytes; float bit encoding is explicit."""
    if isinstance(value,Fraction):
        return {'$rational':f'{value.numerator}/{value.denominator}'}
    if type(value) is float:
        if not math.isfinite(value):raise Refusal('NONFINITE_VALUE')
        return {'$float64':value.hex()}
    if value is None or type(value) in (str,int,bool):return value
    if type(value) in (tuple,list):return [_canonical(x) for x in value]
    if type(value) is dict:
        if not all(type(k) is str for k in value):raise Refusal('INVALID_CONTRACT','object keys')
        return {k:_canonical(v) for k,v in sorted(value.items())}
    raise Refusal('UNSUPPORTED_REPRESENTATION', type(value).__name__)


def canonical_bytes(value):
    return json.dumps(_canonical(value),sort_keys=True,separators=(',',':'),
                      ensure_ascii=False,allow_nan=False).encode('utf8')


def digest(value):return sha256(canonical_bytes(value)).hexdigest()


def exposure_fraction(text):
    if text is None:return None
    if type(text) is not str or not re.fullmatch(r'(0|[1-9][0-9]*)(?:/[1-9][0-9]*)?',text):
        raise Refusal('EXPOSURE_INVALID','use exact nonnegative rational a/b')
    q=Fraction(text)
    if q<0:raise Refusal('EXPOSURE_INVALID')
    return q


@dataclass(frozen=True)
class SourceDescriptor:
    source_id:str
    revision_id:str
    byte_root_sha256:str
    source_class:str     # SYNTHETIC | REAL | DERIVED | ORACLE
    partition:str
    rights_status:str   # GRANTED | BLOCKED | UNASSESSED
    calibration_id:Optional[str]=None
    is_truth_bearing:bool=False

    def __post_init__(self):
        for k in ('source_id','revision_id'):_nonempty(getattr(self,k),k)
        _sha_digest(self.byte_root_sha256,'byte_root_sha256')
        if self.source_class not in ('SYNTHETIC','REAL','DERIVED','ORACLE'):
            raise Refusal('INVALID_CONTRACT','source_class')
        if self.partition not in PARTITIONS:raise Refusal('INVALID_CONTRACT','partition')
        if self.rights_status not in ('GRANTED','BLOCKED','UNASSESSED'):
            raise Refusal('INVALID_CONTRACT','rights_status')
        if self.calibration_id is not None:_nonempty(self.calibration_id,'calibration_id')
        if type(self.is_truth_bearing) is not bool:raise Refusal('INVALID_CONTRACT','truth flag')
        if self.source_class=='REAL' and (self.rights_status!='GRANTED' or self.calibration_id is None):
            raise Refusal('SOURCE_NOT_ADMITTED','real source requires rights and calibration')
        if self.source_class=='ORACLE' and self.partition!='ORACLE_ONLY':
            raise Refusal('EVALUATION_LEAKAGE','oracle partition')
        if self.is_truth_bearing and self.partition not in ('ORACLE_ONLY','TRAIN','RESEARCH'):
            raise Refusal('EVALUATION_LEAKAGE','truth-bearing confirmation/live source')


@dataclass(frozen=True)
class PhysicalEpoch:
    epoch_id:int
    physical_time_key:str
    clock_law_id:str
    source_revision_id:str
    def __post_init__(self):
        _nonnegative_int(self.epoch_id,'epoch_id')
        for k in ('physical_time_key','clock_law_id','source_revision_id'):_nonempty(getattr(self,k),k)


@dataclass(frozen=True)
class OpportunityRecord:
    opportunity_id:str
    epoch_id:int
    sensor_id:str
    channel_id:str
    status:str
    exposure:Optional[str]
    exposure_unit:Optional[str]
    reporting_law_id:str
    clock_law_id:str
    raw_event_id:Optional[str]=None
    mark_ids:tuple[str,...]=()
    exact_count:Optional[int]=None
    censored_lower_bound:Optional[int]=None

    def __post_init__(self):
        for k in ('opportunity_id','sensor_id','channel_id','reporting_law_id','clock_law_id'):
            _nonempty(getattr(self,k),k)
        _nonnegative_int(self.epoch_id,'epoch_id')
        if self.status not in OPPORTUNITY_STATES:raise Refusal('INVALID_STATUS',self.status)
        if type(self.mark_ids) is not tuple or any(type(x) is not str or not x for x in self.mark_ids):
            raise Refusal('INVALID_CONTRACT','mark_ids')
        if len(set(self.mark_ids))!=len(self.mark_ids):raise Refusal('DUPLICATE_MARKS')
        if self.raw_event_id is not None:_nonempty(self.raw_event_id,'raw_event_id')
        if self.exposure is not None:
            exposure_fraction(self.exposure)
            _nonempty(self.exposure_unit,'exposure_unit')
        elif self.exposure_unit is not None:raise Refusal('EXPOSURE_INVALID','unit without value')
        if self.exact_count is not None:_nonnegative_int(self.exact_count,'exact_count')
        if self.censored_lower_bound is not None:_nonnegative_int(self.censored_lower_bound,'censored_lower_bound')
        if self.status in ('UNAVAILABLE','SCHEDULED_MISSING','UNKNOWN_AVAILABILITY'):
            if self.mark_ids or self.exact_count is not None or self.censored_lower_bound is not None:
                raise Refusal('MISSINGNESS_CONFLATED','absence cannot carry detections')
            if self.status=='UNAVAILABLE' and self.raw_event_id is not None:
                raise Refusal('MISSINGNESS_CONFLATED','unavailable cannot be observed empty')
        elif self.raw_event_id is None:
            raise Refusal('SOURCE_NOT_ADMITTED','observed source needs event identity')
        if self.status=='ACTIVE_EMPTY':
            if self.mark_ids or self.exact_count not in (None,0) or self.censored_lower_bound is not None:
                raise Refusal('INVALID_STATUS','active empty')
        if self.status=='ACTIVE_MARKED':
            if not self.mark_ids or (self.exact_count is not None and self.exact_count!=len(self.mark_ids)) or self.censored_lower_bound is not None:
                raise Refusal('INVALID_STATUS','active marked')
        if self.status=='ACTIVE_CENSORED':
            if self.censored_lower_bound is None or self.censored_lower_bound < 1 or self.mark_ids or self.exact_count is not None:
                raise Refusal('INVALID_STATUS','active censored')
        if self.exposure is not None and exposure_fraction(self.exposure)==0:
            if (self.exact_count is not None and self.exact_count>0) or (self.censored_lower_bound is not None and self.censored_lower_bound>0):
                raise Refusal('ZERO_EXPOSURE_CONTRADICTION')


@dataclass(frozen=True)
class EpochBundle:
    epoch:PhysicalEpoch
    opportunities:tuple[OpportunityRecord,...]
    def __post_init__(self):
        if type(self.opportunities) is not tuple:raise Refusal('INVALID_CONTRACT','opportunities')
        ids=set(); channels=set()
        for o in self.opportunities:
            if not isinstance(o,OpportunityRecord) or o.epoch_id!=self.epoch.epoch_id or o.clock_law_id!=self.epoch.clock_law_id:
                raise Refusal('CLOCK_OR_EPOCH_MISMATCH')
            if o.opportunity_id in ids or (o.sensor_id,o.channel_id,o.opportunity_id) in channels:
                raise Refusal('DUPLICATE_OPPORTUNITY')
            ids.add(o.opportunity_id);channels.add((o.sensor_id,o.channel_id,o.opportunity_id))


@dataclass(frozen=True)
class FactorManifest:
    factor_id:str
    epoch_id:int
    raw_event_ids:tuple[str,...]
    source_revision_id:str
    likelihood_model_id:str
    base_measure_id:str
    shared_nuisance_id:Optional[str]=None
    joint_dependency_id:Optional[str]=None
    derived_from:tuple[str,...]=()
    def __post_init__(self):
        _nonempty(self.factor_id,'factor_id');_nonnegative_int(self.epoch_id,'epoch_id')
        for k in ('source_revision_id','likelihood_model_id','base_measure_id'):_nonempty(getattr(self,k),k)
        for k in ('raw_event_ids','derived_from'):
            v=getattr(self,k)
            if type(v) is not tuple or any(type(s) is not str or not s for s in v) or len(set(v))!=len(v):
                raise Refusal('INVALID_CONTRACT',k)
        if not self.raw_event_ids:raise Refusal('FACTOR_WITHOUT_SOURCE')
        if self.shared_nuisance_id is not None:_nonempty(self.shared_nuisance_id,'shared_nuisance_id')
        if self.joint_dependency_id is not None:_nonempty(self.joint_dependency_id,'joint_dependency_id')
        if self.shared_nuisance_id and not self.joint_dependency_id:
            raise Refusal('DEPENDENCE_UNMODELED','shared nuisance must be declared in joint block')


class FactorLedger:
    """Sole consume-once gate; no inference or multiplication happens here."""
    def __init__(self,source_revision_id:str):
        self.source_revision_id=_nonempty(source_revision_id,'source_revision_id')
        self._factors={};self._events={};self._nuisance={}
    def admit(self, factor:FactorManifest):
        if not isinstance(factor,FactorManifest):raise Refusal('INVALID_CONTRACT','factor')
        if factor.source_revision_id!=self.source_revision_id:raise Refusal('STALE_REVISION')
        if factor.factor_id in self._factors:raise Refusal('DUPLICATE_FACTOR')
        for raw in factor.raw_event_ids:
            if raw in self._events:raise Refusal('DUPLICATE_EVIDENCE',raw)
        if factor.shared_nuisance_id:
            key=(factor.epoch_id,factor.shared_nuisance_id)
            prev=self._nuisance.get(key)
            if prev is not None and prev!=factor.joint_dependency_id:
                raise Refusal('DEPENDENCE_UNMODELED','shared nuisance marginalized separately')
        self._factors[factor.factor_id]=factor
        for raw in factor.raw_event_ids:self._events[raw]=factor.factor_id
        if factor.shared_nuisance_id:self._nuisance[(factor.epoch_id,factor.shared_nuisance_id)]=factor.joint_dependency_id
    def snapshot(self):return tuple(self._factors[k] for k in sorted(self._factors))
    def commitment(self):return digest([asdict(x) for x in self.snapshot()])


@dataclass(frozen=True)
class ModelProfile:
    profile_id:str
    family:str
    source_model_id:str
    model_source_sha256:str
    base_measure_id:str
    prior_law_id:str
    transition_law_id:str
    observation_law_ids:tuple[str,...]
    clock_law_id:str
    reporting_law_id:str
    acquisition_law_id:str
    support_description:str
    units:tuple[tuple[str,str],...]
    admission_status:str
    target_quantities:tuple[str,...]
    def __post_init__(self):
        for k in ('profile_id','source_model_id','base_measure_id','prior_law_id','transition_law_id',
                  'clock_law_id','reporting_law_id','acquisition_law_id','support_description'):
            _nonempty(getattr(self,k),k)
        _sha_digest(self.model_source_sha256,'model_source_sha256')
        if self.family not in FAMILIES:raise Refusal('INVALID_CONTRACT','family')
        if self.admission_status not in PROFILES:raise Refusal('INVALID_CONTRACT','admission status')
        for k in ('observation_law_ids','target_quantities'):
            v=getattr(self,k)
            if type(v) is not tuple or not v or any(type(x) is not str or not x for x in v) or len(set(v))!=len(v):
                raise Refusal('INVALID_CONTRACT',k)
        if type(self.units) is not tuple or not self.units or any(type(x) is not tuple or len(x)!=2 or not all(type(a) is str and a for a in x) for x in self.units):
            raise Refusal('INVALID_CONTRACT','units')
        if len(set(x[0] for x in self.units))!=len(self.units):raise Refusal('INVALID_CONTRACT','duplicate unit key')
    @property
    def identity(self):return digest({'schema':SCHEMA,'profile':asdict(self)})
    def require(self,claim_class:str):
        if claim_class=='SYNTHETIC_REFERENCE' and self.admission_status=='SCOPED_SYNTHETIC_REFERENCE':return True
        if claim_class=='REAL_WORLD' and self.admission_status=='QUALIFIED_REAL_PROFILE':return True
        raise Refusal('PROFILE_NOT_QUALIFIED',f'{self.profile_id} for {claim_class}')


class EpochRegistry:
    """Prevent a second *physical* transition for co-timed sensor opportunities.

    No time sorting or uncertain-clock integration is inferred from a string key;
    model-specific time integration remains an explicit later obligation.
    """
    def __init__(self):
        self._by_epoch = {}
        self._by_time = {}
    def admit(self, bundle:EpochBundle):
        if not isinstance(bundle,EpochBundle):raise Refusal('INVALID_CONTRACT','epoch bundle')
        e=bundle.epoch
        if e.epoch_id in self._by_epoch:
            old=self._by_epoch[e.epoch_id]
            if old != e:raise Refusal('PHYSICAL_TIME_REDEFINITION')
        if e.physical_time_key in self._by_time and self._by_time[e.physical_time_key]!=e.epoch_id:
            raise Refusal('DUPLICATE_PHYSICAL_TRANSITION','same time assigned two transitions')
        self._by_epoch[e.epoch_id]=e
        self._by_time[e.physical_time_key]=e.epoch_id
    def transitions(self):
        return tuple(self._by_epoch[k] for k in sorted(self._by_epoch))
