"""Phase D2: rigorously bounded first/second-epoch population moments and
moment-weighted two-epoch ideal-real coarsened-law TV upper bound.

This is a theorem for the EXACT-REAL normalized B016/B017 source model with
binary-rational coefficients and ideal Beta/Legendre quadrature. Finite exact
Fraction operations and rigorously bracketed exponentials bound the moment
quantities. The source's IEEE-754 population/Gaussian/Beta computations are NOT
certified here; no executable 2-entity T2 q>1 filter or observed-data posterior
is provided. All actions retain SOFT_ONLY/ABSTAIN.
"""
from __future__ import annotations
from fractions import Fraction as F
from itertools import product, combinations
from math import comb, factorial, isfinite
from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianProfile
from .e7_e3g_d_quantile_temporal import (
    _exact_binary, _source_model, _check_schedule, WEIGHTS, transport_radius_upper,
)
from .e7_e3g_d_gaussian_interval import _exp_real_bounds

SCHEMA = 'FFBBP_E7_E3G_D2_CERTIFIED_SOURCE_POPULATION_MOMENTS_V1'


def _f(x):
    if isinstance(x, F): return x
    return _exact_binary(x)


def _worlds_after_one_epoch(b, n):
    """Enumerate EVERY legal first-epoch discrete structure at N1=n.

    Birth ordinals 0,...,n-1, next_id=n, sites arbitrary, and every partition
    allowed by the 2-entity source model. Supremum over all such states is
    conservative: no integration or assumption about W-dependent sites.
    """
    if type(n) is not int or not 0 <= n <= b.max_live or n > b.max_ever_born:
        raise Refusal('unsupported first-epoch population cardinality')
    if n == 0:
        return ((0,0,(),()),)
    if n == 1:
        partitions=(((0,),),)
    elif n == 2:
        partitions=(((0,),(1,)),((0,1),))
    else:
        raise Refusal('only <=2 interacting B017 entities supported')
    return tuple((0,n,tuple((i,s,0) for i,s in enumerate(sites)),groups)
        for sites in product(range(b.site_count), repeat=n) for groups in partitions)


def _survival_birth_weights(b, old):
    """Exact-rational enclosures of *unnormalized* B016 population weights.

    The common factor exp(-birth_rate) in Poisson(k;rate) cancels under
    the source joint S,k normalization, so it is omitted identically, not
    approximated. All other terms follow B016 population_kernel exactly.
    Exponential enclosures use exact rational Taylor remainder from D1.
    """
    b.validate_world(old)
    live=() if old is None else old[2]
    groups=() if old is None else old[3]
    nxt=0 if old is None else old[1]
    gamma=_f(b.population_coupling)
    lam=_f(b.birth_rate)
    out=[]
    for mask in product((False,True),repeat=len(live)):
        survivor_ids=tuple(i for (i,site,_),keep in zip(live,mask) if keep)
        bmass=F(1)
        for (_,site,_),keep in zip(live,mask):
            p=_f(b.survival_by_site[site]); bmass*=p if keep else (1-p)
        if not bmass: continue
        cap=min(b.max_births_per_epoch,b.max_live-len(survivor_ids),b.max_ever_born-nxt)
        for births in range(cap+1):
            # B016 old_pairs=sum(C(number of survivors in old group,2)).
            old_pairs=sum(comb(sum(i in survivor_ids for i in group),2) for group in groups)
            exponent=gamma*(comb(len(survivor_ids)+births,2)+old_pairs)
            poisson=lam**births/F(factorial(births))
            if poisson==0: continue
            elo,ehi=_exp_real_bounds(exponent)
            scalar=bmass*poisson
            out.append((len(survivor_ids)+births, scalar*elo,scalar*ehi,
                        (survivor_ids,births)))
    if not out or sum((r[1] for r in out),F(0))<=0:
        raise Refusal('invalid zero B016 population normalizer')
    return tuple(out)


def _moment_enclosure(rows):
    denominator_low=sum((low for n,low,high,key in rows),F(0))
    denominator_high=sum((high for n,low,high,key in rows),F(0))
    numerator_low=sum((n*low for n,low,high,key in rows),F(0))
    numerator_high=sum((n*high for n,low,high,key in rows),F(0))
    if denominator_low<=0 or numerator_low<0:
        raise Refusal('invalid B016 exact source-population probability enclosure')
    return numerator_low/denominator_high,numerator_high/denominator_low


def _initial_cardinality_enclosure(rows, k):
    lo=sum((a for n,a,b,key in rows if n==k),F(0))
    hi=sum((b for n,a,b,key in rows if n==k),F(0))
    denomlo=sum((a for n,a,b,key in rows),F(0))
    denomhi=sum((b for n,a,b,key in rows),F(0))
    if denomlo<=0:raise Refusal('invalid initial B016 law')
    return lo/denomhi,hi/denomlo


