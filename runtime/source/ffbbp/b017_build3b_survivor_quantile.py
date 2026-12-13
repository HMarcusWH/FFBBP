"""FFBBP dev42 / Build3B: exact-rational two-epoch B017 Beta quantile audit.

FROZEN ORIGINAL-MODEL C06/C08 FINITE-q2 ONLY.

A strictly rational a-posteriori enclosure of all 16 second-epoch survivor
coordinate values over the four possible source q2 initial weight vectors.
It also re-brackets the four initial source nodes at 1e-14. Each child bracket
accounts for the full parent bracket (rather than treating source rounded
parent weights as exact). For source exact dyadic model coefficients, this
establishes a conditional pathwise quantile error <1e-14 for this finite grid.

Mathematics: beta(a,b) CDF is J_x(a,b)/(J_1/2(a,b)+J_1/2(b,a)), where
J_x(a,b)=x^a sum_k (-1)^k binom(b-1,k) x^k/(a+k). For x<=1/2,
abs(tail K) <= abs(c_K) x^K /((a+K)(1-x)), when b>1 and K>=b.
All powers x^a are bounded by directed fixed-point integer square roots
and a dyadic exponent enclosure. For x>1/2 use complement symmetry.
CDF monotonicity in alpha (decreasing) and beta (increasing) follows
from the monotone likelihood ratio between respective beta densities.

This is NOT an independently checked floating-point likelihood, continuous
Beta quadrature truncation bound, ten-history integrand inclusion, or a joint
posterior TV guarantee. Synthetic PRIVATE / SOFT_ONLY / NO OPERATIONAL CLAIM.
"""
from __future__ import annotations

from fractions import Fraction as F
from math import isqrt
from pathlib import Path

from .common import Refusal, digest
from .b017_build3_source_bounds import (admitted_case, PROTOCOL_SHA,
    MODEL, PROFILE, CASE_SHAS, exact_uniform_u_bounds,
    beta_cdf_interval as birth_cdf_interval)
from .e7_e3g_population_quadrature import beta_quantiles, unit_gauss

SCHEMA='FFBBP_B017_BUILD3B_SURVIVOR_PARENT_PROPAGATED_Q2_CERTIFICATE_V1'
PARENT_RADIUS=F(1, 10**14)
CHILD_RADIUS=F(1, 10**14)
POW_SCALE=10**85
EXPONENT_BITS=56
SERIES_TERMS=96
CDF_DISPLAY_SCALE=10**25


