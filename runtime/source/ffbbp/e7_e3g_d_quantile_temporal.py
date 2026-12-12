"""FFBBP E7/E3G-D research: exact first-epoch inverse-Beta subcertificates
and a source-law two-epoch *prior-predictive* coarsened-count/discrete-G TV bound.

CRITICAL EXCLUSIONS: not a certificate for source Gaussian/Poisson binary64
arithmetic or complete source posterior, not actual executable q>1 two-entity
T2 enumeration, and not an empirical field-detection or calibration result.

The quantile routine certifies *observed* source SciPy outputs for half-integer
alpha and integer beta, using an exactly evaluated finite CDF polynomial and
rational brackets for ideal Gauss-Legendre abscissae. Unsupported shapes refuse.

The T2 lemma uses monotone beta-quantile coupling across parent states. It
bounds the JOINT mathematical prior law of two discrete G epochs (excluding
continuous W values) and scheduled coarsened-count observation categories.
Its bound is independent of any floating-point filter run or observation.
"""
from __future__ import annotations

from fractions import Fraction as F
from math import comb, isqrt, isfinite
from scipy.special import betaincinv
from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_population_quadrature import unit_gauss
from .e7_e3g_selected_gaussian import SelectedGaussianProfile

SCHEMA = 'FFBBP_E7_E3G_D_SCOPED_QUANTILE_AND_T2_IDEAL_LAW_V1'
WEIGHTS = {
    1: (F(1),),
    2: (F(1, 2), F(1, 2)),
    3: (F(5, 18), F(4, 9), F(5, 18)),
}


def _exact_binary(x):
    if type(x) not in (float, int) or not isfinite(float(x)):
        raise Refusal('finite source floating coefficient required')
    return F.from_float(float(x))


