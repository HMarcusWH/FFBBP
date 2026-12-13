"""Finite-site G-population / continuous W / latent extent / Gaussian PPP-mark SMC.

True prior transition proposal except for exactly corrected B017 group-event tilt.
Latent extent is sampled from an independent normalized conditional Markov row.
All marks are read from same-epoch E3 GaussianSensorOpportunity objects; zero
returns and UNAVAILABLE source differ. Only declared source-replay is supported.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
import copy,math,random
from .common import Refusal,BudgetExceeded,NumericInconclusive,digest
from .gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from .gaussian_group_bridge import (GaussianGroupBridgeModel,BridgeWorld,validate_epoch,
                                     log_epoch_likelihood)
from .continuous_influence_smc import ContinuousTransitionSampler
from .variable_group import _choice,_grouped


@dataclass(frozen=True)
class BridgeParticle:
    state:BridgeWorld
    event:str
    weight:float
    ancestor:int|None


def _cache(model,epoch):
    """Freeze Gaussian E3 mark terms once per epoch, before particle inference."""
    cache={}
    for op in epoch.opportunities:
        if op.status!='ACTIVE':continue
        cat=model.observation.sensors[op.sensor_id]
        cache[op.sensor_id]={'marks':op.marks,'clutter_void':cat['clutter_rate'],
            'clutter':tuple(cat['clutter_rate']*model.observation.gaussian(y,cat['clutter_mean'],cat['clutter_covariance']) for y in op.marks),
            'target':tuple(tuple(model.observation.gaussian(y,cat['means'][z],cat['covariances'][z])
                                  for z in range(model.observation.L)) for y in op.marks)}
    return cache


def cached_log_likelihood(model,world,cache):
    result=0.
    for sensor_id,entry in cache.items():
        rates=model.target_rates(world,sensor_id)
        result-=entry['clutter_void']+math.fsum(x[2] for x in rates)
        for c,row in zip(entry['clutter'],entry['target']):
            intensity=math.fsum([c]+[rate*row[z] for i,z,rate in rates])
            if not intensity>0:return -math.inf
            result+=math.log(intensity)
    return result


class GaussianGroupBridgeSMC:
    def __init__(self,model:GaussianGroupBridgeModel,*,particles=1000,seed=1701,event_boost=1.,
                 max_epochs=4,max_marks=64,max_stage_draws=10000,max_total_draws=1000000):
        if not isinstance(model,GaussianGroupBridgeModel):raise Refusal('bridge model required')
        for k,v,cap in [('particles',particles,12000),('max_epochs',max_epochs,8),('max_marks',max_marks,128)]:
            if type(v) is not int or not 1<=v<=cap:raise Refusal('bridge '+k+' bound')
        self.model=model;self.count=particles;self.seed=seed;self.event_boost=event_boost
        self.max_epochs=max_epochs;self.max_marks=max_marks
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.sampler=ContinuousTransitionSampler(model.group,seed=seed,event_boost=event_boost,
                         max_stage_draws=max_stage_draws,max_total_draws=max_total_draws)
        self.particles=[];self.epochs=[];self.factors={};self.origins=set()
        self.trace=[];self.log_evidence=0.;self.generation=0;self.revisions=[]

    def sample_transition(self,old:BridgeWorld|None):
        self.model.validate_world(old)
        core,event,logcorrection=self.sampler.sample(None if old is None else old[0])
        rows=self.model.extent_rows(old,core)
        modes=tuple((entity[0],_choice(self.sampler.rng,row)) for entity,row in zip(core[2],rows))
        state=(core,modes)
        self.model.validate_world(state)
        return state,event,logcorrection

    def update(self,epoch:GaussianPhysicalEpoch):
        if epoch.epoch<len(self.epochs):
            if epoch==self.epochs[epoch.epoch]:return 1.
            raise Refusal('prior Gaussian opportunity changed without correction')
        if len(self.epochs)>=self.max_epochs:raise BudgetExceeded('Gaussian bridge epoch cap')
        originals=set(self.origins)
        used_ids={k for k in self.factors}
        ids,roots=validate_epoch(self.model,epoch,self.epochs[-1] if self.epochs else None,
                    used_event_ids=used_ids,used_raw_origins=originals,max_marks=self.max_marks)
        existing_marks=sum(len(op.marks) for ep in self.epochs for op in ep.opportunities)
        if existing_marks+sum(len(op.marks) for op in epoch.opportunities)>self.max_marks:
            raise BudgetExceeded('total Gaussian mark cap')
        terms=_cache(self.model,epoch)
        saved=(self.particles[:],self.epochs[:],self.factors.copy(),self.origins.copy(),
               self.trace[:],self.log_evidence,self.sampler.rng.getstate(),
               self.sampler.spatial_draws,self.sampler.spatial_accepted)
        try:
            ancestors=(self.sampler.rng.choices(range(self.count),weights=[p.weight for p in self.particles],k=self.count)
                         if self.epochs else [None]*self.count)
            items=[];lw=[]
            for idx in ancestors:
                old=None if idx is None else self.particles[idx].state
                state,event,logratio=self.sample_transition(old)
                lik=cached_log_likelihood(self.model,state,terms)
                if math.isnan(lik) or lik==math.inf:raise NumericInconclusive('bridge log-likelihood invalid')
                items.append((state,event,idx));lw.append(lik+logratio)
            top=max(lw)
            if top==-math.inf:raise NumericInconclusive('all represented Gaussian likelihoods zero')
            raw=[math.exp(v-top) if v!=-math.inf else 0. for v in lw];total=math.fsum(raw)
            if not total>0 or not math.isfinite(total):raise NumericInconclusive('bridge weights not normalizable')
            probabilities=[w/total for w in raw]
            incr=top+math.log(total/self.count)
            particles=[BridgeParticle(s,e,w,a) for (s,e,a),w in zip(items,probabilities)]
            ess=1/math.fsum(w*w for w in probabilities)
            self.particles=particles;self.epochs.append(epoch)
            self.log_evidence+=incr
            for op in epoch.opportunities:
                self.factors[op.event_id]=(op.revision,op.digest,epoch.epoch,op.sensor_id,op.raw_origin_sha256 or op.source_sha256)
            self.origins=roots
            self.trace.append({'epoch':epoch.epoch,'ess':ess,'active_sensors':sum(op.status=='ACTIVE' for op in epoch.opportunities),
                'observed_marks':sum(len(op.marks) for op in epoch.opportunities),
                'expected_cardinality':math.fsum(p.weight*len(p.state[0][2]) for p in particles),
                'event_probabilities':{ev:math.fsum(p.weight for p in particles if p.event==ev)
                                      for ev in ('STAY','SPLIT','MERGE')},
                'spatial_rejection_draws_total':self.sampler.spatial_draws,
                'log_predictive_estimate':incr})
            return math.exp(incr) if incr>-740 else 0.
        except Exception:
            (self.particles,self.epochs,self.factors,self.origins,self.trace,self.log_evidence,rng,
             self.sampler.spatial_draws,self.sampler.spatial_accepted)=saved
            self.sampler.rng.setstate(rng)
            raise

    def run(self,epochs):
        for ep in epochs:self.update(ep)
        return self.result()

    def correct(self,event_id,replacement:GaussianSensorOpportunity,*,lag=2):
        if event_id not in self.factors:raise Refusal('unknown source event revision')
        oldrev,oldhash,t,sensor,root=self.factors[event_id]
        if replacement.event_id!=event_id or replacement.sensor_id!=sensor or replacement.epoch!=t:
            raise Refusal('correction cannot change original source/physical epoch')
        if replacement.revision==oldrev and replacement.digest==oldhash:return False
        if replacement.revision<=oldrev:raise Refusal('stale correction revision')
        if len(self.epochs)-1-t>lag:raise Refusal('correction replay beyond declared lag')
        replacement_root=replacement.raw_origin_sha256 or replacement.source_sha256
        if replacement_root!=root:raise Refusal('correction cannot silently change raw-origin identity')
        updated=[]
        for ep in self.epochs:
            if ep.epoch==t:
                ep=GaussianPhysicalEpoch(ep.epoch,ep.time_start,ep.time_end,
                      tuple(replacement if x.event_id==event_id else x for x in ep.opportunities))
            updated.append(ep)
        clone=GaussianGroupBridgeSMC(self.model,particles=self.count,seed=self.seed,event_boost=self.event_boost,
              max_epochs=self.max_epochs,max_marks=self.max_marks,max_stage_draws=self.max_stage_draws,
              max_total_draws=self.max_total_draws)
        clone.run(updated)
        self.particles=clone.particles;self.epochs=clone.epochs;self.factors=clone.factors
        self.origins=clone.origins;self.trace=clone.trace;self.log_evidence=clone.log_evidence
        self.sampler=clone.sampler;self.generation+=1
        self.revisions.append({'event_id':event_id,'from_revision':oldrev,
                    'to_revision':replacement.revision,'generation':self.generation,
                    'posterior_digest':digest([(p.state,p.weight) for p in self.particles])})
        return True

    def result(self):
        if not self.epochs:raise Refusal('bridge requires at least one physical epoch')
        particles=self.particles;g=self.model.group;base=g.base;e=self.model.observation.E
        def prob(fn):return math.fsum(p.weight for p in particles if fn(p.state))
        cardinality={str(i):prob(lambda s,i=i:len(s[0][2])==i) for i in range(base.max_live+1)}
        field={str(i):prob(lambda s,i=i:s[0][0]==i) for i in range(len(base.field_values))}
        extents={};weights={};pairs=[]
        for i in range(base.max_ever_born):
            entries=[(p.weight,next((q[2] for q in p.state[0][2] if q[0]==i),None),dict(p.state[1]).get(i))
                     for p in particles]
            present=math.fsum(w for w,q,z in entries if q is not None)
            if present<=0:continue
            extents[str(i)]={'p_present':present,'extent_mode_given_present':{
                str(z):math.fsum(w for w,q,k in entries if q is not None and k==z)/present
                for z in range(e)}}
            means=[math.fsum(p*q[j] for p,q,k in entries if q is not None)/present for j in (0,1)]
            weights[str(i)]={'mean_given_present':means,
                    'variance_given_present':[max(0.,math.fsum(p*q[j]**2 for p,q,k in entries if q is not None)/present-means[j]**2) for j in (0,1)],
                    'covariance_given_present':math.fsum(p*q[0]*q[1] for p,q,k in entries if q is not None)/present-means[0]*means[1],
                    'p_present':present}
        for i in range(base.max_ever_born):
            for j in range(i+1,base.max_ever_born):
                both=prob(lambda s,i=i,j=j:{i,j}.issubset({x[0] for x in s[0][2]}))
                if both<=0:continue
                joint=prob(lambda s,i=i,j=j:_grouped(s[0][3],i,j))
                pairs.append({'birth_ordinals':[i,j],'p_both_exist':both,
                      'p_both_exist_and_cogroup':joint,'p_cogroup_given_both':joint/both})
        return {'status':'E3_G_GAUSSIAN_MULTIRETURN_BRIDGE_SMC','claim':'SOFT_ONLY',
           'model_id':self.model.model_id,'model_digest':self.model.model_digest,
           'representation':'BOUNDED_INTERACTING_G_CONTINUOUS_TWO_FIELD_W_LATENT_EXTENT_POISSON_GAUSSIAN_RETURNS',
           'physical_epochs':len(self.epochs),'particle_count':self.count,'seed':self.seed,
           'generation':self.generation,'event_boost':self.event_boost,
           'source_digest':digest([ep.to_dict() for ep in self.epochs]),
           'factor_ancestry_digest':digest(self.factors),'log_evidence_estimate':self.log_evidence,
           'cardinality_posterior':cardinality,'field_posterior':field,
           'extent_posteriors':extents,'continuous_influence_posteriors':weights,
           'group_pairs':pairs,'group_event_posteriors':[t['event_probabilities'] for t in self.trace],
           'trace':copy.deepcopy(self.trace),'revisions':copy.deepcopy(self.revisions),
           'assurance':{'E3_compatible_sensor_catalog':True,
               'same_epoch_multisensor':True,'poisson_iid_gaussian_target_returns':True,
               'state_and_latent_extent_dependent_rate_and_spread':True,
               'independent_poisson_gaussian_clutter':True,
               'G_population_and_dynamic_continuous_influence':True,
               'E3_H_transition_reused':False,'E3_conditional_PMBM_closure':False,
               'E3_general_continuous_Gaussian_trajectory':False,
               'correlated_sensors':False,'unbounded_cardinality':False,
               'global_posterior_error_bound':False,'durable_G_SQLite':False,
               'external_observational_validation':False,'operational_qualification':False}}