def _ceil(n:int,d:int)->int:
    if type(n) is not int or type(d) is not int or d<=0:
        raise Refusal('invalid directed integer quotient')
    return -((-n)//d)


def _power_bounds(base:F, exponent:F)->tuple[F,F]:
    """Directed all-integer fixed-point bounds on base**exponent."""
    if not isinstance(base,F) or not isinstance(exponent,F) or not (0<base<=1 and 0<exponent<20):
        raise Refusal('fractional power domain')
    S=POW_SCALE; B=EXPONENT_BITS
    lo=base.numerator*S//base.denominator
    hi=_ceil(base.numerator*S,base.denominator)
    roots=[(lo,hi)]
    for _ in range(B):
        lo=isqrt(lo*S)
        t=hi*S
        hi=isqrt(t)
        if hi*hi<t:hi+=1
        roots.append((lo,hi))
    def mullo(a,b):return (a*b)//S
    def mulhi(a,b):return _ceil(a*b,S)
    def form(n):
        whole=n//(1<<B); fraction=n%(1<<B)
        low=high=S
        xl,xh=roots[0]
        while whole:
            if whole&1:
                low=mullo(low,xl);high=mulhi(high,xh)
            whole>>=1
            xl=mullo(xl,xl);xh=mulhi(xh,xh)
        for k in range(1,B+1):
            if fraction & (1<<(B-k)):
                zl,zh=roots[k]
                low=mullo(low,zl);high=mulhi(high,zh)
        return F(low,S),F(high,S)
    n=exponent.numerator*(1<<B)//exponent.denominator
    n_up=n if exponent==F(n,1<<B) else n+1
    lower=form(n_up)[0]   # 0<base<1: increasing exponent decreases power
    upper=form(n)[1]
    if not 0<lower<=upper<=1:raise Refusal('fractional power invalid bounds')
    return lower,upper


def _integral_bounds(a:F,b:F,x:F)->tuple[F,F]:
    """Positive incomplete unnormalized Beta integral bounds, 0<x<=1/2."""
    if not all(isinstance(z,F) for z in (a,b,x)) or not (1<a<20 and 1<b<20 and 0<x<=F(1,2)):
        raise Refusal('unnormalized incomplete Beta domain')
    coeff=F(1); power=F(1); series=F(0)
    for k in range(SERIES_TERMS):
        series += coeff*power/(a+k)
        power *= x
        coeff *= F(k+1)-b
        coeff /= k+1
    if SERIES_TERMS<b:raise Refusal('unbounded beta series tail')
    rem=abs(coeff)*power/((a+SERIES_TERMS)*(1-x))
    if series<=rem:raise Refusal('series failed positive lower')
    p_l,p_u=_power_bounds(x,a)
    return p_l*(series-rem),p_u*(series+rem)


def beta_cdf_bounds_rational(a:F,b:F,x:F)->tuple[F,F]:
    """Self-contained rational interval for exact-real regularized Beta CDF."""
    if not all(isinstance(z,F) for z in (a,b,x)) or not(1<a<20 and 1<b<20 and 0<x<1):
        raise Refusal('regularized Beta interval domain')
    b1=_integral_bounds(a,b,F(1,2)); b2=_integral_bounds(b,a,F(1,2))
    denom_l=b1[0]+b2[0];denom_u=b1[1]+b2[1]
    if denom_l<=0:raise Refusal('Beta normalizer not strictly positive')
    if x<=F(1,2):
        nlo,nhi=_integral_bounds(a,b,x)
        lower=max(F(0),nlo/denom_u)
        upper=min(F(1),nhi/denom_l)
    else:
        nlo,nhi=_integral_bounds(b,a,1-x)
        lower=max(F(0),1-nhi/denom_l)
        upper=min(F(1),1-nlo/denom_u)
    if not 0<=lower<=upper<=1:raise Refusal('invalid normalized Beta interval')
    return lower,upper


def outward_decimal(lo:F,hi:F,scale:int=CDF_DISPLAY_SCALE)->tuple[F,F]:
    if not all(isinstance(x,F) for x in (lo,hi)) or not 0<=lo<=hi<=1 or type(scale) is not int or scale<=1:
        raise Refusal('invalid rational certificate display')
    return F((lo*scale).numerator//(lo*scale).denominator,scale), F(_ceil((hi*scale).numerator,(hi*scale).denominator),scale)


def certify_survivors(protocol:Path,case_id:str)->dict:
    """Reproduce all eligible source q2 survivor cases, with parent errors."""
    _,m,p,epochs=admitted_case(protocol,case_id)
    if (m.model_digest,digest(p.to_dict()),m.group.persistence,m.group.beta_initial)!=(
       MODEL,PROFILE,(9.,8.),((2.,2.),(2.5,2.))):
        raise Refusal('source mathematical Beta law changed')
    if len(epochs)!=2 or m.group.base.max_ever_born!=2:
        raise Refusal('source case does not contain frozen survivor law')
    birth_rows=beta_quantiles(m,None,0,2)
    nodes,weights=unit_gauss(2)
    if len(birth_rows)!=4 or len(nodes)!=2 or tuple(weights)!=(.5,.5) or any(w != .25 for _,w in birth_rows):
        raise Refusal('source q2 initial rows changed')
    U=exact_uniform_u_bounds()
    birth_results=[]
    for axis,(a_float,b_float) in enumerate(m.group.beta_initial):
        a,b=F.from_float(a_float),F.from_float(b_float)
        pair=sorted({w[axis] for w,_ in birth_rows})
        if len(pair)!=2:raise Refusal('initial two-node uniqueness')
        for i,z in enumerate(pair):
            src=F.from_float(z);lo=src-PARENT_RADIUS;hi=src+PARENT_RADIUS
            if not 0<lo<src<hi<1:raise Refusal('source initial q2 node not interior')
            lmax=birth_cdf_interval((a,b),lo)[1]
            hmin=birth_cdf_interval((a,b),hi)[0]
            if not lmax<U[i][0]<=U[i][1]<hmin:
                raise Refusal('initial bound not proven at tighter Build3B radius')
            birth_results.append({'axis':axis,'node':i,'source_value':z,
                   'bracket_lower':str(lo),'bracket_upper':str(hi),
                   'certified_abs_error_upper':str(PARENT_RADIUS)})
    certificates=[]; global_margin=None
    for parent_index,(parent_weights,prob) in enumerate(birth_rows):
        if prob!=.25:raise Refusal('changed q2 parent weight probability')
        # Old state follows the original source-world structure; only the
        # previous entity's two weights affect influence_shapes.
        original_old=((0,1,((0,0,parent_weights),),((0,),)),((0,0),))
        rows=beta_quantiles(m,original_old,0,2)
        if len(rows)!=4 or any(prob != .25 for _,prob in rows):
            raise Refusal('source q2 survivor-product support changed')
        for axis,(a0_f,b0_f) in enumerate(m.group.beta_initial):
            src_values=sorted({w[axis] for w,pr in rows})
            if len(src_values)!=2:raise Refusal('source survivor nodes not distinct')
            a0,b0=F.from_float(a0_f),F.from_float(b0_f)
            k=F.from_float(m.group.persistence[axis]); old=F.from_float(parent_weights[axis])
            lo_parent=old-PARENT_RADIUS; hi_parent=old+PARENT_RADIUS
            if not 0<lo_parent<hi_parent<1 or k<0:raise Refusal('source parent out of Beta domain')
            # Larger old W raises alpha and lowers beta; quantiles move right.
            a_low=a0+k*lo_parent;b_high=b0+k*(1-lo_parent)
            a_high=a0+k*hi_parent;b_low=b0+k*(1-hi_parent)
            for child_node,src in enumerate(src_values):
                z=F.from_float(src);xl=z-CHILD_RADIUS;xh=z+CHILD_RADIUS
                if not 0<xl<z<xh<1:raise Refusal('survivor quantile not interior')
                worst_upper_F=beta_cdf_bounds_rational(a_low,b_high,xl)[1]
                worst_lower_F=beta_cdf_bounds_rational(a_high,b_low,xh)[0]
                u_lo,u_hi=U[child_node]
                if not(worst_upper_F<u_lo<=u_hi<worst_lower_F):
                    raise Refusal('source survivor Beta inverse lacks strict rational enclosure')
                # Display outward bounds are weaker and must independently
                # retain strict margins before being admitted as evidence.
                cdf_upper=outward_decimal(worst_upper_F,worst_upper_F)[1]
                cdf_lower=outward_decimal(worst_lower_F,worst_lower_F)[0]
                if not cdf_upper<u_lo or not cdf_lower>u_hi:
                    raise Refusal('outward evidence precision too coarse')
                margin=min(u_lo-cdf_upper,cdf_lower-u_hi)
                global_margin=margin if global_margin is None else min(global_margin,margin)
                certificates.append({
                   'parent_index':parent_index,'axis':axis,'child_node':child_node,
                   'source_parent_pair':[float(z) for z in parent_weights],
                   'source_survivor_value':src,
                   'parent_lower':str(lo_parent),'parent_upper':str(hi_parent),
                   'alpha_lower':str(a_low),'alpha_upper':str(a_high),
                   'beta_lower':str(b_low),'beta_upper':str(b_high),
                   'survivor_lower':str(xl),'survivor_upper':str(xh),
                   'uniform_node_lower':str(u_lo),'uniform_node_upper':str(u_hi),
                   'CDF_at_lower_upper_outward':str(cdf_upper),
                   'CDF_at_upper_lower_outward':str(cdf_lower),
                   'minimum_strict_rational_margin':str(margin)})
    if len(certificates)!=16 or global_margin is None or global_margin<=0:
        raise Refusal('incomplete two-epoch survivor quantile support')
    return {'schema':SCHEMA,'handling':'PRIVATE','claim':'SOFT_ONLY','case_id':case_id,
      'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
      'observation_sha256':CASE_SHAS[case_id],
      'source_SciPy_quantiles_checked_a_posteriori':True,
      'q2_parent_combinations':4,'q2_survivor_coordinate_checks':16,
      'initial_beta_node_abs_error_upper':str(PARENT_RADIUS),
      'parent_propagated_survivor_beta_abs_error_upper':str(CHILD_RADIUS),
      'minimum_strict_rational_margin':str(global_margin),
      'source_gauss_legendre_order':2,'source_beta_shapes_exact_dyadic_assumed':True,
      'initial_node_certificates':birth_results,'survivor_node_certificates':certificates,
      'complete_C06_C08_source_integrands_certified':False,
      'source_entire_binary64_operations_certified':False,
      'continuous_beta_quadrature_error_certified':False,
      'continuous_to_finite_q2_joint_posterior_error_certified':False,
      'source_sensor_authenticity_established':False,'operational_claim_authorized':False}
