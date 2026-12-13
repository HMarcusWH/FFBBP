"""U06-B B016 finite transition+H/G/C/O proposal bridge.

The observed target is exactly the unchanged U05 *one-transition* law.  A
proposal is not a sensor factor; q affects only importance weights.  B017
continuous memberships and arbitrary particle/smoothing claims are excluded.
"""
from __future__ import annotations
import math,random
from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .u05_joint import JointPopulationModel,JointEpoch,joint_likelihood
from .u06_graph_proposal_contract import corrected_graph_proposal


def _finite_logits(logits, n):
    if not isinstance(logits,(tuple,list)) or len(logits)!=n:
        raise Refusal('U06B proposal logit length mismatch')
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in logits):
        raise Refusal('U06B nonfinite proposal logits')
    return tuple(float(x) for x in logits)


def normalized_proposal_from_logits(logits, *, uniform_floor=0.05):
    """Positive q via a declared floor, not a posterior evidence operation."""
    if type(uniform_floor) not in (int,float) or not 0.<uniform_floor<=0.5:
        raise Refusal('U06B proposal support floor')
    if not isinstance(logits,(tuple,list)) or not logits or len(logits)>2000:
        raise Refusal('U06B support cap')
    logits=_finite_logits(logits,len(logits))
    mx=max(logits)
    z=[math.exp(min(0.,v-mx)) for v in logits]
    total=math.fsum(z)
    if total<=0:raise Refusal('U06B proposal normalization')
    n=len(z);floor=float(uniform_floor)
    q=[(1.-floor)*v/total+floor/n for v in z]
    normalizer=math.fsum(q)
    return [v/normalizer for v in q]


def finite_b016_joint_proposal(model:JointPopulationModel, epoch:JointEpoch,
                               *,previous=None, proposal_logits=None,
                               max_terms=2000,uniform_floor=0.05,
                               particles=1000,seed=17):
    """Exact small support bridge with optional IS experiment.

    p(s,e | previous) is obtained from B016 transition_events; L is the
    unchanged common-latent U05 joint_likelihood. The corrected importance
    ratio p(s,e)*L(s)/q(s,e) has q-expectation equal to evidence. Neither q
    nor the graph scores is multiplied into the model's physical likelihood.
    """
    if not isinstance(model,JointPopulationModel) or model.continuous:
        raise Refusal('U06B finite B016 model only; B017 is continuous')
    if not isinstance(epoch,JointEpoch):raise Refusal('U06B typed joint epoch required')
    model.validate_epoch(epoch)
    if type(max_terms) is not int or not 1<=max_terms<=2000:raise Refusal('U06B finite transition cap')
    if type(particles) is not int or not 1<=particles<=200000:raise Refusal('U06B particle cap')
    if type(seed) is not int or not 0<=seed<=2**32-1:raise Refusal('U06B seed')
    if previous is not None:model.group.validate_world(previous)
    states=list(model.group.transition_events(previous,max_terms=max_terms))
    if not states or len(states)>max_terms:raise BudgetExceeded('U06B transition cap')
    priors=[float(p) for s,e,p in states]
    if any(not math.isfinite(p) or p<0 for p in priors):raise Refusal('U06B invalid B016 transition')
    if not math.isclose(math.fsum(priors),1.,rel_tol=0.,abs_tol=2e-10):
        raise Refusal('U06B incomplete B016 transition support')
    epoch_likelihoods=[joint_likelihood(model,s,epoch) for s,_,_ in states]
    if proposal_logits is None:proposal_logits=(0.,)*len(states)
    q=normalized_proposal_from_logits(proposal_logits,uniform_floor=uniform_floor)
    corrected=corrected_graph_proposal(priors,epoch_likelihoods,q)
    target=corrected['posterior'];ratios=corrected['target_over_q']
    draw=random.Random(seed).choices(range(len(states)),weights=q,k=particles)
    weights=[ratios[i] for i in draw]
    wz=math.fsum(weights)
    if not wz>0:raise NumericInconclusive('U06B particle realization has zero mass')
    norm=[w/wz for w in weights]
    ess=1./math.fsum(w*w for w in norm)
    sampled_fields={str(f):math.fsum(w for i,w in zip(draw,norm) if states[i][0][0]==f)
                    for f in range(len(model.base.field_values))}
    exact_fields={str(f):math.fsum(w for (s,e,_),w in zip(states,target) if s[0]==f)
                  for f in range(len(model.base.field_values))}
    exact_pop=math.fsum(w*len(s[2]) for (s,e,_),w in zip(states,target))
    sampled_pop=math.fsum(w*len(states[i][0][2]) for i,w in zip(draw,norm))
    return {'schema':'U06B_U05_DISCRETE_CORRECTED_PROPOSAL_V1',
            'model_id':model.model_id,'model_digest':model.model_digest,
            'source_factor_digest':epoch.factor_digest,'origin':'B016',
            'reference_measure':'U05_SYNTHETIC_SHARED_LATENT_HCO',
            'transition_support':len(states), 'b016_prior_sum':math.fsum(priors),
            'joint_exact_single_transition_evidence_binary64':corrected['exact_discrete_evidence'],
            'q_weighted_evidence_identity_binary64':corrected['expected_evidence_from_q'],
            'exact_field_marginals':exact_fields,'sampled_field_marginals':sampled_fields,
            'exact_expected_population':exact_pop,'sampled_expected_population':sampled_pop,
            'finite_sample_ess':ess,'particle_budget':particles,'seed':seed,
            'proposal_q':q,'target_over_q':ratios,
            'proposal_does_not_change_joint_likelihood':True,
            'same_joint_target_reference':True,
            'full_U05_filter_replaced':False,
            'native_PyG_execution_qualified':False,
            'continuous_B017_qualified':False,
            'error_envelope_certified':False,
            'physical_science_qualified':False}
