"""FFBBP E7/E3G-D4: separate bounded T2 interacting-G q2 *numeric* reference.

Source B017 normalized birth/survival/group/field/site/Beta/extents and original
E7/E3G selected Gaussian Janossy are used without changes. This implementation
streams all finite quadrature paths (no pruning) and intentionally bypasses no
historical public API: it is a separately named research-only module. Floating
source rates, transitions and sums are not bounded by this enumerator.

A distinct exact-rational continuum-wide likelihood-density LOWER bound, under
source normalization assumptions, protects positivity of a two-epoch Gaussian
observation denominator, including scheduled missing and scalar marks. It is
not a bound on actual Python float calculations and is not a posterior-error
certificate. SOFT_ONLY, ABSTAIN.
"""
from __future__ import annotations
from fractions import Fraction as F
from math import fsum, isfinite
from collections import defaultdict
from pathlib import Path

from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import (
    SelectedGaussianProfile, SelectedGaussianEpoch,
    selected_epoch_likelihood, _validated,
)
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d_quantile_temporal import _source_model, _exact_binary
from .e7_e3g_d_gaussian_interval import (
    _exp_real_bounds, gaussian_density, val, mul, add, _rat,
    _single_sensor_interval,
)

SCHEMA='FFBBP_E7_E3G_D4_TWO_EPOCH_STREAMED_Q1_Q2_RESEARCH_V1'


def _admit(model,profile,epochs,q):
    b=_source_model(model,profile)
    if b.max_live!=2 or b.max_ever_born!=2 or b.max_births_per_epoch!=2:
        raise Refusal('source-frozen two-birth-ordinal interacting G research profile only')
    if type(q) is not int:
        raise Refusal('integer quadrature order required')
    if q==3:
        raise BudgetExceeded('D4 full two-entity two-epoch q3 exceeds declared research oracle cap')
    if q not in (1,2):
        raise Refusal('D4 research only supports q1 and q2')
    if not isinstance(epochs,(tuple,list)) or len(epochs)!=2 or any(
        not isinstance(e,SelectedGaussianEpoch) or e.epoch.epoch!=t
        for t,e in enumerate(epochs)):
        raise Refusal('exactly two contiguous declared physical epochs required')
    prev=None;ids=frozenset();origins=frozenset()
    for ep in epochs:
        ids,origins=_validated(model,ep,profile,prev,ids,origins)
        prev=ep.epoch


