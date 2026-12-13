"""FFBBP Build 3C: exact-real, frozen q2 quantile-to-factor *sensitivity* bound.

For the original B017 C06/C08 two-epoch finite-q2 mathematical law ONLY.

Both kernels use the same frozen dyadic source parameters, field/population/group
transition probabilities, quadrature INDEX choices, sites, extents, nuisance-sign
states, and marked observation origins. The only difference is the exact ideal
Beta inverse nodes versus their already (Build3B) certified source-computed
binary64 quantile values, fed into otherwise EXACT-REAL mathematical factors.

Within that shared q2-index path space, log unnormalized path-mass deviations
are bounded by E, yielding an exact-rational normalized TV bound E/(1-2E)
for 0 <= 2E < 1. The broader model's actual float exp, softmax, Gaussian,
Poisson and aggregation computations are NOT included; neither is continuous
Beta quadrature error nor full continuous-vs-discrete W TV.

Source-law facts used:
- the B017 population / group event / field / extent kernels depend on sites,
  groups, field, structural states, not continuous W (the base stub drops W);
- the site assignment is a Gibbs softmax with W-dependent logscore
  h * sum_j(field_j * W_j) * site_direction per living entity;
- each target's return intensity is base_rate * exp(g * response) with shared
  nuisance multiplicative gain; clutter, marks, Gaussian means/covariances and
  reports are W-independent on a coupled discrete path;
- same-time A/B signals share one nuisance sign, integrated together;
- C06 B1 is unavailable, whereas C08 B1 is actively marked.

All arithmetic here is Fraction rational and the exp inequality exp(t) <=
1/(1-t) for 0<=t<1 gives an exact-real elementary envelope. This is
mathematical analysis of the pinned source law, not a Lean proof.
"""
from __future__ import annotations

from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json

from .b017_build3_source_bounds import admitted_case, MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS
from .b017_build3b_survivor_quantile import certify_survivors, PARENT_RADIUS, CHILD_RADIUS
from .common import Refusal

SCHEMA = 'FFBBP_B017_BUILD3C_Q2_EXACT_REAL_FACTOR_STABILITY_V1'
MAX_EPOCHS = 2
MAX_ENTITIES = 2
INDEXED_SCOPE = 'SAME_Q2_INDEX_HISTORY_WITH_EXACT_REAL_DOWNSTREAM_FACTORS'
PARENT_CERT_SHAS = {
    'C06_B1_unavailable_unscheduled': '3e0b9188eca16dccd20f1a8feeb81a15e2d4ec5ba2ff7c2cf81469bb91e31bf0',
    'C08_B1_shift_minus025': '11e14d173e58469ee943a113e9ff4bbce0cb1a012141d519a9a7151682f1bcc4',
}


def _rat(v):
    if type(v) not in (float,int):
        raise Refusal('non-dyadic model coefficient')
    return Q.from_float(float(v))


def _minmax_abs_response(field_rows):
    """Return C=sum |f_j|, and R=sup_[0,1]^2 |f·W|, as exact rationals."""
    C=Q(0);R=Q(0)
    if len(field_rows)!=2:
        raise Refusal('frozen two-field B017 reference required')
    for f in field_rows:
        if len(f)!=2:raise Refusal('frozen two-coordinate B017 required')
        q=tuple(_rat(c) for c in f)
        C=max(C,sum(abs(v) for v in q))
        R=max(R, sum(max(v,0) for v in q),-sum(min(v,0) for v in q))
    if C<=0 or R<=0 or R>C:raise Refusal('degenerate response envelope')
    return C,R


def _sensor_bound(model,profile,sensor_id,delta,rate_gain,C,R):
    """Uniform |sum lambda_i(w) - sum lambda_i(w')| for all legal G worlds.

    |r_i(w)-r_i(w')| <= C*delta,
    |d/d r (base*g*exp(rate_gain*r))| <= base*g*|rate_gain| /(1-|rate_gain|*R),
    by 0 <= |rate_gain| R < 1 and e^u <= 1/(1-u).
    """
    catalog=model.observation.sensors[sensor_id]
    spec=profile.sensors[sensor_id]
    rates=[_rat(float(v)) for v in catalog['rates']]
    if len(rates)!=model.group.base.site_count*model.observation.E or min(rates)<0:
        raise Refusal('sensor source rates changed')
    gamma=_rat(spec.relative_count_gain)
    if abs(gamma)>=1:raise Refusal('frozen nuisance count gain not strictly positive')
    k=abs(rate_gain)
    if k*R>=1:raise Refusal('field-return exp envelope inapplicable')
    return Q(MAX_ENTITIES)*max(rates)*(1+abs(gamma))*k*C*delta/(1-k*R)


