"""E7/E3G-D3: source-specific, *a-posteriori* survivor inverse-Beta enclosures.

A separately formulated rational series evaluator rigorously brackets the incomplete
Beta integral for strictly-positive *rational* shapes. The rational input is the
exact binary value of each source float; no mpmath/scipy/special functions occur
in the certificate's mathematical side. Exact initial-parent inverse-beta intervals
from D1 are propagated through B017's source survivor-shape mapping, including
an outward enclosure of binary64 shape rounding, before comparing the returned
source SciPy quantile to an exact-real ideal Gauss node/parent-coupled quantile.

This is deliberately NOT a full T2 numerical/likelihood/PMBM posterior certificate.
No source code is patched; all findings are SOFT_ONLY and ABSTAIN.
"""
from __future__ import annotations

from fractions import Fraction as F
from functools import lru_cache
from math import isfinite
from scipy.special import betaincinv
from .common import Refusal, digest
from .e7_e3g_d_gaussian_interval import _exp_real_bounds, outward
from .e7_e3g_d_quantile_temporal import (
    _exact_binary, _source_model, ideal_gauss_node_interval,
    exact_inverse_beta_bracket, WEIGHTS,
)
from .e7_e3g_population_quadrature import unit_gauss, beta_quantiles

SCHEMA = 'FFBBP_E7_E3G_D3_SURVIVOR_BETA_SOURCE_SUBCERTIFICATE_V1'


def _positive_fraction(x):
    if isinstance(x,F):
        if x <= 0: raise Refusal('positive rational Beta shape required')
        return x
    v = _exact_binary(x)
    if v <= 0: raise Refusal('positive binary-rational Beta shape required')
    return v


@lru_cache(maxsize=1024)
def _ln_ge_one_le_two(x, n=55):
    """Exact rational log x bracket for 1<=x<=2 via positive atanh series.

    For r=(x-1)/(x+1) in [0,1/3], ln x = 2 sum r^(2k+1)/(2k+1),
    0<=tail<=2*r^(2n+1)/((2n+1)*(1-r^2)).
    """
    if not isinstance(x,F) or x < 1 or x > 2 or type(n) is not int or not 24<=n<=90:
        raise Refusal('invalid rational log range/terms')
    if x==1:return F(0),F(0)
    r=(x-1)/(x+1)
    r2=r*r
    t=r
    total=F(0)
    for k in range(n):
        total+=2*t/(2*k+1)
        t*=r2
    err=2*t/((2*n+1)*(1-r2))
    return outward((total,total+err))


@lru_cache(maxsize=4096)
def _log_rational_bracket(x):
    """Proven enclosure for log x, positive rational 0<x<=1."""
    if not isinstance(x,F) or not F(0)<x<=1:
        raise Refusal('rational log x must have 0<x<=1')
    if x==1:return F(0),F(0)
    # Choose power-of-two scaling with exact integer/Fraction comparisons.
    k=x.numerator.bit_length()-x.denominator.bit_length()
    z=x/F(2**k) if k>=0 else x*(2**(-k))
    if z<1:
        k-=1;z*=2
    elif z>=2:
        k+=1;z/=2
    assert 1<=z<2
    a,b=_ln_ge_one_le_two(z)
    l2,h2=_ln_ge_one_le_two(F(2))
    if k>=0:return outward((a+k*l2,b+k*h2))
    return outward((a+k*h2,b+k*l2))


