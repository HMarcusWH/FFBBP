"""E4 bounded exact finite **G-family** interacting population/group/field model.

This model deliberately does NOT assert H-family conditional PPP/PMBM closure.
Physical slots have coupled birth/survival and a nonfactorizing joint motion
kernel conditioned even on the explicitly retained shared field, partition and
influence choices. All probability calculations use binary64, not certificates.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from functools import lru_cache
from collections import defaultdict, Counter
from itertools import product
import copy
import math

from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .multisensor_group import (SensorLaw, PhysicalEpoch, ObservationOpportunity,
                                canonical_partition, all_partitions)
from .evidence_graph import graph_for_epochs

MEASURE='CATEGORICAL_COUNT_POISSON_V1'
# Field index; one state per entity (-1 absent); exclusive partition;
# one influence-option index per entity (-1 absent).
GWorld=tuple[int, tuple[int,...], tuple[tuple[int,...],...], tuple[int,...]]


def _id(v,name):
    if not isinstance(v,str) or not v or len(v)>256 or '\x00' in v:raise Refusal(name+' ID invalid')
    return v


def _number(v,name):
    if type(v) not in (int,float) or not math.isfinite(float(v)):raise Refusal(name+' must be finite')
    return float(v)


def _distribution(xs,name):
    if not isinstance(xs,(list,tuple)) or not xs:raise Refusal(name+' is empty')
    vals=tuple(_number(x,name) for x in xs)
    if min(vals)<0 or abs(math.fsum(vals)-1)>1e-12:raise Refusal(name+' must be normalized')
    return vals


def _logistic(a):
    if a>=0:return 1/(1+math.exp(-a))
    e=math.exp(a);return e/(1+e)


def _logit_shift(p,s):
    if p in (0.,1.):return p
    return _logistic(math.log(p/(1-p))+s)


def _poisson(n,rate):
    if n<0:return 0.
    if rate==0:return float(n==0)
    return math.exp(-rate+n*math.log(rate)-math.lgamma(n+1))


def _softmax_positive(log_values):
    if not log_values or all(x==-math.inf for x in log_values):raise NumericInconclusive('empty joint transition support')
    m=max(log_values);v=[0. if x==-math.inf else math.exp(x-m) for x in log_values]
    z=math.fsum(v)
    if not z>0 or not math.isfinite(z):raise NumericInconclusive('joint transition normalization')
    return tuple(p/z for p in v)


def _cogroup(part,a,b):return any(a in q and b in q for q in part)


def _effective_partition(old,live):
    live=set(live)
    blocks=[tuple(v for v in block if v in live) for block in old]
    blocks=[x for x in blocks if x]
    existing={x for b in blocks for x in b}
    blocks.extend((i,) for i in sorted(live-existing))
    return canonical_partition(blocks)


def _candidate_split(part):
    possibilities=set()
    for j,b in enumerate(part):
        if len(b)<2:continue
        members=b[1:]
        for bits in product((0,1),repeat=len(members)):
            left=(b[0],)+tuple(x for x,s in zip(members,bits) if s==0)
            right=tuple(x for x,s in zip(members,bits) if s==1)
            if right:
                possibilities.add(canonical_partition(part[:j]+part[j+1:]+(left,right)))
    return tuple(sorted(possibilities))


def _candidate_merge(part):
    return tuple(sorted({canonical_partition(tuple(b for j,b in enumerate(part) if j not in (i,k))+
                                          (part[i]+part[k],))
                         for i in range(len(part)) for k in range(i+1,len(part))}))


@dataclass(frozen=True)
class InteractingGroupModel:
    """Finite categorical generative G-family with explicit interacting transitions.

    Two field components can both influence a single entity, independently from
    its *exclusive* kinematic group membership. Neither presence nor group
    membership denotes a real-world actor or organization.
    """
    entity_ids:tuple[str,...]
    field_values:tuple[tuple[float,float],...]
    field_initial:tuple[float,...]
    field_transition:tuple[tuple[float,...],...]
    site_count:int
    birth_probability:tuple[float,...]
    survival_probability:tuple[float,...]
    birth_site:tuple[float,...]
    motion_transition:tuple[tuple[float,...],...]
    influence_options:tuple[tuple[float,float],...]
    influence_initial:tuple[float,...]
    influence_transition:tuple[tuple[float,...],...]
    sensors:tuple[SensorLaw,...]
    group_event_weights:tuple[float,float,float]=(0.6,0.2,0.2) # stay/split/merge
    population_coupling:float=0.0  # interacting existence (pair count)
    group_motion_coupling:float=0.0 # nonfactorizing joint location interaction
    nongroup_motion_coupling:float=0.0
    field_motion_gain:float=0.0
    model_id:str='E4_FINITE_INTERACTING_G_V1'

    def __post_init__(self):
        _id(self.model_id,'model')
        if not isinstance(self.entity_ids,(tuple,list)) or not 1<=len(self.entity_ids)<=3:
            raise Refusal('E4 supports 1-3 fixed Bernoulli entity slots')
        if len(set(self.entity_ids))!=len(self.entity_ids):raise Refusal('duplicate entity IDs')
        for v in self.entity_ids:_id(v,'entity')
        if type(self.site_count) is not int or not 1<=self.site_count<=3:
            raise Refusal('E4 supports 1-3 categorical sites')
        for key in ('entity_ids','field_values','field_transition','motion_transition','influence_options','influence_transition'):
            val=getattr(self,key)
            object.__setattr__(self,key,tuple(val) if key=='entity_ids' else tuple(tuple(x) for x in val))
        for key in ('field_initial','birth_probability','survival_probability','birth_site','influence_initial','group_event_weights','sensors'):
            object.__setattr__(self,key,tuple(getattr(self,key)))
        fields=len(self.field_values);infs=len(self.influence_options);n=len(self.entity_ids)
        if not 1<=fields<=3 or any(len(row)!=2 for row in self.field_values):raise Refusal('field must have exactly two coordinates')
        for row in self.field_values:
            for z in row:_number(z,'finite field value')
        if not 2<=infs<=4 or any(len(row)!=2 for row in self.influence_options):raise Refusal('2-4 influence choices with two weights each')
        if any(any(not 0<=_number(x,'influence weight')<=1 for x in row) for row in self.influence_options):
            raise Refusal('influence weights must lie within [0,1]')
        if not any(a>0 and b>0 for a,b in self.influence_options):raise Refusal('overlap-capable influence choice required')
        if len(self.field_initial)!=fields or len(self.field_transition)!=fields:
            raise Refusal('field kernel shape')
        _distribution(self.field_initial,'field initial')
        for row in self.field_transition:
            if len(row)!=fields:raise Refusal('field kernel row dimension')
            _distribution(row,'field kernel row')
        if len(self.influence_initial)!=infs or len(self.influence_transition)!=infs:
            raise Refusal('influence kernel shape')
        _distribution(self.influence_initial,'influence initial')
        for row in self.influence_transition:
            if len(row)!=infs:raise Refusal('influence kernel row dimension')
            _distribution(row,'influence kernel row')
        if len(self.birth_probability)!=n or len(self.survival_probability)!=n:
            raise Refusal('slot probability dimension')
        for p in self.birth_probability+self.survival_probability:
            if _number(p,'existence probability')<0 or p>1:raise Refusal('birth/survival probability out of bounds')
        if len(self.birth_site)!=self.site_count or len(self.motion_transition)!=self.site_count:
            raise Refusal('site/motion dimensions')
        _distribution(self.birth_site,'birth site')
        for row in self.motion_transition:
            if len(row)!=self.site_count:raise Refusal('motion row dimension')
            _distribution(row,'motion row')
        if not 1<=len(self.sensors)<=3 or len({s.source_id for s in self.sensors})!=len(self.sensors):
            raise Refusal('E4 supports 1-3 unique sensors')
        for sensor in self.sensors:
            if not isinstance(sensor,SensorLaw) or len(sensor.detection_by_state)!=self.site_count:
                raise Refusal('sensor must be SensorLaw matching site count')
        _distribution(self.group_event_weights,'group event weights')
        for key in ('population_coupling','group_motion_coupling','nongroup_motion_coupling','field_motion_gain'):
            if abs(_number(getattr(self,key),key))>5:raise Refusal('finite E4 research energy coefficient cap is 5')

    @property
    def n(self):return len(self.entity_ids)
    @property
    def sensor_map(self):return {x.source_id:x for x in self.sensors}
    @property
    def model_digest(self):return digest(asdict(self))

    @classmethod
    def from_dict(cls,raw):
        if not isinstance(raw,dict) or set(raw)!=set(cls.__dataclass_fields__):
            raise Refusal('E4 model requires complete strict field names')
        val=dict(raw)
        try:
            val['sensors']=tuple(SensorLaw(**s) for s in val['sensors'])
            return cls(**val)
        except (TypeError,KeyError) as e:raise Refusal('bad E4 model sensor/schema') from e

    def validate_world(self,world:GWorld|None):
        if world is None:return
        try:f,sites,part,infl=world
        except Exception as e:raise Refusal('E4 world tuple shape') from e
        if type(f) is not int or f<0 or f>=len(self.field_values):raise Refusal('field index')
        if len(sites)!=self.n or len(infl)!=self.n:raise Refusal('E4 world slot dimensions')
        if any(type(x) is not int or x<-1 or x>=self.site_count for x in sites):raise Refusal('physical site index')
        if any(type(x) is not int or x<-1 or x>=len(self.influence_options) for x in infl):raise Refusal('influence index')
        if any((x<0)!=(z<0) for x,z in zip(sites,infl)):raise Refusal('absent influence mismatch')
        live=tuple(i for i,x in enumerate(sites) if x>=0)
        if part!=canonical_partition(part) or tuple(sorted(j for q in part for j in q))!=live:
            raise Refusal('invalid exclusive group partition')

    def effective_response(self,field_index:int,influence_index:int):
        return math.fsum(a*b for a,b in zip(self.field_values[field_index],self.influence_options[influence_index]))

    def group_event_kernel(self,old_group,live):
        base=_effective_partition(old_group,live)
        splits=_candidate_split(base);merges=_candidate_merge(base)
        p_stay,p_split,p_merge=self.group_event_weights
        result=defaultdict(float)
        result[('STAY',base)]+=p_stay
        if splits:
            for g in splits:result[('SPLIT',g)]+=p_split/len(splits)
        else:result[('STAY',base)]+=p_split
        if merges:
            for g in merges:result[('MERGE',g)]+=p_merge/len(merges)
        else:result[('STAY',base)]+=p_merge
        if abs(math.fsum(result.values())-1)>1e-12:raise NumericInconclusive('group event normalization')
        return tuple((event,group,p) for (event,group),p in sorted(result.items()) if p>0)

    def existence_kernel(self,old:GWorld|None):
        if old is None:sites=(-1,)*self.n; group=()
        else:sites=old[1];group=old[2]
        masks=list(product((0,1),repeat=self.n));logweights=[]
        for mask in masks:
            terms=[]
            for i,exists in enumerate(mask):
                p=self.survival_probability[i] if sites[i]>=0 else self.birth_probability[i]
                weight=p if exists else 1-p
                terms.append(-math.inf if weight==0 else math.log(weight))
            if -math.inf in terms:logweights.append(-math.inf);continue
            # Pair potential induces correlated cardinality (not an independent Bernoulli law).
            pairs=sum(mask[i]*mask[j] for i in range(self.n) for j in range(i+1,self.n))
            old_joint=sum(mask[i]*mask[j] for i in range(self.n) for j in range(i+1,self.n) if _cogroup(group,i,j))
            logweights.append(math.fsum(terms)+self.population_coupling*(pairs+old_joint))
        return tuple((mask,p) for mask,p in zip(masks,_softmax_positive(logweights)) if p>0)

    def _influence_kernel(self,old,mask):
        possibilities=[]
        for i,live in enumerate(mask):
            if not live:possibilities.append(((-1,1.),));continue
            if old is None or old[3][i]<0:row=self.influence_initial
            else:row=self.influence_transition[old[3][i]]
            possibilities.append(tuple((j,p) for j,p in enumerate(row) if p>0))
        return tuple((tuple(j for j,p in entry),math.prod(p for j,p in entry)) for entry in product(*possibilities))

    def _spatial_kernel(self,old,mask,group,field,infl):
        live=tuple(i for i,p in enumerate(mask) if p)
        if not live:return (((-1,)*self.n,1.),)
        old_sites=old[1] if old is not None else (-1,)*self.n
        opts=tuple(range(self.site_count))
        choices=[];logw=[]
        for arr in product(opts,repeat=len(live)):
            sites=[-1]*self.n
            for i,x in zip(live,arr):sites[i]=x
            terms=[]
            for i in live:
                base=(self.birth_site[sites[i]] if old_sites[i]<0
                      else self.motion_transition[old_sites[i]][sites[i]])
                if base==0:terms=[-math.inf];break
                response=self.effective_response(field,infl[i])
                direction=2*sites[i]/max(1,self.site_count-1)-1
                terms.append(math.log(base)+self.field_motion_gain*response*direction)
            if -math.inf in terms:score=-math.inf
            else:
                coupling=0.
                for i in live:
                    for j in live:
                        if i>=j or sites[i]!=sites[j]:continue
                        coupling+=(self.group_motion_coupling if _cogroup(group,i,j)
                                   else self.nongroup_motion_coupling)
                score=math.fsum(terms)+coupling
            choices.append(tuple(sites));logw.append(score)
        return tuple((sites,p) for sites,p in zip(choices,_softmax_positive(logw)) if p>0)

    @lru_cache(maxsize=256)
    def transition_events(self,old:GWorld|None):
        """Normalized full joint transition with an explicit effective split/merge event label."""
        self.validate_world(old)
        field_row=self.field_initial if old is None else self.field_transition[old[0]]
        result=defaultdict(float)
        for field,fp in enumerate(field_row):
            if fp<=0:continue
            for mask,mp in self.existence_kernel(old):
                live=tuple(i for i,x in enumerate(mask) if x)
                for event,grp,gp in self.group_event_kernel(() if old is None else old[2],live):
                    for infl,ip in self._influence_kernel(old,mask):
                        if ip<=0:continue
                        for sites,sp in self._spatial_kernel(old,mask,grp,field,infl):
                            key=((field,sites,grp,infl),event)
                            result[key]+=fp*mp*gp*ip*sp
        total=math.fsum(result.values())
        if not math.isfinite(total) or abs(total-1)>1e-10:
            raise NumericInconclusive('joint G-family transition not normalized')
        return tuple((state,event,p) for (state,event),p in sorted(result.items()) if p>0)

    @lru_cache(maxsize=256)
    def transitions(self,old:GWorld|None):
        z=defaultdict(float)
        for state,event,p in self.transition_events(old):z[state]+=p
        return tuple(sorted(z.items()))

    def sensor_outcomes(self,state:GWorld,i:int,sensor:SensorLaw):
        f,sites,grp,infl=state
        x=sites[i];p=sensor.detection_by_state[x]
        baseline=sensor.mark_one_by_state[x]
        one=_logit_shift(baseline,sensor.field_gain*self.effective_response(f,infl[i]))
        return ((-1,1-p),(0,p*(1-one)),(1,p*one))


def _sensor_a(model:InteractingGroupModel,state:GWorld,sensor:SensorLaw,marks):
    """Target-origin enumeration with independent Poisson clutter remainder."""
    seen=Counter(marks)
    live=[i for i,x in enumerate(state[1]) if x>=0]
    z=0.
    for choices in product(*(model.sensor_outcomes(state,i,sensor) for i in live)):
        target=Counter(category for category,p in choices if category>=0)
        if any(target[k]>seen[k] for k in (0,1)):continue
        w=math.prod(p for category,p in choices)
        for k in (0,1):w*=_poisson(seen[k]-target[k],sensor.clutter_rate*sensor.clutter_mix[k])
        z+=w
    return z


def _sensor_b(model:InteractingGroupModel,state:GWorld,sensor:SensorLaw,marks):
    """Alternative count-generating-polynomial coefficient evaluation."""
    seen=Counter(marks);a,b=seen[0],seen[1]
    poly={(0,0):1.}
    for i,x in enumerate(state[1]):
        if x<0:continue
        nxt=defaultdict(float)
        for (q,r),w in poly.items():
            for k,p in model.sensor_outcomes(state,i,sensor):
                u,v=q+(k==0),r+(k==1)
                if u<=a and v<=b:nxt[(u,v)]+=w*p
        poly=nxt
    return math.fsum(w*_poisson(a-u,sensor.clutter_rate*sensor.clutter_mix[0])*
                     _poisson(b-v,sensor.clutter_rate*sensor.clutter_mix[1]) for (u,v),w in poly.items())


def epoch_likelihood(model,state,epoch:PhysicalEpoch,algorithm='A'):
    if algorithm not in ('A','B'):raise Refusal('E4 algorithm A/B only')
    if not isinstance(epoch,PhysicalEpoch):raise Refusal('expected PhysicalEpoch')
    sources={s.source_id for s in epoch.opportunities}
    if sources!=set(model.sensor_map):raise Refusal('E4 every configured sensor must be declared active or inactive')
    product_p=1.
    for op in epoch.opportunities:
        if op.status=='UNKNOWN':raise Refusal('unknown availability is not missing evidence')
        if op.status!='ACTIVE':continue
        fn=_sensor_a if algorithm=='A' else _sensor_b
        product_p*=fn(model,state,model.sensor_map[op.source_id],op.marks)
    return product_p


class ExactInteractingGroupFilter:
    """Exact finite-state joint posterior; no marginal PMBM factorization."""
    def __init__(self,model:InteractingGroupModel,*,max_worlds=800,max_work=300000,max_epochs=3,max_marks=8):
        if not isinstance(model,InteractingGroupModel):raise Refusal('expected E4 model')
        for k,x in (('max_worlds',max_worlds),('max_work',max_work),('max_epochs',max_epochs),('max_marks',max_marks)):
            if type(x) is not int or x<1:raise Refusal(k+' budget')
        self.model=model;self.max_worlds=max_worlds;self.max_work=max_work;self.max_epochs=max_epochs;self.max_marks=max_marks
        self.epochs=[];self.posterior={};self.log_evidence=0.;self.evidence_factors={}
        self.event_trace=[];self.generation=0;self.revisions=[];self.graph_digest=None

    def _predict(self):
        predicted=defaultdict(float);events=defaultdict(lambda:defaultdict(float));work=0
        for old,prior in (self.posterior.items() if self.epochs else [(None,1.)]):
            for state,event,p in self.model.transition_events(old):
                work+=1
                if work>self.max_work:raise BudgetExceeded('E4 exact transition work limit')
                v=prior*p
                if v==0:continue
                predicted[state]+=v;events[state][event]+=v
                if len(predicted)>self.max_worlds:raise BudgetExceeded('E4 world state budget exceeded')
        if abs(math.fsum(predicted.values())-1)>1e-9:raise NumericInconclusive('E4 predictive normalization')
        return predicted,events,work

    def _apply(self,epoch:PhysicalEpoch,algorithm='A'):
        if len(self.epochs)>=self.max_epochs:raise BudgetExceeded('E4 horizon budget')
        if sum(len(o.marks) for e in self.epochs+( [epoch] if isinstance(self.epochs,list) else (epoch,)) for o in e.opportunities)>self.max_marks:
            raise BudgetExceeded('E4 total categorical marks budget')
        if epoch.epoch!=len(self.epochs) or (self.epochs and epoch.event_time<=self.epochs[-1].event_time):
            raise Refusal('E4 requires ordered physical epochs: use correction replay for older data')
        seen={x.source_id for x in epoch.opportunities}
        if seen!=set(self.model.sensor_map):raise Refusal('E4 sensor coverage must be explicit')
        for o in epoch.opportunities:
            key=(o.source_id,o.event_id)
            if key in self.evidence_factors:raise Refusal('duplicate physical observation identity')
        predicted,events,work=self._predict()
        emissions={s:epoch_likelihood(self.model,s,epoch,algorithm) for s in predicted}
        masses={s:p*emissions[s] for s,p in predicted.items()}
        z=math.fsum(masses.values())
        if not math.isfinite(z) or z<=0:raise NumericInconclusive('E4 zero or nonfinite evidence')
        post={s:p/z for s,p in masses.items() if p>0}
        eventp=defaultdict(float)
        for s,by_event in events.items():
            for name,mass in by_event.items():eventp[name]+=mass*emissions[s]/z
        self.posterior=post;self.epochs.append(epoch);self.log_evidence+=math.log(z)
        for op in epoch.opportunities:
            self.evidence_factors[(op.source_id,op.event_id)]=(op.revision,op.factor_digest,epoch.epoch)
        self.event_trace.append({'epoch':epoch.epoch,'effective_group_events':dict(sorted(eventp.items())),
                                 'states':len(post),'transition_terms':work,'log_predictive':math.log(z)})
        return z

    def update(self,epoch:PhysicalEpoch,*,algorithm='A'):
        if not isinstance(epoch,PhysicalEpoch):raise Refusal('E4 update requires PhysicalEpoch')
        if epoch.epoch<len(self.epochs):
            if epoch==self.epochs[epoch.epoch]:return 1.
            raise Refusal('E4 changed previous epoch requires explicit correction')
        graph=graph_for_epochs(self.epochs+[epoch],self.model.model_digest)
        snapshot=(dict(self.posterior),list(self.epochs),self.log_evidence,dict(self.evidence_factors),
                  copy.deepcopy(self.event_trace),self.graph_digest)
        try:
            out=self._apply(epoch,algorithm)
            self.graph_digest=graph.graph_digest
            return out
        except Exception:
            self.posterior,self.epochs,self.log_evidence,self.evidence_factors,self.event_trace,self.graph_digest=snapshot
            raise

    def run(self,epochs,*,algorithm='A'):
        for e in epochs:self.update(e,algorithm=algorithm)
        return self.result()

    def correct(self,source_id,event_id,replacement:ObservationOpportunity,*,lag=2,algorithm='A'):
        key=(source_id,event_id)
        if key not in self.evidence_factors:raise Refusal('unknown factor correction')
        old_revision,old_digest,old_epoch=self.evidence_factors[key]
        if replacement.source_id!=source_id or replacement.event_id!=event_id:
            raise Refusal('correction changes source identity')
        if replacement.revision==old_revision and replacement.factor_digest==old_digest:return False
        if replacement.revision<=old_revision:raise Refusal('stale/conflicting revision')
        if len(self.epochs)-1-old_epoch>lag:raise Refusal('E4 correction beyond replay lag')
        changes=[]
        for ep in self.epochs:
            if ep.epoch!=old_epoch:changes.append(ep);continue
            ops=tuple(replacement if (o.source_id,o.event_id)==key else o for o in ep.opportunities)
            changes.append(PhysicalEpoch(ep.epoch,ep.event_time,ops,ep.epoch_id))
        fresh=ExactInteractingGroupFilter(self.model,max_worlds=self.max_worlds,max_work=self.max_work,max_epochs=self.max_epochs,max_marks=self.max_marks)
        fresh.run(changes,algorithm=algorithm)
        self.posterior=fresh.posterior;self.epochs=fresh.epochs;self.log_evidence=fresh.log_evidence
        self.evidence_factors=fresh.evidence_factors;self.graph_digest=fresh.graph_digest
        self.event_trace=fresh.event_trace;self.generation+=1
        self.revisions.append({'source_id':source_id,'event_id':event_id,'from':old_revision,'to':replacement.revision,
                               'generation':self.generation,'result_digest':digest(fresh.posterior_rows())})
        return True

    def posterior_rows(self):
        return [{'field':s[0],'site_states':s[1],'groups':s[2],'influence_modes':s[3],'probability':p}
                for s,p in sorted(self.posterior.items())]

    def result(self):
        if not self.epochs:raise Refusal('E4 requires at least one epoch')
        model=self.model
        field={str(j):math.fsum(p for s,p in self.posterior.items() if s[0]==j)
               for j in range(len(model.field_values))}
        exist={eid:math.fsum(p for s,p in self.posterior.items() if s[1][i]>=0)
               for i,eid in enumerate(model.entity_ids)}
        influence={eid:{str(j):math.fsum(p for s,p in self.posterior.items() if s[3][i]==j)
                        for j in range(len(model.influence_options))}
                   for i,eid in enumerate(model.entity_ids)}
        overlap={eid:math.fsum(p for s,p in self.posterior.items()
                               if s[3][i]>=0 and all(z>0 for z in model.influence_options[s[3][i]]))
                 for i,eid in enumerate(model.entity_ids)}
        pairs=[]
        for i in range(model.n):
            for j in range(i+1,model.n):
                both=math.fsum(p for s,p in self.posterior.items() if s[1][i]>=0 and s[1][j]>=0)
                joint=math.fsum(p for s,p in self.posterior.items() if _cogroup(s[2],i,j))
                pairs.append({'pair':[model.entity_ids[i],model.entity_ids[j]],
                              'p_exist_and_cogroup':joint,'p_both_exist':both,
                              'p_cogroup_given_both':joint/both if both>0 else None})
        return {'status':'E4_EXACT_FINITE_JOINT_G_BINARY64','claim':'SOFT_ONLY',
                'model_id':model.model_id,'model_digest':model.model_digest,
                'epochs':len(self.epochs),'generation':self.generation,
                'input_digest':digest([asdict(ep) for ep in self.epochs]),
                'factor_graph_digest':self.graph_digest,'log_evidence':self.log_evidence,
                'field_posterior':field,'entity_existence':exist,'group_pairs':pairs,
                'influence_mode_marginals':influence,'overlapping_influence_probability':overlap,
                'group_event_posterior':[x['effective_group_events'] for x in self.event_trace],
                'posterior_worlds':len(self.posterior),'posterior_rows':self.posterior_rows(),
                'trace':copy.deepcopy(self.event_trace),'revisions':copy.deepcopy(self.revisions),
                'assurance':{'general_variable_cardinality':False,'conditional_PMBM_closure':False,
                             'interval_certified':False,'external_validation':False,
                             'causal_identification':False,'production_authorized':False}}


def demo_model():
    return InteractingGroupModel(
        entity_ids=('e0','e1'),field_values=((-1.,.5),(.75,-.5)),
        field_initial=(.55,.45),field_transition=((.8,.2),(.2,.8)),
        site_count=2,birth_probability=(.7,.8),survival_probability=(.92,.9),
        birth_site=(.5,.5),motion_transition=((.8,.2),(.25,.75)),
        influence_options=((1.,0.),(0.,1.),(.75,.75)),
        influence_initial=(.35,.3,.35),influence_transition=((.8,.1,.1),(.1,.8,.1),(.1,.1,.8)),
        sensors=(SensorLaw('A',(.65,.9),(.15,.85),.08,(.55,.45),.35),
                 SensorLaw('B',(.72,.8),(.2,.8),.05,(.65,.35),-.25)),
        group_event_weights=(.55,.2,.25),population_coupling=.45,
        group_motion_coupling=.75,nongroup_motion_coupling=-.2,field_motion_gain=.2,
        model_id='E4_INTERACTING_FINITE_DEMO')
