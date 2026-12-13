"""Bounded E3/G full-joint backward simulation (FFBSi) for Gaussian return sets.

Keeps complete forward SMC particle clouds. Backward conditional probabilities
are proportional to forward filtering mass times the EXACT E3/G continuous
transition density for the selected next state *and* its split/merge event.
This is a particle approximation, not an exact finite smoother and not an
unconditional posterior error guarantee. Supports immutable source correction
by atomically replaying the entire represented horizon.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import asdict
import math
import random
from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from .gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from .variable_group import _grouped


class GaussianGroupBridgeHistorySmoother(GaussianGroupBridgeSMC):
    def __init__(self, model, **kwargs):
        super().__init__(model, **kwargs)
        self.clouds=[]

    def update(self, epoch):
        previous=len(self.epochs)
        result=super().update(epoch)
        if len(self.epochs)>previous:
            self.clouds.append(tuple(self.particles))
        return result

    def correct(self, event_id, replacement:GaussianSensorOpportunity, *, lag=2):
        """Transactional correction: rejected revisions never change smoothing clouds."""
        if event_id not in self.factors:raise Refusal('unknown Gaussian event for history correction')
        oldrev,oldhash,t,sensor,root=self.factors[event_id]
        if replacement.event_id!=event_id or replacement.sensor_id!=sensor or replacement.epoch!=t:
            raise Refusal('changed physical source/epoch on correction')
        if replacement.revision==oldrev and replacement.digest==oldhash:return False
        if replacement.revision<=oldrev or len(self.epochs)-1-t>lag:
            raise Refusal('stale correction or declared replay lag exceeded')
        if (replacement.raw_origin_sha256 or replacement.source_sha256)!=root:
            raise Refusal('raw physical source origin changed')
        updated=[GaussianPhysicalEpoch(ep.epoch,ep.time_start,ep.time_end,
                 tuple(replacement if op.event_id==event_id else op for op in ep.opportunities))
                 if ep.epoch==t else ep for ep in self.epochs]
        clone=type(self)(self.model,particles=self.count,seed=self.seed,event_boost=self.event_boost,
              max_epochs=self.max_epochs,max_marks=self.max_marks,
              max_stage_draws=self.max_stage_draws,max_total_draws=self.max_total_draws)
        clone.run(updated)  # ALL validation/inference before committing any state
        self.particles=clone.particles;self.clouds=clone.clouds;self.epochs=clone.epochs
        self.factors=clone.factors;self.origins=clone.origins;self.trace=clone.trace
        self.log_evidence=clone.log_evidence;self.sampler=clone.sampler
        self.generation+=1
        self.revisions.append({'event_id':event_id,'from_revision':oldrev,
                               'to_revision':replacement.revision,'generation':self.generation,
                               'joint_cloud_digest':digest([[p.state,p.weight,p.event] for cloud in self.clouds for p in cloud])})
        return True

    def smooth(self, *, paths=250, seed=None, max_backward_terms=200000, max_spatial_assignments=200000, include_lineages=False):
        if type(include_lineages) is not bool:raise Refusal('lineage export flag must be boolean')
        if not self.epochs or len(self.clouds)!=len(self.epochs):
            raise Refusal('joint smoother needs complete frozen forward particle history')
        if type(paths) is not int or not 1<=paths<=3000:
            raise Refusal('joint backward draws must be in 1..3000')
        if type(max_backward_terms) is not int or not 1<=max_backward_terms<=3_000_000:
            raise Refusal('backward transition-density budget must be positive and bounded')
        if type(max_spatial_assignments) is not int or not 1<=max_spatial_assignments<=200000:
            raise Refusal('backward spatial normalization budget')
        planned=paths*self.count*(len(self.clouds)-1)
        if planned>max_backward_terms:
            raise BudgetExceeded('backward FFBSi transition-density work budget exceeded: no biased partial histories')
        rand=random.Random(self.seed+771177 if seed is None else seed)
        n=len(self.clouds)
        weighted_last=[p.weight for p in self.clouds[-1]]
        if abs(math.fsum(weighted_last)-1)>1e-9:
            raise NumericInconclusive('terminal filtering weights not normalized')
        # Cache expensive exact transition-density evals across repeated terminal indices.
        kernel_cache={}
        accepted_paths=[];ancestors=set();retained=set();ess_min=math.inf
        for draw in range(paths):
            last=rand.choices(range(self.count),weights=weighted_last,k=1)[0]
            lineage=[last]
            for t in range(n-1,0,-1):
                child=self.clouds[t][lineage[-1]]
                logs=[]
                for prev_idx,parent in enumerate(self.clouds[t-1]):
                    key=(t,lineage[-1],prev_idx)
                    if key not in kernel_cache:
                        kernel_cache[key]=self.model.transition_density(parent.state,child.state,child.event,
                             max_spatial_assignments=max_spatial_assignments)
                    density=kernel_cache[key]
                    if density<0 or not math.isfinite(density):
                        raise NumericInconclusive('invalid E3/G backward transition density')
                    logs.append(math.log(parent.weight)+math.log(density) if density>0 and parent.weight>0 else -math.inf)
                top=max(logs)
                if top==-math.inf:raise NumericInconclusive('backward kernel has no represented positive support')
                row=[math.exp(v-top) if v!=-math.inf else 0. for v in logs]
                total=math.fsum(row)
                if total<=0 or not math.isfinite(total):raise NumericInconclusive('backward mass normalization failed')
                ess=total**2/math.fsum(x*x for x in row)
                ess_min=min(ess_min,ess)
                ancestor=rand.choices(range(self.count),weights=row,k=1)[0]
                lineage.append(ancestor)
            lineage.reverse()
            accepted_paths.append(tuple(lineage))
            ancestors.add(self.clouds[-1][last].ancestor)
            retained.add(lineage[0])
        records=[]
        for t,cloud in enumerate(self.clouds):
            idx=[path[t] for path in accepted_paths]
            states=[cloud[i].state for i in idx];events=[cloud[i].event for i in idx]
            card=Counter(len(s[0][2]) for s in states)
            fields=Counter(s[0][0] for s in states)
            ev=Counter(events)
            expected=math.fsum(len(s[0][2]) for s in states)/paths
            members={}
            for ordinal in range(self.model.group.base.max_ever_born):
                present=[];extent=[];weights=[]
                for state in states:
                    person=next((x for x in state[0][2] if x[0]==ordinal),None)
                    if person is not None:
                        present.append(person);extent.append(dict(state[1])[ordinal]);weights.append(person[2])
                if present:
                    members[str(ordinal)]={'p_present':len(present)/paths,
                          'w_mean_given_present':[math.fsum(w[j] for w in weights)/len(weights) for j in (0,1)],
                          'extent_given_present':{str(e):extent.count(e)/len(extent) for e in range(self.model.observation.E)}}
            both=sum(len(s[0][2])==2 for s in states)
            grouped=sum(len(s[0][2])==2 and _grouped(s[0][3],s[0][2][0][0],s[0][2][1][0]) for s in states)
            # The inherited 'p_both_present' is a *two-live-cardinality* result.
            # General 3+ populations need ordinal-aware co-membership marginals.
            pairs=[]
            for i in range(self.model.group.base.max_ever_born):
                for j in range(i+1,self.model.group.base.max_ever_born):
                    denom=sum(i in {x[0] for x in s[0][2]} and
                              j in {x[0] for x in s[0][2]} for s in states)
                    if not denom:continue
                    num=sum(_grouped(s[0][3],i,j) for s in states)
                    pairs.append({'birth_ordinals':[i,j],
                        'p_both_exist':denom/paths,
                        'p_both_exist_and_cogroup':num/paths,
                        'p_cogroup_given_both':num/denom})
            records.append({'epoch':t,'cardinality_posterior':{str(j):card[j]/paths for j in range(self.model.group.base.max_live+1)},
                      'field_posterior':{str(j):fields[j]/paths for j in range(len(self.model.group.base.field_values))},
                      'expected_cardinality':expected,'p_both_present':both/paths,
                      'p_both_present_and_cogroup':grouped/paths,
                      'p_cogroup_given_both':grouped/both if both else None,
                      'event_posterior':{j:ev[j]/paths for j in ('STAY','SPLIT','MERGE')},
                      'ordinal_posteriors':members,'ordinal_pair_posteriors':pairs})
        # Explicitly label the sampled event at t0 and t1 as a latent transition
        # variable, NOT a claim of a real-world social group decision.
        output={'status':'E3_G_GAUSSIAN_JOINT_HISTORY_FFBSI','claim':'SOFT_ONLY',
                'method':'FORWARD_FILTER_FULL_JOINT_BACKWARD_SIMULATION',
                'model_digest':self.model.model_digest,'source_digest':digest([x.to_dict() for x in self.epochs]),
                'particle_count':self.count,'sampled_paths':paths,
                'physical_epochs':n,'log_evidence_estimate':self.log_evidence,
                'smoothed_epochs':records,
                'diagnostics':{'backward_density_evaluations':len(kernel_cache),
                               'min_backward_conditional_ess':ess_min if n>1 else None,
                               'unique_epoch0_backward_cloud_indices':len(retained),
                               'distinct_last_step_ancestor_indices':len(ancestors),
                               'budget_limit':max_backward_terms,'particle_filter_ess':[x['ess'] for x in self.trace]},
                'assurance':{'actual_E3_G_interacting_transition_density':True,
                             'latent_group_event_conditioned':True,
                             'full_source_dependency_preserved':True,
                             'exact_complete_history_oracle':False,
                             'sampling_approximation':True,
                             'uniform_posterior_error_bound':False,
                             'externally_qualified':False}}
        if include_lineages:
            output['sampled_backward_cloud_indices']=[list(row) for row in accepted_paths]
            output['sampled_backward_path_digest']=digest(accepted_paths)
        return output