def _exp_negative_fraction_bracket(t):
    """exp(t) for -240<=t<=0 by rigorous fractional Taylor + range reduction."""
    if not isinstance(t,F) or not -240<=t<=0:
        raise Refusal('exp exponent outside bounded negative domain')
    if not t:return F(1),F(1)
    # Real-valued exponent may exceed the base source interval's 24 budget.
    # Divide by an integer so the primitive enclosure is valid, then power.
    divisions=1+int((-t)//12)
    l,h=_exp_real_bounds(t/divisions)
    return outward((l**divisions,h**divisions))


@lru_cache(maxsize=4096)
def _rational_power_bracket(x, exponent):
    """For source rational x in (0,1], positive rational exponent."""
    if not isinstance(x,F) or not isinstance(exponent,F) or not 0<x<=1 or not 0<exponent<=100:
        raise Refusal('rational power restricted to interior x and positive exponent <=100')
    if x==1:return F(1),F(1)
    if exponent.denominator==1:
        val=x**int(exponent)
        return val,val
    lo,hi=_log_rational_bracket(x)
    el,eh=_exp_negative_fraction_bracket(lo*exponent),_exp_negative_fraction_bracket(hi*exponent)
    return outward((el[0],eh[1]))


def _isource_unnormalized_small_x(x,a,b,terms=90):
    """Exact rational enclosure of B_x(a,b) for x in [0,1/2].

    (1-t)^(b-1) = sum c_k*t^k, where c0=1 and
    c[k+1]=c[k]*(k-(b-1))/(k+1). Termwise integration is legal on [0,1/2].
    For k>=ceil(b-1) the absolute coefficients decrease. Therefore the
    unsigned tail after N is <= |c[N+1]|*x^(a+N+1)/((a+N+1)*(1-x)).
    No probabilistic/scientific assumption enters this analytical identity.
    """
    a=_positive_fraction(a);b=_positive_fraction(b)
    if a<1 or b<1 or a>24 or b>24 or not isinstance(x,F) or not 0<=x<=F(1,2):
        raise Refusal('D3 rational Beta CDF supports shapes 1..24, x in [0,1/2]')
    if type(terms) is not int or not max(32,int(b)+8)<=terms<=110:
        raise Refusal('D3 Beta truncation order insufficient or excessive')
    if not x:return F(0),F(0)
    coef=F(1);p=F(1);series=F(0)
    for k in range(terms+1):
        series+=coef*p/(a+k)
        coef*=F(k+1)-b
        coef/=k+1
        p*=x
    tail=abs(coef)*p/((a+terms+1)*(1-x))
    if series-tail<=0:
        raise Refusal('Beta series enclosure nonpositive at given accuracy')
    xpower=_rational_power_bracket(x,a)
    # Can sharpen interval because x^a positive and series interval positive.
    return outward(((series-tail)*xpower[0],(series+tail)*xpower[1]))


@lru_cache(maxsize=2048)
def _beta_normalizer_bracket(a,b):
    """B(a,b) = B_(1/2)(a,b) + B_(1/2)(b,a), exactly."""
    al,ah=_isource_unnormalized_small_x(F(1,2),a,b)
    bl,bh=_isource_unnormalized_small_x(F(1,2),b,a)
    return outward((al+bl,ah+bh))


@lru_cache(maxsize=12000)
def rational_regularized_beta_bracket(x,a,b):
    """A complete real-integral Beta CDF *interval*, exact-rational arithmetic.

    All x,a,b must be rational. No source scipy/float library calls.
    """
    if not isinstance(x,F) or not 0<=x<=1:
        raise Refusal('CDF x outside rational [0,1]')
    a,b=_positive_fraction(a),_positive_fraction(b)
    if a<1 or b<1 or a>24 or b>24:
        raise Refusal('unsupported noninteger source Beta shape')
    if x==0:return F(0),F(0)
    if x==1:return F(1),F(1)
    denlo,denhi=_beta_normalizer_bracket(a,b)
    if denlo<=0:raise Refusal('incomplete Beta normalization cannot be certified')
    if x<=F(1,2):
        nlo,nhi=_isource_unnormalized_small_x(x,a,b)
        return max(F(0),nlo/denhi),min(F(1),nhi/denlo)
    # Complement identity, keeping total Beta normalization unchanged.
    nlo,nhi=_isource_unnormalized_small_x(1-x,b,a)
    return max(F(0),1-nhi/denlo),min(F(1),1-nlo/denhi)


def _bracket_source_survivor_quantile(q_source, alow, ahigh, blow, bhigh,
                                       u_lower, u_upper, *, tolerance=F(1,10**11)):
    """A-posteriori root enclosure by monotone Beta likelihood-ratio ordering.

    For lower root: Beta(a_low,b_high) has the largest CDF, so a valid xL
    obeys I_xL(a_low,b_high)<=u_lower. For upper root: Beta(a_high,b_low)
    has the smallest CDF, so a valid xU obeys I_xU(a_high,b_low)>=u_upper.
    The actual source float q_source is treated as an exact rational binary value.
    """
    if any(not isinstance(k,F) for k in (alow,ahigh,blow,bhigh,u_lower,u_upper)):
        raise Refusal('all survivor shape/probability endpoints must be rational')
    if not (1<=alow<=ahigh<=24 and 1<=blow<=bhigh<=24 and 0<u_lower<=u_upper<1):
        raise Refusal('unsupported survivor Beta envelope or probability node')
    v=F.from_float(q_source)
    if not 0<v<1 or tolerance<=0:
        raise Refusal('source float survivor quantile outside support')
    radius=tolerance
    for _ in range(20):
        lower=max(F(0),v-radius)
        upper=min(F(1),v+radius)
        # Need upper CDF of stochastically leftmost Beta at lower <= ulo,
        # and lower CDF of rightmost Beta at upper >= uhi.
        below=rational_regularized_beta_bracket(lower,alow,bhigh)[1]
        above=rational_regularized_beta_bracket(upper,ahigh,blow)[0]
        if below<=u_lower and above>=u_upper:
            return lower,upper,radius
        radius*=2
        if radius>=F(1,100):break
    raise Refusal('source survivor Beta inverse certificate cannot bound within accepted error budget')


def survivor_source_quantile_audit(model,profile,order=3,parent_steps=108,
                                   tolerance=F(1,10**11)):
    """Certify the finitely enumerated source first-parent/second-survivor grid.

    At T1 first-epoch each Beta coordinate has q ideal GL parent nodes (source
    T1 float quantile may differ). For every source parent node in each
    coordinate, the exact-real ideal parent lies in the D1 polynomial bracket.
    Propagate that interval through the B017 survivor shape map; enclose the
    original rounded shape computation, then bound actual T2 betaincinv output
    vs the exact-real T2 quantile at the ideal GL node for the ideal parent.

    Not a proof for arbitrary continuous parent W, arbitrary shapes, multiepoch
    filter normalization, source Gaussian/Poisson computation or any sensor.
    """
    _source_model(model,profile)
    if type(order) is not int or order not in WEIGHTS:
        raise Refusal('only orders 1/2/3 supported')
    if type(parent_steps) is not int or not 80<=parent_steps<=128:
        raise Refusal('restricted parent exact polynomial bisection precision')
    if not isinstance(tolerance,F) or not 0<tolerance<=F(1,10**7):
        raise Refusal('rational output tolerance required')
    gn,gw=unit_gauss(order)
    records=[]
    maxerr=F(0)
    shape_max=F(0)
    for coordinate,(af,bf) in enumerate(model.group.beta_initial):
        kf=model.group.persistence[coordinate]
        af,bf,kf=map(_exact_binary,(af,bf,kf))
        for parent_i,parent_u in enumerate(gn):
            # Check the **inherited source transition path**, not merely a
            # locally reimplemented expression for the survivor shape.
            parent_vector=tuple(float(betaincinv(*model.group.beta_initial[j],parent_u))
                                for j in (0,1))
            old_core=(0,1,((0,0,parent_vector),),((0,),))
            old_world=(old_core,((0,0),))
            model.validate_world(old_world)
            inherited_shapes=model.group.influence_shapes(old_core,0)
            inherited_child_rows=beta_quantiles(model,old_world,0,order)
            child_source_nodes=tuple(sorted({row[0][coordinate] for row in inherited_child_rows}))
            if len(child_source_nodes)!=order:
                raise Refusal('inherited q-quantile source child grid was not unique')
            ulo,uhi=ideal_gauss_node_interval(order,parent_i)
            ideal_p_lo,ideal_p_hi=exact_inverse_beta_bracket(float(af),float(bf),ulo,uhi,steps=parent_steps)
            source_parent=float(betaincinv(float(af),float(bf),parent_u))
            if not isfinite(source_parent) or not 0<source_parent<1:
                raise Refusal('source parent Beta float invalid')
            parent_err=max(abs(F.from_float(source_parent)-ideal_p_lo),
                           abs(F.from_float(source_parent)-ideal_p_hi))
            if source_parent!=parent_vector[coordinate]:
                raise Refusal('inherited source parent Beta grid does not match')
            # The exact source shape tuple is used; a separate literal
            # Python-expression check catches future source-semantic drift.
            sa,sb=inherited_shapes[coordinate]
            if (sa!=float(af)+float(kf)*source_parent or
                sb!=float(bf)+float(kf)*(1-source_parent)):
                raise Refusal('B017 source survivor-shape contract drift')
            if not 1<=sa<=24 or not 1<=sb<=24:
                raise Refusal('source survivor rounded shape outside audited domain')
            s_a,s_b=F.from_float(sa),F.from_float(sb)
            a_true_lo=af+kf*ideal_p_lo
            a_true_hi=af+kf*ideal_p_hi
            b_true_lo=bf+kf*(1-ideal_p_hi)
            b_true_hi=bf+kf*(1-ideal_p_lo)
            shape_max=max(shape_max,
                          abs(s_a-a_true_lo),abs(s_a-a_true_hi),
                          abs(s_b-b_true_lo),abs(s_b-b_true_hi))
            a_lo=min(s_a,a_true_lo)
            a_hi=max(s_a,a_true_hi)
            b_lo=min(s_b,b_true_lo)
            b_hi=max(s_b,b_true_hi)
            for child_i,child_u in enumerate(gn):
                cl,ch=ideal_gauss_node_interval(order,child_i)
                source_quantile=float(betaincinv(sa,sb,child_u))
                if source_quantile!=child_source_nodes[child_i]:
                    raise Refusal('inherited source Beta grid disagrees with source audit')
                if not isfinite(source_quantile) or not 0<source_quantile<1:
                    raise Refusal('source second Beta float invalid')
                low,high,radius=_bracket_source_survivor_quantile(
                    source_quantile,a_lo,a_hi,b_lo,b_hi,cl,ch,tolerance=tolerance)
                v=F.from_float(source_quantile)
                err=max(v-low,high-v)
                maxerr=max(maxerr,err)
                records.append({
                    'coordinate':coordinate,'parent_node_index':parent_i,
                    'child_node_index':child_i,
                    'source_parent_quantile':source_parent,
                    'parent_quantile_ideal_lower_exact':str(ideal_p_lo),
                    'parent_quantile_ideal_upper_exact':str(ideal_p_hi),
                    'parent_source_absolute_error_upper_exact':str(parent_err),
                    'source_survivor_alpha_float':sa,'source_survivor_beta_float':sb,
                    'ideal_alpha_lower_exact':str(a_true_lo),
                    'ideal_alpha_upper_exact':str(a_true_hi),
                    'ideal_beta_lower_exact':str(b_true_lo),
                    'ideal_beta_upper_exact':str(b_true_hi),
                    'source_shape_vs_ideal_error_upper_exact':str(shape_max),
                    'source_child_probability_node':child_u,
                    'source_child_quantile_float':source_quantile,
                    'ideal_child_quantile_lower_exact':str(low),
                    'ideal_child_quantile_upper_exact':str(high),
                    'source_child_quantile_absolute_error_upper_exact':str(err),
                    'source_child_quantile_absolute_error_upper_display':float(err),
                    'certified_using_exact_rational_beta_integral':True,
                })
    return {
        'schema':SCHEMA,'claim':'SOFT_ONLY','order':order,
        'source_model_sha256':model.model_digest,
        'profile_sha256':digest(profile.to_dict()),
        'source_library':'scipy.special.betaincinv + numpy Legendre nodes',
        'numeric_subcertificate':'T1 initial Beta float -> exact ideal parent + T2 survivor shape rounding + source T2 float vs ideal conditional quantile',
        'max_source_parent_quantile_error_upper_display':max(float(F(r['parent_source_absolute_error_upper_exact'])) for r in records),
        'max_source_survivor_shape_roundoff_upper_exact':str(shape_max),
        'max_source_survivor_quantile_error_upper_exact':str(maxerr),
        'max_source_survivor_quantile_error_upper_display':float(maxerr),
        'certified_enumerated_survivor_node_count':len(records),
        'supports_arbitrary_continuous_parent_W':False,
        'source_T2_population_spatial_selected_gaussian_binary64_certified':False,
        'complete_T2_q_greater_than_1_two_entity_filter_executed':False,
        'conditional_posterior_denominator_certified':False,
        'source_truth_or_real_sensor_calibration':False,
        'raw_source_gauss_weight_budget':source_legendre_weight_budget(order),
        'inherited_source_shape_and_grid_parity':True,
        'decision':'ABSTAIN_SOFT_ONLY_T2_NUMERICAL_AND_SCIENTIFIC_GAPS',
        'details':records,
    }


def source_legendre_weight_budget(order:int, max_entities:int=2, epochs:int=2):
    """Exact Fraction accounting for q-specific binary64 Gauss weight errors.

    Treats source *returned* binary64 numbers as exact rational coefficients.
    Since each W coordinate receives independently its 1D quadrature weights,
    a maximum of 2*max_entities*epochs coordinate weights occur across T2.
    The original source uses raw weights, which for q3 have total mass > 1.
    We separately bound (a) the unnormalized mass difference and (b) the
    normalized tensor-product weight TV vs ideal Gauss weights. This excludes
    any errors in Python multiplication or other transition/sensor arithmetic.
    """
    if type(order) is not int or order not in WEIGHTS or type(max_entities) is not int or max_entities != 2 or type(epochs) is not int or epochs != 2:
        raise Refusal('D3 only certified for q 1/2/3, <=2 entities and two epochs')
    _,raw=unit_gauss(order)
    unnormalized=tuple(F.from_float(x) for x in raw)
    c=sum(unnormalized,F(0))
    if c<=0:raise Refusal('invalid source quadrature normalization')
    tv1=sum((abs(w/c-v) for w,v in zip(unnormalized,WEIGHTS[order])),F(0))/2
    coordinate_count=2*max_entities*epochs
    max_mass_bias=max(abs(c**n-1) for n in range(coordinate_count+1))
    tensor_tv=min(F(1),coordinate_count*tv1)
    return {
       'order':order,
       'one_coordinate_source_weight_sum_exact':str(c),
       'ideal_one_coordinate_weight_sum_exact':'1',
       'tensor_max_independent_coordinate_draws':coordinate_count,
       'unnormalized_tensor_mass_bias_upper_exact':str(max_mass_bias),
       'unnormalized_tensor_mass_bias_upper_display':float(max_mass_bias),
       'normalized_tensor_weight_TV_upper_exact':str(tensor_tv),
       'normalized_tensor_weight_TV_upper_display':float(tensor_tv),
       'combined_mass_and_weight_only_event_error_upper_exact':str(max_mass_bias+tensor_tv),
       'source_float_weight_multiplication_error_certified':False,
       'whole_source_filter_probabilistic_normalization_certified':False,
       'claim':'SOFT_ONLY',
    }
