"""B016 bounded variable-cardinality G-family bootstrap SMC.

Sample from the actual capped, interacting joint transition. Spatial Gibbs
samples are exact *conditional on accepted rejection sampling*; budget refusal
never silently substitutes an approximate transition. Optional group event
boost uses the corresponding p/q correction. The posterior/evidence remain
Monte Carlo estimates and do not inherit B16 numerical interval claims.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import asdict, dataclass
import copy, math, random

from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .evidence_graph import graph_for_epochs
from .multisensor_group import PhysicalEpoch, ObservationOpportunity
from .variable_group import (VariableCardinalityGroupModel, VWorld, epoch_likelihood,
                             _choice, _grouped)


@dataclass(frozen=True)
class VariableParticle:
    state:VWorld
    event:str
    weight:float
    ancestor:int|None


class VariableGTransitionSampler:
    def __init__(self,model:VariableCardinalityGroupModel,seed=17,*,event_boost=1.,
                 max_stage_draws=10000,max_total_draws=1000000):
        if not isinstance(model,VariableCardinalityGroupModel):raise Refusal('B016 model type')
        if type(seed) is not int or seed<0:raise Refusal('B016 seed')
        if type(event_boost) not in (float,int) or not math.isfinite(event_boost) or not 0<event_boost<=100:
            raise Refusal('B016 event boost')
        for key,v in [('max_stage_draws',max_stage_draws),('max_total_draws',max_total_draws)]:
            if type(v) is not int or v<1:raise Refusal('B016 '+key)
        self.model=model;self.seed=seed;self.rng=random.Random(seed)
        self.event_boost=float(event_boost)
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.spatial_draws=0;self.spatial_accepted=0

    def sample(self,old:VWorld|None):
        m=self.model;m.validate_world(old)
        frow=m.field_initial if old is None else m.field_transition[old[0]]
        f=_choice(self.rng,frow)
        population=m.population_kernel(old)
        survivors,k,_=population[_choice(self.rng,[v[2] for v in population])]
        next_id=0 if old is None else old[1]
        ids=tuple(sorted(survivors+tuple(range(next_id,next_id+k))))
        groups=m.group_kernel(old,ids)
        raw=tuple(p*(self.event_boost if event!='STAY' else 1.) for event,part,p in groups)
        denominator=math.fsum(raw)
        selected=_choice(self.rng,raw)
        event,part,_=groups[selected]
        log_p_over_q=(math.log(denominator)-(math.log(self.event_boost) if event!='STAY' else 0.))
        modes=tuple(_choice(self.rng,row) for row in m.influence_rows(old,ids))
        prev={} if old is None else {i:s for i,s,w in old[2]}
        bases=tuple(m.motion_transition[prev[i]] if i in prev else m.birth_site for i in ids)
        # Upper bound on field/pair potential. The base product is a normalized
        # categorical proposal, and rejection integrates the unknown spatial Z.
        n=len(ids);field_bound=sum(abs(m.field_motion_gain*m.response(f,w)) for w in modes)
        pair_bound=max(0.,m.group_motion_coupling,m.nongroup_motion_coupling)*n*(n-1)/2
        bound=field_bound+pair_bound
        if not ids:
            sites=()
        else:
            sites=None
            for _ in range(self.max_stage_draws):
                if self.spatial_draws>=self.max_total_draws:
                    raise BudgetExceeded('B016 exact spatial rejection budget')
                self.spatial_draws+=1
                candidate=tuple(_choice(self.rng,row) for row in bases)
                score=m.spatial_log_score(old,ids,candidate,part,f,modes)
                base_log=math.fsum(math.log(bases[j][site]) for j,site in enumerate(candidate))
                energy=score-base_log
                # Accept rejection using the *true* Gibbs interaction and
                # field potential, not a product of per-entity filters.
                accept=math.exp(min(0.,energy-bound))
                if self.rng.random()<accept:
                    sites=candidate;self.spatial_accepted+=1;break
            if sites is None:raise BudgetExceeded('B016 spatial rejection stage budget')
        world=(f,next_id+k,tuple((i,s,w) for i,s,w in zip(ids,sites,modes)),part)
        m.validate_world(world)
        return world,event,log_p_over_q


class VariableGParticleFilter:
    """Source/revision guarded bootstrap SMC with monotonic dynamic birth IDs."""
    def __init__(self,model:VariableCardinalityGroupModel,*,particles=512,seed=17,
                 event_boost=1.,max_epochs=6,max_marks=64,max_stage_draws=10000,
                 max_total_draws=1000000):
        if not isinstance(model,VariableCardinalityGroupModel):raise Refusal('B016 model required')
        for name,v,cap in (('particles',particles,10000),('max_epochs',max_epochs,12),('max_marks',max_marks,1000)):
            if type(v) is not int or not 1<=v<=cap:raise Refusal('B016 '+name+' cap')
        self.model=model;self.count=particles;self.seed=seed;self.event_boost=event_boost
        self.max_epochs=max_epochs;self.max_marks=max_marks
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.sampler=VariableGTransitionSampler(model,seed,event_boost=event_boost,
                         max_stage_draws=max_stage_draws,max_total_draws=max_total_draws)
        self.particles=[];self.epochs=[];self.factors={};self.graph_digest=None
        self.trace=[];self.log_evidence=0.;self.generation=0;self.revisions=[]

    def update(self,epoch:PhysicalEpoch):
        if not isinstance(epoch,PhysicalEpoch):raise Refusal('B016 requires PhysicalEpoch')
        if epoch.epoch<len(self.epochs):
            if epoch==self.epochs[epoch.epoch]:return 1.
            raise Refusal('B016 previous observations require explicit correct()')
        if epoch.epoch!=len(self.epochs) or (self.epochs and epoch.event_time<=self.epochs[-1].event_time):
            raise Refusal('B016 physical epochs ordered')
        if len(self.epochs)>=self.max_epochs:raise BudgetExceeded('B016 horizon cap')
        total_marks=sum(len(op.marks) for e in self.epochs for op in e.opportunities)
        if total_marks+sum(len(op.marks) for op in epoch.opportunities)>self.max_marks:
            raise BudgetExceeded('B016 mark cap')
        if {op.source_id for op in epoch.opportunities}!=set(self.model.sensor_map):
            raise Refusal('B016 all sensors must be declared')
        if any(op.status=='UNKNOWN' for op in epoch.opportunities):
            raise Refusal('B016 UNKNOWN sensor availability')
        if any((op.source_id,op.event_id) in self.factors for op in epoch.opportunities):
            raise Refusal('B016 duplicate source factor')
        graph=graph_for_epochs(self.epochs+[epoch],self.model.model_digest)
        backup=(self.particles[:],self.epochs[:],self.factors.copy(),self.graph_digest,
                self.trace[:],self.log_evidence,self.sampler.rng.getstate(),
                self.sampler.spatial_draws,self.sampler.spatial_accepted)
        try:
            if self.epochs:
                ancestors=self.sampler.rng.choices(range(self.count),
                          weights=[p.weight for p in self.particles],k=self.count)
            else:ancestors=[None]*self.count
            items=[];logweights=[]
            for a in ancestors:
                before=None if a is None else self.particles[a].state
                world,event,logcorrection=self.sampler.sample(before)
                v=epoch_likelihood(self.model,world,epoch,'B')
                if v<0 or not math.isfinite(v):raise NumericInconclusive('B016 nonfinite likelihood')
                items.append((world,event,a))
                logweights.append(-math.inf if v==0 else math.log(v)+logcorrection)
            peak=max(logweights)
            if peak==-math.inf:raise NumericInconclusive('B016 zero particle evidence')
            raw=[math.exp(v-peak) if v>-math.inf else 0. for v in logweights]
            total=math.fsum(raw)
            if not total>0 or not math.isfinite(total):raise NumericInconclusive('B016 weight normalization')
            weights=[w/total for w in raw]
            inc=peak+math.log(total/self.count)
            ens=[VariableParticle(s,e,w,a) for (s,e,a),w in zip(items,weights)]
            self.particles=ens;self.epochs.append(epoch)
            self.log_evidence+=inc
            self.graph_digest=graph.graph_digest
            for op in epoch.opportunities:
                self.factors[(op.source_id,op.event_id)]=(op.revision,op.factor_digest,epoch.epoch)
            events={name:math.fsum(p.weight for p in ens if p.event==name)
                    for name in ('STAY','SPLIT','MERGE')}
            self.trace.append({'epoch':epoch.epoch,'ess':1/math.fsum(w*w for w in weights),
               'unique_live_counts':len({len(p.state[2]) for p in ens}),
               'unique_worlds':len({p.state for p in ens}),
               'expected_live':math.fsum(p.weight*len(p.state[2]) for p in ens),
               'effective_group_events':events,'log_predictive_estimate':inc,
               'spatial_rejection_draws_total':self.sampler.spatial_draws})
            return math.exp(inc) if inc>-740 else 0.
        except Exception:
            (self.particles,self.epochs,self.factors,self.graph_digest,self.trace,
             self.log_evidence,rng,self.sampler.spatial_draws,self.sampler.spatial_accepted)=backup
            self.sampler.rng.setstate(rng)
            raise

    def run(self,epochs):
        for ep in epochs:self.update(ep)
        return self.result()

    def correct(self,source_id,event_id,replacement:ObservationOpportunity,*,lag=2):
        key=(source_id,event_id)
        if key not in self.factors:raise Refusal('B016 correction key absent')
        old_revision,old_hash,at=self.factors[key]
        if (replacement.source_id,replacement.event_id)!=key:raise Refusal('B016 source identity changes')
        if replacement.revision==old_revision and replacement.factor_digest==old_hash:return False
        if replacement.revision<=old_revision:raise Refusal('B016 stale source revision')
        if len(self.epochs)-1-at>lag:raise Refusal('B016 correction beyond replay lag')
        corrected=[]
        for ep in self.epochs:
            if ep.epoch==at:
                ops=tuple(replacement if (x.source_id,x.event_id)==key else x for x in ep.opportunities)
                ep=PhysicalEpoch(ep.epoch,ep.event_time,ops,ep.epoch_id)
            corrected.append(ep)
        fresh=VariableGParticleFilter(self.model,particles=self.count,seed=self.seed,
             event_boost=self.event_boost,max_epochs=self.max_epochs,max_marks=self.max_marks,
             max_stage_draws=self.max_stage_draws,max_total_draws=self.max_total_draws)
        fresh.run(corrected)
        self.particles=fresh.particles;self.epochs=fresh.epochs;self.factors=fresh.factors
        self.graph_digest=fresh.graph_digest;self.trace=fresh.trace;self.log_evidence=fresh.log_evidence
        self.sampler=fresh.sampler;self.generation+=1
        self.revisions.append({'factor':[source_id,event_id],'from':old_revision,'to':replacement.revision,
                               'generation':self.generation,'posterior_digest':digest(fresh.posterior_rows())})
        return True

    def posterior_rows(self):
        total=defaultdict(float)
        for p in self.particles:total[p.state]+=p.weight
        return [{'field':s[0],'next_birth_id':s[1],'entities':s[2],'groups':s[3],
                 'probability':w} for s,w in sorted(total.items())]

    def result(self):
        if not self.epochs:raise Refusal('B016 no epochs')
        parts=self.particles;m=self.model
        def mass(test):return math.fsum(p.weight for p in parts if test(p.state))
        cardinality={str(i):mass(lambda s,i=i:len(s[2])==i) for i in range(m.max_live+1)}
        births={str(i):mass(lambda s,i=i:s[1]==i) for i in range(m.max_ever_born+1)}
        field={str(i):mass(lambda s,i=i:s[0]==i) for i in range(len(m.field_values))}
        # Birth-ordinal IDs are internal genealogy indices; never identifiable people.
        pairs=[]
        for i in range(m.max_ever_born):
            for j in range(i+1,m.max_ever_born):
                both=mass(lambda s,i=i,j=j:{i,j}.issubset({x[0] for x in s[2]}))
                together=mass(lambda s,i=i,j=j:_grouped(s[3],i,j))
                if both>0:
                    pairs.append({'birth_ordinals':[i,j], 'p_exist_and_cogroup':together,
                                  'p_both_exist':both,'p_cogroup_given_both':together/both})
        return {'status':'B016_BOUNDED_VARIABLE_CARDINALITY_G_SMC','claim':'SOFT_ONLY',
                'model_id':m.model_id,'model_digest':m.model_digest,
                'representation':'MONOTONIC_BIRTH_IDS_NO_FIXED_BERNOULLI_SLOTS',
                'epochs':len(self.epochs),'generation':self.generation,'particles':self.count,
                'seed':self.seed,'event_boost':self.event_boost,
                'input_digest':digest([asdict(ep) for ep in self.epochs]),
                'factor_graph_digest':self.graph_digest,
                'log_evidence_estimate':self.log_evidence,
                'cardinality_posterior':cardinality,'cumulative_birth_count_posterior':births,
                'field_posterior':field,'group_pairs':pairs,
                'group_event_posterior':[t['effective_group_events'] for t in self.trace],
                'posterior_rows':self.posterior_rows(),'trace':copy.deepcopy(self.trace),
                'revisions':copy.deepcopy(self.revisions),
                'assurance':{'explicit_capped_joint_Gibbs_Poisson_law':True,
                    'unbounded_cardinality':False,'caps_are_part_of_model_not_error_bounds':True,
                    'independently_verified_small_reference':False,
                    'continuous_influence_weights':False,'general_PMBM_closure':False,
                    'global_SMC_error_certificate':False,'independent_real_domain_validation':False,
                    'E3_E4_measurement_bridge':False,'durable_E4_SQLite':False}}