def _missing_log_multiplier(p):
    """For scheduled missing L=(1-rN)+(rN-rE)*exp(-Lambda).

    With exp(-Lambda) in [0,1], L is a convex combination of 1-rN
    and 1-rE. Thus |d log L / d Lambda| <= |rN-rE| / min(1-rN,1-rE).
    """
    re=_rat(p.report_empty);rn=_rat(p.report_nonempty)
    if not 0<=re<=1 or not 0<=rn<=1:raise Refusal('invalid reporting probabilities')
    z=min(1-re,1-rn)
    if z<=0:raise Refusal('no positive missing-report probability floor')
    return abs(rn-re)/z


def certified_factor_stability(protocol: str|Path, case_id: str, *, replay_beta: bool=True) -> dict:
    """Exact-rational pathwise sensitivity for C06/C08 *mathematical q2* law.

    This bounds ONLY quantile-node error propagated through exact-real source
    kernels; it is not an error budget for the source's binary64 exp/log/mul.
    """
    c, model, profile, epochs = admitted_case(protocol, case_id)
    if case_id not in CASE_SHAS or len(epochs)!=MAX_EPOCHS:
        raise Refusal('source case not in two-epoch finite-q2 scope')
    base=model.group.base
    if not(base.max_live==base.max_ever_born==MAX_ENTITIES and
           base.site_count==2 and len(base.field_values)==2 and
           model.observation.E==2 and model.observation.M==1 and
           base.group_event_weights is not None):
        raise Refusal('unsupported B017 source model family')
    if len(profile.sensors)!=2 or set(profile.sensors)!={'A','B'}:
        raise Refusal('not two frozen co-timed sensors')
    if PARENT_RADIUS!=CHILD_RADIUS or PARENT_RADIUS!=Q(1,10**14):
        raise Refusal('source parent beta radius unexpectedly changed')
    radius=CHILD_RADIUS
    if replay_beta:
        parent=certify_survivors(protocol,case_id)
    else:
        p=Path(__file__).resolve().parents[1]/'evidence/b017_build3b_stage'/(case_id+'_build3b_survivor_beta_certificate.json')
        parent=json.loads(p.read_bytes())
        if not (parent.get('case_id')==case_id and parent.get('protocol_sha256')==PROTOCOL_SHA
                and parent.get('model_sha256')==MODEL and parent.get('profile_sha256')==PROFILE
                and parent.get('observation_sha256')==CASE_SHAS[case_id]
                and parent.get('q2_survivor_coordinate_checks')==16):
            raise Refusal('invalid dev42 parent quantile evidence')
    if Q(parent['parent_propagated_survivor_beta_abs_error_upper'])>radius or len(parent['survivor_node_certificates'])!=16:
        raise Refusal('parent quantum source radius not justified')
    if Q(parent['initial_beta_node_abs_error_upper'])>radius or len(parent['initial_node_certificates'])!=4:
        raise Refusal('unproved initial quantiles')
    C,R=_minmax_abs_response(base.field_values)
    spatial_gain=abs(_rat(base.field_motion_gain))
    rate_gain=_rat(model.field_return_gain)
    v=abs(rate_gain)*R
    if v>=1:raise Refusal('return exp magnitude outside rational envelope')
    rate_log=abs(rate_gain)*C*radius
    spatial_log_per_epoch=2*MAX_ENTITIES*spatial_gain*C*radius
    rate_lambdas={s:_sensor_bound(model,profile,s,radius,rate_gain,C,R) for s in ('A','B')}
    epoch_parts=[];overall=Q(0)
    for epoch in epochs:
        t=epoch.epoch.epoch
        terms=[];e=spatial_log_per_epoch
        for op in epoch.epoch.opportunities:
            s=op.sensor_id;status=epoch.status(s)
            n=len(op.marks)
            if status=='UNAVAILABLE':
                if n:raise Refusal('unavailable source includes marks')
                K=Q(0);bound=Q(0)
            elif status=='SCHEDULED_MISSING':
                if n:raise Refusal('scheduled missing source includes marks')
                K=_missing_log_multiplier(profile.sensors[s]);bound=K*rate_lambdas[s]
            elif status=='ACTIVE':
                if n>1:raise Refusal('marked source beyond frozen one-mark scope')
                observed_report=profile.sensors[s].report_empty if n==0 else profile.sensors[s].report_nonempty
                if _rat(observed_report)<=0:raise Refusal('source report likelihood lacks positive support')
                K=Q(1);bound=rate_lambdas[s]+n*rate_log
            else:raise Refusal('unsupported observation status')
            e+=bound
            terms.append({'sensor_id':s,'status':status,'observed_marks':n,
                          'max_intensity_delta':str(rate_lambdas[s]),
                          'missing_or_active_log_multiplier':str(K),
                          'marked_rate_log_term':str(n*rate_log),
                          'conditional_log_emission_error_bound':str(bound)})
        overall+=e
        epoch_parts.append({'physical_epoch':t,'spatial_log_row_error_bound':str(spatial_log_per_epoch),
                            'sensors':terms,'combined_epoch_log_error_bound':str(e)})
    if not Q(0)<overall<Q(1,2):
        raise Refusal('quantile error envelope does not admit a useful normalized bound')
    # If each positive unnormalized indexed path mass ratio lies in [exp(-E),exp(E)],
    # then normalization changes it by at most exp(E), so each normalized ratio
    # lies in [exp(-2E),exp(2E)] and TV <=(exp(2E)-1)/2<=E/(1-2E).
    # Evidence relative error <= exp(E)-1 <= E/(1-E), exact rational bounds.
    indexed_tv=overall/(1-2*overall)
    relative_evidence=overall/(1-overall)
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
      'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,
      'profile_sha256':PROFILE,'observation_sha256':CASE_SHAS[case_id],
      'case_id':case_id,'comparison_space':INDEXED_SCOPE,
      'input_quantile_abs_error_upper_exact':str(radius),
      'parent_source_quantile_certificate_sha256':_parent_hash(protocol,case_id,parent),
      'max_living_entities':MAX_ENTITIES,'physical_epochs':MAX_EPOCHS,
      'response_l1_coefficient_bound_exact':str(C),
      'response_absolute_magnitude_bound_exact':str(R),
      'field_motion_gain_abs_exact':str(spatial_gain),
      'return_rate_gain_abs_exact':str(abs(rate_gain)),
      'uniform_log_target_rate_delta_exact':str(rate_log),
      'exp_magnitude_geometric_majorant_exact':str(1/(1-v)),
      'sensor_max_intensity_delta_exact':{s:str(rate_lambdas[s]) for s in ('A','B')},
      'epoch_factor_budgets':epoch_parts,
      'full_indexed_path_log_mass_ratio_abs_bound_exact':str(overall),
      'indexed_finite_q2_posterior_TV_quantile_only_upper_exact':str(indexed_tv),
      'indexed_finite_q2_evidence_relative_error_quantile_only_upper_exact':str(relative_evidence),
      'within_same_index_path_W_coordinate_error_upper_exact':str(radius),
      'full_indexed_path_bounded_metric_W1_quantile_only_upper_exact':str(min(Q(1),indexed_tv+radius)),
      'all_frozen_q2_branch_shapes_covered_by_uniform_bound':True,
      'both_epochs_and_C06_C08_source_mask_semantics_preserved':True,
      'original_source_binary64_exp_softmax_gaussian_poisson_error_bounded':False,
      'complete_original_real_source_integrands_certified':False,
      'continuous_beta_quadrature_error_certified':False,
      'full_continuous_vs_atomized_W_TV_small':False,
      'global_joint_accuracy_established':False,
      'real_source_calibration_or_sensor_authentication_established':False,
      'github_or_lean_used':False,'operational_claim_authorized':False}


def _parent_hash(protocol,case_id,parent):
    """Bind the exact frozen dev42 parent evidence; reject a non-replayed mismatch."""
    p=Path(__file__).resolve().parents[1]/'evidence/b017_build3b_stage'/(case_id+'_build3b_survivor_beta_certificate.json')
    raw=p.read_bytes()
    if json.loads(raw)!=parent:
        raise Refusal('parent evidence does not match rational replay')
    actual=sha256(raw).hexdigest()
    if actual!=PARENT_CERT_SHAS[case_id]:
        raise Refusal('immutable dev42 parent certificate digest changed')
    return actual
