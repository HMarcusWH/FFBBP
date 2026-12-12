"""Bounded exact-enumeration (binary64) H/G finite reference.

This is a distinct, discrete *categorical-count* observation model.  It is NOT
an extension of the frozen continuous-mark Janossy B16 result, not a general
PMBM implementation, and not a real-domain fitted/calibrated detector.

There is exactly one physical/field transition per PhysicalEpoch; each active
independent sensor contributes one normalized count-vector likelihood. A
current posterior retains joint uncertainty in existence, location, exclusive
group partitions, and a (possibly multi-coordinate) shared finite field.

Data custody and timing are explicit. Unknown source availability, positive
clock uncertainty, undeclared sensor dependence, inconsistent revision state,
and unsupported measurement families fail closed.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from functools import lru_cache
from itertools import product
from collections import Counter
from typing import Literal
import copy
import math

from .common import Refusal, BudgetExceeded, NumericInconclusive, digest

MEASURE = 'CATEGORICAL_COUNT_POISSON_V1'
AVAILABILITY = ('ACTIVE', 'INACTIVE', 'UNKNOWN')


def _prob(p, name):
    if type(p) not in (int, float) or not math.isfinite(float(p)) or not 0 <= p <= 1:
        raise Refusal(name + ' must be a finite probability')
    return float(p)


def _finite(x, name):
    if type(x) not in (int, float) or not math.isfinite(float(x)):
        raise Refusal(name + ' must be finite')
    return float(x)


def _distribution(values, name):
    a = tuple(_prob(x, name) for x in values)
    if not a or abs(math.fsum(a) - 1.) > 1e-11:
        raise Refusal(name + ' must sum to one')
    return a


def _sigmoid(z):
    if z >= 0:
        return 1/(1+math.exp(-z))
    v = math.exp(z)
    return v/(1+v)


def _shift_probability(p, shift):
    if p == 0 or p == 1:
        return p
    return _sigmoid(math.log(p/(1-p)) + shift)


def _identity(value):
    if not isinstance(value, str) or not value or len(value) > 256 or '\x00' in value:
        raise Refusal('non-empty bounded ID required')
    return value


def _hash(value):
    if not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
        raise Refusal('source content SHA-256 required')
    return value


@dataclass(frozen=True)
class ObservationOpportunity:
    source_id: str
    event_id: str
    status: Literal['ACTIVE', 'INACTIVE', 'UNKNOWN']
    marks: tuple[int, ...] = ()
    revision: int = 0
    source_sha256: str = '0'*64
    calibration_id: str = 'synthetic-research-v1'
    clock_uncertainty: float = 0.
    independence: str = 'CONDITIONAL_INDEPENDENT'
    reference_measure: str = MEASURE
    raw_evidence_id: str | None = None  # shared physical-origin ID for derived feature views

    def __post_init__(self):
        for key in ('source_id', 'event_id', 'calibration_id'):
            _identity(getattr(self, key))
        _hash(self.source_sha256)
        if self.raw_evidence_id is not None:_identity(self.raw_evidence_id)
        if self.source_sha256 == '0'*64:raise Refusal('source hash placeholder is not admitted')
        if type(self.revision) is not int or self.revision < 0:
            raise Refusal('revision must be nonnegative integer')
        if self.status not in AVAILABILITY:
            raise Refusal('unknown opportunity state')
        if self.independence != 'CONDITIONAL_INDEPENDENT':
            raise Refusal('shared/unmodeled sensor noise requires a joint observation law')
        if self.reference_measure != MEASURE:
            raise Refusal('observation reference measure mismatch')
        if _finite(self.clock_uncertainty, 'clock uncertainty') != 0:
            raise Refusal('time uncertainty needs a separately calibrated time likelihood')
        if not isinstance(self.marks, (tuple, list)) or any(type(x) is not int or x not in (0, 1) for x in self.marks):
            raise Refusal('categorical mark must be integer 0 or 1')
        if self.status != 'ACTIVE' and self.marks:
            raise Refusal('inactive/unknown sensor cannot contain observed marks')
        object.__setattr__(self, 'marks', tuple(sorted(self.marks)))

    @classmethod
    def from_dict(cls,raw):
        if not isinstance(raw,dict):raise Refusal('opportunity must be object')
        if set(raw)-set(cls.__dataclass_fields__):raise Refusal('unsupported opportunity fields')
        try:return cls(**raw)
        except TypeError as exc:raise Refusal('invalid opportunity schema') from exc

    @property
    def factor_digest(self):
        return digest(asdict(self))


@dataclass(frozen=True)
class PhysicalEpoch:
    epoch: int
    event_time: float
    opportunities: tuple[ObservationOpportunity, ...]
    epoch_id: str = ''

    def __post_init__(self):
        if type(self.epoch) is not int or self.epoch < 0:
            raise Refusal('physical epoch index')
        _finite(self.event_time, 'physical event time')
        if not isinstance(self.opportunities, (tuple, list)) or not self.opportunities:
            raise Refusal('physical epoch needs at least one explicitly available/absent sensor')
        a = tuple(self.opportunities)
        if any(not isinstance(x, ObservationOpportunity) for x in a):
            raise Refusal('invalid observation opportunity')
        if len({x.source_id for x in a}) != len(a):
            raise Refusal('multiple exposures for the same sensor require a joint likelihood')
        if self.epoch_id:
            _identity(self.epoch_id)
        else:
            object.__setattr__(self, 'epoch_id', f'physical_epoch:{self.epoch}')
        object.__setattr__(self, 'opportunities', tuple(sorted(a, key=lambda x: x.source_id)))

    @classmethod
    def from_dict(cls,raw):
        if not isinstance(raw,dict) or set(raw)-set(cls.__dataclass_fields__):raise Refusal('invalid physical epoch schema')
        temp=dict(raw)
        temp['opportunities']=tuple(ObservationOpportunity.from_dict(item) for item in temp.get('opportunities',()))
        try:return cls(**temp)
        except TypeError as exc:raise Refusal('invalid physical epoch fields') from exc


@dataclass(frozen=True)
class SensorLaw:
    source_id: str
    detection_by_state: tuple[float, ...]
    mark_one_by_state: tuple[float, ...]
    clutter_rate: float
    clutter_mix: tuple[float, float]
    field_gain: float = 0.

    def __post_init__(self):
        object.__setattr__(self,'detection_by_state',tuple(self.detection_by_state))
        object.__setattr__(self,'mark_one_by_state',tuple(self.mark_one_by_state))
        object.__setattr__(self,'clutter_mix',tuple(self.clutter_mix))
        _identity(self.source_id)
        if len(self.detection_by_state) != len(self.mark_one_by_state) or not self.detection_by_state:
            raise Refusal('sensor mark/state dimensions')
        tuple(_prob(x, 'detection_by_state') for x in self.detection_by_state)
        tuple(_prob(x, 'mark_one_by_state') for x in self.mark_one_by_state)
        _distribution(self.clutter_mix, 'clutter_mix')
        if _finite(self.clutter_rate, 'clutter_rate') < 0:
            raise Refusal('clutter rate must be >=0')
        _finite(self.field_gain, 'field_gain')


@dataclass(frozen=True)
class FiniteSharedSensorNuisance:
    """Normalized same-epoch common-nuisance mixture (E3 finite reference).

    One latent component u_t is sampled *once* per physical epoch, independently
    over epochs conditional on the declared field/population. All active sensor
    returns are independent only CONDITIONAL ON that common component and the
    physical world. Unavailable opportunities integrate out to probability 1.
    The profile does not model temporally correlated nuisance paths.
    """
    weights: tuple[float, ...]
    components: tuple[tuple[SensorLaw, ...], ...]
    profile_id: str = 'SENSOR_COMMON_NUISANCE_IID_FINITE_V1'

    def __post_init__(self):
        _identity(self.profile_id)
        if not isinstance(self.weights,(tuple,list)) or len(self.weights)<2 or len(self.weights)>4:
            raise Refusal('shared nuisance requires 2-4 components')
        weights=_distribution(self.weights,'nuisance mixing weights')
        if len(self.components)!=len(weights):raise Refusal('nuisance weights/components mismatch')
        source_names=None
        rows=[]
        for comp in self.components:
            comp=tuple(comp)
            if not comp or len({x.source_id for x in comp})!=len(comp):
                raise Refusal('nuisance component sensor identities')
            if any(not isinstance(x,SensorLaw) for x in comp):raise Refusal('nuisance component requires SensorLaw')
            names=tuple(sorted(x.source_id for x in comp))
            if source_names is None:source_names=names
            if names!=source_names:raise Refusal('all nuisance components need identical sensor sources')
            rows.append(tuple(sorted(comp,key=lambda x:x.source_id)))
        object.__setattr__(self,'components',tuple(rows))
        object.__setattr__(self,'weights',weights)

    @classmethod
    def from_dict(cls,raw):
        if not isinstance(raw,dict) or set(raw)-set(cls.__dataclass_fields__):
            raise Refusal('invalid finite nuisance profile')
        tmp=dict(raw)
        try:
            tmp['components']=tuple(tuple(SensorLaw(**sensor) for sensor in row) for row in tmp['components'])
            return cls(**tmp)
        except (KeyError,TypeError) as exc:raise Refusal('invalid finite nuisance sensor law') from exc

    @property
    def profile_digest(self):return digest(asdict(self))

    def validate_for_model(self,model):
        expected=set(model.sensor_map)
        for comp in self.components:
            if {x.source_id for x in comp}!=expected:raise Refusal('nuisance profile/model sensor mismatch')
            if any(len(x.detection_by_state)!=model.state_count for x in comp):
                raise Refusal('nuisance sensor/physical state dimensions')


Partition = tuple[tuple[int, ...], ...]
WorldState = tuple[int, tuple[int, ...], Partition]


def canonical_partition(blocks) -> Partition:
    rows = tuple(sorted((tuple(sorted(b)) for b in blocks), key=lambda x: (x[0], x)))
    if any(not b for b in rows):
        raise Refusal('empty group block')
    members = [i for b in rows for i in b]
    if len(members) != len(set(members)):
        raise Refusal('exclusive group partition overlaps')
    return rows


@lru_cache(maxsize=None)
def all_partitions(members: tuple[int, ...]) -> tuple[Partition, ...]:
    members = tuple(sorted(members))
    if not members:
        return ((),)
    head, rest = members[0], members[1:]
    result = set()
    for remainder in all_partitions(rest):
        result.add(canonical_partition(((head,),)+remainder))
        for i, block in enumerate(remainder):
            new = tuple(x for j, x in enumerate(remainder) if i != j)+(block+(head,),)
            result.add(canonical_partition(new))
    return tuple(sorted(result))


def _cogroup(part: Partition, a: int, b: int):
    return any(a in block and b in block for block in part)


@dataclass(frozen=True)
class FiniteGroupFieldModel:
    entity_ids: tuple[str, ...]
    field_values: tuple[tuple[float, ...], ...]
    field_initial: tuple[float, ...]
    field_transition: tuple[tuple[float, ...], ...]
    state_count: int
    birth_probability: tuple[float, ...]
    birth_state: tuple[float, ...]
    survival_probability: tuple[float, ...]
    motion_transition: tuple[tuple[float, ...], ...]
    response_weights: tuple[tuple[float, ...], ...]
    sensors: tuple[SensorLaw, ...]
    group_inertia: float = 0.5
    group_same_state: float = 0.5
    group_motion_coupling: float = 0.0
    birth_field_gain: float = 0.0
    survival_field_gain: float = 0.0
    motion_field_gain: float = 0.0
    model_id: str = 'FINITE_HG_RESEARCH_V1'

    def __post_init__(self):
        for key in ('entity_ids','field_values','field_transition','motion_transition','response_weights'):
            value=getattr(self,key)
            object.__setattr__(self,key,tuple(tuple(row) for row in value) if key!='entity_ids' else tuple(value))
        for key in ('field_initial','birth_probability','birth_state','survival_probability'):
            object.__setattr__(self,key,tuple(getattr(self,key)))
        object.__setattr__(self,'sensors',tuple(self.sensors))
        _identity(self.model_id)
        n = len(self.entity_ids)
        if not 1 <= n <= 3 or len(set(self.entity_ids)) != n:
            raise Refusal('bounded group reference supports 1 to 3 unique entities')
        for v in self.entity_ids:
            _identity(v)
        if type(self.state_count) is not int or not 1 <= self.state_count <= 3:
            raise Refusal('reference supports 1-3 categorical physical states')
        s = len(self.field_values)
        if not 1 <= s <= 4:
            raise Refusal('reference supports 1-4 finite field configurations')
        k = len(self.field_values[0])
        if k < 1 or k > 3 or any(len(row)!=k or any(not math.isfinite(float(x)) for x in row) for row in self.field_values):
            raise Refusal('finite field dimensions')
        _distribution(self.field_initial, 'field_initial')
        if len(self.field_initial)!=s or len(self.field_transition)!=s:
            raise Refusal('field transition shape')
        for row in self.field_transition:
            if len(row)!=s: raise Refusal('field transition shape')
            _distribution(row, 'field transition')
        if len(self.birth_probability)!=n or len(self.survival_probability)!=n or len(self.response_weights)!=n:
            raise Refusal('slot probability/field response dimensions')
        for row in self.response_weights:
            if len(row)!=k or any(not math.isfinite(float(x)) for x in row):
                raise Refusal('field response dimensions')
        tuple(_prob(x, 'birth_probability') for x in self.birth_probability)
        tuple(_prob(x, 'survival_probability') for x in self.survival_probability)
        if len(self.birth_state)!=self.state_count:
            raise Refusal('birth state dimensions')
        _distribution(self.birth_state, 'birth state')
        if len(self.motion_transition)!=self.state_count:
            raise Refusal('motion transition dimensions')
        for row in self.motion_transition:
            if len(row)!=self.state_count:raise Refusal('motion transition dimensions')
            _distribution(row, 'motion_transition')
        if not 1<=len(self.sensors)<=3 or len({x.source_id for x in self.sensors}) != len(self.sensors):
            raise Refusal('1-3 unique sensor laws required')
        if any(len(s.detection_by_state)!=self.state_count for s in self.sensors):
            raise Refusal('sensor and physical state dimension mismatch')
        for key in ('group_inertia','group_same_state','group_motion_coupling', 'birth_field_gain','survival_field_gain','motion_field_gain'):
            _finite(getattr(self,key),key)

    @classmethod
    def from_dict(cls,raw):
        if not isinstance(raw,dict) or set(raw)!=set(cls.__dataclass_fields__):
            raise Refusal('full finite H/G model schema required')
        tmp=dict(raw)
        tmp['sensors']=tuple(SensorLaw(**sensor) for sensor in tmp['sensors'])
        try:return cls(**tmp)
        except TypeError as exc:raise Refusal('invalid finite H/G model schema') from exc

    @property
    def model_digest(self): return digest(asdict(self))

    @property
    def sensor_map(self): return {s.source_id:s for s in self.sensors}

    def response(self, i: int, f: int) -> float:
        return math.fsum(a*b for a,b in zip(self.response_weights[i],self.field_values[f]))

    def group_kernel(self, old:Partition, states:tuple[int,...]) -> dict[Partition, float]:
        live=tuple(i for i,x in enumerate(states) if x>=0)
        possible=all_partitions(live)
        # The previous partition is defined on a possibly different live set.
        # Compare only pairs surviving in both epochs; newly born slots are neutral.
        weights=[]
        for g in possible:
            consistency=0
            similarity=0
            for i in live:
                for j in live:
                    if i>=j:continue
                    was_both=any(i in block and j in block for block in old)
                    now_both=_cogroup(g,i,j)
                    if was_both==now_both: consistency+=1
                    if now_both and states[i]==states[j]:similarity+=1
            logw=self.group_inertia*consistency+self.group_same_state*similarity
            weights.append(math.exp(logw))
        z=math.fsum(weights)
        if z<=0 or not math.isfinite(z):raise NumericInconclusive('group transition normalization')
        return {g:w/z for g,w in zip(possible,weights)}

    def _slot_options(self, i:int, prev:tuple[int,...], prior_group:Partition, f:int):
        p=self.response(i,f)
        x=prev[i]
        if x<0:
            birth=_shift_probability(self.birth_probability[i],self.birth_field_gain*p)
            return ((-1,1-birth),)+tuple((y,birth*q) for y,q in enumerate(self.birth_state) if birth*q>0)
        survive=_shift_probability(self.survival_probability[i],self.survival_field_gain*p)
        logits=[]
        for y,base in enumerate(self.motion_transition[x]):
            same=sum(1 for j,z in enumerate(prev) if j!=i and z==y and _cogroup(prior_group,i,j))
            shift=self.motion_field_gain*p*(2*y/max(1,self.state_count-1)-1)+self.group_motion_coupling*same
            logits.append(0. if base==0 else base*math.exp(shift))
        z=math.fsum(logits)
        if z<=0 or not math.isfinite(z):raise NumericInconclusive('normalized interaction motion')
        return ((-1,1-survive),)+tuple((y,survive*w/z) for y,w in enumerate(logits) if survive*w>0)

    def transitions(self, previous:WorldState|None):
        if previous is None:
            prior_f=[(f,p) for f,p in enumerate(self.field_initial) if p>0]
            prior_slots=(-1,)*len(self.entity_ids);prior_group=()
        else:
            prior_f=[(f,p) for f,p in enumerate(self.field_transition[previous[0]]) if p>0]
            prior_slots,prior_group=previous[1],previous[2]
        result={}
        for f,fw in prior_f:
            opts=[self._slot_options(i,prior_slots,prior_group,f) for i in range(len(prior_slots))]
            for assignment in product(*opts):
                states=tuple(int(x) for x,_ in assignment)
                pw=fw*math.prod(w for _,w in assignment)
                if pw<=0:continue
                for group,gw in self.group_kernel(prior_group,states).items():
                    key=(f,states,group)
                    result[key]=result.get(key,0.)+pw*gw
        z=math.fsum(result.values())
        if abs(z-1.)>1e-10:raise NumericInconclusive('joint Markov kernel normalization')
        return result

    def sensor_outcomes(self, i:int, x:int, f:int, law:SensorLaw):
        det=law.detection_by_state[x]
        one=_shift_probability(law.mark_one_by_state[x],law.field_gain*self.response(i,f))
        return ((-1,1-det),(0,det*(1-one)),(1,det*one))


def _poisson_category(rate:float,k:int):
    if rate==0:
        return 1. if k==0 else 0.
    return math.exp(-rate+k*math.log(rate)-math.lgamma(k+1))


def likelihood_A(model:FiniteGroupFieldModel, world:WorldState, law:SensorLaw, marks:tuple[int,...]):
    """Independent exact combinatorial oracle: enumerate each target origin choice."""
    f, states, _=world
    live=[i for i,x in enumerate(states) if x>=0]
    seen=Counter(marks)
    z=0.
    for choices in product(*(model.sensor_outcomes(i,states[i],f,law) for i in live)):
        t=Counter(category for category,w in choices if category!=-1)
        if any(t[k]>seen[k] for k in (0,1)):continue
        p=math.prod(w for _,w in choices)
        for k in (0,1):p*=_poisson_category(law.clutter_rate*law.clutter_mix[k],seen[k]-t[k])
        z+=p
    return z


def likelihood_B(model:FiniteGroupFieldModel, world:WorldState, law:SensorLaw, marks:tuple[int,...]):
    """Different exact computation: generating-polynomial convolution and Poisson coefficients."""
    f,states,_=world
    seen=Counter(marks); n0=seen[0];n1=seen[1]
    poly={(0,0):1.}
    for i,x in enumerate(states):
        if x<0:continue
        missed,z0,z1=(v[1] for v in model.sensor_outcomes(i,x,f,law))
        expanded={}
        for (a,b),p in poly.items():
            for key,mult in (((a,b),missed),((a+1,b),z0),((a,b+1),z1)):
                if key[0]<=n0 and key[1]<=n1:
                    expanded[key]=expanded.get(key,0.)+p*mult
        poly=expanded
    return math.fsum(p*_poisson_category(law.clutter_rate*law.clutter_mix[0],n0-a)
                     *_poisson_category(law.clutter_rate*law.clutter_mix[1],n1-b)
                     for (a,b),p in poly.items())


def epoch_likelihood(model:FiniteGroupFieldModel,world:WorldState,epoch:PhysicalEpoch,algorithm='A',
                     nuisance_profile:FiniteSharedSensorNuisance|None=None):
    fn={'A':likelihood_A,'B':likelihood_B}.get(algorithm)
    if fn is None:raise Refusal('unknown independent likelihood reference')
    if nuisance_profile is not None:
        nuisance_profile.validate_for_model(model)
        total=[]
        for weight,comp in zip(nuisance_profile.weights,nuisance_profile.components):
            laws={x.source_id:x for x in comp}
            likelihood=1.
            for op in epoch.opportunities:
                if op.source_id not in laws:raise Refusal('unsupported nuisance sensor')
                if op.status=='UNKNOWN':raise Refusal('UNKNOWN availability cannot become inactive or observed-empty')
                if op.status=='ACTIVE':likelihood*=fn(model,world,laws[op.source_id],op.marks)
            total.append(weight*likelihood)
        return math.fsum(total)
    z=1.
    laws=model.sensor_map
    for opportunity in epoch.opportunities:
        if opportunity.source_id not in laws:raise Refusal('unsupported sensor law')
        if opportunity.status=='UNKNOWN':raise Refusal('UNKNOWN availability cannot become inactive or observed-empty')
        if opportunity.status=='INACTIVE':continue
        z*=fn(model,world,laws[opportunity.source_id],opportunity.marks)
    return z


class ExactGroupFieldFilter:
    """Bounded forward law over joint (field, existence, physical, group) state."""
    def __init__(self,model:FiniteGroupFieldModel,*,max_transitions=1_000_000,max_states=5000,
                 nuisance_profile:FiniteSharedSensorNuisance|None=None):
        if not isinstance(model,FiniteGroupFieldModel):raise Refusal('invalid finite joint model')
        self.model=model
        if nuisance_profile is not None:
            if not isinstance(nuisance_profile,FiniteSharedSensorNuisance):raise Refusal('nuisance profile type')
            nuisance_profile.validate_for_model(model)
        self.nuisance_profile=nuisance_profile
        self.max_transitions=max_transitions
        self.max_states=max_states
        self.posterior={}
        self.epochs=[]
        self.factors={}
        self.log_evidence=0.
        self.trace=[]
        self.revisions=[]
        self.generation=0
        self.dependency_graph_digest=None

    @property
    def complete_model_digest(self):
        return (self.model.model_digest if self.nuisance_profile is None else digest({
            'physical_model':self.model.model_digest,
            'shared_sensor_nuisance':self.nuisance_profile.profile_digest,
            'observation_measure':MEASURE}))

    def _apply(self, epoch:PhysicalEpoch, *, algorithm='A'):
        if epoch.epoch!=len(self.epochs):raise Refusal('out-of-order physical epoch requires versioned replay')
        if self.epochs and epoch.event_time<=self.epochs[-1].event_time:
            raise Refusal('physical epoch time must advance; same-time measurements belong within one epoch')
        supplied={x.source_id for x in epoch.opportunities}
        known=set(self.model.sensor_map)
        if supplied-known:raise Refusal('unsupported sensor law')
        if supplied!=known:
            raise Refusal('all configured sensors require explicit ACTIVE or INACTIVE opportunities')
        for op in epoch.opportunities:
            key=(op.source_id,op.event_id)
            if key in self.factors:
                raise Refusal('duplicate or revised observation requires idempotent retry/replay')
        predicted={}
        work=0
        sources=self.posterior.items() if self.epochs else [(None,1.)]
        for old,prior in sources:
            for new,p in self.model.transitions(old).items():
                work+=1
                if work>self.max_transitions:raise BudgetExceeded('exact transition work exceeded')
                predicted[new]=predicted.get(new,0.)+prior*p
        if len(predicted)>self.max_states:raise BudgetExceeded('finite world state count exceeded')
        updates={s:p*epoch_likelihood(self.model,s,epoch,algorithm,self.nuisance_profile) for s,p in predicted.items()}
        evidence=math.fsum(updates.values())
        if evidence<=0 or not math.isfinite(evidence):raise NumericInconclusive('zero/nonfinite observed evidence')
        new={s:p/evidence for s,p in updates.items() if p>0}
        if abs(math.fsum(new.values())-1)>1e-10:raise NumericInconclusive('posterior normalization')
        self.posterior=new
        self.log_evidence+=math.log(evidence)
        self.epochs.append(epoch)
        for op in epoch.opportunities:self.factors[(op.source_id,op.event_id)]=(op.revision,op.factor_digest,epoch.epoch)
        self.trace.append({'epoch':epoch.epoch,'factor_count':len(epoch.opportunities),'active_factors':sum(x.status=='ACTIVE' for x in epoch.opportunities),
                           'state_count':len(new),'transition_work':work,'log_predictive_density':math.log(evidence),
                           'generation':self.generation})
        return evidence

    def update(self,epoch:PhysicalEpoch,*,algorithm='A'):
        if not isinstance(epoch,PhysicalEpoch):raise Refusal('expected PhysicalEpoch')
        # A repeated *identical* epoch is a no-op, never an additional factor.
        # A changed/revised epoch requires correct() and full gated replay.
        if epoch.epoch<len(self.epochs):
            if epoch==self.epochs[epoch.epoch]:return 1.0
            raise Refusal('changed prior epoch requires versioned replay')
        snapshot=(copy.deepcopy(self.posterior),list(self.epochs),dict(self.factors),self.log_evidence,
                  list(self.trace),self.dependency_graph_digest)
        try:
            # The mathematical target owns all evidence factors. Reconstruct
            # the full active-factor ancestry before attempting an update.
            # No image-derived sibling may silently become a second sensor.
            from .evidence_graph import graph_for_epochs
            graph=graph_for_epochs(self.epochs+[epoch],self.complete_model_digest)
            evidence=self._apply(epoch,algorithm=algorithm)
            self.dependency_graph_digest=graph.graph_digest
            return evidence
        except Exception:
            (self.posterior,self.epochs,self.factors,self.log_evidence,self.trace,
             self.dependency_graph_digest)=snapshot
            raise

    def run(self,epochs,*,algorithm='A'):
        for epoch in epochs:self.update(epoch,algorithm=algorithm)
        return self.result()

    def correct(self, *, source_id:str,event_id:str,replacement:ObservationOpportunity,lag:int=3):
        """Rebuild posterior from original epochs, never multiply revised factor twice."""
        key=(source_id,event_id)
        if key not in self.factors:raise Refusal('cannot correct an unknown source event')
        old_revision,old_digest,index=self.factors[key]
        if replacement.source_id!=source_id or replacement.event_id!=event_id:
            raise Refusal('revision must preserve source event identity')
        if replacement.revision==old_revision and replacement.factor_digest==old_digest:
            return False
        if replacement.revision<=old_revision:raise Refusal('revision monotonicity/conflicting retry')
        if len(self.epochs)-1-index>lag:raise Refusal('revision exceeds admitted replay lag')
        epochs=[]
        for t,e in enumerate(self.epochs):
            if t!=index:epochs.append(e);continue
            repl=tuple(replacement if (o.source_id,o.event_id)==key else o for o in e.opportunities)
            epochs.append(PhysicalEpoch(e.epoch,e.event_time,repl,e.epoch_id))
        fresh=ExactGroupFieldFilter(self.model,max_transitions=self.max_transitions,max_states=self.max_states,
                                          nuisance_profile=self.nuisance_profile)
        fresh.generation=self.generation+1
        fresh.run(epochs)
        self.posterior=fresh.posterior;self.epochs=fresh.epochs;self.factors=fresh.factors
        self.trace=fresh.trace;self.log_evidence=fresh.log_evidence
        self.dependency_graph_digest=fresh.dependency_graph_digest
        self.revisions.append({'event_id':event_id,'source_id':source_id,'old_revision':old_revision,'new_revision':replacement.revision,
                               'old_factor_digest':old_digest,'new_factor_digest':replacement.factor_digest,
                               'generation':fresh.generation,'new_posterior_digest':digest(fresh.posterior_as_rows())})
        self.generation=fresh.generation
        return True

    def posterior_as_rows(self):
        return [{'field_index':s[0],'entity_states':s[1],'group_partition':s[2],'probability':p}
                for s,p in sorted(self.posterior.items())]

    def result(self):
        if not self.epochs:raise Refusal('no physical epochs')
        n=len(self.model.entity_ids)
        alive={i:math.fsum(p for (f,states,g),p in self.posterior.items() if states[i]>=0) for i in range(n)}
        field={str(f):math.fsum(p for (idx,states,g),p in self.posterior.items() if idx==f) for f in range(len(self.model.field_values))}
        present_partitions=sorted({g for f,states,g in self.posterior})
        groups={str(g):math.fsum(p for (f,states,gg),p in self.posterior.items() if gg==g) for g in present_partitions}
        pairwise=[]
        for i in range(n):
            for j in range(i+1,n):
                both=math.fsum(p for (f,states,g),p in self.posterior.items() if states[i]>=0 and states[j]>=0)
                shared=math.fsum(p for (f,states,g),p in self.posterior.items() if _cogroup(g,i,j))
                pairwise.append({'pair':[self.model.entity_ids[i],self.model.entity_ids[j]],
                                 'p_exist_and_cogroup':shared,'p_both_exist':both,
                                 'p_cogroup_given_both_exist':shared/both if both>0 else None})
        return {'model_id':self.model.model_id,'model_digest':self.complete_model_digest,
                'physical_model_digest':self.model.model_digest,
                'nuisance_profile_digest':None if self.nuisance_profile is None else self.nuisance_profile.profile_digest,
                'nuisance_scope':'NONE' if self.nuisance_profile is None else 'INDEPENDENT_FINITE_MIXTURE_PER_EPOCH',
                'input_digest':digest([asdict(e) for e in self.epochs]),
                'factor_lineage':[{'source_id':key[0],'event_id':key[1],'revision':value[0],
                    'factor_digest':value[1],'epoch':value[2]} for key,value in sorted(self.factors.items())],
                'status':'FINITE_JOINT_ENUMERATION_BINARY64',
                'numeric_certification':'NOT_INTERVAL_CERTIFIED','observation_measure':MEASURE,'physical_epochs':len(self.epochs),
                'sensor_opportunities':sum(len(x.opportunities) for x in self.epochs),
                'factor_dependency_graph_digest':self.dependency_graph_digest,
                'log_evidence':self.log_evidence,'field_posterior':field,
                'entity_existence':{self.model.entity_ids[i]:v for i,v in alive.items()},'group_probabilities':groups,
                'pairwise_group':pairwise,'posterior_states':len(self.posterior),
                'generation':self.generation,'trace':copy.deepcopy(self.trace),'revision_history':copy.deepcopy(self.revisions),
                'assurance':{'causal_identification':False,'general_PMBM_closure':False,'real_world_calibration':False,
                             'operational_authorization':False,'b16_certification_transferred':False}}


def demo_model(*,entity_count=2):
    if not 1<=entity_count<=3:raise Refusal('demo entity count')
    sensors=(SensorLaw('camera_a',(.7,.9),(.1,.9),.12,(.55,.45),.15),
             SensorLaw('camera_b',(.6,.8),(.2,.8),.09,(.7,.3),-.1))
    return FiniteGroupFieldModel(
        entity_ids=tuple(chr(97+i) for i in range(entity_count)),
        field_values=((-1.,.5),(.7,-.8)),field_initial=(.5,.5),field_transition=((.85,.15),(.2,.8)),
        state_count=2,birth_probability=(.75,)*entity_count,birth_state=(.5,.5),
        survival_probability=(.91,)*entity_count,motion_transition=((.8,.2),(.25,.75)),
        response_weights=((.35,.15),)*entity_count,sensors=sensors,
        group_inertia=.8,group_same_state=.5,group_motion_coupling=.35,
        birth_field_gain=.3,survival_field_gain=.1,motion_field_gain=.25,
        model_id='finite-HG-multisensor-demo-v1')
