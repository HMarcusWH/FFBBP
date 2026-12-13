"""B016: normalized, bounded *variable-cardinality* interacting G-family law.

New IDs are allocated once at birth and never recycled.  Unlike E4/B019's
fixed Bernoulli slots, the dimension of this entity tuple genuinely changes.
A finite Gibbs-Poisson cap is an explicit part of the probability law, NOT a
posterior approximation guarantee for an unbounded process.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from functools import lru_cache
from itertools import product
import math

from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .interacting_group import (InteractingGroupModel, _distribution, _id, _number,
                                _logit_shift, _poisson, _softmax_positive,
                                _effective_partition, _candidate_split, _candidate_merge)
from .multisensor_group import SensorLaw, PhysicalEpoch, canonical_partition

# (field index, monotonically increasing next birth ID,
#  ((unique birth ID, categorical site, influence-mode index), ...),
#  ((exclusive group member birth IDs,...),...))
VWorld = tuple[int, int, tuple[tuple[int,int,int],...], tuple[tuple[int,...],...]]


def _nchoose2(n):return n*(n-1)//2


def _grouped(part,i,j):return any(i in block and j in block for block in part)


def _choice(rng,weights):
    z=math.fsum(weights)
    if not z>0 or not math.isfinite(z):raise NumericInconclusive('B016 invalid categorical weights')
    cutoff=rng.random()*z;total=0.;last=0
    for i,w in enumerate(weights):
        if not math.isfinite(w) or w<0:raise NumericInconclusive('B016 invalid mass')
        total+=w
        if w>0:last=i
        if cutoff<total:return i
    return last


@dataclass(frozen=True)
class VariableCardinalityGroupModel:
    """Finite Gibbs-Poisson interacting groups with state-dependent survival.

    Within each epoch, survival set and number of births follow ONE jointly
    normalized law. The cap can force zero births and is never hidden.
    Birth IDs are local latent genealogy indices, not names/person identities.
    """
    field_values:tuple[tuple[float,float],...]
    field_initial:tuple[float,...]
    field_transition:tuple[tuple[float,...],...]
    site_count:int
    survival_by_site:tuple[float,...]
    birth_rate:float
    birth_site:tuple[float,...]
    motion_transition:tuple[tuple[float,...],...]
    influence_options:tuple[tuple[float,float],...]
    influence_initial:tuple[float,...]
    influence_transition:tuple[tuple[float,...],...]
    sensors:tuple[SensorLaw,...]
    max_live:int=4
    max_ever_born:int=6
    max_births_per_epoch:int=2
    group_event_weights:tuple[float,float,float]=(.6,.2,.2)
    population_coupling:float=.0
    group_motion_coupling:float=.0
    nongroup_motion_coupling:float=.0
    field_motion_gain:float=.0
    model_id:str='B016_BOUNDED_VARIABLE_CARDINALITY_G_V1'

    def __post_init__(self):
        _id(self.model_id,'B016 model')
        for k,lo,hi in [('max_live',1,8),('max_ever_born',1,16),('max_births_per_epoch',1,3)]:
            x=getattr(self,k)
            if type(x) is not int or not lo<=x<=hi:raise Refusal('B016 '+k+' cap')
        if self.max_ever_born<self.max_live:raise Refusal('max_ever_born must cover max_live')
        if not 0<=_number(self.birth_rate,'Poisson birth rate')<=4:
            raise Refusal('B016 birth rate out of scope')
        if len(self.survival_by_site)!=self.site_count:
            raise Refusal('B016 survival per-site length')
        for x in self.survival_by_site:
            if not 0<=_number(x,'survival per site')<=1:raise Refusal('survival probability')
        # Independently validate the unchanged E4 field, sensor and motion law
        # on a one-entity schema witness; this is NOT an inference reduction.
        checker=InteractingGroupModel(entity_ids=('schema_witness',),
             field_values=self.field_values,field_initial=self.field_initial,
             field_transition=self.field_transition,site_count=self.site_count,
             birth_probability=(.5,),survival_probability=(.8,),
             birth_site=self.birth_site,motion_transition=self.motion_transition,
             influence_options=self.influence_options,influence_initial=self.influence_initial,
             influence_transition=self.influence_transition,sensors=self.sensors,
             group_event_weights=self.group_event_weights,
             population_coupling=self.population_coupling,
             group_motion_coupling=self.group_motion_coupling,
             nongroup_motion_coupling=self.nongroup_motion_coupling,
             field_motion_gain=self.field_motion_gain,model_id='B016_SCHEMA_WITNESS')
        for key in ('field_values','field_initial','field_transition','birth_site','motion_transition',
                    'influence_options','influence_initial','influence_transition','sensors','group_event_weights'):
            object.__setattr__(self,key,getattr(checker,key))
        object.__setattr__(self,'survival_by_site',tuple(float(x) for x in self.survival_by_site))
        object.__setattr__(self,'birth_rate',float(self.birth_rate))

    @property
    def model_digest(self):return digest(asdict(self))
    @property
    def sensor_map(self):return {x.source_id:x for x in self.sensors}

    @classmethod
    def from_dict(cls,obj):
        if not isinstance(obj,dict) or set(obj)!=set(cls.__dataclass_fields__):
            raise Refusal('B016 model requires exact complete schema')
        obj=dict(obj)
        try:
            obj['sensors']=tuple(SensorLaw(**s) for s in obj['sensors'])
            return cls(**obj)
        except (ValueError,TypeError,KeyError) as e:
            raise Refusal('invalid B016 model') from e

    def validate_world(self,old:VWorld|None):
        if old is None:return
        try:f,nxt,entities,parts=old
        except Exception as e:raise Refusal('B016 world tuple malformed') from e
        if type(f) is not int or not 0<=f<len(self.field_values):raise Refusal('field index')
        if type(nxt) is not int or not 0<=nxt<=self.max_ever_born:raise Refusal('birth counter')
        if not isinstance(entities,tuple) or not 0<=len(entities)<=self.max_live:
            raise Refusal('entity count exceeds capacity')
        if any(not isinstance(v,tuple) or len(v)!=3 for v in entities):raise Refusal('entity tuple')
        identifiers=[]
        for i,s,w in entities:
            if type(i) is not int or not 0<=i<nxt:raise Refusal('entity birth index')
            if type(s) is not int or not 0<=s<self.site_count:raise Refusal('site index')
            if type(w) is not int or not 0<=w<len(self.influence_options):raise Refusal('influence index')
            identifiers.append(i)
        if identifiers!=sorted(set(identifiers)):raise Refusal('duplicate/noncanonical birth indices')
        if parts!=canonical_partition(parts) or tuple(sorted(x for b in parts for x in b))!=tuple(identifiers):
            raise Refusal('invalid B016 exclusive partition')

    def _survival_birth_cap(self,survivors,nxt):
        return min(self.max_births_per_epoch,self.max_live-survivors,self.max_ever_born-nxt)

    @lru_cache(maxsize=8192)
    def population_kernel(self,old:VWorld|None):
        """ONE Gibbs-normalized joint law of survivors and Poisson birth count.

        P(S,k) proportional to product_i Bern(survival_i) * Pois(k;rate)
        * exp(lambda*[choose(|S|+k,2)+within-old-group surviving pairs]).
        k is conditionally capped based on the realized survival set.
        The whole admissible support is normalized *after* this interaction.
        """
        self.validate_world(old)
        live=() if old is None else old[2]
        part=() if old is None else old[3]
        nxt=0 if old is None else old[1]
        keys=[];logs=[]
        for mask in product((0,1),repeat=len(live)):
            survivors=tuple(v[0] for v,m in zip(live,mask) if m)
            logb=0.
            for (_,site,_),m in zip(live,mask):
                p=self.survival_by_site[site]
                prob=p if m else 1-p
                logb+=(-math.inf if prob==0 else math.log(prob))
            max_new=self._survival_birth_cap(len(survivors),nxt)
            for k in range(max_new+1):
                if logb==-math.inf:continue
                poi=_poisson(k,self.birth_rate)
                if poi==0:continue
                old_pairs=sum(_nchoose2(sum(i in survivors for i in b)) for b in part)
                potential=self.population_coupling*(_nchoose2(len(survivors)+k)+old_pairs)
                keys.append((survivors,k));logs.append(logb+math.log(poi)+potential)
        probs=_softmax_positive(logs)
        return tuple((s,k,p) for (s,k),p in zip(keys,probs))

    def group_kernel(self,old:VWorld|None, live_ids):
        base=_effective_partition(() if old is None else old[3],live_ids)
        splits=_candidate_split(base);merges=_candidate_merge(base)
        a,b,c=self.group_event_weights
        rows=defaultdict(float)
        rows[('STAY',base)]+=a
        if splits:
            for part in splits:rows[('SPLIT',part)]+=b/len(splits)
        else:rows[('STAY',base)]+=b
        if merges:
            for part in merges:rows[('MERGE',part)]+=c/len(merges)
        else:rows[('STAY',base)]+=c
        if abs(math.fsum(rows.values())-1)>1e-12:raise NumericInconclusive('group normalization')
        return tuple((event,part,p) for (event,part),p in sorted(rows.items()) if p>0)

    def influence_rows(self,old:VWorld|None, live_ids):
        prev={} if old is None else {i:w for i,s,w in old[2]}
        return tuple(self.influence_transition[prev[i]] if i in prev else self.influence_initial
                     for i in live_ids)

    def response(self,field,mode):
        return math.fsum(a*b for a,b in zip(self.field_values[field],self.influence_options[mode]))

    def spatial_log_score(self,old,ids,sites,groups,field,modes):
        prev={} if old is None else {i:s for i,s,w in old[2]}
        terms=[]
        for i,s,w in zip(ids,sites,modes):
            v=self.motion_transition[prev[i]][s] if i in prev else self.birth_site[s]
            if v<=0:return -math.inf
            terms.append(math.log(v)+self.field_motion_gain*self.response(field,w)*(
                2*s/max(1,self.site_count-1)-1))
        for j in range(len(ids)):
            for k in range(j+1,len(ids)):
                if sites[j]==sites[k]:
                    terms.append(self.group_motion_coupling if _grouped(groups,ids[j],ids[k])
                                 else self.nongroup_motion_coupling)
        return math.fsum(terms)

    def spatial_kernel(self,old,ids,groups,field,modes):
        if not ids:return (((),1.),)
        keys=list(product(range(self.site_count),repeat=len(ids)))
        logs=[self.spatial_log_score(old,ids,sites,groups,field,modes) for sites in keys]
        probs=_softmax_positive(logs)
        return tuple((sites,p) for sites,p in zip(keys,probs) if p>0)

    def transition_events(self,old:VWorld|None,*,max_terms=100000):
        """Independent enumeration for tiny-world references; exact *model* law."""
        self.validate_world(old)
        prev={} if old is None else {i:(s,w) for i,s,w in old[2]}
        next_id=0 if old is None else old[1]
        frow=self.field_initial if old is None else self.field_transition[old[0]]
        output=defaultdict(float);terms=0
        for f,fp in enumerate(frow):
            if fp==0:continue
            for survivors,k,pp in self.population_kernel(old):
                ids=tuple(sorted(survivors+tuple(range(next_id,next_id+k))))
                for ev,part,gp in self.group_kernel(old,ids):
                    rows=self.influence_rows(old,ids)
                    choices=[tuple((j,p) for j,p in enumerate(row) if p>0) for row in rows]
                    for combo in product(*choices):
                        modes=tuple(x[0] for x in combo)
                        ip=math.prod(x[1] for x in combo)
                        for sites,sp in self.spatial_kernel(old,ids,part,f,modes):
                            terms+=1
                            if terms>max_terms:raise BudgetExceeded('B016 exact transition term cap')
                            world=(f,next_id+k,tuple((i,s,w) for i,s,w in zip(ids,sites,modes)),part)
                            output[(world,ev)]+=fp*pp*gp*ip*sp
        total=math.fsum(output.values())
        if abs(total-1)>1e-9 or not math.isfinite(total):
            raise NumericInconclusive('B016 joint transition not normalized')
        return tuple((world,event,p) for (world,event),p in sorted(output.items()) if p>0)

    def sensor_outcomes(self,world,member,sensor):
        _,site,mode=member
        p=sensor.detection_by_state[site]
        one=_logit_shift(sensor.mark_one_by_state[site],sensor.field_gain*self.response(world[0],mode))
        return ((-1,1-p),(0,p*(1-one)),(1,p*one))


def _sensor_A(model,world,sensor,marks):
    counts=Counter(marks);answer=0.
    options=(model.sensor_outcomes(world,member,sensor) for member in world[2])
    for drawn in product(*options):
        detected=Counter(j for j,p in drawn if j>=0)
        if any(detected[x]>counts[x] for x in (0,1)):continue
        factor=math.prod(p for j,p in drawn)
        for x in (0,1):factor*=_poisson(counts[x]-detected[x],sensor.clutter_rate*sensor.clutter_mix[x])
        answer+=factor
    return answer


def _sensor_B(model,world,sensor,marks):
    counts=Counter(marks);a,b=counts[0],counts[1]
    poly={(0,0):1.}
    for member in world[2]:
        new=defaultdict(float)
        for (j,k),v in poly.items():
            for symbol,p in model.sensor_outcomes(world,member,sensor):
                x=j+(symbol==0);y=k+(symbol==1)
                if x<=a and y<=b:new[(x,y)]+=v*p
        poly=new
    return math.fsum(w*_poisson(a-j,sensor.clutter_rate*sensor.clutter_mix[0])*
                     _poisson(b-k,sensor.clutter_rate*sensor.clutter_mix[1])
                     for (j,k),w in poly.items())


def epoch_likelihood(model,world,epoch:PhysicalEpoch,algorithm='B'):
    model.validate_world(world)
    if not isinstance(epoch,PhysicalEpoch):raise Refusal('B016 PhysicalEpoch required')
    if algorithm not in ('A','B'):raise Refusal('B016 likelihood A or B')
    if {o.source_id for o in epoch.opportunities}!=set(model.sensor_map):
        raise Refusal('B016 missing sensor declaration')
    z=1.
    for op in epoch.opportunities:
        if op.status=='UNKNOWN':raise Refusal('B016 unknown availability is unsupported')
        if op.status=='ACTIVE':
            sensor=model.sensor_map[op.source_id]
            z*=(_sensor_A if algorithm=='A' else _sensor_B)(model,world,sensor,op.marks)
    return z


def demo_model(*,max_live=3,max_ever_born=5):
    return VariableCardinalityGroupModel(
        field_values=((-1.,.5),(.75,-.5)),field_initial=(.55,.45),
        field_transition=((.8,.2),(.2,.8)),site_count=2,
        survival_by_site=(.85,.93),birth_rate=.95,birth_site=(.5,.5),
        motion_transition=((.8,.2),(.25,.75)),
        influence_options=((1.,0.),(.7,.7)),influence_initial=(.55,.45),
        influence_transition=((.83,.17),(.15,.85)),
        sensors=(SensorLaw('A',(.65,.9),(.15,.85),.08,(.55,.45),.35),),
        max_live=max_live,max_ever_born=max_ever_born,max_births_per_epoch=2,
        group_event_weights=(.55,.2,.25),population_coupling=.45,
        group_motion_coupling=.75,nongroup_motion_coupling=-.2,field_motion_gain=.2,
        model_id='B016_DYNAMIC_BOUNDED_DEMO')
