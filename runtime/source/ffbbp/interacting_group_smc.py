"""B019 finite G-family sequential importance resampling with exact conditional draws.

Model specialization: the original E4 finite categorical-count *law*, including an
additive 4--12 Bernoulli slot extension with the identical pair energies. It is
NOT generic random-finite-set cardinality, PMBM closure, continuous W, or
independent real-world evaluation.

The population Gibbs law is sampled by rejecting from independent Bernoulli
masks with known (finite) pair-energy upper bound. Joint physical sites are
similarly drawn by exact rejection from field-tilted independent sites. Thus
no spatial or existence partition-function approximation occurs, provided the
sampler returns. A declared rejection-work cap FAILS CLOSED, never switches
to biased accepted samples. Group split/merge are exact combinatorial draws.

Resampling is multinomial; proposal ratios correct deliberate split/merge
oversampling. Particle likelihood and log-evidence are Monte Carlo estimates,
not exact or interval-enclosed posterior quantities.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import copy
import math
import random

from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .evidence_graph import graph_for_epochs
from .interacting_group import (InteractingGroupModel, GWorld, _cogroup,
                                _effective_partition, epoch_likelihood, _id, _number)
from .multisensor_group import ObservationOpportunity, PhysicalEpoch, canonical_partition


class ScalableInteractingGroupModel(InteractingGroupModel):
    """Conservative *fixed-slot* extension of E4 up to twelve uncertain slots.

    E4's original class remains unchanged with its 1--3-slot refusal. This
    subclass reuses the identical normalized E4 law, not new birth identities.
    Large-slot models may ONLY use the B019 direct sampler, not E4 enumeration.
    """
    def __post_init__(self):
        if not isinstance(self.entity_ids, (tuple,list)):
            raise Refusal('B019 entity IDs must be a sequence')
        n=len(self.entity_ids)
        if not 1<=n<=12:raise Refusal('B019 supports 1--12 fixed Bernoulli slots')
        if n<=3:
            super().__post_init__()
            return
        if len(set(self.entity_ids))!=n:raise Refusal('duplicate B019 entity identities')
        for ident in self.entity_ids:_id(ident,'entity')
        if len(self.birth_probability)!=n or len(self.survival_probability)!=n:
            raise Refusal('B019 entity probability vector length mismatch')
        for p in tuple(self.birth_probability)+tuple(self.survival_probability):
            if not 0<=_number(p,'slot probability')<=1:
                raise Refusal('B019 slot probability out of range')
        # E4 validates and canonicalizes every *shared* law and E4 sensor field.
        # The three-slot projection is a SCHEMA validator, not the proposal law.
        # All n-slot transition sampling uses every actual slot below.
        original={k:getattr(self,k) for k in self.__dataclass_fields__}
        original['entity_ids']=tuple(self.entity_ids[:3])
        original['birth_probability']=tuple(self.birth_probability[:3])
        original['survival_probability']=tuple(self.survival_probability[:3])
        checked=InteractingGroupModel(**original)
        for k in self.__dataclass_fields__:
            if k not in ('entity_ids','birth_probability','survival_probability'):
                object.__setattr__(self,k,getattr(checked,k))
        object.__setattr__(self,'entity_ids',tuple(self.entity_ids))
        object.__setattr__(self,'birth_probability',tuple(float(x) for x in self.birth_probability))
        object.__setattr__(self,'survival_probability',tuple(float(x) for x in self.survival_probability))

    def transition_events(self,old):
        if self.n>3:raise Refusal('B019 extended slots require direct joint sampling; E4 exact enumeration is bounded to 3')
        return super().transition_events(old)

    def transitions(self,old):
        if self.n>3:raise Refusal('B019 extended slots require direct joint sampling; E4 exact enumeration is bounded to 3')
        return super().transitions(old)


@dataclass(frozen=True)
class TransitionDraw:
    world:GWorld
    group_event:str
    log_p_over_q:float


class JointGTransitionSampler:
    """Exact conditional E4 transition sampler, with budgeted rejection and q.

    Splits are uniform over all nontrivial unordered bipartitions of any one
    existing block. Merges are uniform over pairs of blocks. The event boost
    changes only the event-label proposal and is corrected in log(p/q).
    """
    def __init__(self,model:InteractingGroupModel,seed=0,*,event_boost=1.,
                 max_stage_draws=10000,max_total_draws=1000000):
        if not isinstance(model,InteractingGroupModel):raise Refusal('B019 expects E4 G-family model')
        if type(seed) is not int or seed<0:raise Refusal('B019 seed must be nonnegative integer')
        if type(event_boost) not in (int,float) or not math.isfinite(event_boost) or not 0<event_boost<=100:
            raise Refusal('B019 split/merge proposal multiplier out of scope')
        for k,v in (('max_stage_draws',max_stage_draws),('max_total_draws',max_total_draws)):
            if type(v) is not int or v<1:raise Refusal('B019 '+k+' must be positive integer')
        self.model=model;self.rng=random.Random(seed);self.seed=seed
        self.event_boost=float(event_boost)
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.population_draws=0;self.site_draws=0;self.accepted_population=0;self.accepted_site=0

    @property
    def draws(self):return self.population_draws+self.site_draws

    def _spend(self,stage):
        if self.draws>=self.max_total_draws:raise BudgetExceeded('B019 total rejection-proposal budget exhausted')
        if stage=='population':self.population_draws+=1
        else:self.site_draws+=1

    def _choice(self,probs):
        total=math.fsum(probs)
        if not math.isfinite(total) or total<=0:raise NumericInconclusive('B019 proposal has no positive support')
        u=self.rng.random()*total;partial=0.;last=None
        for j,p in enumerate(probs):
            if p<0 or not math.isfinite(p):raise NumericInconclusive('invalid B019 proposal probability')
            if p>0:last=j
            partial+=p
            if u<partial:return j
        return last

    def _population(self,old):
        m=self.model;n=m.n
        old_sites=(-1,)*n if old is None else old[1]
        old_parts=() if old is None else old[2]
        old_joint=sum(len(b)*(len(b)-1)//2 for b in old_parts)
        max_pairs=n*(n-1)//2+old_joint
        bound=max(0.,m.population_coupling)*max_pairs
        ps=[m.birth_probability[i] if old_sites[i]<0 else m.survival_probability[i] for i in range(n)]
        for attempt in range(self.max_stage_draws):
            self._spend('population')
            mask=tuple(int(self.rng.random()<p) for p in ps)
            count=sum(mask);paired=count*(count-1)//2
            for group in old_parts:
                a=sum(mask[i] for i in group)
                paired+=a*(a-1)//2
            energy=m.population_coupling*paired
            # Rejection from independent Bernoulli q0 gives exact normalized
            # interacting mask law; no unknown Gibbs normalizer in weights.
            if self.rng.random()<math.exp(energy-bound):
                self.accepted_population+=1
                return mask
        raise BudgetExceeded('B019 interacting population rejection budget exhausted; no approximate fallback')

    def _group(self,old,live):
        m=self.model;base=_effective_partition(() if old is None else old[2],live)
        ns=tuple((1<<(len(b)-1))-1 for b in base)
        total_splits=sum(ns);total_merges=len(base)*(len(base)-1)//2
        ps,pt,pm=m.group_event_weights
        weights={'STAY':ps+(pt if total_splits==0 else 0.)+(pm if total_merges==0 else 0.),
                 'SPLIT':pt if total_splits else 0.,'MERGE':pm if total_merges else 0.}
        options=('STAY','SPLIT','MERGE')
        boost=self.event_boost
        q=tuple(weights[k]*(boost if k!='STAY' else 1.) for k in options)
        z=math.fsum(q)
        if z<=0 or abs(math.fsum(weights.values())-1.)>1e-12:
            raise NumericInconclusive('B019 group event proposal invalid')
        label=options[self._choice(q)]
        correction=math.log(z)-(math.log(boost) if label!='STAY' else 0.)
        if label=='STAY':return base,label,correction
        if label=='MERGE':
            pairs=[(i,j) for i in range(len(base)) for j in range(i+1,len(base))]
            i,j=pairs[self.rng.randrange(len(pairs))]
            result=canonical_partition(tuple(b for k,b in enumerate(base) if k not in (i,j))+(base[i]+base[j],))
            return result,label,correction
        j=self._choice(ns)
        block=base[j]
        # Anchor block[0] in the first fragment, choose one of
        # 2^(k-1)-1 nonempty complementary fragments uniformly.
        bits=self.rng.randrange(1,1<<(len(block)-1))
        left=(block[0],)+tuple(block[k+1] for k in range(len(block)-1) if not bits&(1<<k))
        right=tuple(block[k+1] for k in range(len(block)-1) if bits&(1<<k))
        result=canonical_partition(tuple(b for k,b in enumerate(base) if k!=j)+(left,right))
        return result,label,correction

    def _influences(self,old,mask):
        m=self.model
        rows=[]
        for i,live in enumerate(mask):
            if not live:rows.append(-1);continue
            distribution=(m.influence_initial if old is None or old[3][i]<0
                          else m.influence_transition[old[3][i]])
            rows.append(self._choice(distribution))
        return tuple(rows)

    def _sites(self,old,mask,group,field,influences):
        m=self.model
        live=[i for i,s in enumerate(mask) if s]
        if not live:
            self._spend('site');self.accepted_site+=1
            return (-1,)*m.n
        previous=(-1,)*m.n if old is None else old[1]
        probs=[]
        for i in live:
            bases=m.birth_site if previous[i]<0 else m.motion_transition[previous[i]]
            response=m.effective_response(field,influences[i])
            scores=[(-math.inf if b<=0 else math.log(b)+m.field_motion_gain*response*(2*j/max(1,m.site_count-1)-1))
                    for j,b in enumerate(bases)]
            mx=max(scores)
            if mx==-math.inf:raise NumericInconclusive('B019 site proposal has no support')
            raw=[0. if x==-math.inf else math.exp(x-mx) for x in scores]
            z=math.fsum(raw)
            probs.append([x/z for x in raw])
        coupling_pairs=[];bound=0.
        for a,i in enumerate(live):
            for b in range(a+1,len(live)):
                j=live[b]
                c=m.group_motion_coupling if _cogroup(group,i,j) else m.nongroup_motion_coupling
                coupling_pairs.append((a,b,c));bound+=max(0.,c)
        for attempt in range(self.max_stage_draws):
            self._spend('site')
            values=[self._choice(row) for row in probs]
            energy=math.fsum(c for a,b,c in coupling_pairs if values[a]==values[b])
            if self.rng.random()<math.exp(energy-bound):
                sites=[-1]*m.n
                for i,v in zip(live,values):sites[i]=v
                self.accepted_site+=1
                return tuple(sites)
        raise BudgetExceeded('B019 interacting joint-motion rejection budget exhausted; no approximate fallback')

    def sample(self,old:GWorld|None)->TransitionDraw:
        self.model.validate_world(old)
        m=self.model
        field=self._choice(m.field_initial if old is None else m.field_transition[old[0]])
        mask=self._population(old)
        live=tuple(i for i,p in enumerate(mask) if p)
        group,label,correction=self._group(old,live)
        influence=self._influences(old,mask)
        sites=self._sites(old,mask,group,field,influence)
        state=(field,sites,group,influence)
        m.validate_world(state)
        return TransitionDraw(state,label,correction)


@dataclass(frozen=True)
class GParticle:
    state:GWorld
    event:str
    weight:float
    ancestor:int|None


class JointGParticleFilter:
    """Finite interacting-G particle filter with complete factor/replay boundaries.

    Resamples each previous filtering population multinomially, then draws
    conditional K_t; split/merge tilt q is corrected in p/q. Evidence is the
    product of mean *unnormalized* incremental importance weights. Neither
    ESS nor particle variance is a finite-sample global posterior error bound.
    """
    def __init__(self,model:InteractingGroupModel,*,particles=1024,seed=1701,
                 event_boost=1.,max_epochs=20,max_marks=128,
                 max_stage_draws=10000,max_total_draws=1000000):
        if not isinstance(model,InteractingGroupModel):raise Refusal('B019 requires interacting-G model')
        for k,v,limit in (('particles',particles,200000),('max_epochs',max_epochs,1000),('max_marks',max_marks,100000)):
            if type(v) is not int or not 1<=v<=limit:raise Refusal('B019 invalid '+k)
        self.model=model;self.particle_count=particles;self.seed=seed
        self.event_boost=event_boost;self.max_epochs=max_epochs;self.max_marks=max_marks
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.sampler=JointGTransitionSampler(model,seed,event_boost=event_boost,
                       max_stage_draws=max_stage_draws,max_total_draws=max_total_draws)
        self.particle_state=[];self.epochs=[];self.factor_ids={};self.graph_digest=None
        self.log_evidence=0.;self.trace=[];self.revisions=[];self.generation=0

    def update(self,epoch:PhysicalEpoch):
        if not isinstance(epoch,PhysicalEpoch):raise Refusal('B019 requires PhysicalEpoch')
        if epoch.epoch<len(self.epochs):
            if epoch==self.epochs[epoch.epoch]:return 1.
            raise Refusal('B019 historical revision requires explicit correct()')
        if epoch.epoch!=len(self.epochs) or (self.epochs and epoch.event_time<=self.epochs[-1].event_time):
            raise Refusal('B019 physical epochs must be consecutive and time ordered')
        if len(self.epochs)>=self.max_epochs:raise BudgetExceeded('B019 horizon budget exceeded')
        if sum(len(o.marks) for e in self.epochs for o in e.opportunities)+sum(len(o.marks) for o in epoch.opportunities)>self.max_marks:
            raise BudgetExceeded('B019 total observed marks budget exceeded')
        if {o.source_id for o in epoch.opportunities}!=set(self.model.sensor_map):
            raise Refusal('B019 sensor opportunities must explicitly cover all configured sources')
        if any(o.status=='UNKNOWN' for o in epoch.opportunities):
            raise Refusal('B019 UNKNOWN opportunity not modeled')
        if any((o.source_id,o.event_id) in self.factor_ids for o in epoch.opportunities):
            raise Refusal('B019 duplicate physical source factor')
        graph=graph_for_epochs(self.epochs+[epoch],self.model.model_digest)
        old=(list(self.particle_state),list(self.epochs),dict(self.factor_ids),self.graph_digest,
             self.log_evidence,copy.deepcopy(self.trace),
             self.sampler.rng.getstate(),self.sampler.population_draws,self.sampler.site_draws,
             self.sampler.accepted_population,self.sampler.accepted_site)
        try:
            count=self.particle_count
            if not self.epochs:
                ancestors=[None]*count
            else:
                ancestors=self.sampler.rng.choices(range(count),weights=[p.weight for p in self.particle_state],k=count)
            trial=[];logweights=[]
            for ancestor in ancestors:
                prev=None if ancestor is None else self.particle_state[ancestor].state
                drawn=self.sampler.sample(prev)
                likelihood=epoch_likelihood(self.model,drawn.world,epoch,algorithm='B')
                if likelihood<0 or not math.isfinite(likelihood):raise NumericInconclusive('B019 emission invalid')
                logw=(-math.inf if likelihood==0 else math.log(likelihood)+drawn.log_p_over_q)
                trial.append((drawn.world,drawn.group_event,ancestor));logweights.append(logw)
            hi=max(logweights)
            if hi==-math.inf:raise NumericInconclusive('B019 particle support collapse: no positive evidence')
            scaled=[0. if v==-math.inf else math.exp(v-hi) for v in logweights]
            total=math.fsum(scaled)
            if total<=0 or not math.isfinite(total):raise NumericInconclusive('B019 invalid particle weights')
            weights=[v/total for v in scaled]
            log_predictive=hi+math.log(total/count)
            ess=1./math.fsum(w*w for w in weights)
            self.particle_state=[GParticle(s,e,w,a) for (s,e,a),w in zip(trial,weights)]
            self.log_evidence+=log_predictive
            ev={name:math.fsum(p.weight for p in self.particle_state if p.event==name)
                for name in ('STAY','SPLIT','MERGE')}
            self.epochs.append(epoch)
            for op in epoch.opportunities:
                self.factor_ids[(op.source_id,op.event_id)]=(op.revision,op.factor_digest,epoch.epoch)
            self.graph_digest=graph.graph_digest
            self.trace.append({'epoch':epoch.epoch,'log_predictive_estimate':log_predictive,'ess':ess,
               'effective_group_events':ev,'unique_worlds':len({p.state for p in self.particle_state}),
               'proposal_draws_total':self.sampler.draws,
               'population_acceptance':self.sampler.accepted_population/max(1,self.sampler.population_draws),
               'motion_acceptance':self.sampler.accepted_site/max(1,self.sampler.site_draws)})
            return math.exp(log_predictive) if log_predictive>-740 else 0.
        except Exception:
            (self.particle_state,self.epochs,self.factor_ids,self.graph_digest,self.log_evidence,self.trace,
             rng,pd,sd,pa,sa)=old
            self.sampler.rng.setstate(rng);self.sampler.population_draws=pd;self.sampler.site_draws=sd
            self.sampler.accepted_population=pa;self.sampler.accepted_site=sa
            raise

    def run(self,epochs):
        for ep in epochs:self.update(ep)
        return self.result()

    def correct(self,source_id,event_id,replacement:ObservationOpportunity,*,lag=2):
        key=(source_id,event_id)
        if key not in self.factor_ids:raise Refusal('B019 correction factor not found')
        prior_revision,prior_digest,at=self.factor_ids[key]
        if (replacement.source_id,replacement.event_id)!=key:raise Refusal('B019 replacement changes source identity')
        if replacement.revision==prior_revision and replacement.factor_digest==prior_digest:return False
        if replacement.revision<=prior_revision:raise Refusal('B019 stale/conflicting correction revision')
        if len(self.epochs)-1-at>lag:raise Refusal('B019 correction beyond declared replay lag')
        epochs=[]
        for ep in self.epochs:
            if ep.epoch==at:
                ops=tuple(replacement if (x.source_id,x.event_id)==key else x for x in ep.opportunities)
                ep=PhysicalEpoch(ep.epoch,ep.event_time,ops,ep.epoch_id)
            epochs.append(ep)
        fresh=JointGParticleFilter(self.model,particles=self.particle_count,seed=self.seed,
             event_boost=self.event_boost,max_epochs=self.max_epochs,max_marks=self.max_marks,
             max_stage_draws=self.max_stage_draws,max_total_draws=self.max_total_draws)
        fresh.run(epochs)  # if this refuses, original instance stays unchanged
        self.particle_state=fresh.particle_state;self.epochs=fresh.epochs;self.factor_ids=fresh.factor_ids
        self.graph_digest=fresh.graph_digest;self.log_evidence=fresh.log_evidence;self.trace=fresh.trace
        self.sampler=fresh.sampler;self.generation+=1
        self.revisions.append({'factor':[source_id,event_id],'from':prior_revision,'to':replacement.revision,
                 'generation':self.generation,'new_posterior_digest':digest(fresh.posterior_rows())})
        return True

    def posterior_rows(self):
        agg=defaultdict(float)
        for p in self.particle_state:agg[p.state]+=p.weight
        return [{'field':s[0],'site_states':s[1],'groups':s[2],
                 'influence_modes':s[3],'probability':w} for s,w in sorted(agg.items())]

    def result(self):
        if not self.epochs:raise Refusal('B019 requires an observed epoch')
        m=self.model;parts=self.particle_state
        def weight(pred):return math.fsum(p.weight for p in parts if pred(p.state))
        field={str(j):weight(lambda s:s[0]==j) for j in range(len(m.field_values))}
        existence={ident:weight(lambda s,i=i:s[1][i]>=0) for i,ident in enumerate(m.entity_ids)}
        inf={ident:{str(j):weight(lambda s,i=i,j=j:s[3][i]==j)
                    for j in range(len(m.influence_options))} for i,ident in enumerate(m.entity_ids)}
        overlap={ident:weight(lambda s,i=i:s[3][i]>=0 and all(v>0 for v in m.influence_options[s[3][i]]))
                 for i,ident in enumerate(m.entity_ids)}
        pairs=[]
        for i in range(m.n):
            for j in range(i+1,m.n):
                both=weight(lambda s,i=i,j=j:s[1][i]>=0 and s[1][j]>=0)
                together=weight(lambda s,i=i,j=j:_cogroup(s[2],i,j))
                pairs.append({'pair':[m.entity_ids[i],m.entity_ids[j]],'p_exist_and_cogroup':together,
                              'p_both_exist':both,'p_cogroup_given_both':together/both if both else None})
        return {'status':'B019_FINITE_G_JOINT_PARTICLE_APPROXIMATION','claim':'SOFT_ONLY',
                'model_id':m.model_id,'model_digest':m.model_digest,
                'representation':'FIXED_BERNOULLI_SLOTS_WITH_INTERACTIONS',
                'epochs':len(self.epochs),'generation':self.generation,'particles':self.particle_count,
                'seed':self.seed,'event_proposal_boost':self.event_boost,
                'input_digest':digest([asdict(ep) for ep in self.epochs]),
                'factor_graph_digest':self.graph_digest,'log_evidence_estimate':self.log_evidence,
                'field_posterior':field,'entity_existence':existence,'group_pairs':pairs,
                'influence_mode_marginals':inf,'overlapping_influence_probability':overlap,
                'group_event_posterior':[x['effective_group_events'] for x in self.trace],
                'posterior_worlds':len(self.posterior_rows()),'posterior_rows':self.posterior_rows(),
                'trace':copy.deepcopy(self.trace),'revisions':copy.deepcopy(self.revisions),
                'assurance':{'complete_transition_samples':True,
                             'proposal_weights_corrected':True,
                             'likelihood_type':'E4_CATEGORICAL_COUNT_PGF',
                             'numerical_precision':'binary64',
                             'posterior_exact':False,'finite_sample_global_error_certificate':False,
                             'unbounded_cardinality':False,'continuous_field_influence':False,
                             'conditional_PMBM_closure':False,'full_history_smoothing':False,
                             'durable_SQLite_E4_journal':False,'external_validation':False,
                             'causal_identification':False,'production_authorized':False}}
