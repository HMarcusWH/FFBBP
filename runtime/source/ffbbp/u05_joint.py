"""U05: versioned *new* finite H/G/C/O law with dynamic groups.

G uses unchanged normalized B016 population/partition transitions. The B017
variant replaces categorical influence modes with genuine continuous, two-
coordinate, nonexclusive Beta amplitudes. H uses the existing native categorical
count sensor likelihood. New C and O are a synthetic marked-count (one mark)
Poisson and scalar Gaussian measurement, conditionally independent GIVEN THE
SAME complete G/field/physical world. This is neither the R8.0 model nor a
re-interpretation of its Gaussian/Poisson-tilt oracle.

The H, C and O opportunities are not independent *unconditionally*. They
share latent field, cardinality, partition and influence responses. No real
sensor calibration or externally supported source role is implied.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import math
from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .multisensor_group import ObservationOpportunity, PhysicalEpoch, _identity, _hash
from .variable_group import VariableCardinalityGroupModel, epoch_likelihood as discrete_h
from .continuous_influence import ContinuousInfluenceGroupModel, epoch_likelihood as continuous_h

_STATES = frozenset({'ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'})
_C_MEASURE = 'U05_SYNTHETIC_SINGLE_MARK_POISSON_COUNT_V1'
_O_MEASURE = 'U05_SYNTHETIC_SCALAR_GAUSSIAN_DENSITY_V1'


def _finite(value, description, lower=None, upper=None):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise Refusal('U05 '+description+' must be finite number')
    if lower is not None and value < lower or upper is not None and value > upper:
        raise Refusal('U05 '+description+' outside declared bounds')
    return float(value)


@dataclass(frozen=True)
class CountOpportunity:
    source_id: str
    event_id: str
    status: str
    count: int | None
    exposure: float
    source_sha256: str
    revision: int = 0
    raw_evidence_id: str | None = None
    calibration_id: str = 'u05-synthetic-fixed'
    reference_measure: str = _C_MEASURE
    clock_uncertainty: float = 0.

    def __post_init__(self):
        _identity(self.source_id);_identity(self.event_id);_identity(self.calibration_id)
        _hash(self.source_sha256)
        if self.source_sha256=='0'*64:raise Refusal('U05 source placeholder')
        if self.raw_evidence_id is not None:_identity(self.raw_evidence_id)
        if self.status not in _STATES or self.reference_measure!=_C_MEASURE:
            raise Refusal('U05 C status/measure')
        if type(self.revision) is not int or self.revision<0:raise Refusal('U05 C revision')
        if _finite(self.clock_uncertainty,'C clock')!=0.:raise Refusal('U05 C clock is not calibrated')
        object.__setattr__(self,'exposure',_finite(self.exposure,'C exposure',0.,8.))
        if self.status=='ACTIVE':
            if type(self.count) is not int or not 0<=self.count<=8:
                raise Refusal('U05 C bounded observed count')
        elif self.count is not None or self.exposure!=0:
            raise Refusal('U05 missing C cannot contain count or exposure')

    @property
    def factor_digest(self):return digest(asdict(self))


@dataclass(frozen=True)
class OperatorOpportunity:
    source_id: str
    event_id: str
    status: str
    reading: float | None
    variance: float | None
    source_sha256: str
    revision: int = 0
    raw_evidence_id: str | None = None
    calibration_id: str = 'u05-synthetic-fixed'
    reference_measure: str = _O_MEASURE
    clock_uncertainty: float = 0.

    def __post_init__(self):
        _identity(self.source_id);_identity(self.event_id);_identity(self.calibration_id)
        _hash(self.source_sha256)
        if self.source_sha256=='0'*64:raise Refusal('U05 source placeholder')
        if self.raw_evidence_id is not None:_identity(self.raw_evidence_id)
        if self.status not in _STATES or self.reference_measure!=_O_MEASURE:
            raise Refusal('U05 O status/measure')
        if type(self.revision) is not int or self.revision<0:raise Refusal('U05 O revision')
        if _finite(self.clock_uncertainty,'O clock')!=0.:raise Refusal('U05 O clock is not calibrated')
        if self.status=='ACTIVE':
            object.__setattr__(self,'reading',_finite(self.reading,'O reading',-20.,20.))
            object.__setattr__(self,'variance',_finite(self.variance,'O variance',0.01,10.))
        elif self.reading is not None or self.variance is not None:
            raise Refusal('U05 missing O cannot contain reading/variance')

    @property
    def factor_digest(self):return digest(asdict(self))


@dataclass(frozen=True)
class JointEpoch:
    h: PhysicalEpoch
    c: CountOpportunity
    o: OperatorOpportunity

    def __post_init__(self):
        if not isinstance(self.h,PhysicalEpoch) or not isinstance(self.c,CountOpportunity) or not isinstance(self.o,OperatorOpportunity):
            raise Refusal('U05 typed H/C/O epoch required')
        ops=list(self.h.opportunities)+[self.c,self.o]
        if len({x.source_id for x in ops})!=len(ops):
            raise Refusal('U05 separate source identities required')
        if len({(x.source_id,x.event_id) for x in ops})!=len(ops):
            raise Refusal('U05 duplicated factor key')
        roots=[x.raw_evidence_id for x in ops if x.raw_evidence_id is not None]
        if len(set(roots))!=len(roots):
            raise Refusal('U05 shared raw-origin evidence requires dependent joint likelihood')

    @property
    def epoch(self):return self.h.epoch
    @property
    def event_time(self):return self.h.event_time
    @property
    def opportunities(self):return self.h.opportunities+(self.c,self.o)
    @property
    def factor_digest(self):return digest(asdict(self))


@dataclass(frozen=True)
class JointPopulationModel:
    group: VariableCardinalityGroupModel | ContinuousInfluenceGroupModel
    count_rate: float = .4
    count_field_gain: float = .4
    count_population_gain: float = .3
    count_group_gain: float = .5
    count_influence_gain: float = .35
    operator_intercept: float = 0.
    operator_field_gain: float = .7
    operator_population_gain: float = .25
    operator_group_gain: float = .3
    operator_influence_gain: float = .25
    count_source: str = 'C'
    operator_source: str = 'O'
    model_id: str = 'U05_DYNAMIC_G_TWO_FIELD_SYNTHETIC_HCO_V1'

    def __post_init__(self):
        if not isinstance(self.group,(VariableCardinalityGroupModel,ContinuousInfluenceGroupModel)):
            raise Refusal('U05 requires B016 or B017 group law, not R8.0 pair law')
        _identity(self.model_id);_identity(self.count_source);_identity(self.operator_source)
        if self.count_source==self.operator_source or self.count_source in self.group.sensor_map or self.operator_source in self.group.sensor_map:
            raise Refusal('U05 count, operator and H source identities must be disjoint')
        for key in ('count_field_gain','count_population_gain','count_group_gain','count_influence_gain',
                    'operator_intercept','operator_field_gain','operator_population_gain',
                    'operator_group_gain','operator_influence_gain'):
            object.__setattr__(self,key,_finite(getattr(self,key),key,-3.,3.))
        object.__setattr__(self,'count_rate',_finite(self.count_rate,'count_rate',.00001,10.))

    @property
    def continuous(self):return isinstance(self.group,ContinuousInfluenceGroupModel)
    @property
    def base(self):return self.group.base if self.continuous else self.group
    @property
    def model_digest(self):return digest(asdict(self))

    def world_features(self,world):
        self.group.validate_world(world)
        field,_,entities,parts=world
        bases=self.base.field_values[field]
        if self.continuous:
            weights=tuple(w for _,_,w in entities)
        else:
            weights=tuple(self.base.influence_options[w] for _,_,w in entities)
        amp=math.fsum(math.fsum(row) for row in weights)
        groups_connected=sum(len(part)-1 for part in parts)
        return bases[0],len(entities),groups_connected,amp

    def validate_epoch(self,epoch):
        if not isinstance(epoch,JointEpoch):raise Refusal('U05 joint physical epoch required')
        if {x.source_id for x in epoch.h.opportunities}!=set(self.group.sensor_map):
            raise Refusal('U05 complete H sensor opportunities required')
        if any(x.status=='UNKNOWN' for x in epoch.h.opportunities):
            raise Refusal('U05 UNKNOWN source state not admitted')
        if epoch.c.source_id!=self.count_source or epoch.o.source_id!=self.operator_source:
            raise Refusal('U05 model source identity mismatch')

    def count_lambda(self,world,exposure):
        f,n,g,a=self.world_features(world)
        t=self.count_field_gain*f+self.count_population_gain*n+self.count_group_gain*g+self.count_influence_gain*a
        if abs(t)>20:raise BudgetExceeded('U05 exponent budget')
        return exposure*self.count_rate*math.exp(t)

    def operator_mean(self,world):
        f,n,g,a=self.world_features(world)
        return self.operator_intercept+self.operator_field_gain*f+self.operator_population_gain*n+\
               self.operator_group_gain*g+self.operator_influence_gain*a


def count_likelihood(model,world,op:CountOpportunity):
    if op.status!='ACTIVE':return 1.
    lam=model.count_lambda(world,op.exposure)
    if lam==0:return float(op.count==0)
    return math.exp(-lam+op.count*math.log(lam)-math.lgamma(op.count+1))


def operator_likelihood(model,world,op:OperatorOpportunity):
    if op.status!='ACTIVE':return 1.
    err=op.reading-model.operator_mean(world)
    return math.exp(-.5*err*err/op.variance)/math.sqrt(2*math.pi*op.variance)


def joint_likelihood(model,world,epoch,*,h_algorithm='B'):
    """One common latent world for H/G/C/O. No posterior-product shortcut."""
    if not isinstance(model,JointPopulationModel):raise Refusal('U05 model required')
    model.validate_epoch(epoch)
    h=(continuous_h if model.continuous else discrete_h)(model.group,world,epoch.h,h_algorithm)
    c=count_likelihood(model,world,epoch.c)
    o=operator_likelihood(model,world,epoch.o)
    z=h*c*o
    if not math.isfinite(z) or z<0:raise NumericInconclusive('U05 joint likelihood invalid')
    return z


def demo_model(*,continuous=True,max_live=2,max_ever_born=2):
    if continuous:
        from .continuous_influence import demo_model as original
        g=original(max_live=max_live,max_ever_born=max_ever_born,
                   model_id='U05_B017_CONTINUOUS_BASE')
    else:
        from .variable_group import demo_model as original
        g=original(max_live=max_live,max_ever_born=max_ever_born)
    return JointPopulationModel(group=g,model_id='U05_B017_COUPLED' if continuous else 'U05_B016_COUPLED')
