"""B017 bootstrap particle inference for dynamic continuous overlapping W.

Proposal is EXACTLY the declared continuous Beta W law and the interacting
Gibbs site law (budgeted rejection). The sole optional event-tilt correction
is the analytic p/q ratio. SMC evidence and moments are estimates, not bounds.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass,asdict
import copy,math,random

from .common import Refusal,BudgetExceeded,NumericInconclusive,digest
from .evidence_graph import graph_for_epochs
from .multisensor_group import PhysicalEpoch,ObservationOpportunity
from .continuous_influence import ContinuousInfluenceGroupModel,CWorld,epoch_likelihood,_base_stub
from .variable_group import _choice,_grouped

@dataclass(frozen=True)
class ContinuousParticle:
    state:CWorld
    event:str
    weight:float
    ancestor:int|None

class ContinuousTransitionSampler:
    def __init__(self,model,seed=17,*,event_boost=1.,max_stage_draws=10000,max_total_draws=1000000):
        if not isinstance(model,ContinuousInfluenceGroupModel):raise Refusal('B017 model required')
        if type(seed) is not int or seed<0:raise Refusal('B017 nonnegative seed')
        if type(event_boost) not in (int,float) or not math.isfinite(event_boost) or not 0<event_boost<=100:
            raise Refusal('B017 event boost must be in (0,100]')
        for k,v in [('max_stage_draws',max_stage_draws),('max_total_draws',max_total_draws)]:
            if type(v) is not int or not 1<=v<=100000000:raise Refusal('B017 '+k)
        self.model=model;self.seed=seed;self.rng=random.Random(seed)
        self.event_boost=float(event_boost)
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.spatial_draws=0;self.spatial_accepted=0
        self.spatial_score_evaluations=0

    def sample(self,old:CWorld|None):
        m=self.model;m.validate_world(old);b=m.base
        fb=b.field_initial if old is None else b.field_transition[old[0]]
        field=_choice(self.rng,fb)
        populations=b.population_kernel(_base_stub(m,old))
        survivors,nnew,_=populations[_choice(self.rng,[p for s,k,p in populations])]
        nextid=0 if old is None else old[1]
        ids=tuple(sorted(survivors+tuple(range(nextid,nextid+nnew))))
        groups=b.group_kernel(_base_stub(m,old),ids)
        tilted=[p*(self.event_boost if e!='STAY' else 1.) for e,g,p in groups]
        tilt_total=math.fsum(tilted)
        event,part,_=groups[_choice(self.rng,tilted)]
        logcorrection=math.log(tilt_total)-(math.log(self.event_boost) if event!='STAY' else 0.)
        w=tuple(tuple(self.rng.betavariate(a,c) for a,c in m.influence_shapes(old,i)) for i in ids)
        if any(not 0<k<1 for item in w for k in item):
            raise NumericInconclusive('B017 Beta sampler returned boundary')
        previous={} if old is None else {i:s for i,s,_ in old[2]}
        bases=tuple(b.motion_transition[previous[i]] if i in previous else b.birth_site for i in ids)
        high=sum(abs(b.field_motion_gain*m.response(field,item)) for item in w)
        high+=max(0.,b.group_motion_coupling,b.nongroup_motion_coupling)*len(ids)*(len(ids)-1)/2
        # Only positions vary during this rejection loop. Never share
        # acceptance probabilities across different sampled transitions.
        acceptance={}
        sites=None
        if not ids:sites=()
        for _ in range(self.max_stage_draws) if ids else ():
            if self.spatial_draws>=self.max_total_draws:
                raise BudgetExceeded('B017 cumulative spatial-rejection budget')
            self.spatial_draws+=1
            positions=tuple(_choice(self.rng,row) for row in bases)
            accept=acceptance.get(positions)
            if accept is None:
                score=m.spatial_log_score(old,ids,positions,part,field,w)
                self.spatial_score_evaluations+=1
                base_score=math.fsum(math.log(row[k]) for row,k in zip(bases,positions))
                accept=math.exp(min(0.,score-base_score-high))
                if len(acceptance)<64 and type(m) is ContinuousInfluenceGroupModel:
                    acceptance[positions]=accept
            if self.rng.random()<accept:
                sites=positions;self.spatial_accepted+=1;break
        if sites is None:raise BudgetExceeded('B017 exact Gibbs spatial sampling stage cap')
        state=(field,nextid+nnew,tuple((i,s,item) for i,s,item in zip(ids,sites,w)),part)
        m.validate_world(state)
        return state,event,logcorrection

class ContinuousInfluenceParticleFilter:
    def __init__(self,model,*,particles=1024,seed=17,event_boost=1.,
                 max_epochs=6,max_marks=64,max_stage_draws=10000,max_total_draws=1000000,
                 overlap_threshold=.5):
        if not isinstance(model,ContinuousInfluenceGroupModel):raise Refusal('B017 model required')
        for name,v,cap in (('particles',particles,12000),('max_epochs',max_epochs,12),('max_marks',max_marks,1000)):
            if type(v) is not int or not 1<=v<=cap:raise Refusal('B017 '+name+' budget')
        if type(overlap_threshold) not in (int,float) or not math.isfinite(overlap_threshold) or not 0<overlap_threshold<1:
            raise Refusal('B017 overlap threshold')
        self.model=model;self.count=particles;self.seed=seed;self.event_boost=event_boost
        self.overlap_threshold=float(overlap_threshold)
        self.max_epochs=max_epochs;self.max_marks=max_marks
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.sampler=ContinuousTransitionSampler(model,seed=seed,event_boost=event_boost,
                    max_stage_draws=max_stage_draws,max_total_draws=max_total_draws)
        self.particles=[];self.epochs=[];self.factors={};self.graph_digest=None
        self.trace=[];self.log_evidence=0.;self.generation=0;self.revisions=[]

    def update(self,epoch:PhysicalEpoch):
        if not isinstance(epoch,PhysicalEpoch):raise Refusal('B017 physical epoch required')
        if epoch.epoch<len(self.epochs):
            if epoch==self.epochs[epoch.epoch]:return 1.
            raise Refusal('B017 prior source changed without correction')
        if epoch.epoch!=len(self.epochs) or (self.epochs and epoch.event_time<=self.epochs[-1].event_time):
            raise Refusal('B017 epoch ordering')
        if len(self.epochs)>=self.max_epochs:raise BudgetExceeded('B017 epoch limit')
        nmarks=sum(len(x.marks) for ep in self.epochs for x in ep.opportunities)
        nmarks+=sum(len(x.marks) for x in epoch.opportunities)
        if nmarks>self.max_marks:raise BudgetExceeded('B017 mark limit')
        if {x.source_id for x in epoch.opportunities}!=set(self.model.sensor_map):
            raise Refusal('B017 missing sensor opportunity')
        if any(x.status=='UNKNOWN' for x in epoch.opportunities):
            raise Refusal('B017 UNKNOWN sensor availability')
        if any((x.source_id,x.event_id) in self.factors for x in epoch.opportunities):
            raise Refusal('B017 raw-factor duplication')
        graph=graph_for_epochs(self.epochs+[epoch],self.model.model_digest)
        saved=(self.particles[:],self.epochs[:],self.factors.copy(),self.graph_digest,
              self.trace[:],self.log_evidence,self.sampler.rng.getstate(),
              self.sampler.spatial_draws,self.sampler.spatial_accepted)
        try:
            if self.epochs:
                ancestors=self.sampler.rng.choices(range(self.count),
                    weights=[p.weight for p in self.particles],k=self.count)
            else:ancestors=[None]*self.count
            items=[];logweights=[]
            for ancestor in ancestors:
                before=None if ancestor is None else self.particles[ancestor].state
                state,event,logratio=self.sampler.sample(before)
                likelihood=epoch_likelihood(self.model,state,epoch,'B')
                if not math.isfinite(likelihood) or likelihood<0:
                    raise NumericInconclusive('B017 likelihood numeric')
                items.append((state,event,ancestor))
                logweights.append(-math.inf if likelihood==0 else math.log(likelihood)+logratio)
            peak=max(logweights)
            if peak==-math.inf:raise NumericInconclusive('B017 zero represented evidence')
            raw=[math.exp(w-peak) if w!=-math.inf else 0. for w in logweights]
            z=math.fsum(raw)
            if z<=0 or not math.isfinite(z):raise NumericInconclusive('B017 invalid posterior weights')
            weights=[w/z for w in raw]
            increment=peak+math.log(z/self.count)
            current=[ContinuousParticle(s,e,w,a) for (s,e,a),w in zip(items,weights)]
            self.particles=current;self.epochs.append(epoch);self.log_evidence+=increment
            self.graph_digest=graph.graph_digest
            for op in epoch.opportunities:
                self.factors[(op.source_id,op.event_id)]=(op.revision,op.factor_digest,epoch.epoch)
            events={label:math.fsum(p.weight for p in current if p.event==label)
                    for label in ('STAY','SPLIT','MERGE')}
            self.trace.append({'epoch':epoch.epoch,'ess':1./math.fsum(w*w for w in weights),
                 'unique_cardinalities':len({len(p.state[2]) for p in current}),
                 'expected_live_count':math.fsum(p.weight*len(p.state[2]) for p in current),
                 'group_event_posterior':events,'spatial_rejection_draws_total':self.sampler.spatial_draws,
                 'log_predictive_estimate':increment})
            return math.exp(increment) if increment>-740 else 0.
        except Exception:
            (self.particles,self.epochs,self.factors,self.graph_digest,self.trace,
             self.log_evidence,rng,self.sampler.spatial_draws,self.sampler.spatial_accepted)=saved
            self.sampler.rng.setstate(rng)
            raise

    def run(self,epochs):
        for e in epochs:self.update(e)
        return self.result()

    def correct(self,source_id,event_id,replacement:ObservationOpportunity,*,lag=2):
        key=(source_id,event_id)
        if key not in self.factors:raise Refusal('B017 unknown correction key')
        oldrev,oldhash,t=self.factors[key]
        if (replacement.source_id,replacement.event_id)!=key:
            raise Refusal('B017 correction origin changes')
        if replacement.revision==oldrev and replacement.factor_digest==oldhash:return False
        if replacement.revision<=oldrev:raise Refusal('B017 stale correction')
        if len(self.epochs)-1-t>lag:raise Refusal('B017 replay lag')
        revised=[]
        for ep in self.epochs:
            if ep.epoch==t:
                ops=tuple(replacement if (x.source_id,x.event_id)==key else x for x in ep.opportunities)
                ep=PhysicalEpoch(ep.epoch,ep.event_time,ops,ep.epoch_id)
            revised.append(ep)
        fresh=ContinuousInfluenceParticleFilter(self.model,particles=self.count,seed=self.seed,
             event_boost=self.event_boost,max_epochs=self.max_epochs,max_marks=self.max_marks,
             max_stage_draws=self.max_stage_draws,max_total_draws=self.max_total_draws,
             overlap_threshold=self.overlap_threshold)
        fresh.run(revised) # Entire replay either succeeds or leaves original untouched
        self.particles=fresh.particles;self.epochs=fresh.epochs;self.factors=fresh.factors
        self.graph_digest=fresh.graph_digest;self.trace=fresh.trace;self.log_evidence=fresh.log_evidence
        self.sampler=fresh.sampler;self.generation+=1
        self.revisions.append({'factor':[source_id,event_id],'from':oldrev,'to':replacement.revision,
             'generation':self.generation,'posterior_digest':digest(self.posterior_digest_rows())})
        return True

    def posterior_digest_rows(self):
        return [(p.state,p.event,p.weight,p.ancestor) for p in self.particles]

    def result(self):
        if not self.epochs:raise Refusal('B017 no epochs')
        b=self.model.base;ps=self.particles
        def mass(test):return math.fsum(p.weight for p in ps if test(p.state))
        cardinality={str(n):mass(lambda s,n=n:len(s[2])==n) for n in range(b.max_live+1)}
        field={str(f):mass(lambda s,f=f:s[0]==f) for f in range(len(b.field_values))}
        m=self.model.max_ever_born if hasattr(self.model,'max_ever_born') else b.max_ever_born
        coords={}
        for i in range(m):
            entries=[(p.weight,w) for p in ps for j,_,w in p.state[2] if j==i]
            present=math.fsum(w for w,_ in entries)
            if present<=0:continue
            mean=[math.fsum(q*w[k] for q,w in entries)/present for k in (0,1)]
            second=[math.fsum(q*w[k]**2 for q,w in entries)/present for k in (0,1)]
            cross=math.fsum(q*w[0]*w[1] for q,w in entries)/present
            overlap=math.fsum(q for q,w in entries if w[0]>self.overlap_threshold and
                              w[1]>self.overlap_threshold)/present
            coords[str(i)]={'p_present':present,'mean_given_present':mean,
                'variance_given_present':[max(0.,second[k]-mean[k]**2) for k in (0,1)],
                'covariance_given_present':cross-mean[0]*mean[1],
                'p_both_influences_above_threshold_given_present':overlap}
        pair=[]
        for i in range(m):
            for j in range(i+1,m):
                both=mass(lambda s,i=i,j=j:{i,j}.issubset({x[0] for x in s[2]}))
                if both>0:
                    joint=mass(lambda s,i=i,j=j:_grouped(s[3],i,j))
                    pair.append({'birth_ordinals':[i,j],'p_both_exist':both,
                        'p_exist_and_cogroup':joint,'p_cogroup_given_both':joint/both})
        return {'status':'B017_CONTINUOUS_OVERLAP_G_SMC','claim':'SOFT_ONLY',
           'model_id':self.model.model_id,'model_digest':self.model.model_digest,
           'representation':'CHANGING_CARDINALITY_DYNAMIC_BETA_W_TWO_NONEXCLUSIVE_FIELDS',
           'epochs':len(self.epochs),'generation':self.generation,'particles':self.count,
           'seed':self.seed,'event_boost':self.event_boost,'overlap_threshold':self.overlap_threshold,
           'input_digest':digest([asdict(e) for e in self.epochs]),
           'factor_graph_digest':self.graph_digest,'log_evidence_estimate':self.log_evidence,
           'cardinality_posterior':cardinality,'field_posterior':field,
           'continuous_influence_posteriors':coords,'group_pairs':pair,
           'group_event_posteriors':[x['group_event_posterior'] for x in self.trace],
           'trace':copy.deepcopy(self.trace),'revisions':copy.deepcopy(self.revisions),
           'assurance':{'continuous_influence_membership_inferred':True,
               'two_nonexclusive_amplitudes_not_group_membership':True,
               'fixed_basis_and_scale_required':True,'normalized_beta_weight_law':True,
               'capped_B016_population':True,'population_cardinality_unbounded':False,
               'exact_joint_W_posterior':False,'global_particle_error_certificate':False,
               'E3_E4_measurement_bridge':False,'durable_G_SQLite':False,
               'independent_real_domain_validation':False}}
