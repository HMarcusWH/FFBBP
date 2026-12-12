"""B019/B020 follow-on: observation-guided joint proposals and trajectory resample-move.

This is a bounded finite G-family SMC approximation, not a proof of exact
filtering or a cure for particle collapse. The target is the *unchanged* E4
joint law. The R-candidate selection includes its mean incremental importance
factor, and whole-suffix independent-prior MH proposals cancel every K factor.
No approximation to the interacting population or joint spatial Gibbs laws is
introduced by these methods: proposals invoke the inherited exact rejection
sampler, and rejection-budget failure is an atomic refusal.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
import copy
import math
import random

from .common import BudgetExceeded, NumericInconclusive, Refusal, digest
from .evidence_graph import graph_for_epochs
from .interacting_group import epoch_likelihood
from .interacting_group_smc import JointGParticleFilter, JointGTransitionSampler, GParticle
from .multisensor_group import ObservationOpportunity, PhysicalEpoch


def _logsumexp(values):
    mx=max(values)
    if mx==-math.inf:return -math.inf
    return mx+math.log(math.fsum(math.exp(v-mx) for v in values if v!=-math.inf))


def _pick_index(rng,logweights):
    """Sample an index proportional to finite exp(logweights) in stable arithmetic."""
    best=max(logweights)
    if best==-math.inf: return None
    scaled=[0. if v==-math.inf else math.exp(v-best) for v in logweights]
    return rng.choices(range(len(scaled)),weights=scaled,k=1)[0]


class JointGResampleMoveFilter(JointGParticleFilter):
    """B020R research profile: fixed-slot interacting particle resample-move.

    Each ancestor has R iid event-tilted q transitions x_j. Define
    a_j = L(y_t|x_j) p(x_j|parent)/q(x_j|parent), choose j with mass a_j,
    then assign the *outer* particle incremental weight mean_j(a_j).
    This is exact importance accounting on the auxiliary candidate pool.

    When move_sweeps>0, weighted particles are multinomial-resampled then
    independent-prior suffix-block MH kernels are applied to complete paths.
    The MH proposal resamples states AND explicit event labels through the
    unchanged normalized E4 transition sampler with event_boost=1. Since
    the entire future suffix is replaced, all K terms cancel, leaving the
    likelihood-product acceptance ratio. No hard group-ID collapse occurs.

    The evidence estimator is computed BEFORE the move step. A resampled
    empirical posterior is still approximate and can be badly degenerate.
    """
    def __init__(self,model,*,candidate_pool=3,move_sweeps=1,max_suffix_depth=2,
                 max_candidate_evaluations=300000,**kwargs):
        super().__init__(model,**kwargs)
        for k,v,limit in (('candidate_pool',candidate_pool,32),
                          ('move_sweeps',move_sweeps,20),
                          ('max_suffix_depth',max_suffix_depth,50),
                          ('max_candidate_evaluations',max_candidate_evaluations,2000000)):
            if type(v) is not int or not (0 if k=='move_sweeps' else 1)<=v<=limit:
                raise Refusal('joint resample-move '+k+' outside supported budget')
        if self.particle_count*candidate_pool>max_candidate_evaluations:
            raise BudgetExceeded('joint candidate pool exceeds declared evaluation budget')
        self.candidate_pool=candidate_pool
        self.move_sweeps=move_sweeps
        self.max_suffix_depth=max_suffix_depth
        self.max_candidate_evaluations=max_candidate_evaluations
        self.selection_rng=random.Random(self.seed ^ 0x55BC891B)
        self.move_sampler=JointGTransitionSampler(model,seed=self.seed ^ 0x73C1D1EF,
            event_boost=1.,max_stage_draws=self.max_stage_draws,
            max_total_draws=self.max_total_draws)
        self.histories=[]             # one tuple ((joint state, event), ...) per particle
        self.move_acceptance=[]

    def _emission_log(self,world,epoch):
        result=epoch_likelihood(self.model,world,epoch,algorithm='B')
        if not math.isfinite(result) or result<0:
            raise NumericInconclusive('joint rejuvenation invalid emission')
        return -math.inf if result==0 else math.log(result)

    def _snapshot(self):
        return {
            'particle_state':self.particle_state[:], 'histories':self.histories[:],
            'epochs':self.epochs[:], 'factor_ids':self.factor_ids.copy(),
            'graph_digest':self.graph_digest, 'log_evidence':self.log_evidence,
            'trace':copy.deepcopy(self.trace), 'move_acceptance':self.move_acceptance[:],
            'sampler_rng':self.sampler.rng.getstate(),
            'sampler_counters':(self.sampler.population_draws,self.sampler.site_draws,
                                self.sampler.accepted_population,self.sampler.accepted_site),
            'move_rng':self.move_sampler.rng.getstate(),
            'move_counters':(self.move_sampler.population_draws,self.move_sampler.site_draws,
                             self.move_sampler.accepted_population,self.move_sampler.accepted_site),
            'selection_rng':self.selection_rng.getstate()}

    def _restore(self,s):
        for k in ('particle_state','histories','epochs','factor_ids','graph_digest',
                  'log_evidence','trace','move_acceptance'):setattr(self,k,s[k])
        self.sampler.rng.setstate(s['sampler_rng'])
        (self.sampler.population_draws,self.sampler.site_draws,
         self.sampler.accepted_population,self.sampler.accepted_site)=s['sampler_counters']
        self.move_sampler.rng.setstate(s['move_rng'])
        (self.move_sampler.population_draws,self.move_sampler.site_draws,
         self.move_sampler.accepted_population,self.move_sampler.accepted_site)=s['move_counters']
        self.selection_rng.setstate(s['selection_rng'])

    def _draw_checked(self,sampler,old):
        # One stated total cap for proposal + rejuvenation stages combined.
        if self.sampler.draws+self.move_sampler.draws>=self.max_total_draws:
            raise BudgetExceeded('combined forward/move rejection-draw budget exhausted')
        draw=sampler.sample(old)
        if self.sampler.draws+self.move_sampler.draws>self.max_total_draws:
            raise BudgetExceeded('combined forward/move rejection-draw budget exhausted')
        return draw

    def _refresh_suffix(self,path,epochs,depth):
        """MH on full event-labeled latent suffix, conditioned on earlier prefix.

        With q(new suffix | prefix)=K_t...K_T, all prior kernels in
        pi(path)*q(reverse)/(pi(path_new)*q(forward)) cancel exactly.
        Hence log acceptance = log L(new suffix)-log L(old suffix).
        """
        first=len(epochs)-depth
        prefix=path[:first]
        oldlik=0.
        for step in range(first,len(epochs)):
            ll=self._emission_log(path[step][0],epochs[step])
            if ll==-math.inf:
                raise NumericInconclusive('positive-weight posterior path has zero emission')
            oldlik+=ll
        new=list(prefix)
        newlik=0.
        previous=prefix[-1][0] if prefix else None
        for step in range(first,len(epochs)):
            draw=self._draw_checked(self.move_sampler,previous)
            if abs(draw.log_p_over_q)>1e-10:
                raise NumericInconclusive('suffix proposal must use true transition law')
            new.append((draw.world,draw.group_event))
            ll=self._emission_log(draw.world,epochs[step])
            if ll==-math.inf:
                return path,False
            newlik+=ll
            previous=draw.world
        log_accept=min(0.,newlik-oldlik)
        if math.log(max(self.selection_rng.random(),1e-300))<log_accept:
            return tuple(new),True
        return path,False

    def update(self,epoch:PhysicalEpoch):
        if not isinstance(epoch,PhysicalEpoch):raise Refusal('B020R requires PhysicalEpoch')
        if epoch.epoch<len(self.epochs):
            if epoch==self.epochs[epoch.epoch]:return 1.
            raise Refusal('historical source revision requires explicit correct()')
        if epoch.epoch!=len(self.epochs) or (self.epochs and epoch.event_time<=self.epochs[-1].event_time):
            raise Refusal('physical epochs must be consecutive and ordered')
        if len(self.epochs)>=self.max_epochs:raise BudgetExceeded('horizon budget exhausted')
        marks=sum(len(o.marks) for e in self.epochs for o in e.opportunities)
        if marks+sum(len(o.marks) for o in epoch.opportunities)>self.max_marks:
            raise BudgetExceeded('total observed marks budget exceeded')
        if {o.source_id for o in epoch.opportunities}!=set(self.model.sensor_map):
            raise Refusal('sensor opportunities must cover every configured source')
        if any(o.status=='UNKNOWN' for o in epoch.opportunities):
            raise Refusal('UNKNOWN observation opportunity not modeled')
        if any((o.source_id,o.event_id) in self.factor_ids for o in epoch.opportunities):
            raise Refusal('duplicate physical source factor')
        if self.particle_count*self.candidate_pool>self.max_candidate_evaluations:
            raise BudgetExceeded('candidate evaluation budget exceeded')
        graph=graph_for_epochs(self.epochs+[epoch],self.model.model_digest)
        saved=self._snapshot()
        try:
            n=self.particle_count
            if self.epochs:
                ancestors=self.sampler.rng.choices(range(n),weights=[p.weight for p in self.particle_state],k=n)
            else:ancestors=[None]*n
            paths=[];states=[];outer=[]
            for ancestor in ancestors:
                previous=None if ancestor is None else self.particle_state[ancestor].state
                candidate_log=[];candidate_draw=[]
                for _ in range(self.candidate_pool):
                    draw=self._draw_checked(self.sampler,previous)
                    candidate_draw.append(draw)
                    candidate_log.append(self._emission_log(draw.world,epoch)+draw.log_p_over_q)
                # Unbiased extended-target predictive estimator per ancestor:
                # mean_j L_j * (p/q)_j, NOT selected L_j or max_j L_j.
                log_mean=(candidate_log[0] if self.candidate_pool==1 else
                          _logsumexp(candidate_log)-math.log(self.candidate_pool))
                chosen=(0 if self.candidate_pool==1 else _pick_index(self.selection_rng,candidate_log))
                if chosen is None:chosen=0 # zero-mass particle remains weight zero
                draw=candidate_draw[chosen]
                prevpath=() if ancestor is None else self.histories[ancestor]
                paths.append(prevpath+((draw.world,draw.group_event),))
                states.append((draw.world,draw.group_event,ancestor))
                outer.append(log_mean)
            hi=max(outer)
            if hi==-math.inf:raise NumericInconclusive('all candidate pools have zero evidence')
            scaled=[0. if x==-math.inf else math.exp(x-hi) for x in outer]
            total=math.fsum(scaled)
            if not (total>0 and math.isfinite(total)):
                raise NumericInconclusive('invalid candidate-pool evidence normalizer')
            weights=[x/total for x in scaled]
            if abs(math.fsum(weights)-1.)>1e-10:
                raise NumericInconclusive('invalid candidate-pool importance normalization')
            inc=hi+math.log(total/n)
            pre_ess=1./math.fsum(w*w for w in weights)
            pre_unique=len(set(p[-1][0] for p in paths))
            epoch_list=self.epochs+[epoch]
            attempted=accepted=0
            if self.move_sweeps:
                # Resampling is performed only after the evidence estimate is fixed.
                indices=self.selection_rng.choices(range(n),weights=weights,k=n)
                paths=[paths[i] for i in indices]
                for sweep in range(self.move_sweeps):
                    for i in range(n):
                        depth=1+(sweep+i)%min(self.max_suffix_depth,len(epoch_list))
                        paths[i],ok=self._refresh_suffix(paths[i],epoch_list,depth)
                        attempted+=1;accepted+=int(ok)
                parts=[GParticle(path[-1][0],path[-1][1],1./n,None) for path in paths]
            else:
                parts=[GParticle(st[0],st[1],w,st[2]) for st,w in zip(states,weights)]
            post_unique=len(set(p[-1][0] for p in paths))
            origins=[path[0][0] for path in paths]
            distinct_initial=len(set(origins))
            path_mass=defaultdict(float)
            for p,particle in zip(paths,parts):path_mass[p]+=particle.weight
            path_ess=1./math.fsum(w*w for w in path_mass.values())
            self.particle_state=parts
            self.histories=paths
            self.log_evidence+=inc
            self.epochs.append(epoch)
            self.graph_digest=graph.graph_digest
            for o in epoch.opportunities:
                self.factor_ids[(o.source_id,o.event_id)]=(o.revision,o.factor_digest,epoch.epoch)
            ev={x:math.fsum(p.weight for p in parts if p.event==x) for x in ('STAY','SPLIT','MERGE')}
            self.trace.append({'epoch':epoch.epoch,'log_predictive_estimate':inc,
                'importance_ess_before_resampling':pre_ess,
                'unique_states_before_rejuvenation':pre_unique,
                'unique_states_after_rejuvenation':post_unique,
                'distinct_initial_states_after_rejuvenation':distinct_initial,
                'empirical_path_ess':path_ess,
                'candidate_pool':self.candidate_pool,
                'resample_move_attempts':attempted,'resample_move_accepted':accepted,
                'resample_move_acceptance_rate':accepted/attempted if attempted else None,
                'effective_group_events':ev,
                'proposal_draws_total':self.sampler.draws+self.move_sampler.draws})
            self.move_acceptance.append((attempted,accepted))
            return math.exp(inc) if inc>-740 else 0.
        except Exception:
            self._restore(saved)
            raise

    def correct(self,source_id,event_id,replacement:ObservationOpportunity,*,lag=2):
        key=(source_id,event_id)
        if key not in self.factor_ids:raise Refusal('correction source factor not found')
        prev_revision,prev_digest,at=self.factor_ids[key]
        if (replacement.source_id,replacement.event_id)!=key:
            raise Refusal('replacement changes physical source identity')
        if replacement.revision==prev_revision and replacement.factor_digest==prev_digest:
            return False
        if replacement.revision<=prev_revision:raise Refusal('stale correction revision')
        if len(self.epochs)-1-at>lag:raise Refusal('correction beyond replay lag')
        epochs=[]
        for ep in self.epochs:
            if ep.epoch==at:
                ops=tuple(replacement if (x.source_id,x.event_id)==key else x for x in ep.opportunities)
                ep=PhysicalEpoch(ep.epoch,ep.event_time,ops,ep.epoch_id)
            epochs.append(ep)
        fresh=JointGResampleMoveFilter(self.model,particles=self.particle_count,seed=self.seed,
            event_boost=self.event_boost,max_epochs=self.max_epochs,max_marks=self.max_marks,
            max_stage_draws=self.max_stage_draws,max_total_draws=self.max_total_draws,
            candidate_pool=self.candidate_pool,move_sweeps=self.move_sweeps,
            max_suffix_depth=self.max_suffix_depth,
            max_candidate_evaluations=self.max_candidate_evaluations)
        fresh.run(epochs)
        self.particle_state=fresh.particle_state;self.histories=fresh.histories
        self.epochs=fresh.epochs;self.factor_ids=fresh.factor_ids
        self.graph_digest=fresh.graph_digest;self.log_evidence=fresh.log_evidence
        self.trace=fresh.trace;self.move_acceptance=fresh.move_acceptance
        self.sampler=fresh.sampler;self.move_sampler=fresh.move_sampler
        self.selection_rng=fresh.selection_rng
        self.generation+=1
        self.revisions.append({'factor':[source_id,event_id], 'from':prev_revision,
           'to':replacement.revision,'generation':self.generation,
           'new_posterior_digest':digest(fresh.posterior_rows())})
        return True

    def result(self):
        base=super().result()
        base['status']='B020R_JOINT_CANDIDATE_POOL_AND_TRAJECTORY_RESAMPLE_MOVE'
        base['candidate_pool']=self.candidate_pool
        base['trajectory_move_sweeps']=self.move_sweeps
        base['max_suffix_depth']=self.max_suffix_depth
        path_summaries=[]
        for t in range(len(self.epochs)):
            agg=defaultdict(float)
            ev=defaultdict(float)
            for hist,p in zip(self.histories,self.particle_state):
                s,e=hist[t];agg[s]+=p.weight;ev[e]+=p.weight
            path_summaries.append({'epoch':t,'unique_joint_states':len(agg),
                'state_effective_support':1./math.fsum(v*v for v in agg.values()),
                'event_probabilities':{x:ev[x] for x in ('STAY','SPLIT','MERGE')},
                'note':'full-history marginal from weighted SMC paths; not exact FFBS'})
        base['joint_history_marginals']=path_summaries
        base['assurance'].update({'importance_scheme':'AUXILIARY_MULTIPLE_TRY_MEAN_WEIGHT',
            'trajectory_mh':'EXACT_PRIOR_SUFFIX_INDEPENDENCE_PROPOSAL',
            'resample_move_is_exact_posterior_invariant_under_declared_law':True,
            'finite_sample_global_error_certificate':False,
            'resampling_creates_new_information':False,
            'new_E3_multi_return_observation_law':False,
            'general_unknown_cardinality':False,
            'E1_durable_SQLite_joint_group_posterior':False})
        return base