def _sqrt_bounds(rational: F, digits: int = 48):
    """Proved square-root bracket using integer arithmetic, not float sqrt."""
    if rational <= 0 or type(digits) is not int or not 16 <= digits <= 100:
        raise Refusal('positive rational sqrt and bounded precision required')
    s = 10 ** digits
    k = isqrt((rational.numerator * s * s) // rational.denominator)
    lo, hi = F(k, s), F(k + 1, s)
    assert lo * lo <= rational <= hi * hi
    return lo, hi


def ideal_gauss_node_interval(q, i):
    """Outward rational bracket of ideal LEGENDRE probability-scale node."""
    if type(q) is not int or q not in WEIGHTS or type(i) is not int or not 0 <= i < q:
        raise Refusal('q=1..3 and existing node only')
    if q == 1:
        return F(1, 2), F(1, 2)
    rad_lo, rad_hi = _sqrt_bounds(F(1, 3) if q == 2 else F(3, 5))
    if q == 3 and i == 1:
        return F(1, 2), F(1, 2)
    if i == 0:
        return (1 - rad_hi) / 2, (1 - rad_lo) / 2
    return (1 + rad_lo) / 2, (1 + rad_hi) / 2


def transport_radius_upper(q):
    """Optimal generic bound from exact Gaussian-Legendre *cell geometry*.

    E |Q(U) - Q(u_cell)| <= R_q (Q(1)-Q(0)), with
    R_q=max_{cells} max(u_i-a_i,b_i-u_i). This uses monotone Q,
    Tonelli/Stieltjes integration, not a Beta shape or a numeric derivative.
    R1=1/2, R2=sqrt(3)/6, R3=2/9. R2 is outward-rounded rationally.
    """
    if type(q) is not int or q not in WEIGHTS:
        raise Refusal('q must be 1,2,3')
    if q == 1: return F(1, 2)
    if q == 3: return F(2, 9)
    return _sqrt_bounds(F(3))[1] / 6


def _half_integer_beta_cdf_polynomial(alpha, beta):
    """Return exact normalized polynomial in y=sqrt(x), Beta(m/2,n).

    I_(y^2)(m/2,n) = P(y)/P(1),
    P(y)=sum_{k=0}^{n-1} (-1)^k binom(n-1,k) 2*y^(m+2k)/(m+2k).
    The derivative is 2*y^(m-1)*(1-y^2)^(n-1)/P(1)>0 on (0,1).
    """
    a, b = _exact_binary(alpha), _exact_binary(beta)
    m, n = 2*a, b
    if m.denominator != 1 or n.denominator != 1:
        raise Refusal('exact inverse-Beta CDF certificate requires half-integer alpha and integer beta')
    m, n = int(m), int(n)
    if not 1 <= m <= 60 or not 1 <= n <= 12:
        raise Refusal('half-integer polynomial shape outside audited cap')
    terms = tuple((F(2 * (-1)**k * comb(n-1, k), m+2*k), m+2*k)
                  for k in range(n))
    norm = sum((c for c, _ in terms), F(0))
    if norm <= 0:
        raise Refusal('nonpositive beta normalization')
    return terms, norm


def _cdf_at_y(y, poly):
    terms, norm = poly
    return sum((c*y**degree for c, degree in terms), F(0)) / norm


def exact_inverse_beta_bracket(alpha, beta, u_lo, u_hi, steps=108):
    """Rationally bracket Q(u) for every u in exact rational [lo,hi].

    Uses only exact fraction comparisons against the Beta CDF polynomial,
    and monotonicity. The returned bracket encloses x=Q(u)=y^2. The
    actual SciPy implementation is NOT called by this verifier.
    """
    if (not isinstance(u_lo,F) or not isinstance(u_hi,F) or
        not 0 < u_lo <= u_hi < 1 or type(steps) is not int or not 32 <= steps <= 160):
        raise Refusal('interior rational probability bracket and bisection limit required')
    poly = _half_integer_beta_cdf_polynomial(alpha,beta)
    lo, hi = F(0), F(1)
    for _ in range(steps):
        mid = (lo+hi)/2
        if _cdf_at_y(mid,poly) <= u_lo: lo=mid
        else: hi=mid
    root_y_lo=lo
    lo, hi = F(0), F(1)
    for _ in range(steps):
        mid=(lo+hi)/2
        if _cdf_at_y(mid,poly) < u_hi: lo=mid
        else: hi=mid
    root_y_hi=hi
    assert _cdf_at_y(root_y_lo,poly) <= u_lo
    assert _cdf_at_y(root_y_hi,poly) >= u_hi
    return root_y_lo**2, root_y_hi**2


def _source_model(model, profile):
    if not isinstance(model,GaussianGroupBridgeModel) or not isinstance(profile,SelectedGaussianProfile):
        raise Refusal('source B017 E3/G and selected profile required')
    b=model.group.base
    if ((b.max_live,b.max_ever_born) not in ((1,1),(2,2)) or b.site_count != 2 or
        len(b.field_values) != 2 or any(len(v)!=2 for v in b.field_values) or
        model.observation.E!=2 or model.observation.M!=1 or
        len(model.observation.sensors)!=2 or set(profile.sensors)!=set(model.observation.sensors)):
        raise Refusal('restricted source two-field, two-sensor, at most two entities only')
    return b


def first_epoch_source_quantile_audit(model, profile, q, steps=108):
    """A posteriori, exact-rational containment of T1 source float quantiles.

    Quantiles for birth alpha/beta only. Return fractions are EXACT bounds
    on the absolute error vs the ideal Gauss node and exact Beta inverse;
    no claim concerning source field/Gibbs/Poisson/Gaussian calculations.
    """
    _source_model(model,profile)
    if type(q) is not int or q not in WEIGHTS:
        raise Refusal('q=1,2,3 only')
    u_source, weights_source = unit_gauss(q)
    entries=[]
    all_err=[]
    for j,(a,b) in enumerate(model.group.beta_initial):
        _half_integer_beta_cdf_polynomial(a,b)
        for i,(uf,wf) in enumerate(zip(u_source, weights_source)):
            ulo,uhi=ideal_gauss_node_interval(q,i)
            low,high=exact_inverse_beta_bracket(a,b,ulo,uhi,steps)
            src = float(betaincinv(a,b,uf))
            if not isfinite(src) or not 0<src<1:
                raise Refusal('source betaincinv did not return finite interior Beta quantile')
            source_exact=F.from_float(src)
            absolute_max=max(abs(source_exact-low),abs(source_exact-high))
            all_err.append(absolute_max)
            error_node=max(abs(F.from_float(uf)-ulo),abs(F.from_float(uf)-uhi))
            entries.append({
                'coordinate': j, 'node_index':i, 'a_binary_exact':str(_exact_binary(a)),
                'b_binary_exact':str(_exact_binary(b)),
                'source_u_float':uf, 'source_weight_float':wf,
                'ideal_weight_exact':str(WEIGHTS[q][i]),
                'source_weight_error_exact':str(abs(F.from_float(wf)-WEIGHTS[q][i])),
                'ideal_u_lower_exact':str(ulo),'ideal_u_upper_exact':str(uhi),
                'source_probability_node_error_upper_exact':str(error_node),
                'ideal_beta_quantile_lower_exact':str(low),
                'ideal_beta_quantile_upper_exact':str(high),
                'source_scipy_quantile_float':src,
                'source_quantile_absolute_error_upper_exact':str(absolute_max),
                'source_quantile_absolute_error_upper_display':float(absolute_max),
            })
    return {
        'schema':'FFBBP_E7_E3G_D_T1_RESTRICTED_SOURCE_QUANTILE_NUMERIC_SUBCERTIFICATE_V1',
        'claim':'SOFT_ONLY', 'order':q,'epoch':0,
        'source_model_sha256': model.model_digest,
        'profile_sha256':digest(profile.to_dict()),
        'source_library':'scipy.special.betaincinv + numpy.polynomial.legendre.leggauss',
        'allowed_shapes':'alpha=m/2, beta=n positive integers, source T1 birth only',
        'node_count':len(entries),
        'max_source_quantile_absolute_error_upper_exact':str(max(all_err)),
        'max_source_quantile_absolute_error_upper_display':float(max(all_err)),
        'all_source_weight_errors_exact':[
            str(abs(F.from_float(w)-ideal)) for w,ideal in zip(weights_source,WEIGHTS[q])],
        'details':entries,
        'actual_binary64_inverse_beta_at_these_T1_inputs_a_posteriori_bounded':True,
        'generic_survivor_shapes_or_entire_source_numeric_likelihood_certified':False,
        'decision':'ABSTAIN_UNCERTIFIED_FULL_SOURCE_NUMERIC_AND_T2_POSTERIOR',
    }


def _check_schedule(profile, schedule):
    if (not isinstance(schedule,dict) or set(schedule)!=set(profile.sensors) or
        any(type(k)!=str or type(v)!=str or v not in ('SCHEDULED','UNAVAILABLE')
            for k,v in schedule.items())):
        raise Refusal('complete source schedule SCHEDULED/UNAVAILABLE required')


def ideal_two_epoch_coarsened_TV_bound(model,profile,q,schedules):
    """A priori TV bound for joint (G1,G2, coarsened source statuses at T1,T2).

    Continuous W itself excluded. The T2 Beta Markov kernel depends on W1.
    By its increasing likelihood ratio in x, Q_(a+k*w,b+k*(1-w))(u)
    is monotonically increasing in w. With common U, E|Q_w(U)-Q_v(U)|
    equals the difference of their means k/(a+b+k)*|w-v|.
    Subsequently quantizing U by the q Legendre weight cells adds <=R_q.
    Therefore E|W2-W2(q)| <=R_q*(1+k/(a+b+k)) for survivors,
    or <=R_q for new births. This is a correct two-step coupling.

    On equal parent discrete states, source population, field, partition and
    extent kernels are matched identically; the spatial Gibbs kernel changes
    by <= sum_(entity,j) |motion_gain|*Fmax_j*|DeltaW_ij| in TV.
    For scheduled coarsened counts, Poisson void and reporting probabilities
    change by <=sum_(entity,j) (S*|return_gain|/2)*Fmax_j*|DeltaW_ij|.
    Mismatched G1 histories are charged wholly to their first-epoch coupling.
    Union bound across two epochs yields the reported source-ideal TV cap.

    This is NOT a probability of field existence or a conditional posterior
    bound; conditioning on a rare observation needs a separate denominator.
    """
    base=_source_model(model,profile)
    if type(q) is not int or q not in WEIGHTS:
        raise Refusal('q=1,2,3 only')
    if (not isinstance(schedules,(tuple,list)) or len(schedules)!=2):
        raise Refusal('two explicit physical-epoch source schedules required')
    for schedule in schedules: _check_schedule(profile,schedule)
    radius=transport_radius_upper(q)
    maxfield=[max(abs(_exact_binary(row[j])) for row in base.field_values) for j in (0,1)]
    shape_ratios=[]
    for j,(a,b) in enumerate(model.group.beta_initial):
        a,b,k=_exact_binary(a),_exact_binary(b),_exact_binary(model.group.persistence[j])
        if not a>0 or not b>0 or not k>=0:
            raise Refusal('positive Beta initial shapes and nonnegative persistence required')
        shape_ratios.append(k/(a+b+k))
    out=[]
    for t,sch in enumerate(schedules):
        S=sum(v=='SCHEDULED' for v in sch.values())
        common=abs(_exact_binary(base.field_motion_gain)) +F(S,2)*abs(_exact_binary(model.field_return_gain))
        per=[f*common for f in maxfield]
        factor=[F(1),F(1)] if t==0 else [1+r for r in shape_ratios]
        bound=radius*base.max_live*sum((p*fac for p,fac in zip(per,factor)),F(0))
        out.append(bound)
    total=out[0]+out[1]
    return {
        'schema':'FFBBP_E7_E3G_D_T2_IDEAL_COARSENED_COUNT_DISCRETE_G_TV_V1',
        'claim':'SOFT_ONLY','epochs':2,'order':q,
        'source_model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'target':'JOINT (G0,G1 excluding continuous W, two-epoch E/P/M/U count-category outcomes)',
        'legendre_transport_radius_upper_fraction':str(radius),
        'legendre_transport_radius_upper_display':float(radius),
        'survivor_mean_transport_ratios_exact':[str(x) for x in shape_ratios],
        'one_epoch_contribution_fraction':str(out[0]),
        'second_epoch_survivor_and_fresh_quantile_contribution_fraction':str(out[1]),
        'raw_upper_fraction':str(total),
        'joint_T2_total_variation_upper_exact':str(min(F(1),total)),
        'joint_T2_total_variation_upper_display':float(min(F(1),total)),
        'is_nonvacuous':total<1,
        'excludes_continuous_W_distribution':True,
        'source_binary64_floating_and_full_mark_Janossy_error_certified':False,
        'T2_q_higher_order_two_entity_filter_executable':False,
        'T2_posterior_denominator_and_operational_group_detection_qualified':False,
        'decision':'ABSTAIN_SOFT_ONLY_IDEAL_COARSENED_LAW_NO_POSTERIOR_CERTIFICATE'
    }