def stream_joint_T2(model,epochs,profile,q=2,*,max_first_worlds=2000,
                    max_total_arcs=1500000):
    """Sum ALL q-grid G histories, return only aggregate finite-grid posterior.

    All first states are retained; at t2 every transition in each source row is
    consumed. Resource refusal is explicit; incomplete partial sums not returned.
    Historic Phase-B q>1 interacting filter remains unchanged and refuses.
    """
    _admit(model,profile,epochs,q)
    if (type(max_first_worlds) is not int or type(max_total_arcs) is not int or
            not 1<=max_first_worlds<=2000 or not 1<=max_total_arcs<=2000000):
        raise Refusal('finite work cap required and limited')
    first=transition_row(model,None,q)
    if len(first)>max_first_worlds:
        raise BudgetExceeded('D4 first-epoch full quadrature exceeds declared world cap')
    # No incomplete posterior is materialized. The estimated worst-case arcs
    # is checked dynamically, and each complete source row is retained locally.
    first_unnormalized=[]
    for w,p in first:
        y=selected_epoch_likelihood(model,w,epochs[0],profile,'A')
        if y<0 or not isfinite(y):raise NumericInconclusive('invalid T1 source likelihood')
        first_unnormalized.append((w,p*y))
    t1_evidence=fsum(v for w,v in first_unnormalized)
    if not isfinite(t1_evidence) or t1_evidence<=0:
        raise NumericInconclusive('invalid first event evidence')
    sums=[]
    arcs=0
    largest_row=0
    row_mass_max_error=0.0
    t2_a=[];alive=[];two=[];grouped=[];field1=[];w0=[];w1=[]
    for old,p0 in first_unnormalized:
        row=transition_row(model,old,q)
        largest_row=max(largest_row,len(row))
        arcs+=len(row)
        if arcs>max_total_arcs:
            raise BudgetExceeded('D4 exhausted complete transition arc cap; no pruning accepted')
        row_mass_max_error=max(row_mass_max_error,abs(fsum(v for w,v in row)-1.0))
        ev=[];a=[];b=[];g=[];f=[];x=[];y=[]
        for new,tr in row:
            if tr<0 or not isfinite(tr):raise NumericInconclusive('invalid G transition')
            obs=selected_epoch_likelihood(model,new,epochs[1],profile,'A')
            if obs<0 or not isfinite(obs):raise NumericInconclusive('invalid T2 source likelihood')
            z=tr*obs
            ev.append(z)
            count=len(new[0][2])
            a.append(z if count else 0.0)
            b.append(z if count==2 else 0.0)
            g.append(z if any(len(c)==2 for c in new[0][3]) else 0.0)
            f.append(z if new[0][0]==1 else 0.0)
            x.append(z*new[0][2][0][2][0] if count else 0.0)
            y.append(z*new[0][2][0][2][1] if count else 0.0)
        t2_a.append(p0*fsum(ev))
        alive.append(p0*fsum(a));two.append(p0*fsum(b));grouped.append(p0*fsum(g))
        field1.append(p0*fsum(f));w0.append(p0*fsum(x));w1.append(p0*fsum(y))
    density=fsum(t2_a)
    if density<=0 or not isfinite(density):raise NumericInconclusive('zero/nonfinite T2 evidence')
    alive_n=fsum(alive)
    out={
        'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_NUMERIC_ONLY_NOT_CERTIFIED',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([x.to_dict() for x in epochs]),
        'q':q,'epochs':2,'first_world_count':len(first),
        'full_transition_arcs':arcs,'largest_T2_row':largest_row,
        'no_path_pruning_or_partial_result':True,
        'max_source_numeric_transition_row_mass_discrepancy':row_mass_max_error,
        'first_event_density_binary64':t1_evidence,'joint_T2_event_density_binary64':density,
        'posterior_live_binary64':alive_n/density,
        'posterior_two_binary64':fsum(two)/density,
        'posterior_grouped_binary64':fsum(grouped)/density,
        'posterior_field1_binary64':fsum(field1)/density,
        'posterior_W_first_live_means_binary64':[
            fsum(w0)/alive_n,fsum(w1)/alive_n] if alive_n>0 else None,
        'B017_source_model_normalization_and_mathematical_likelihood_assumed':True,
        'source_float_error_enclosure':False,'continuous_W_quadrature_error_conditional_posterior':False,
        'general_G_or_operational_mechanism_detection':False,
    }
    return out


