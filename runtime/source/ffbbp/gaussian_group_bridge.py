"""E3/G finite-site extent-dependent Poisson-Gaussian multi-return bridge.

A NEW bounded G-family probability law, not a general Gaussian-state TPMBM.
The B017 interacting population/continuous-W kernel is unchanged; each living
birth-ordinal additionally has a categorical *latent extent* with a normalized
site-dependent birth/Markov kernel. Conditional on joint state, every active
source produces independent Poisson-iid Gaussian target marks and independent
Poisson Gaussian clutter, using the E3 FiniteExtentModel SENSOR catalog only.
E3's H-family birth, survival, and state-transition matrices are NOT imported.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
from itertools import product
from collections import Counter
import math
from .common import Refusal,BudgetExceeded,NumericInconclusive,digest
from .continuous_influence import ContinuousInfluenceGroupModel
from .finite_extent_reference import FiniteExtentModel
from .gaussian_multisensor_reference import GaussianPhysicalEpoch
from .variable_group import _choice

# (B017 CWorld, sorted tuple of (birth_ordinal, latent_extent_index))
BridgeWorld=tuple[tuple,tuple[tuple[int,int],...]]


def _stochastic_row(row,n,label):
    if not isinstance(row,(tuple,list)) or len(row)!=n:
        raise Refusal(label+' length')
    values=[]
    for val in row:
        if type(val) not in (int,float) or not math.isfinite(val) or not 0<=val<=1:
            raise Refusal(label+' finite probability required')
        values.append(float(val))
    if abs(math.fsum(values)-1)>1e-12:raise Refusal(label+' not normalized')
    return tuple(values)


@dataclass(frozen=True)
class GaussianGroupBridgeModel:
    """B017 G prior + evolving extent + frozen E3 Gaussian measurement catalog.

    The Gaussian observation model's H-family process law is EXCLUDED: only
    Gaussian conditional means/covariances, Poisson rates and clutter are used.
    """
    group:ContinuousInfluenceGroupModel
    observation:FiniteExtentModel
    extent_initial_by_site:tuple[tuple[float,...],...]
    extent_transition_by_site:tuple[tuple[tuple[float,...],...],...]
    field_return_gain:float=0.2
    model_id:str='E3_G_BRIDGE_EXTENT_POISSON_GAUSSIAN_V1'

    def __post_init__(self):
        from .interacting_group import _id
        _id(self.model_id,'bridge model')
        if not isinstance(self.group,ContinuousInfluenceGroupModel):raise Refusal('B017 parent required')
        if not isinstance(self.observation,FiniteExtentModel):raise Refusal('E3 sensor catalog required')
        s=self.group.base.site_count;e=self.observation.E
        if self.observation.S!=s:raise Refusal('E3 and B017 site count must agree')
        if set(self.observation.sensors)!=set(self.group.sensor_map):
            raise Refusal('E3 and G sensor identifiers must agree')
        if type(self.field_return_gain) not in (int,float) or not math.isfinite(self.field_return_gain) or not -2<=self.field_return_gain<=2:
            raise Refusal('field-return gain outside registered model bounds')
        init=self.extent_initial_by_site;tr=self.extent_transition_by_site
        if len(init)!=s or len(tr)!=s:raise Refusal('extent site rows missing')
        init=tuple(_stochastic_row(init[j],e,'extent prior') for j in range(s))
        transitions=[]
        for j in range(s):
            if len(tr[j])!=e:raise Refusal('extent Markov rows missing')
            transitions.append(tuple(_stochastic_row(tr[j][k],e,'extent Markov') for k in range(e)))
        object.__setattr__(self,'extent_initial_by_site',init)
        object.__setattr__(self,'extent_transition_by_site',tuple(transitions))
        object.__setattr__(self,'field_return_gain',float(self.field_return_gain))

    def to_dict(self):return {'group':asdict(self.group),'observation':self.observation.to_dict(),
          'extent_initial_by_site':self.extent_initial_by_site,
          'extent_transition_by_site':self.extent_transition_by_site,
          'field_return_gain':self.field_return_gain,'model_id':self.model_id}

    @classmethod
    def from_dict(cls,obj):
        if not isinstance(obj,dict) or set(obj)!=set(cls.__dataclass_fields__):
            raise Refusal('bridge requires complete exact model schema')
        try:
            return cls(ContinuousInfluenceGroupModel.from_dict(obj['group']),
                    FiniteExtentModel.from_dict(obj['observation']),
                    tuple(tuple(v) for v in obj['extent_initial_by_site']),
                    tuple(tuple(tuple(q) for q in v) for v in obj['extent_transition_by_site']),
                    obj['field_return_gain'],obj['model_id'])
        except (TypeError,ValueError,KeyError) as exc:raise Refusal('invalid bridge model') from exc

    @property
    def model_digest(self):return digest(self.to_dict())

    def validate_world(self,world:BridgeWorld|None):
        if world is None:return
        if not isinstance(world,tuple) or len(world)!=2:raise Refusal('bridge world tuple required')
        core,ext=world
        self.group.validate_world(core)
        if not isinstance(ext,tuple) or len(ext)!=len(core[2]):raise Refusal('extent membership mismatch')
        ids=tuple(x[0] for x in core[2])
        if tuple(i for i,e in ext)!=ids:raise Refusal('extent birth IDs/order mismatch')
        if any(type(e) is not int or not 0<=e<self.observation.E for i,e in ext):
            raise Refusal('extent mode outside support')

    def extent_rows(self,old:BridgeWorld|None,new_core):
        self.validate_world(old)
        prior={} if old is None else dict(old[1]);rows=[]
        for i,site,w in new_core[2]:
            rows.append(self.extent_initial_by_site[site] if i not in prior else
                        self.extent_transition_by_site[site][prior[i]])
        return tuple(rows)

    def transition_density(self,old,new,event,*,max_spatial_assignments=200000):
        self.validate_world(new)
        core,ext=new
        density=self.group.transition_density(None if old is None else old[0],core,event,
                                               max_spatial_assignments=max_spatial_assignments)
        if density==0:return 0.
        for (_,mode),row in zip(ext,self.extent_rows(old,core)):density*=row[mode]
        return density

    def target_rates(self,world:BridgeWorld,sensor_id):
        self.validate_world(world)
        if sensor_id not in self.observation.sensors:raise Refusal('undeclared Gaussian sensor')
        catalog=self.observation.sensors[sensor_id];cores=world[0][2];ex=dict(world[1]);out=[]
        for i,site,w in cores:
            z=site*self.observation.E+ex[i];base=catalog['rates'][z]
            response=self.group.response(world[0][0],w)
            v=self.field_return_gain*response
            if not math.isfinite(v) or abs(v)>20:raise Refusal('unsupported field-dependent rate magnitude')
            rate=float(base)*math.exp(v) if base else 0.
            if not math.isfinite(rate) or rate>120:raise Refusal('unbounded return rate')
            out.append((i,z,rate))
        return tuple(out)


def validate_epoch(model:GaussianGroupBridgeModel,epoch:GaussianPhysicalEpoch,previous=None,
                   used_event_ids=frozenset(),used_raw_origins=frozenset(),max_marks=64):
    if not isinstance(epoch,GaussianPhysicalEpoch):raise Refusal('GaussianPhysicalEpoch required')
    if previous is None:
        if epoch.epoch!=0:raise Refusal('first physical epoch must be zero')
    elif epoch.epoch!=previous.epoch+1 or epoch.time_start<previous.time_end:
        raise Refusal('physical epoch clock/order unsupported')
    if {o.sensor_id for o in epoch.opportunities}!=set(model.observation.sensors):
        raise Refusal('every source must declare one available or unavailable opportunity')
    seen_ids=set(used_event_ids);roots=set(used_raw_origins)
    marks=0
    for op in epoch.opportunities:
        if op.status=='UNKNOWN':raise Refusal('UNKNOWN sensor availability needs model')
        if not (epoch.time_start<=op.clock_lower<=op.event_time<=op.clock_upper<epoch.time_end):
            raise Refusal('ambiguous Gaussian opportunity clock')
        if op.detection_scale!=1 or op.clutter_scale!=1 or any(getattr(op,k) is not None for k in
             ('measurement_matrix','measurement_bias','extra_covariance')):
            raise Refusal('bridge uses frozen E3 sensor profile only: no unmodeled overrides')
        if op.event_id in seen_ids:raise Refusal('duplicate source event identity')
        root=op.raw_origin_sha256 or op.source_sha256
        if root in roots:raise Refusal('duplicate underlying raw physical origin')
        seen_ids.add(op.event_id);roots.add(root)
        if any(len(mark)!=model.observation.M for mark in op.marks):raise Refusal('Gaussian mark dimension')
        marks+=len(op.marks)
    if marks>max_marks:raise BudgetExceeded('Gaussian marks per epoch cap')
    return seen_ids,roots


def log_epoch_likelihood(model:GaussianGroupBridgeModel,world:BridgeWorld,
                         epoch:GaussianPhysicalEpoch,algorithm='A',max_assignments=1000000):
    """Poisson superposition (A) or independent exhaustive origins (B).

    Density is w.r.t. sorted-simplex Lebesgue mark-set measure; there is NO
    1/n! factor. Every source observes the same ONE physical epoch. Returns
    from one target in one source are allowed multiple times, with Poisson iid
    conditional marks. Existence, groups, extents and W remain joint latents.
    """
    if algorithm not in ('A','B'):raise Refusal('bridge likelihood reference A or B only')
    model.validate_world(world)
    if {op.sensor_id for op in epoch.opportunities}!=set(model.observation.sensors):
        raise Refusal('source opportunity coverage mismatch')
    total=0.
    for op in epoch.opportunities:
        if op.status=='UNKNOWN':raise Refusal('UNKNOWN sensor availability')
        if op.status=='UNAVAILABLE':continue
        if op.status!='ACTIVE':raise Refusal('invalid Gaussian availability')
        catalog=model.observation.sensors[op.sensor_id]
        target=model.target_rates(world,op.sensor_id)
        intensities=[float(catalog['clutter_rate'])]+[rate for i,z,rate in target]
        total-=math.fsum(intensities)
        marks=op.marks
        if algorithm=='B' and (len(intensities)**len(marks)>max_assignments):
            raise BudgetExceeded('independent origin-reference combinatorial cap')
        for mark in marks:
            factors=[float(catalog['clutter_rate'])*model.observation.gaussian(mark,catalog['clutter_mean'],catalog['clutter_covariance'])]
            factors.extend(rate*model.observation.gaussian(mark,catalog['means'][z],catalog['covariances'][z]) for i,z,rate in target)
            v=math.fsum(factors)
            if v<0 or not math.isfinite(v):raise NumericInconclusive('nonfinite Gaussian mixture mark intensity')
            if algorithm=='A':
                if v==0:return -math.inf
                total+=math.log(v)
        if algorithm=='B':
            pieces=[]
            for assignments in product(range(len(intensities)),repeat=len(marks)):
                factor=1.
                for mark,j in zip(marks,assignments):
                    if j==0:
                        factor*=float(catalog['clutter_rate'])*model.observation.gaussian(mark,catalog['clutter_mean'],catalog['clutter_covariance'])
                    else:
                        i,z,rate=target[j-1]
                        factor*=rate*model.observation.gaussian(mark,catalog['means'][z],catalog['covariances'][z])
                pieces.append(factor)
            s=math.fsum(pieces)
            if s<=0:return -math.inf
            total+=math.log(s)
    return total


def epoch_likelihood(model,world,epoch,algorithm='A',**kwargs):
    log=log_epoch_likelihood(model,world,epoch,algorithm,**kwargs)
    return 0. if log==-math.inf else math.exp(log)


def count_pmf_reference(model,world,sensor_id,count):
    """Independent Poisson convolution for an active source's observed count."""
    from .interacting_group import _poisson
    model.validate_world(world)
    if type(count) is not int or count<0 or count>40:raise Refusal('count reference cap')
    r=model.observation.sensors[sensor_id]['clutter_rate']
    rates=[r]+[rate for i,z,rate in model.target_rates(world,sensor_id)]
    row=[1.]+[0.]*count
    for rate in rates:
        nxt=[0.]*(count+1)
        for a,p in enumerate(row):
            for b in range(count-a+1):
                nxt[a+b]+=p*_poisson(b,rate)
        row=nxt
    return row[count]


