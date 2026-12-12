"""U05 importance-corrected dynamic G + continuous overlap + joint H/C/O SMC.

Uses unchanged B016/B017 transition samplers: *no* hard association, fixed-
slot conversion, split/merge renormalization, or replacement of continuous W.
Ancestral smoothing is a discrete finite-cloud approximation, not FFBS over
an analytically integrated state space and not an exact posterior certificate.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass,asdict,replace
import copy,math
from .common import Refusal, BudgetExceeded, NumericInconclusive,digest
from .continuous_influence_smc import ContinuousTransitionSampler
from .variable_group_smc import VariableGTransitionSampler
from .variable_group import _grouped
from .multisensor_group import PhysicalEpoch,ObservationOpportunity
from .u05_joint import (JointPopulationModel,JointEpoch,CountOpportunity,
                         OperatorOpportunity,joint_likelihood)


@dataclass(frozen=True)
class JointParticle:
    state: tuple
    event: str
    weight: float
    ancestor: int|None


def _summarize(model,particles,weights,*,overlap_threshold):
    b=model.base
    mass=lambda test:math.fsum(w for p,w in zip(particles,weights) if test(p.state))
    cardinality={str(i):mass(lambda s,i=i:len(s[2])==i) for i in range(b.max_live+1)}
    fields={str(i):mass(lambda s,i=i:s[0]==i) for i in range(len(b.field_values))}
    events={e:math.fsum(w for p,w in zip(particles,weights) if p.event==e)
            for e in ('STAY','SPLIT','MERGE')}
    pairs=[]
    for i in range(b.max_ever_born):
        for j in range(i+1,b.max_ever_born):
            both=mass(lambda s,i=i,j=j: {i,j}.issubset({e[0] for e in s[2]}))
            joint=mass(lambda s,i=i,j=j: _grouped(s[3],i,j))
            pairs.append({'ordinal_pair':[i,j], 'p_both_present':both,
                          'p_present_and_cogroup':joint,
                          'p_cogroup_given_both':joint/both if both else None})
    wpost={}
    if model.continuous:
        for i in range(b.max_ever_born):
            rows=[(weight,item[2]) for p,weight in zip(particles,weights)
                  for item in p.state[2] if item[0]==i]
            found=math.fsum(z for z,w in rows)
            if found<=0:continue
            mean=[math.fsum(z*w[k] for z,w in rows)/found for k in (0,1)]
            v=[math.fsum(z*w[k]**2 for z,w in rows)/found-mean[k]**2 for k in (0,1)]
            cross=math.fsum(z*w[0]*w[1] for z,w in rows)/found-mean[0]*mean[1]
            overlap=math.fsum(z for z,w in rows if w[0]>overlap_threshold and w[1]>overlap_threshold)/found
            wpost[str(i)]={'p_present':found,'mean_given_present':mean,
                           'variance_given_present':[max(0.,x) for x in v],
                           'covariance_given_present':cross,
                           'p_overlap_given_present':overlap}
    return {'cardinality':cardinality,'field':fields,'group_events':events,
            'group_pairs':pairs,'continuous_W':wpost,
            'mean_population':math.fsum(w*len(p.state[2]) for p,w in zip(particles,weights))}


class CoupledGroupFilter:
    def __init__(self,model:JointPopulationModel,*,particles=1200,seed=17,
                 event_boost=1.,max_epochs=3,max_marks=30,max_stage_draws=10000,
                 max_total_draws=1000000,overlap_threshold=.5):
        if not isinstance(model,JointPopulationModel):raise Refusal('U05 model required')
        if type(particles) is not int or not 20<=particles<=12000:raise Refusal('U05 particle budget 20..12000')
        if type(seed) is not int or seed<0:raise Refusal('U05 seed')
        if type(max_epochs) is not int or not 1<=max_epochs<=4:raise Refusal('U05 max epochs')
        if type(max_marks) is not int or not 1<=max_marks<=1000:raise Refusal('U05 marks cap')
        if type(overlap_threshold) not in (int,float) or not 0<overlap_threshold<1:
            raise Refusal('U05 overlap threshold')
        self.model=model;self.particles_n=particles;self.seed=seed
        self.event_boost=event_boost;self.max_epochs=max_epochs;self.max_marks=max_marks
        self.max_stage_draws=max_stage_draws;self.max_total_draws=max_total_draws
        self.overlap_threshold=float(overlap_threshold)
        args=dict(seed=seed,event_boost=event_boost,max_stage_draws=max_stage_draws,
                  max_total_draws=max_total_draws)
        if model.continuous:self.sampler=ContinuousTransitionSampler(model.group,**args)
        else:self.sampler=VariableGTransitionSampler(model.group,**args)
        self.layers=[];self.epochs=[];self.factors={};self.raw_roots=set()
        self.trace=[];self.log_evidence=0.;self.generation=0;self.revisions=[]

    def update(self,epoch:JointEpoch):
        self.model.validate_epoch(epoch)
        t=len(self.epochs)
        if epoch.epoch<t:
            if epoch==self.epochs[epoch.epoch]:return 1.
            raise Refusal('U05 changed past source requires correct()')
        if epoch.epoch!=t or (t and epoch.event_time<=self.epochs[-1].event_time):
            raise Refusal('U05 unordered physical epoch')
        if t>=self.max_epochs:raise BudgetExceeded('U05 horizon cap')
        nmarks=sum(len(op.marks) for e in self.epochs for op in e.h.opportunities)
        nmarks+=sum(len(op.marks) for op in epoch.h.opportunities)
        if nmarks>self.max_marks:raise BudgetExceeded('U05 H mark cap')
        if any((op.source_id,op.event_id) in self.factors for op in epoch.opportunities):
            raise Refusal('U05 source factor reused')
        roots=[op.raw_evidence_id for op in epoch.opportunities if op.raw_evidence_id]
        if any(r in self.raw_roots for r in roots):
            raise Refusal('U05 duplicate raw origin across epochs')
        prior=self.layers[-1] if self.layers else ()
        saved=(self.sampler.rng.getstate(),self.sampler.spatial_draws,self.sampler.spatial_accepted)
        try:
            ancestors=(self.sampler.rng.choices(range(self.particles_n),
                     weights=[p.weight for p in prior],k=self.particles_n) if t else [None]*self.particles_n)
            new=[];logweights=[]
            for a in ancestors:
                old=None if a is None else prior[a].state
                state,event,logratio=self.sampler.sample(old)
                v=joint_likelihood(self.model,state,epoch)
                new.append((state,event,a))
                logweights.append(-math.inf if v==0 else math.log(v)+logratio)
            mx=max(logweights)
            if mx==-math.inf:raise NumericInconclusive('U05 zero particle likelihood')
            scaled=[math.exp(w-mx) if math.isfinite(w) else 0. for w in logweights]
            total=math.fsum(scaled)
            if not total>0 or not math.isfinite(total):raise NumericInconclusive('U05 invalid importance weights')
            weights=[v/total for v in scaled]
            inc=mx+math.log(total/self.particles_n)
            current=tuple(JointParticle(s,e,w,a) for (s,e,a),w in zip(new,weights))
        except Exception:
            rng,draws,accepted=saved
            self.sampler.rng.setstate(rng)
            self.sampler.spatial_draws=draws;self.sampler.spatial_accepted=accepted
            raise
        self.layers.append(current);self.epochs.append(epoch)
        self.log_evidence+=inc
        for op in epoch.opportunities:
            self.factors[(op.source_id,op.event_id)]=(op.revision,op.factor_digest,epoch.epoch)
            if op.raw_evidence_id:self.raw_roots.add(op.raw_evidence_id)
        base=_summarize(self.model,current,weights,overlap_threshold=self.overlap_threshold)
        self.trace.append({'epoch':t,'log_predictive_estimate':inc,
                           'ess':1./math.fsum(w*w for w in weights),
                           'expected_population':base['mean_population'],
                           'group_events':base['group_events'],
                           'rejection_draws_total':self.sampler.spatial_draws})
        return math.exp(inc) if inc>-740 else 0.

    def run(self,epochs):
        for e in epochs:self.update(e)
        return self.result()

    def correct(self,source_id,event_id,replacement,*,lag=2):
        key=(source_id,event_id)
        if key not in self.factors:raise Refusal('U05 correction key absent')
        oldrev,oldhash,at=self.factors[key]
        if (replacement.source_id,replacement.event_id)!=key:raise Refusal('U05 origin changed')
        if replacement.revision==oldrev and replacement.factor_digest==oldhash:return False
        if replacement.revision<=oldrev:raise Refusal('U05 stale revision')
        if len(self.epochs)-1-at>lag:raise Refusal('U05 revision beyond lag')
        eps=[];found=False
        for ep in self.epochs:
            if ep.epoch==at:
                if key==(ep.c.source_id,ep.c.event_id):
                    if not isinstance(replacement,CountOpportunity):raise Refusal('U05 C role immutable')
                    ep=replace(ep,c=replacement);found=True
                elif key==(ep.o.source_id,ep.o.event_id):
                    if not isinstance(replacement,OperatorOpportunity):raise Refusal('U05 O role immutable')
                    ep=replace(ep,o=replacement);found=True
                else:
                    if not isinstance(replacement,ObservationOpportunity):raise Refusal('U05 H role immutable')
                    ops=tuple(replacement if (x.source_id,x.event_id)==key else x for x in ep.h.opportunities)
                    if all(x!=replacement for x in ops):raise Refusal('U05 H factor not found')
                    ep=replace(ep,h=PhysicalEpoch(ep.epoch,ep.event_time,ops,ep.h.epoch_id));found=True
            eps.append(ep)
        if not found:raise Refusal('U05 correction factor not found')
        fresh=type(self)(self.model,particles=self.particles_n,seed=self.seed,
               event_boost=self.event_boost,max_epochs=self.max_epochs,max_marks=self.max_marks,
               max_stage_draws=self.max_stage_draws,max_total_draws=self.max_total_draws,
               overlap_threshold=self.overlap_threshold)
        fresh.run(eps)  # failures leave the original filter untouched
        self.layers=fresh.layers;self.epochs=fresh.epochs;self.factors=fresh.factors
        self.raw_roots=fresh.raw_roots;self.trace=fresh.trace;self.log_evidence=fresh.log_evidence
        self.sampler=fresh.sampler;self.generation+=1
        self.revisions.append({'key':key,'from':oldrev,'to':replacement.revision,
                               'generation':self.generation,'posterior_digest':digest(self.posterior_samples())})
        return True

    def posterior_samples(self):
        if not self.layers:raise Refusal('U05 empty posterior')
        return [(p.state,p.event,p.weight,p.ancestor) for p in self.layers[-1]]

    def smoothing(self):
        """Backward ancestry *within the retained particle genealogy*.

        The base weights at every t are filtered, while the backward labels
        follow each final particle's actual ancestor IDs, not a product of
        independently normalized marginal posteriors.
        """
        if not self.layers:raise Refusal('U05 no samples')
        end=self.layers[-1];n=len(end)
        indices=list(range(n));weights=[p.weight for p in end]
        rows=[None]*len(self.layers)
        for t in range(len(self.layers)-1,-1,-1):
            layer=self.layers[t]
            sm=_summarize(self.model,[layer[i] for i in indices],weights,
                          overlap_threshold=self.overlap_threshold)
            sm['epoch']=t;sm['support_ancestors']=len(set(indices))
            rows[t]=sm
            if t:
                indices=[layer[i].ancestor for i in indices]
                if any(i is None for i in indices):raise NumericInconclusive('U05 broken ancestor chain')
        return {'method':'WEIGHTED_PARTICLE_ANCESTRAL_HISTORY',
                'rows':rows,
                'assurance':{'retained_finite_genealogy_only':True,
                             'exact_analytic_backward_kernel':False,
                             'global_smoothing_error_certificate':False,
                             'complete_joint_history_reference':False}}

    def result(self):
        if not self.layers:raise Refusal('U05 no epochs')
        layer=self.layers[-1]
        filtered=_summarize(self.model,layer,[p.weight for p in layer],
                            overlap_threshold=self.overlap_threshold)
        return {'status':'U05_DYNAMIC_POPULATION_HGCO_PARTICLE_PILOT',
                'claim':'PRIVATE_SOFT_ONLY','model_id':self.model.model_id,
                'model_digest':self.model.model_digest,
                'group_model_id':self.model.group.model_id,
                'representation':('CONTINUOUS_BETA_TWO_NONEXCLUSIVE_W' if self.model.continuous else 'CATEGORICAL_TWO_FIELD_RESPONSE'),
                'profile_distinct_from_R80':True,
                'epochs':len(self.epochs),'generation':self.generation,
                'particles':self.particles_n,'seed':self.seed,
                'event_boost':self.event_boost,
                'source_factors':{str(k):{'revision':v[0],'hash':v[1],'epoch':v[2]}
                                  for k,v in self.factors.items()},
                'input_digest':digest([asdict(e) for e in self.epochs]),
                'posterior_sample_digest':digest(self.posterior_samples()),
                'log_evidence_estimate':self.log_evidence,
                'filtered':filtered,'smoothing':self.smoothing(),
                'trace':copy.deepcopy(self.trace),'revisions':copy.deepcopy(self.revisions),
                'assurance':{'bounded_G_population_law_preserved':True,
                    'H_C_O_conditionally_independent_given_one_latent_world':True,
                    'H_origin_marginalized_not_named':True,
                    'C_count_has_no_entity_identity':True,
                    'O_static_scalar_measurement_not_an_entity':True,
                    'two_W_nonexclusive':self.model.continuous,
                    'normalized_discrete_G_transition':True,
                    'uncapped_population':False,
                    'certified_total_numerical_error':False,
                    'exact_non_gaussian_posterior':False,
                    'R8_posterior_owner_integration':False,
                    'native_sensor_calibration':False,
                    'external_science_qualification':False}}
