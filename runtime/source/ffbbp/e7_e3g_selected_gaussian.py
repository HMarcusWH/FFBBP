"""E7/E3G-A: bounded selected multireturn Poisson-Gaussian conditional law.

Scientific status SOFT_ONLY. A fixed E3/G *physical world* is conditioned on;
this is NOT a posterior over the evolving interacting G population, and the
new nuisance parameters are assumed, not authenticated/calibrated.

One shared latent calibration sign U_t ~ {(0,1-rho),(-1,rho/2),(+1,rho/2)}
per physical epoch (not per sensor). Conditional sensors follow independent
Poisson-Gaussian point processes with positive gain (1+U_t eta_s), with a
common signed mark offset, followed by observation-dependent reporting:
  Pr(report | N=0)=r_empty; Pr(report | N>=1)=r_nonempty.
ACTIVE empty is an observed Poisson void; SCHEDULED_MISSING is an informative
reporting outcome; UNAVAILABLE is not scheduled and supplies factor one.

Janossy density uses the source's sorted-simplex set convention. No 1/n!
for the observed mark configuration. Zero shared nuisance and full reporting
reduce exactly as a mathematical model to the original E3/G source Janossy.
"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import product
import math
from typing import Any
from .common import Refusal, NumericInconclusive, BudgetExceeded, digest
from .gaussian_multisensor_reference import GaussianPhysicalEpoch
from .gaussian_group_bridge import GaussianGroupBridgeModel, validate_epoch, log_epoch_likelihood

_ALLOWED = ('ACTIVE', 'SCHEDULED_MISSING', 'UNAVAILABLE')


def _num(value, name, lo=None, hi=None):
    if type(value) not in (int, float) or not math.isfinite(float(value)):
        raise Refusal(name + ': finite numeric required')
    x=float(value)
    if (lo is not None and x<lo) or (hi is not None and x>hi):
        raise Refusal(name+': out of declared support')
    return x


@dataclass(frozen=True)
class SelectedSensorProfile:
    relative_count_gain: float
    mark_bias: tuple[float,...]
    report_empty: float
    report_nonempty: float

    def __post_init__(self):
        object.__setattr__(self,'relative_count_gain',_num(self.relative_count_gain,'gain',0,0.75))
        if not isinstance(self.mark_bias,(tuple,list)) or len(self.mark_bias) not in (1,2):
            raise Refusal('one or two mark-bias coordinates required')
        object.__setattr__(self,'mark_bias',tuple(_num(x,'bias',-2,2) for x in self.mark_bias))
        # Zero reporting is allowed in a normalized model, but yields no ability
        # to observe marks; the status always remains a scoped abstention.
        for k in ('report_empty','report_nonempty'):
            object.__setattr__(self,k,_num(getattr(self,k),k,0,1))

    def to_dict(self):
        return {'relative_count_gain':self.relative_count_gain,'mark_bias':list(self.mark_bias),
                'report_empty':self.report_empty,'report_nonempty':self.report_nonempty}
    @classmethod
    def from_dict(cls,x):
        if not isinstance(x,dict) or set(x)!=set(cls.__dataclass_fields__):
            raise Refusal('exact selected-source sensor profile fields required')
        try:return cls(**x)
        except (ValueError,TypeError) as exc:raise Refusal('invalid source profile') from exc


@dataclass(frozen=True)
class SelectedGaussianProfile:
    shared_state_probability: float
    sensors: dict[str,SelectedSensorProfile]
    schema: str='FFBBP_E7_E3G_A_SHARED_POISSON_GAUSSIAN_REPORTING_V1'

    def __post_init__(self):
        if self.schema!='FFBBP_E7_E3G_A_SHARED_POISSON_GAUSSIAN_REPORTING_V1':
            raise Refusal('unknown selected measurement law')
        object.__setattr__(self,'shared_state_probability',_num(self.shared_state_probability,'rho',0,1))
        if not isinstance(self.sensors,dict) or not 1<=len(self.sensors)<=2 or any(type(k)!=str or not k or len(k)>128 for k in self.sensors):
            raise Refusal('one or two named sources are supported')
        if not all(isinstance(v,SelectedSensorProfile) for v in self.sensors.values()):
            raise Refusal('exact selected source profiles required')
        object.__setattr__(self,'sensors',dict(sorted(self.sensors.items())))

    def to_dict(self):
        return {'schema':self.schema,'shared_state_probability':self.shared_state_probability,
                'sensors':{k:v.to_dict() for k,v in sorted(self.sensors.items())}}
    @classmethod
    def from_dict(cls,x):
        if not isinstance(x,dict) or set(x)!=set(cls.__dataclass_fields__):
            raise Refusal('exact selected shared profile fields required')
        return cls(shared_state_probability=x['shared_state_probability'],
                   sensors={k:SelectedSensorProfile.from_dict(v) for k,v in x['sensors'].items()},schema=x['schema'])


@dataclass(frozen=True)
class SelectedGaussianEpoch:
    """Physical E3/G epoch plus explicit *scheduled* missingness sidecar.

    Legacy source status UNAVAILABLE alone is always UNSCHEDULED. A registered
    member of scheduled_missing_sensors changes its observation to literal M.
    The legacy record MUST be UNAVAILABLE and contain zero marks for this.
    """
    epoch: GaussianPhysicalEpoch
    scheduled_missing_sensors: tuple[str,...]=()

    def __post_init__(self):
        if not isinstance(self.epoch,GaussianPhysicalEpoch):
            raise Refusal('source Gaussian epoch required')
        ids=self.scheduled_missing_sensors
        if not isinstance(ids,(list,tuple)) or any(type(x)!=str for x in ids) or len(ids)!=len(set(ids)):
            raise Refusal('duplicate or malformed scheduled missing sensors')
        present={x.sensor_id:x for x in self.epoch.opportunities}
        if any(x not in present or present[x].status!='UNAVAILABLE' for x in ids):
            raise Refusal('scheduled missing must bind a declared unavailable source opportunity')
        object.__setattr__(self,'scheduled_missing_sensors',tuple(sorted(ids)))

    def status(self,sensor):
        op=next((op for op in self.epoch.opportunities if op.sensor_id==sensor),None)
        if op is None:raise Refusal('sensor missing from epoch')
        return 'SCHEDULED_MISSING' if sensor in self.scheduled_missing_sensors else op.status

    def to_dict(self):
        from dataclasses import asdict
        return {'epoch':asdict(self.epoch),'scheduled_missing_sensors':list(self.scheduled_missing_sensors)}
    @classmethod
    def from_dict(cls,raw):
        if not isinstance(raw,dict) or set(raw)!={'epoch','scheduled_missing_sensors'}:
            raise Refusal('exact selected epoch fields required')
        return cls(GaussianPhysicalEpoch.from_dict(raw['epoch']),tuple(raw['scheduled_missing_sensors']))


def _validated(model,epoch,profile,previous=None,ids=frozenset(),origins=frozenset()):
    if not isinstance(model,GaussianGroupBridgeModel) or not isinstance(epoch,SelectedGaussianEpoch) or not isinstance(profile,SelectedGaussianProfile):
        raise Refusal('declared E3/G model, selection epoch and profile required')
    obs=model.observation
    if set(obs.sensors)!=set(profile.sensors):raise Refusal('selected sensors must match complete E3/G sensor catalog')
    if obs.M not in (1,2) or any(len(p.mark_bias)!=obs.M for p in profile.sensors.values()):
        raise Refusal('source-dependent mark bias dimensionality mismatch')
    if len(obs.sensors)>2:raise Refusal('bounded two-sensor bridge only')
    if len(epoch.epoch.opportunities)!=len(obs.sensors):raise Refusal('every sensor must declare an opportunity')
    if sum(len(op.marks) for op in epoch.epoch.opportunities)>6:raise BudgetExceeded('at most 6 Gaussian returns per epoch')
    return validate_epoch(model,epoch.epoch,previous,ids,origins,max_marks=6)


def _sensor_density(model,world,op,mode,profile,sign,algorithm,max_assignments=50000):
    if mode=='UNAVAILABLE':return 1.0
    if mode not in ('ACTIVE','SCHEDULED_MISSING'):raise Refusal('unsupported observation status')
    s=model.observation.sensors[op.sensor_id]
    g=1+sign*profile.relative_count_gain
    clutter=float(s['clutter_rate'])*g
    targets=[(i,z,lam*g) for i,z,lam in model.target_rates(world,op.sensor_id)]
    rates=[clutter]+[rate for _,_,rate in targets]
    lam=math.fsum(rates)
    if not math.isfinite(lam) or lam>500:raise Refusal('total intensity outside bridge budget')
    q0=math.exp(-lam)
    if mode=='SCHEDULED_MISSING':
        # Raw mark-set integrated away. Every count has been included;
        # no use of the observed empty-set Janossy as a proxy for missing.
        return (1-profile.report_nonempty)*(1-q0)+(1-profile.report_empty)*q0
    n=len(op.marks)
    report=profile.report_empty if n==0 else profile.report_nonempty
    if report==0:return 0.0
    if n==0:return report*q0
    if n>6 or algorithm=='B' and len(rates)**n>max_assignments:
        raise BudgetExceeded('explicit Gaussian mark-origin reference work cap')
    bias=tuple(sign*x for x in profile.mark_bias)
    gauss=model.observation.gaussian
    mu=[tuple(float(x)+b for x,b in zip(s['clutter_mean'],bias))]
    mu += [tuple(float(x)+b for x,b in zip(s['means'][z],bias)) for _,z,_ in targets]
    cov=[s['clutter_covariance']]+[s['covariances'][z] for _,z,_ in targets]
    values=[]
    for mark in op.marks:
        values.append(tuple(rate*gauss(mark,m,c) for rate,m,c in zip(rates,mu,cov)))
    if algorithm=='A':
        product_density=math.prod(math.fsum(row) for row in values)
    elif algorithm=='B':
        terms=[]
        for assignment in product(range(len(rates)),repeat=n):
            terms.append(math.prod(values[j][a] for j,a in enumerate(assignment)))
        product_density=math.fsum(terms)
    else:raise Refusal('only independently structured A and B Janossy references supported')
    val=report*q0*product_density
    if val<0 or not math.isfinite(val):raise NumericInconclusive('nonfinite Janossy')
    return val


def selected_epoch_likelihood(model,world,epoch,profile,algorithm='A'):
    """Conditional E3/G fixed-world density, shared nuisance marginalized once."""
    if algorithm not in ('A','B'):raise Refusal('unknown likelihood algorithm')
    # Single-epoch evaluation is conditional on its world and does not
    # assert that an earlier G epoch has been modeled. Sequence chronology
    # is checked separately by selected_world_path_evidence.
    if epoch.epoch.epoch==0:
        _validated(model,epoch,profile)
    else:
        t=epoch.epoch.epoch
        previous_stub=GaussianPhysicalEpoch(t-1,epoch.epoch.time_start-1.0,epoch.epoch.time_start,())
        _validated(model,epoch,profile,previous_stub)
    model.validate_world(world)
    if len(world[0][2])>2:raise Refusal('at most two living targets in bridge reference')
    if epoch.epoch.epoch>3:raise Refusal('at most four physical epochs')
    r=profile.shared_state_probability
    states=((0,1-r),(-1,r/2),(1,r/2))
    terms=[]
    for sign,prob in states:
        if prob==0:continue
        row=prob
        for op in epoch.epoch.opportunities:
            row*=_sensor_density(model,world,op,epoch.status(op.sensor_id),profile.sensors[op.sensor_id],sign,algorithm)
        terms.append(row)
    ans=math.fsum(terms)
    if not math.isfinite(ans) or ans<0:raise NumericInconclusive('nonfinite selected likelihood')
    return ans


def selected_world_path_evidence(model,worlds,epochs,profile,algorithm='A'):
    """Conditional density for a PROVIDED physical trajectory; no G path prior."""
    if not isinstance(worlds,(list,tuple)) or not isinstance(epochs,(list,tuple)) or not 1<=len(epochs)<=2 or len(epochs)!=len(worlds):
        raise Refusal('one or two supplied conditional physical worlds/epochs required')
    previous=None;ids=frozenset();origins=frozenset();parts=[]
    for t,(world,ep) in enumerate(zip(worlds,epochs)):
        if ep.epoch.epoch!=t:raise Refusal('physical epochs must start at zero and be contiguous')
        ids,origins=_validated(model,ep,profile,previous,ids,origins)
        previous=ep.epoch
        parts.append(selected_epoch_likelihood(model,world,ep,profile,algorithm))
    return math.prod(parts)


def compare_fixed_world_paths(model,paths,epochs,profile):
    """Equal-prior *conditional rivals*, not source G state-posterior or detector."""
    if not isinstance(paths,dict) or set(paths)!={'EMPTY_WORLD','ONE_ENTITY_WORLD'}:
        raise Refusal('exact named conditional rivals required')
    a=selected_world_path_evidence(model,paths['EMPTY_WORLD'],epochs,profile,'A')
    b=selected_world_path_evidence(model,paths['ONE_ENTITY_WORLD'],epochs,profile,'A')
    if a+b<=0:raise Refusal('zero evidence; cannot normalize posterior')
    return {'schema':'FFBBP_E7_E3G_A_CONDITIONAL_GAUSSIAN_POISSON_BRIDGE_V1',
            'claim':'SOFT_ONLY','model_digest':model.model_digest,'profile_digest':digest(profile.to_dict()),
            'physical_epochs':len(epochs),'conditional_world_likelihoods':{'EMPTY_WORLD':a,'ONE_ENTITY_WORLD':b},
            'equal_prior_conditional_one_entity_weight':b/(a+b),
            'decision':'ABSTAIN_UNQUALIFIED_PHYSICAL_CUSTODY_AND_G_WORLD_PRIOR',
            'no_E7_calibration_or_field_sensitivity_transfer':True,
            'no_G_transition_or_population_prior_integrated':True,
            'no_real_sensor_or_missingness_propensity_authenticated':True}


def source_reduction(model,world,epoch):
    """Only when rho=0 and complete reporting; check source reduction numerically."""
    sensors={s:SelectedSensorProfile(0.0,tuple(0.0 for _ in range(model.observation.M)),1.0,1.0) for s in model.observation.sensors}
    prof=SelectedGaussianProfile(0.0,sensors)
    ep=SelectedGaussianEpoch(epoch)
    a=selected_epoch_likelihood(model,world,ep,prof,'A')
    original=log_epoch_likelihood(model,world,epoch,'A')
    b=0. if original==-math.inf else math.exp(original)
    return (a,b)
