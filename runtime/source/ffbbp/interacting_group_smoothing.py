"""B020 joint entity/group/field/influence history smoothing, finite G family.

Two explicitly different inference semantics:
  * ANCESTRAL: O(N T) genealogical particle-path smoothing for the 1..12
    Bernoulli-slot B019 law. This retains *whole joint state and event paths*
    but is vulnerable to ancestry collapse.
  * EXACT_OVERLAP_FFBS: Rao-Blackwellized forward-filter backward smoothing
    on the distinct states in the B019 particle supports, using *exact E4*
    normalized event-marked transition kernels. ONLY 1..3 slots.
  * EXTENDED_CLOUD_FFBS: on-demand exact conditional transition density over
    1..12 fixed-slot E4/B019 states, computed from bounded population and
    joint-site normalizers rather than enumerating every successor world.
    Smoothed marginals and sampled paths use the *empirical* filtering clouds.
    Zero reverse support and exceeded work budgets always refuse.

Every smoothing result is a SOFT_ONLY approximation; no population-wide
coverage or global error bound follows from these algorithms or diagnostics.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
import copy
import math
import random

from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .interacting_group_smc import JointGParticleFilter
from .interacting_group_backward import ExactFiniteGroupTransitionDensity
from .interacting_group import _cogroup
from .multisensor_group import ObservationOpportunity, PhysicalEpoch

EVENTS = ('STAY', 'SPLIT', 'MERGE')


def _normalize(dist, *, name):
    z = math.fsum(dist.values())
    if z <= 0 or not math.isfinite(z):
        raise NumericInconclusive('B020 zero/nonfinite '+name)
    result = {state: w/z for state, w in dist.items() if w > 0}
    if abs(math.fsum(result.values())-1.) > 1e-10:
        raise NumericInconclusive('B020 not normalized: '+name)
    return result


def _weighted_pick(rng, items):
    """Ordered sequence of (object, nonnegative mass), no hidden RNG global."""
    total=math.fsum(weight for _,weight in items)
    if not math.isfinite(total) or total<=0:
        raise NumericInconclusive('B020 no positive backward proposal support')
    cursor=rng.random()*total
    subtotal=0.
    last=None
    for obj,p in items:
        if p<0 or not math.isfinite(p):
            raise NumericInconclusive('B020 invalid backward weight')
        if p>0:last=obj
        subtotal+=p
        if cursor<subtotal:return obj
    return last


def _rows(dist):
    return [{'field':world[0], 'site_states':world[1], 'groups':world[2],
             'influence_modes':world[3], 'probability':prob}
            for world,prob in sorted(dist.items())]


def _summaries(model, states, events, *, method, diagnostics=None):
    """No identities, labels or causal conclusions inferred from a group."""
    output=[]
    for t,(state_mass,event_mass) in enumerate(zip(states,events)):
        state_mass=_normalize(state_mass,name='smoothed epoch distribution')
        event_mass=_normalize(event_mass,name='smoothed event distribution')
        field={str(j):math.fsum(p for st,p in state_mass.items() if st[0]==j)
               for j in range(len(model.field_values))}
        existence={name:math.fsum(p for st,p in state_mass.items() if st[1][i]>=0)
                   for i,name in enumerate(model.entity_ids)}
        overlap={name:math.fsum(p for st,p in state_mass.items()
                    if st[3][i]>=0 and all(w>0 for w in model.influence_options[st[3][i]]))
                 for i,name in enumerate(model.entity_ids)}
        influence={name:{str(j):math.fsum(p for st,p in state_mass.items() if st[3][i]==j)
                         for j in range(len(model.influence_options))}
                   for i,name in enumerate(model.entity_ids)}
        group_partition=[{'blocks':group,'probability':math.fsum(p for st,p in state_mass.items() if st[2]==group)}
                         for group in sorted({s[2] for s in state_mass})]
        group_pairs=[]
        for i in range(model.n):
            for j in range(i+1,model.n):
                both=math.fsum(p for s,p in state_mass.items() if s[1][i]>=0 and s[1][j]>=0)
                joint=math.fsum(p for s,p in state_mass.items() if _cogroup(s[2],i,j))
                group_pairs.append({'pair':[model.entity_ids[i],model.entity_ids[j]],
                       'p_exist_and_cogroup':joint,'p_both_exist':both,
                       'p_cogroup_given_both':joint/both if both else None})
        output.append({'epoch':t,'method':method,'smoothed_worlds':len(state_mass),
                       'state_posterior':_rows(state_mass),'field_posterior':field,
                       'entity_existence':existence,'influence_mode_marginals':influence,
                       'overlapping_influence_probability':overlap,
                       'exclusive_group_partition_posterior':group_partition,
                       'group_pairs':group_pairs,
                       'event_posterior':{event:event_mass.get(event,0.) for event in EVENTS}})
        if diagnostics is not None:
            output[-1]['diagnostics']=diagnostics[t]
    return output


class JointGHistorySmoother(JointGParticleFilter):
    """B019 filter with immutable per-epoch ancestry and optional FFBSm/FFBSi.

    B019's original source is not edited; inherited epoch updates retain its
    atomic rollback semantics. Corrections rebuild the complete B020 trajectory
    from its original seed and only commit after the replacement succeeds.
    """
    def __init__(self,*args,smoothing_mode='ANCESTRAL',history_path_draws=256,
                 max_backward_transition_terms=400000,
                 max_backward_site_assignments=4000000,
                 max_backward_population_masks=4000000,**kwargs):
        super().__init__(*args,**kwargs)
        if smoothing_mode not in ('ANCESTRAL','EXACT_OVERLAP_FFBS','EXTENDED_CLOUD_FFBS'):
            raise Refusal('B020 smoothing mode invalid')
        if type(history_path_draws) is not int or not 0<=history_path_draws<=5000:
            raise Refusal('B020 history path draws outside 0..5000')
        if type(max_backward_transition_terms) is not int or max_backward_transition_terms<1:
            raise Refusal('B020 backward transition work cap must be positive integer')
        if smoothing_mode=='EXACT_OVERLAP_FFBS' and self.model.n>3:
            raise Refusal('B020 exact overlap backward kernel requires 1..3 slots')
        self.smoothing_mode=smoothing_mode
        self.history_path_draws=history_path_draws
        self.max_backward_transition_terms=max_backward_transition_terms
        for label,v in (('site assignments',max_backward_site_assignments),
                        ('population masks',max_backward_population_masks)):
            if type(v) is not int or v<1:
                raise Refusal('B020 backward '+label+' budget must be positive integer')
        self.max_backward_site_assignments=max_backward_site_assignments
        self.max_backward_population_masks=max_backward_population_masks
        self.particle_layers=[]

    def update(self,epoch:PhysicalEpoch):
        count=len(self.epochs)
        value=super().update(epoch)
        if len(self.epochs)>count:
            # Snapshot must precede next epoch's resampling; particle ancestor
            # indices refer to this frozen, pre-resampling layer.
            self.particle_layers.append(tuple(self.particle_state))
        return value

    def correct(self,source_id,event_id,replacement:ObservationOpportunity,*,lag=2):
        key=(source_id,event_id)
        if key not in self.factor_ids:raise Refusal('B020 correction factor not found')
        prev_revision,prev_digest,at=self.factor_ids[key]
        if (replacement.source_id,replacement.event_id)!=key:
            raise Refusal('B020 correction changes source identity')
        if replacement.revision==prev_revision and replacement.factor_digest==prev_digest:
            return False
        if replacement.revision<=prev_revision:raise Refusal('B020 stale/conflicting correction')
        if len(self.epochs)-1-at>lag:raise Refusal('B020 correction beyond declared replay lag')
        corrected=[]
        for ep in self.epochs:
            if ep.epoch==at:
                ops=tuple(replacement if (o.source_id,o.event_id)==key else o for o in ep.opportunities)
                ep=PhysicalEpoch(ep.epoch,ep.event_time,ops,ep.epoch_id)
            corrected.append(ep)
        fresh=JointGHistorySmoother(self.model,particles=self.particle_count,seed=self.seed,
            event_boost=self.event_boost,max_epochs=self.max_epochs,max_marks=self.max_marks,
            max_stage_draws=self.max_stage_draws,max_total_draws=self.max_total_draws,
            smoothing_mode=self.smoothing_mode,history_path_draws=self.history_path_draws,
            max_backward_transition_terms=self.max_backward_transition_terms,
            max_backward_site_assignments=self.max_backward_site_assignments,
            max_backward_population_masks=self.max_backward_population_masks)
        fresh.run(corrected)  # complete validation and smoothing; no mutation on failure
        self.particle_state=fresh.particle_state
        self.epochs=fresh.epochs
        self.factor_ids=fresh.factor_ids
        self.graph_digest=fresh.graph_digest
        self.log_evidence=fresh.log_evidence
        self.trace=fresh.trace
        self.sampler=fresh.sampler
        self.particle_layers=fresh.particle_layers
        self.generation+=1
        self.revisions.append({'factor':[source_id,event_id],'from':prev_revision,
            'to':replacement.revision,'generation':self.generation,
            'new_joint_history_digest':digest(fresh.smooth())})
        return True

    def _layers(self):
        if not self.epochs or len(self.epochs)!=len(self.particle_layers):
            raise Refusal('B020 requires complete successfully filtered history')
        if any(len(x)!=self.particle_count for x in self.particle_layers):
            raise NumericInconclusive('B020 particle history has missing entries')
        return self.particle_layers

    def _ancestral(self):
        layers=self._layers();T=len(layers)
        marginals=[defaultdict(float) for _ in range(T)]
        events=[defaultdict(float) for _ in range(T)]
        indexweights=[defaultdict(float) for _ in range(T)]
        trajectories=defaultdict(float)
        for final_index,p in enumerate(layers[-1]):
            weight=p.weight
            if weight==0:continue
            index=final_index
            states=[None]*T;labels=[None]*T
            for t in range(T-1,-1,-1):
                if index is None or index<0 or index>=self.particle_count:
                    raise NumericInconclusive('B020 genealogy index invalid')
                particle=layers[t][index]
                states[t]=particle.state;labels[t]=particle.event
                marginals[t][particle.state]+=weight
                events[t][particle.event]+=weight
                indexweights[t][index]+=weight
                if t>0:
                    index=particle.ancestor
                elif particle.ancestor is not None:
                    raise NumericInconclusive('B020 initial genealogy has an unexpected ancestor')
            trajectories[(tuple(states),tuple(labels))]+=weight
        diagnostics=[]
        for t,ids in enumerate(indexweights):
            z=math.fsum(ids.values())
            if abs(z-1)>1e-9:raise NumericInconclusive('B020 genealogy mass invalid')
            ess=1/math.fsum((w/z)**2 for w in ids.values())
            diagnostics.append({'unique_ancestors':len(ids),'ancestral_effective_sample_size':ess,
                                'backward_transition_terms':0,
                                'genealogy_collapse_warning':ess<max(5.,.05*self.particle_count)})
        trajectories=_normalize(trajectories,name='joint ancestral paths')
        top=sorted(trajectories.items(),key=lambda x:(-x[1],repr(x[0])))[:20]
        path_rows=[{'states':[_rows({s:1.})[0] for s in path[0]],
                    'events':list(path[1]),'probability':p} for path,p in top]
        return {'method':'ANCESTRAL','epochs':_summaries(self.model,marginals,events,method='ANCESTRAL',diagnostics=diagnostics),
                'total_joint_path_support':len(trajectories),'top_joint_histories':path_rows,
                'unreported_joint_path_mass':max(0.,1-math.fsum(p for _,p in top)),
                'joint_path_representation':'TERMINAL_WEIGHTED_PARTICLE_ANCESTRAL_PATHS',
                'full_history_smoothing':True,'future_observations_used':T>1,
                'exact_E4_backward_transition':False,
                'assurance':{'path_space_posterior_exact':False,'global_error_certificate':False,
                             'severe_genealogical_degeneracy_is_possible':True}}

    def _ffbsm(self):
        layers=self._layers();m=self.model
        if m.n>3:raise Refusal('B020 exact backward kernel limited to <=3 slots')
        filtering=[]
        for layer in layers:
            d=defaultdict(float)
            for p in layer:d[p.state]+=p.weight
            filtering.append(_normalize(d,name='filtered layer'))
        used=0;cache={}
        def kernel(old):
            nonlocal used
            if old not in cache:
                options=m.transition_events(old) # exact E4 event-marked kernel, not product approximation
                used+=len(options)
                if used>self.max_backward_transition_terms:
                    raise BudgetExceeded('B020 exact backward transition term budget exhausted')
                by_next=defaultdict(lambda:defaultdict(float))
                for s,e,p in options:by_next[s][e]+=p
                cache[old]={s:dict(ev) for s,ev in by_next.items()}
            return cache[old]
        # We do not sample backward from the resampling ancestor proposal:
        # this exact transition reweights each filtered previous state by K.
        smoothed=[None]*len(layers)
        events=[None]*len(layers)
        smoothed[-1]=dict(filtering[-1]);denoms={}
        for t in range(len(layers)-2,-1,-1):
            past=filtering[t]
            update=defaultdict(float);eventdist=defaultdict(float)
            for next_state,next_mass in smoothed[t+1].items():
                rows=[]
                den=0.
                for old,w in past.items():
                    by_event=kernel(old).get(next_state,{})
                    vals={event:w*p for event,p in by_event.items() if p>0}
                    if vals:
                        mass=math.fsum(vals.values());den+=mass
                        rows.append((old,vals,mass))
                if den<=0 or not math.isfinite(den):
                    raise NumericInconclusive('B020 backward support absent in filtered state cloud')
                denoms[t,next_state]=den
                for old,ev,mass in rows:
                    update[old]+=next_mass*mass/den
                    for name,val in ev.items():
                        eventdist[name]+=next_mass*val/den
            smoothed[t]=_normalize(update,name='FFBSm smoothed layer')
            events[t+1]=_normalize(eventdist,name='FFBSm event posterior')
        # Initial group-event label can be reconstructed conditionally on S_0.
        init=defaultdict(float)
        for s,w in smoothed[0].items():
            by_event=kernel(None).get(s,{})
            z=math.fsum(by_event.values())
            if z<=0:raise NumericInconclusive('B020 initial state has no prior event support')
            for name,p in by_event.items():init[name]+=w*p/z
        events[0]=_normalize(init,name='FFBSm initial group event')
        # A standalone pure seeded FFBSi complete-path sampler for a *joint*
        # trajectory distribution under the same empirical filtering clouds.
        rng=random.Random(self.seed ^ 0xB020AA55)
        history_counts=defaultdict(int)
        sampled_event_counts=[defaultdict(int) for _ in layers]
        for _ in range(self.history_path_draws):
            path=[None]*len(layers);labels=[None]*len(layers)
            path[-1]=_weighted_pick(rng,list(sorted(filtering[-1].items())))
            for t in range(len(layers)-2,-1,-1):
                candidates=[]
                for old,w in sorted(filtering[t].items()):
                    for event,p in sorted(kernel(old).get(path[t+1],{}).items()):
                        if p>0:candidates.append(((old,event),w*p))
                path[t],labels[t+1]=_weighted_pick(rng,candidates)
            labels[0]=_weighted_pick(rng,list(sorted(kernel(None).get(path[0],{}).items())))
            history_counts[(tuple(path),tuple(labels))]+=1
            for t,label in enumerate(labels):sampled_event_counts[t][label]+=1
        top=sorted(history_counts.items(),key=lambda x:(-x[1],repr(x[0])))[:20]
        sample_n=self.history_path_draws
        path_rows=[{'states':[_rows({s:1.})[0] for s in path[0]],
                    'events':list(path[1]), 'sample_frequency':count/sample_n}
                   for path,count in top] if sample_n else []
        diagnostics=[{'filtered_worlds':len(filtering[t]),'backward_transition_terms':used,
                      'smoothed_worlds':len(smoothed[t]),
                      'zero_supported_backward_terms_refused':True} for t in range(len(layers))]
        return {'method':'EXACT_OVERLAP_FFBS','epochs':_summaries(m,smoothed,events,method='EXACT_OVERLAP_FFBS',diagnostics=diagnostics),
                'total_joint_path_samples':sample_n,'distinct_sampled_joint_histories':len(history_counts),
                'sampled_event_frequencies':[{name:count[name]/sample_n for name in EVENTS} for count in sampled_event_counts] if sample_n else [],
                'top_joint_histories':path_rows,
                'unreported_joint_path_sample_mass':max(0.,1-sum(k for _,k in top)/sample_n) if sample_n else None,
                'joint_path_representation':'SEEDED_FFBSi_COMPLETE_JOINT_STATE_EVENT_PATH_DRAWS',
                'full_history_smoothing':True,'future_observations_used':len(layers)>1,
                'exact_E4_backward_transition':True,'backward_transition_terms':used,
                'assurance':{'path_space_posterior_exact':False,'filtering_cloud_is_monte_carlo':True,
                             'global_error_certificate':False,'general_slots_supported':False}}


    def _extended_ffbs(self):
        """Rao-Blackwellized FFBSm on observed finite particle support, n<=12.

        Exact *conditional* transition probabilities (including nonfactorizing
        existence and joint motion) are evaluated on demand. The filtering
        clouds remain B019 Monte Carlo approximations; missing support and
        approximation bias are not repaired by using exact transition factors.
        """
        layers=self._layers();m=self.model
        filtering=[]
        for layer in layers:
            d=defaultdict(float)
            for p in layer:d[p.state]+=p.weight
            filtering.append(_normalize(d,name='extended filtered layer'))
        evaluator=ExactFiniteGroupTransitionDensity(m,
                max_pair_terms=self.max_backward_transition_terms,
                max_population_masks=self.max_backward_population_masks,
                max_site_assignments=self.max_backward_site_assignments)
        # Edges indexed by following epoch and *next* state; unnormalized
        # backward probability equals pi_t(old) times exact K(next,event|old).
        backward_edges=[None]*len(layers)
        smoothed=[None]*len(layers);events=[None]*len(layers)
        smoothed[-1]=dict(filtering[-1])
        for t in range(len(layers)-2,-1,-1):
            past=filtering[t]
            updated=defaultdict(float);eventdist=defaultdict(float)
            edges_for_next={}
            for next_state,next_mass in sorted(smoothed[t+1].items()):
                candidates=[]
                for old,w in sorted(past.items()):
                    if w<=0:continue
                    for event,p in sorted(evaluator.event_probabilities(old,next_state).items()):
                        if p>0:candidates.append(((old,event),w*p))
                denom=math.fsum(v for _,v in candidates)
                if not math.isfinite(denom) or denom<=0:
                    raise NumericInconclusive('extended backward smoothing has no reverse support')
                edges_for_next[next_state]=candidates
                for (old,event),v in candidates:
                    updated[old]+=next_mass*v/denom
                    eventdist[event]+=next_mass*v/denom
            smoothed[t]=_normalize(updated,name='extended smoothed layer')
            events[t+1]=_normalize(eventdist,name='extended event posterior')
            backward_edges[t+1]=edges_for_next
        initial_event=defaultdict(float)
        for state,w in smoothed[0].items():
            row=evaluator.initial_event(state)
            norm=math.fsum(row.values())
            if norm<=0 or not math.isfinite(norm):
                raise NumericInconclusive('extended backward initial event lacks support')
            for event,p in row.items():initial_event[event]+=w*p/norm
        events[0]=_normalize(initial_event,name='extended initial event')
        # Path sampler is a separately seeded *derived* result. It does not
        # consume/rewind the filter's own RNG or mutate retained particles.
        rng=random.Random(self.seed ^ 0xB020FBB5)
        paths=defaultdict(int)
        sampled_events=[defaultdict(int) for _ in layers]
        for _ in range(self.history_path_draws):
            states=[None]*len(layers);labels=[None]*len(layers)
            states[-1]=_weighted_pick(rng,list(sorted(filtering[-1].items())))
            for t in range(len(layers)-2,-1,-1):
                states[t],labels[t+1]=_weighted_pick(rng,backward_edges[t+1][states[t+1]])
            labels[0]=_weighted_pick(rng,list(sorted(evaluator.initial_event(states[0]).items())))
            paths[(tuple(states),tuple(labels))]+=1
            for t,event in enumerate(labels):sampled_events[t][event]+=1
        top=sorted(paths.items(),key=lambda x:(-x[1],repr(x[0])))[:20]
        sampled=self.history_path_draws
        pathrows=[{'states':[_rows({s:1.})[0] for s in item[0]],
                   'events':list(item[1]),'sample_frequency':count/sampled}
                  for item,count in top] if sampled else []
        # Genealogical comparison is a diversity *diagnostic*, not proof of
        # improved predictive accuracy or restored absent posterior support.
        ancestor=self._ancestral()['epochs']
        diagnostics=[]
        for t in range(len(layers)):
            ancestor_states=set()
            for row in ancestor[t]['state_posterior']:
                ancestor_states.add((row['field'],tuple(row['site_states']),
                        tuple(tuple(g) for g in row['groups']),tuple(row['influence_modes'])))
            recovered_mass=math.fsum(w for state,w in smoothed[t].items() if state not in ancestor_states)
            smoothed_ess=1/math.fsum(w*w for w in smoothed[t].values())
            diagnostics.append({'filtered_worlds':len(filtering[t]),
                 'backward_supported_worlds':len(smoothed[t]),
                 'genealogical_worlds':ancestor[t]['smoothed_worlds'],
                 'extra_supported_worlds_vs_genealogy':max(0,len(smoothed[t])-
                                                 ancestor[t]['smoothed_worlds']),
                 'backward_posterior_mass_outside_terminal_genealogy':recovered_mass,
                 'backward_smoothed_state_effective_support':smoothed_ess,
                 'genealogical_effective_sample_size':ancestor[t]['diagnostics']['ancestral_effective_sample_size'],
                 'transition_pair_evaluations':evaluator.pair_evaluations,
                 'global_error_certificate':False})
        return {'method':'EXTENDED_CLOUD_FFBS',
                'epochs':_summaries(m,smoothed,events,method='EXTENDED_CLOUD_FFBS',diagnostics=diagnostics),
                'total_joint_path_samples':sampled,
                'distinct_sampled_joint_histories':len(paths),
                'top_joint_histories':pathrows,
                'sampled_event_frequencies':[{name:row[name]/sampled for name in EVENTS}
                            for row in sampled_events] if sampled else [],
                'unreported_joint_path_sample_mass':max(0.,1-sum(k for _,k in top)/sampled) if sampled else None,
                'joint_path_representation':'EMPIRICAL_CLOUD_EXACT_TRANSITION_FFBSm_AND_SEEDED_FFBSi',
                'future_observations_used':len(layers)>1,
                'full_history_smoothing':True,
                'exact_E4_backward_transition':True,
                'backward_transition_terms':evaluator.pair_evaluations,
                'normalizer_work':evaluator.diagnostics(),
                'assurance':{'path_space_posterior_exact':False,
                             'filtering_cloud_is_monte_carlo':True,
                             'genealogical_collapse_not_fully_removed':True,
                             'global_error_certificate':False,
                             'unbounded_cardinality':False,
                             'claim':'SOFT_ONLY'}}

    def smooth(self,mode=None):
        mode=self.smoothing_mode if mode is None else mode
        if mode=='ANCESTRAL':smooth=self._ancestral()
        elif mode=='EXACT_OVERLAP_FFBS':smooth=self._ffbsm()
        elif mode=='EXTENDED_CLOUD_FFBS':smooth=self._extended_ffbs()
        else:raise Refusal('B020 unrecognized smoothing algorithm')
        if not self.epochs:raise Refusal('B020 no observations')
        # Last-epoch posterior must equal B019 filter under both methods.
        last={tuple((r['field'],tuple(r['site_states']),tuple(tuple(x) for x in r['groups']),tuple(r['influence_modes']))):r['probability']
              for r in smooth['epochs'][-1]['state_posterior']}
        aggregate=defaultdict(float)
        for p in self.particle_state:aggregate[p.state]+=p.weight
        if set(last)!=set(aggregate) or max(abs(last[s]-aggregate[s]) for s in aggregate)>1e-9:
            raise NumericInconclusive('B020 terminal filtering and smoothing disagreement')
        return smooth

    def result(self):
        base=super().result()
        base['status']='B020_FINITE_G_JOINT_HISTORY_SMOOTHING'
        base['smoothing']=self.smooth()
        base['assurance']['full_history_smoothing']=True
        base['assurance']['exact_joint_history_posterior']=False
        base['assurance']['smoothing_method']=self.smoothing_mode
        base['assurance']['future_observation_genealogy_or_ffbs']=True
        base['assurance']['population_calibrated_smoothing']=False
        return base