def certified_first_two_epoch_moments(model, profile):
    """An exact-rational upper on E[N1] and E[N2] for source B017.

    E[N1] uses the initial exact joint truncated Poisson/Gibbs law.
    For each possible N1, the next-step E[N2|G1] is maximized over *all*
    site assignments and canonical group partitions (field irrelevant to
    this population subkernel; W irrelevant given the finite structure).
    The source expectation E[N2] is bounded by summing those maxima against
    rigorously enclosed P(N1=k). This remains valid for any field/W-
    dependent site distribution at t1. No stochastic independence of N1 and
    the next survival or group process is assumed.
    """
    b=_source_model(model,profile)
    if b.max_live!=2 or b.max_ever_born!=2 or b.site_count!=2 or b.max_births_per_epoch<2:
        raise Refusal('Phase D2 is source-specific: 2 live/everborn, two sites, 2 initial births enabled')
    initial=_survival_birth_weights(b,None)
    moment1_lo,moment1_hi=_moment_enclosure(initial)
    conditional=[]
    p1=[]
    moment2_upper=F(0)
    for n in range(3):
        p_lo,p_hi=_initial_cardinality_enclosure(initial,n)
        olds=_worlds_after_one_epoch(b,n)
        upper_cond=F(0); lower_cond=F(10)
        argmax=None
        for old in olds:
            b.validate_world(old)
            lo,hi=_moment_enclosure(_survival_birth_weights(b,old))
            if hi>upper_cond:upper_cond,argmax=hi,old
            if lo<lower_cond:lower_cond=lo
        # Sum of individually valid upper products yields a global bound,
        # with a slight outward width due to independent P_N bounds.
        moment2_upper+=p_hi*upper_cond
        conditional.append({
            'N1':n,'legal_first_epoch_structural_state_count':len(olds),
            'P_N1_lower_exact':str(p_lo),'P_N1_upper_exact':str(p_hi),
            'E_N2_given_N1_lower_floor_exact':str(lower_cond),
            'E_N2_given_N1_upper_exact':str(upper_cond),
            'worst_case_state':repr(argmax),
        })
        p1.append((p_lo,p_hi))
    if moment2_upper>b.max_live:
        moment2_upper=F(b.max_live)
    return {
        'schema':SCHEMA,
        'claim':'SOFT_ONLY',
        'model_sha256':model.model_digest,
        'profile_sha256':digest(profile.to_dict()),
        'precision':'exact rational; outward bracket of exp via proven Taylor remainder and 10^-48 grid',
        'normalization_note':'Poisson exp(-lambda) cancels exactly in normalized joint S,k weights',
        'E_N1_lower_exact':str(moment1_lo),'E_N1_upper_exact':str(moment1_hi),
        'E_N1_display':float(moment1_hi),
        'E_N2_upper_exact':str(moment2_upper),
        'E_N2_display':float(moment2_upper),
        'conditional_cardinality_envelopes':conditional,
        'all_legal_first_epoch_states_considered':True,
        'full_source_binary64_population_evaluation_certified':False,
        'reuses_original_B017_model_without_change':True,
        'physical_or_operational_admission':False,
        'decision':'ABSTAIN_SOFT_ONLY_NUMERICAL_AND_PHYSICAL_SOURCE_NOT_CERTIFIED',
    }