def demo_model(*,max_live=2,max_ever_born=3):
    """An explicit *synthetic* bridge: same E3 measurement family, new G law."""
    from dataclasses import replace
    from .continuous_influence import demo_model as b017_demo
    from .multisensor_group import SensorLaw
    g=b017_demo(max_live=max_live,max_ever_born=max_ever_born,model_id='E3G_B017_DEMO')
    a=g.base.sensors[0]
    b=SensorLaw('B',a.detection_by_state,a.mark_one_by_state,a.clutter_rate,a.clutter_mix,a.field_gain)
    g=replace(g,base=replace(g.base,sensors=(a,b)))
    extent={'model_kind':FiniteExtentModel.model_kind,'id':'E3G_SYNTHETIC_OBSERVATION_CATALOG',
      'site_centers':[[0.],[1.]],'extent_covariances':[[[.03]],[[.34]]],
      'birth_intensity':[0.,0.,0.,0.],'survival':[.8]*4,
      'transition':[[1. if i==j else 0. for j in range(4)] for i in range(4)],
      'sensors':{}}
    for src in ('A','B'):
        extent['sensors'][src]={'return_rates':[[.5,1.4],[.9,1.7]] if src=='A' else [[.4,1.],[.85,1.3]],
          'mark_offsets':[[[0.],[.12]],[[0.],[-.12]]],
          'measurement_covariance':[[.07 if src=='A' else .12]],
          'clutter_rate':.12 if src=='A' else .08,'clutter_mean':[.3],
          'clutter_covariance':[[2.5]]}
    return GaussianGroupBridgeModel(g,FiniteExtentModel(extent),((.55,.45),(.4,.6)),
         (((.8,.2),(.3,.7)),((.72,.28),(.15,.85))),.25)
