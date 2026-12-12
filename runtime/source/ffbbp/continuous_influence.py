"""B017 continuous overlapping two-field response weights for B016's bounded G-law.

The B016 capped population, dynamic exclusive partition and field kernels are
preserved *exactly*, while categorical influence modes are replaced by two
NONEXCLUSIVE real-valued response amplitudes W_i=(w_i1,w_i2) in (0,1)^2.
There is an explicit fixed field basis and background (the base model's
intercepts); this profile does NOT infer field-basis sign/scale gauges.

W_new,j ~ Beta(alpha_j, beta_j) for a birth;
W_new,j | W_old,j ~ Beta(alpha_j+kappa_j*W_old,j,
                              beta_j+kappa_j*(1-W_old,j)) for a survivor.
The two coordinates are independently generated conditional on old state, but
posterior dependence is induced by joint group/motion and measurements.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict, replace
from collections import Counter, defaultdict
from itertools import product
from functools import lru_cache
import math
from .common import Refusal,BudgetExceeded,NumericInconclusive,digest
from .variable_group import (VariableCardinalityGroupModel,_grouped,_choice,_poisson)
from .interacting_group import _logit_shift,_id
from .multisensor_group import PhysicalEpoch,canonical_partition

# field index, ever-born upper bound, ((monotone birth ID, site, (w1,w2)),...), partition
CWorld = tuple[int,int,tuple[tuple[int,int,tuple[float,float]],...],tuple[tuple[int,...],...]]

def _beta_logpdf(x,a,b):
    if not 0<x<1 or not math.isfinite(x):return -math.inf
    return (a-1)*math.log(x)+(b-1)*math.log1p(-x)-(
        math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b))


def _base_stub(model, old):
    if old is None:return None
    f,nxt,ents,groups=old
    return (f,nxt,tuple((i,s,0) for i,s,_ in ents),groups)


@dataclass(frozen=True)
class ContinuousInfluenceGroupModel:
    """Normalized finite-population model with truly continuous inferred W.

    base is an exact B016 *structural* law with a dummy one-state mode. Its
    population/group/field priors are not replaced or reinterpreted.
    """
    base:VariableCardinalityGroupModel
    beta_initial:tuple[tuple[float,float],tuple[float,float]]
    persistence:tuple[float,float]
    model_id:str='B017_TWO_CONTINUOUS_OVERLAPPING_INFLUENCES'

    def __post_init__(self):
        _id(self.model_id,'B017 model')
        if not isinstance(self.base,VariableCardinalityGroupModel):
            raise Refusal('B017 requires B016 structural base')
        if (len(self.base.influence_options)!=2 or self.base.influence_options[0]!=(0.,0.)
            or self.base.influence_initial!=(1.,0.) or self.base.influence_transition[0]!=(1.,0.)):
            raise Refusal('B017 structural B016 base must have the frozen zero dummy mode')
        if not isinstance(self.beta_initial,(tuple,list)) or len(self.beta_initial)!=2:
            raise Refusal('B017 exactly two continuous field-influence priors required')
        betas=[]
        for ab in self.beta_initial:
            if not isinstance(ab,(tuple,list)) or len(ab)!=2:
                raise Refusal('B017 beta prior requires alpha,beta')
            a,b=ab
            if any(type(v) not in (int,float) or not math.isfinite(v) or not .2<=v<=20 for v in (a,b)):
                raise Refusal('B017 beta prior shape bounds')
            betas.append((float(a),float(b)))
        if not isinstance(self.persistence,(tuple,list)) or len(self.persistence)!=2 or any(
            type(v) not in (float,int) or not math.isfinite(v) or not 0<=v<=50 for v in self.persistence):
            raise Refusal('B017 persistence cap')
        object.__setattr__(self,'beta_initial',tuple(betas))
        object.__setattr__(self,'persistence',tuple(float(v) for v in self.persistence))

    @property
    def model_digest(self):return digest(asdict(self))
    @property
    def sensor_map(self):return self.base.sensor_map
    @classmethod
    def from_dict(cls,obj):
        if not isinstance(obj,dict) or set(obj)!=set(cls.__dataclass_fields__):
            raise Refusal('B017 requires complete exact model schema')
        return cls(base=VariableCardinalityGroupModel.from_dict(obj['base']),
                   beta_initial=tuple(tuple(r) for r in obj['beta_initial']),
                   persistence=tuple(obj['persistence']),model_id=obj['model_id'])

    def validate_world(self,world:CWorld|None):
        if world is None:return
        try:f,nxt,ents,groups=world
        except (TypeError,ValueError) as e:raise Refusal('B017 malformed world') from e
        if not isinstance(ents,tuple):raise Refusal('B017 entities tuple required')
        for entry in ents:
            if not isinstance(entry,tuple) or len(entry)!=3:
                raise Refusal('B017 invalid entity')
            _,_,w=entry
            if not isinstance(w,tuple) or len(w)!=2 or any(
                type(q) not in (float,int) or not math.isfinite(q) or not 0<q<1 for q in w):
                raise Refusal('B017 continuous W must be strictly interior of unit square')
        self.base.validate_world(_base_stub(self,world))
        if groups!=canonical_partition(groups):raise Refusal('B017 group partition gauge')

    def influence_shapes(self,previous,identifier):
        if previous is None:return self.beta_initial
        prior={i:pair for i,_,pair in previous[2]}
        if identifier not in prior:return self.beta_initial
        return tuple((self.beta_initial[j][0]+self.persistence[j]*prior[identifier][j],
                      self.beta_initial[j][1]+self.persistence[j]*(1-prior[identifier][j]))
                     for j in (0,1))

    def influence_transition_logpdf(self,old,identifier,weights):
        shapes=self.influence_shapes(old,identifier)
        return math.fsum(_beta_logpdf(weights[j],*shapes[j]) for j in (0,1))

    def response(self,field,weights):
        return math.fsum(a*b for a,b in zip(self.base.field_values[field],weights))

    def spatial_log_score(self,old,ids,sites,groups,field,weights):
        b=self.base
        prev={} if old is None else {i:s for i,s,_ in old[2]}
        result=[]
        for i,s,w in zip(ids,sites,weights):
            baseprob=b.motion_transition[prev[i]][s] if i in prev else b.birth_site[s]
            if baseprob<=0:return -math.inf
            result.append(math.log(baseprob)+b.field_motion_gain*self.response(field,w)*(
                  2*s/max(1,b.site_count-1)-1))
        for j in range(len(ids)):
            for k in range(j+1,len(ids)):
                if sites[j]==sites[k]:
                    result.append(b.group_motion_coupling if _grouped(groups,ids[j],ids[k])
                                  else b.nongroup_motion_coupling)
        return math.fsum(result)

    def spatial_kernel(self,old,ids,groups,field,weights,*,max_assignments=100000):
        if self.base.site_count**len(ids)>max_assignments:
            raise BudgetExceeded('B017 exact spatial normalizer work cap')
        sites=list(product(range(self.base.site_count),repeat=len(ids)))
        scores=[self.spatial_log_score(old,ids,s,groups,field,weights) for s in sites]
        top=max(scores)
        if top==-math.inf:raise NumericInconclusive('B017 zero spatial support')
        raw=[math.exp(v-top) if v!=-math.inf else 0. for v in scores]
        norm=math.fsum(raw)
        if norm<=0:raise NumericInconclusive('B017 invalid spatial normalizer')
        return tuple((s,v/norm) for s,v in zip(sites,raw) if v>0)

    def sensor_outcomes(self,world,member,sensor):
        _,site,w=member
        detect=sensor.detection_by_state[site]
        p=_logit_shift(sensor.mark_one_by_state[site],
                       sensor.field_gain*self.response(world[0],w))
        return ((-1,1-detect),(0,detect*(1-p)),(1,detect*p))

    def transition_density(self,old:CWorld|None,new:CWorld,event,*,max_spatial_assignments=200000):
        """Continuous density w.r.t. dW and counting measure on discrete worlds.
        For exact-overlap checks only; does not enumerate continuous W-grid.
        """
        self.validate_world(old);self.validate_world(new)
        b=self.base;f,nxt,entities,part=new
        fb=b.field_initial if old is None else b.field_transition[old[0]]
        if fb[f]==0:return 0.
        prev=set() if old is None else {i for i,_,_ in old[2]}
        survivors=tuple(i for i,_,_ in entities if i in prev)
        previous_next=0 if old is None else old[1]
        born_count=nxt-previous_next
        ids=tuple(i for i,_,_ in entities)
        if born_count<0 or ids!=tuple(sorted(survivors+tuple(range(previous_next,nxt)))):
            return 0.
        pop=next((p for surv,k,p in b.population_kernel(_base_stub(self,old))
                  if surv==survivors and k==born_count),0.)
        group=next((p for ev,parts,p in b.group_kernel(_base_stub(self,old),ids)
                    if ev==event and parts==part),0.)
        if pop==0 or group==0:return 0.
        weights=tuple(w for _,_,w in entities)
        log_density=math.fsum(self.influence_transition_logpdf(old,i,w)
                              for (i,_,w) in entities)
        sites=tuple(s for _,s,_ in entities)
        spatial=next((p for position,p in self.spatial_kernel(old,ids,part,f,weights,
                         max_assignments=max_spatial_assignments) if position==sites),0.)
        return fb[f]*pop*group*math.exp(log_density)*spatial


def epoch_likelihood(model:ContinuousInfluenceGroupModel,world:CWorld,epoch:PhysicalEpoch,
                     algorithm='B'):
    """Full categorical count likelihood: B PGF vs independent A origins."""
    model.validate_world(world)
    if algorithm not in ('A','B'):raise Refusal('B017 supports A or B only')
    if {o.source_id for o in epoch.opportunities}!=set(model.sensor_map):
        raise Refusal('B017 incomplete sensor opportunity coverage')
    likelihood=1.
    for op in epoch.opportunities:
        if op.status=='UNKNOWN':raise Refusal('B017 UNKNOWN availability unsupported')
        if op.status=='INACTIVE':continue
        if op.status!='ACTIVE':raise Refusal('B017 sensor status unsupported')
        sensor=model.sensor_map[op.source_id];counts=Counter(op.marks)
        if any(k not in (0,1) for k in counts):raise Refusal('B017 mark outside 0/1 domain')
        a,b=counts[0],counts[1]
        if algorithm=='A':
            total=0.
            for selection in product(*(model.sensor_outcomes(world,x,sensor) for x in world[2])):
                assigned=Counter(k for k,p in selection if k>=0)
                if assigned[0]>a or assigned[1]>b:continue
                total+=math.prod(p for k,p in selection)*_poisson(a-assigned[0],
                     sensor.clutter_rate*sensor.clutter_mix[0])*_poisson(b-assigned[1],
                     sensor.clutter_rate*sensor.clutter_mix[1])
        else:
            polynomial={(0,0):1.}
            for entity in world[2]:
                nxt=defaultdict(float)
                for (c,d),v in polynomial.items():
                    for symbol,p in model.sensor_outcomes(world,entity,sensor):
                        x,y=c+(symbol==0),d+(symbol==1)
                        if x<=a and y<=b:nxt[(x,y)]+=v*p
                polynomial=nxt
            total=math.fsum(p*_poisson(a-x,sensor.clutter_rate*sensor.clutter_mix[0])*
                _poisson(b-y,sensor.clutter_rate*sensor.clutter_mix[1])
                for (x,y),p in polynomial.items())
        likelihood*=total
    if likelihood<0 or not math.isfinite(likelihood):
        raise NumericInconclusive('B017 observation likelihood invalid')
    return likelihood


def demo_model(*,max_live=3,max_ever_born=5,model_id='B017_CONTINUOUS_OVERLAP_DEMO'):
    from .variable_group import demo_model as b016_demo
    base=b016_demo(max_live=max_live,max_ever_born=max_ever_born)
    base=replace(base,influence_options=((0.,0.),(.5,.5)),influence_initial=(1.,0.),
                 influence_transition=((1.,0.),(1.,0.)),model_id=model_id+'_STRUCTURE')
    return ContinuousInfluenceGroupModel(base=base,beta_initial=((2.,2.),(2.5,2.)),
                    persistence=(9.,8.),model_id=model_id)