def moment_weighted_two_epoch_TV(model,profile,q,schedules):
    """Conservative T2 prior-predictive TV for discrete G & E/P/M/U.

    Certified E[N1] replaces Nmax in step one. For t2 the expected total
    *new* Beta quantization cost is <=R_q E[N2], and the accumulated
    survivor parent-dependence cost is <=R_q r_j E[N1]. This is valid after
    coupling previous *discrete* states; paths already mismatched are charged
    once to epoch1. Old G equality allows identical B016 population and
    group kernels despite W mismatch; birth/survival conditional on sites.
    Source spatial, extent and coarsened selected count kernels are then
    handled by the same Lipschitz/coupling argument as Phase C/D1.

    NOT a Gaussian density/posterior error or source floating-point bound.
    """
    b=_source_model(model,profile)
    if type(q) is not int or q not in WEIGHTS:
        raise Refusal('ideal Gauss-Legendre orders q=1..3 only')
    if not isinstance(schedules,(list,tuple)) or len(schedules)!=2:
        raise Refusal('two explicit epoch schedules required')
    for schedule in schedules:_check_schedule(profile,schedule)
    moment=certified_first_two_epoch_moments(model,profile)
    n1=F(moment['E_N1_upper_exact'])
    n2=F(moment['E_N2_upper_exact'])
    r=[]
    for j,(a,beta) in enumerate(model.group.beta_initial):
        a,beta,k=_f(a),_f(beta),_f(model.group.persistence[j])
        if a<=0 or beta<=0 or k<0:raise Refusal('invalid Beta survivor shape')
        r.append(k/(a+beta+k))
    coeffs=[]
    for sch in schedules:
        scheduled=sum(s=='SCHEDULED' for s in sch.values())
        total=abs(_f(b.field_motion_gain))+F(scheduled,2)*abs(_f(model.field_return_gain))
        coeffs.append(tuple(max(abs(_f(values[j])) for values in b.field_values)*total for j in (0,1)))
    radius=transport_radius_upper(q)
    one=radius*n1*sum(coeffs[0],F(0))
    two_new=radius*n2*sum(coeffs[1],F(0))
    two_surv=radius*n1*sum((rj*aj for rj,aj in zip(r,coeffs[1])),F(0))
    raw=one+two_new+two_surv
    prev_max=F(1)
    return {
        'schema':'FFBBP_E7_E3G_D2_MOMENT_WEIGHTED_T2_IDEAL_COARSENED_LAW_TV_V1',
        'claim':'SOFT_ONLY',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'q':q,'epochs':2,
        'schedule_digest':digest(schedules),
        'N1_max_prior_moment_exact':str(n1),'N2_max_prior_moment_exact':str(n2),
        'survivor_mean_transport_ratios_exact':[str(x) for x in r],
        'quantile_transport_radius_upper_exact':str(radius),
        'first_epoch_TV_contribution_exact':str(one),
        'second_epoch_fresh_quantization_contribution_exact':str(two_new),
        'second_epoch_survivor_parent_coupling_contribution_exact':str(two_surv),
        'raw_bound_exact':str(raw),
        'two_epoch_TV_upper_exact':str(min(F(1),raw)),
        'two_epoch_TV_upper_display':float(min(F(1),raw)),
        'nonvacuous':raw<1,
        'coarsening':'discrete G both epochs excluding W + E/P/M/U two sensor categories',
        'population_moment_source':'exact source joint S,k Gibbs-Poisson law; conditional over all t1 site/partition states',
        'source_binary64_numerical_error_included':False,
        'actual_q>1_two_entity_T2_inference_executed':False,
        'Gaussian_marks_posterior_or_operational_claim_qualified':False,
        'decision':'ABSTAIN_NO_CONDITIONAL_POSTERIOR_OR_PHYSICAL_SOURCE_QUALIFICATION',
    }


def denominator_guard_posterior_envelope(*, tv_upper, base_event_interval,
                                          base_event_and_claim_interval, observation_type,
                                          evidence_assumption):
    """Conditional *algebraic* posterior enclosure, never source certification.

    Given an externally and rigorously established reference-Q event-mass
    interval and event-and-claim joint-mass interval, plus a genuine full
    joint-law TV <= epsilon, the event numerator and denominator differ by
    at most epsilon. This theorem protects from dividing by vanishing
    evidence. The present release cannot manufacture those ideal-Q masses:
    source q>1 2-entity T2 filtering is not implemented or certified.
    """
    if observation_type!='DISCRETE_G_AND_EP_MU_CATEGORIES_T2' or evidence_assumption!='ASSUMED_NOT_AUDITED_SOURCE_MASS':
        raise Refusal('only declared T2 coarsened-law assumed reference masses; no auto qualification')
    def pair(raw):
        if not isinstance(raw,(tuple,list)) or len(raw)!=2:
            raise Refusal('two exact rational interval endpoints required')
        a,b=raw
        if not isinstance(a,F) or not isinstance(b,F) or not F(0)<=a<=b<=1:
            raise Refusal('exact Fraction endpoints between 0 and 1 required')
        return a,b
    if not isinstance(tv_upper,F) or not 0<=tv_upper<=1:
        raise Refusal('exact TV input in [0,1] required')
    bl,bh=pair(base_event_interval)
    cl,ch=pair(base_event_and_claim_interval)
    if ch>bh or cl>bh or cl>ch or bl>bh or ch<0:
        raise Refusal('inconsistent event and joint reference mass intervals')
    den_lo=max(F(0),bl-tv_upper)
    den_hi=min(F(1),bh+tv_upper)
    num_lo=max(F(0),cl-tv_upper)
    num_hi=min(F(1),ch+tv_upper)
    if den_lo<=0:
        return {'schema':'FFBBP_E7_E3G_D2_POSTERIOR_DENOMINATOR_GUARD_V1',
                'status':'REFUSED_UNCONTROLLED_POSTERIOR_DENOMINATOR',
                'claim':'SOFT_ONLY',
                'evidence_assumption':'NOT_VERIFIED_IN_THIS_RELEASE',
                'decision':'ABSTAIN'}
    l=num_lo/den_hi
    u=min(F(1),num_hi/den_lo)
    return {'schema':'FFBBP_E7_E3G_D2_POSTERIOR_DENOMINATOR_GUARD_V1',
            'status':'ALGEBRAIC_ONLY_ASSUMED_REFERENCE_Q_MASSES',
            'posterior_lower_exact':str(l),'posterior_upper_exact':str(u),
            'posterior_lower_display':float(l),'posterior_upper_display':float(u),
            'conditional_on_valid_external_exact_Q_masses':True,
            'source_Q_masses_verified':False,
            'claim':'SOFT_ONLY','decision':'ABSTAIN'}