def from_scenario(scenario,*,max_first_worlds=2000,max_total_arcs=1500000):
    if not isinstance(scenario,dict) or set(scenario)!={
            'schema','research_claim','model','profile','epochs','quadrature_order'} or \
            scenario['schema']!='FFBBP_E7_E3G_B_INPUT_V1' or \
            scenario['research_claim']!='SOFT_ONLY':
        raise Refusal('exact historical B observation-only schema, no oracle fields')
    model=GaussianGroupBridgeModel.from_dict(scenario['model'])
    profile=SelectedGaussianProfile.from_dict(scenario['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(e) for e in scenario['epochs'])
    return stream_joint_T2(model,epochs,profile,scenario['quadrature_order'],
       max_first_worlds=max_first_worlds,max_total_arcs=max_total_arcs)


def exact_real_evidence_density_floor(model,epochs,profile):
    """Strict positive exact-rational lower for two-epoch MARKED Janossy density.

    For arbitrary source G states and W, bound each total target/clutter rate
    from ABOVE using frozen site/extent catalogue and |field response|. For
    observed marks use the always-present independent clutter contribution
    from BELOW, with rationally enclosed Gaussian tails and the *minimum*
    shared source-sign likelihood. For zero counts use report-empty*Poisson
    void. For scheduled missing use the convex-combination minimum of
    1-r_empty and 1-r_nonempty. For unscheduled use 1.

    Source normalized G/Beta law and ideal exact weights imply the weighted
    average of products cannot fall below this constant. All returned
    comparisons/exp/normalizers use rational outward intervals, not source
    binary64. It proves positivity under exactly the stated conditional model,
    not correctness/rounding of the implementation, or positive support of
    a real-world sensor record.
    """
    _admit(model,profile,epochs,1)
    b=model.group.base
    field_response_max=max(sum(abs(_rat(x)) for x in f) for f in b.field_values)
    intensity_multiplier=_exp_real_bounds(abs(_rat(model.field_return_gain))*field_response_max)[1]
    combined=F(1)
    factors=[]
    for ep in epochs:
        for op in sorted(ep.epoch.opportunities,key=lambda e:e.sensor_id):
            status=ep.status(op.sensor_id)
            pr=profile.sensors[op.sensor_id]
            c=model.observation.sensors[op.sensor_id]
            rho=_rat(pr.relative_count_gain)
            r0=_rat(pr.report_empty); rp=_rat(pr.report_nonempty)
            if status=='UNAVAILABLE':
                lo=F(1); reason='not scheduled, source factor exactly one'
            elif status=='SCHEDULED_MISSING':
                lo=min(1-r0,1-rp)
                reason='source scheduled-M: lower convex report-loss probability'
            elif status=='ACTIVE':
                max_rate=max((_rat(x) for x in c['rates']),default=F(0))
                intensity_upper=(1+rho)*(_rat(c['clutter_rate'])+
                    F(b.max_live)*max_rate*intensity_multiplier)
                if intensity_upper>24:
                    raise Refusal('rational Gaussian/Poisson exp-interval scope exceeded')
                void_lower=_exp_real_bounds(-intensity_upper)[0]
                n=len(op.marks)
                report=r0 if n==0 else rp
                lo=report*void_lower
                if n:
                    clutter_min=_rat(c['clutter_rate'])*(1-rho)
                    if clutter_min<=0:
                        raise Refusal('strict denominator floor with observed marks requires clutter support')
                    for mark in op.marks:
                        if len(mark)!=1:raise Refusal('scalar Gaussian marks only')
                        means=(_rat(c['clutter_mean'][0])+sign*_rat(pr.mark_bias[0]) for sign in (-1,0,1))
                        gh=min(gaussian_density(mark[0],mu,c['clutter_covariance'][0][0])[0] for mu in means)
                        lo*=clutter_min*gh
                reason='source active Janossy: Poisson-void bound and clutter-only positive mark intensity'
            else:raise Refusal('unsupported observation status')
            if lo<=0:raise Refusal('no strict positive source evidence lower bound')
            combined*=lo
            factors.append({'epoch':ep.epoch.epoch,'sensor':op.sensor_id,
                'status':status,'mark_count':len(op.marks),
                'strict_lower_exact':str(lo),'strict_lower_display':float(lo),
                'reason':reason})
    if combined<=0:raise Refusal('strictly positive integrated Janossy denominator required')
    return {'schema':'FFBBP_E7_E3G_D4_EXACT_REAL_SOURCE_T2_EVIDENCE_DENSITY_FLOOR_V1',
        'claim':'SOFT_ONLY','decision':'ABSTAIN_NO_SOURCE_FLOAT_OR_CONDITIONAL_POSTERIOR_CERTIFICATE',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([x.to_dict() for x in epochs]),
        'lower_exact':str(combined),'lower_display':float(combined),
        'strict_positive':True,'rational_source_exponential_and_clutter_gaussian_bound':True,
        'applies_to_ideal_exact_real_continuous_W_G_and_ideal_normalized_q1_q2_q3':True,
        'only_source_law_with_normalized_population_and_G_kernel':True,
        'includes_binary64_source_path_likelihood_error':False,
        'provides_full_conditional_posterior_error':False,
        'sensor_physical_calibration_authenticated':False,
        'source_factors':factors}


def fixed_world_any_epoch_binary64_subcertificate(model,epoch,profile,world):
    """D1 exact-real interval evaluated at a declared later physical epoch.

    Same source conditional likelihood, index 0 or 1, no Markov path weight,
    with W treated as exactly the explicit binary rational in the input.
    It does NOT bound actual beta-node parent/survivor uncertainty.
    """
    _source_model(model,profile)
    if not isinstance(epoch,SelectedGaussianEpoch) or epoch.epoch.epoch not in (0,1):
        raise Refusal('one or two real physical epochs only')
    model.validate_world(world)
    from .gaussian_multisensor_reference import GaussianPhysicalEpoch
    if epoch.epoch.epoch==0: prev=None
    else: prev=GaussianPhysicalEpoch(epoch.epoch.epoch-1,epoch.epoch.time_start-1.0,
                                      epoch.epoch.time_start,())
    _validated(model,epoch,profile,prev)
    ops={a.sensor_id:a for a in epoch.epoch.opportunities}
    if len(ops)!=2 or sum(len(op.marks) for op in ops.values())>3:
        raise Refusal('restricted fixed-world source Janossy interval mark scope')
    r=_rat(profile.shared_state_probability)
    total=val(F(0))
    for sign,p in ((0,F(1)-r),(-1,r/2),(1,r/2)):
        if not p:continue
        v=val(p)
        for src,prm in profile.sensors.items():
            v=mul(v,_single_sensor_interval(model,world,ops[src],epoch,prm,sign))
        total=add(total,v)
    if total[0]<0 or total[1]<total[0]:raise Refusal('invalid real source Janossy enclosure')
    source=selected_epoch_likelihood(model,world,epoch,profile,'A')
    exact=F.from_float(source)
    error=max(abs(exact-total[0]),abs(exact-total[1]))
    return {'schema':'FFBBP_E7_E3G_D4_T2_FIXED_WORLD_JANOSSY_BINARY64_SUBCERTIFICATE_V1',
       'claim':'SOFT_ONLY','epoch':epoch.epoch.epoch,
       'world_sha256':digest(repr(world)),
       'source_binary64_float':source,
       'source_absolute_error_upper_exact':str(error),
       'source_absolute_error_upper_display':float(error),
       'true_fixed_binary_W_density_lower_exact':str(total[0]),
       'true_fixed_binary_W_density_upper_exact':str(total[1]),
       'source_output_inside_true_enclosure':total[0]<=exact<=total[1],
       'W_node_vs_ideal_real_error_included':False,
       'population_site_and_Beta_transition_error_included':False,
       'integrated_posterior_certified':False,'decision':'ABSTAIN_FIXED_WORLD_NUMERIC_ONLY'}


def empty_population_path_evidence_floor(model,epochs,profile):
    """Exact-real T2 density lower from the B016 path with ZERO births twice.

    This is stronger than a global sup-rate bound whenever the all-empty path
    has appreciable probability. It does not truncate or CONDITION the
    likelihood: all other physical histories contribute nonnegative mass.
    Source birth law for no survivors has normalized weights proportional to
    {1, lambda, lambda²*exp(gamma)/2} with the common Poisson exponential
    cancelling. Field rows and empty group/site/extent kernels sum to one.
    The all-empty source Janossy depends only on clutter, selected reporting,
    and one shared nuisance variable PER epoch. Independent rigorous Fraction
    enclosures multiply a complete joint-history lower bound.
    """
    _admit(model,profile,epochs,1)
    from .e7_e3g_d2_population_moments import (
        _survival_birth_weights, _initial_cardinality_enclosure,
        _worlds_after_one_epoch,
    )
    from .gaussian_multisensor_reference import GaussianPhysicalEpoch
    b=model.group.base
    prior_rows=_survival_birth_weights(b,None)
    p0low,p0hi=_initial_cardinality_enclosure(prior_rows,0)
    old_empty=_worlds_after_one_epoch(b,0)[0]
    next_rows=_survival_birth_weights(b,old_empty)
    pnextlow,pnexthi=_initial_cardinality_enclosure(next_rows,0)
    if not (0<p0low<=p0hi<=1 and 0<pnextlow<=pnexthi<=1):
        raise Refusal('zero-birth population path not lower-boundable')
    empty_world=((0,0,(),()),())
    model.validate_world(empty_world)
    epoch_lowers=[]
    for ep in epochs:
        # Fixed-empty-path source Janossy has no W. Lower bounds are a
        # rational enclosure of the exact-real clutter-only likelihood.
        one=fixed_world_any_epoch_binary64_subcertificate(model,ep,profile,empty_world)
        z=F(one['true_fixed_binary_W_density_lower_exact'])
        if z<=0:raise Refusal('no certified positive all-empty path Janossy likelihood')
        epoch_lowers.append(z)
    lo=p0low*pnextlow*epoch_lowers[0]*epoch_lowers[1]
    if lo<=0:raise Refusal('nonpositive all-empty history path lower')
    return {'schema':'FFBBP_E7_E3G_D4_EXACT_RATIONAL_EMPTY_PATH_T2_JANOSSY_LOWER_V1',
        'claim':'SOFT_ONLY','decision':'ABSTAIN_INCOMPLETE_FULL_NUMERIC_ERROR_BUDGET',
        'source_model_sha256':model.model_digest,
        'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([e.to_dict() for e in epochs]),
        'initial_no_birth_probability_lower_exact':str(p0low),
        'next_no_birth_probability_given_empty_lower_exact':str(pnextlow),
        'two_epoch_clutter_only_janossy_lower_exact':list(map(str,epoch_lowers)),
        'joint_evidence_density_lower_exact':str(lo),
        'joint_evidence_density_lower_display':float(lo),
        'exact_source_B016_population_and_e3g_selected_clutter_law':True,
        'applies_to_ideal_continuous_W_and_ideal_normalized_q1_q2_q3':True,
        'source_float_population_and_transition_error_certified':False,
        'posterior_numerator_or_full_ratio_certified':False,
        'external_sensor_calibration':False}
