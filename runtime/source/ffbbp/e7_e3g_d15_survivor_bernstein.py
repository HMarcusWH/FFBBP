"""D15: exact-Beta-binomial polynomial lift for ONE surviving entity at T2.

Only pinned B017/E3/G synthetic two-epoch record; source numeric coefficients
interpreted as exact binary rationals. The stratum is N0=1, sole ID 0 survives,
N1 births=0. Sums both fields/sites/extents/nuisance, including transition extents.

The conditional survivor Beta(alpha+kappa*w,beta+kappa*(1-w)) itself need NOT
have polynomial CDF: its Bernstein/binomial moments are rational polynomials in
its parent w because alpha+beta+kappa stays constant. Integrate those moments
exactly under initial Beta parent, and enclose analytic Janossy factors with
outward exact rationals. A separate Lipschitz/Binomial coupling bounds the gap
from the non-polynomial continuous child Beta law. Does NOT certify complete
posterior or all histories, source floating error, nor physical observations.
"""
from __future__ import annotations
from fractions import Fraction as Q
from math import comb, isqrt
from functools import lru_cache
from .common import Refusal,digest
from .e7_e3g_d14_adaptive_stratum import (_validate,_spatial,_t0_likelihood,
  _w_response,_rate,_pre_constants,_half_integer_beta_cdf_polynomial,_cell_weight_mass,
  _rat,_exp_real_bounds,val,add,sub,mul,div,exp_interval)
from .e7_e3g_d_gaussian_interval import gaussian_density
from .e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256
from .e7_e3g_c_count_error import _janossy_source_uniform_bounds
from .e7_e3g_d4_two_epoch_reference import empty_population_path_evidence_floor

SCHEMA='FFBBP_D15_SOURCE_PINNED_ONE_SURVIVOR_BERNSTEIN_EXACT_BETA_MOMENTS_V1'


def _poly_multiply(a,b):
    out=[Q(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):out[i+j]+=x*y
    return tuple(out)


def _rise_linear(c,d,k):
    p=(Q(1),)
    for t in range(k):p=_poly_multiply(p,(c+t,d))
    return p


def _bernstein_polynomial(alpha,beta,kappa,n,k):
    """Exact polynomial in parent w for P(K=k | Wparent=w).

    If child X|w~Beta(a+kappa*w,b+kappa*(1-w)) and K|X~Binomial(n,X),
    this is C(n,k) (a+kappa*w)_k (b+kappa*(1-w))_(n-k)/(a+b+kappa)_n.
    No regularized incomplete beta approximation is used.
    """
    if not(type(n) is int and type(k) is int and 0<=k<=n<=32):
        raise Refusal('bounded Bernstein surrogate degree and index required')
    a,b,p=_rat(alpha),_rat(beta),_rat(kappa)
    if not (a>0 and b>0 and p>=0):raise Refusal('positive Beta shapes and persistence required')
    x=_rise_linear(a,p,k); y=_rise_linear(b+p,-p,n-k)
    denom=Q(1)
    for z in range(n):denom*=a+b+p+z
    return tuple(Q(comb(n,k))*v/denom for v in _poly_multiply(x,y))


def _poly_parent_beta_integral(poly,shape,lo,hi):
    """Integrate p(w) over y∈[lo,hi] with w=y^2 and exact Beta birth density.

    The birth CDF is a finite polynomial P(y)/P(1); its derivative is the
    exact density of Y=sqrt(W). Only initial half-integer/integer shapes admit.
    """
    if not Q(0)<=lo<hi<=Q(1):raise Refusal('dyadic parent interval outside [0,1]')
    terms,norm=shape
    out=Q(0)
    for j,c in enumerate(poly):
        for coeff,d in terms:
            out+=c*coeff*Q(d)*((hi**(2*j+d)-lo**(2*j+d))/Q(2*j+d))/norm
    return out


def _axis_joint_mass(model,j,lo,hi,n):
    a,b=model.group.beta_initial[j]
    kappa=model.group.persistence[j]
    shape=_half_integer_beta_cdf_polynomial(a,b)
    masses=tuple(_poly_parent_beta_integral(_bernstein_polynomial(a,b,kappa,n,k),shape,lo,hi)
             for k in range(n+1))
    parent=_cell_weight_mass(shape,lo,hi)
    if not all(x>=0 for x in masses) or sum(masses,Q(0))!=parent or parent<=0:
        raise Refusal('Bernstein exact conditional joint masses do not partition parent Beta mass')
    return masses,parent


def _survival_no_birth(model):
    b=model.group.base
    lam=_rat(b.birth_rate); eta=_rat(b.population_coupling)
    exp=_exp_real_bounds(eta)
    result=[]
    for p0 in b.survival_by_site:
        p=_rat(p0)
        d=add(val((1-p)*(1+lam)),mul(val(p),add(val(1),mul(val(lam),exp))))
        result.append(div(val(p),d))
    return tuple(result)


def _moving_spatial(model,response,old_site,new_site):
    base=model.group.base
    b0=_rat(base.motion_transition[old_site][0]);b1=_rat(base.motion_transition[old_site][1])
    if b0<=0 or b1<=0:raise Refusal('D15 source motion row must be strictly positive')
    h=_rat(base.field_motion_gain)
    z=exp_interval((-2*h*response[1],-2*h*response[0]))
    p1=div(val(1),add(val(1),mul(val(b0/b1),z)))
    if not Q(0)<=p1[0]<=p1[1]<=Q(1):raise Refusal('invalid source motion support')
    return p1 if new_site else sub(val(1),p1)


def _t1_marked_likelihood(model,profile,response,site,extent):
    """Exact-real enclosure of original second-epoch A zero/B one-mark Janossy.

    One nuisance sign is shared by A and B. B's one-return mark is a sum of
    clutter and one target intensity times the exact Gaussian basis density.
    """
    rho=_rat(profile.shared_state_probability)
    total=val(0)
    for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if prob<=0:continue
        parts=[]
        for src in ('A','B'):
            prm=profile.sensors[src]; law=model.observation.sensors[src]
            gain=1+sign*_rat(prm.relative_count_gain)
            if gain<=0:raise Refusal('D15 source nonpositive sensor nuisance gain')
            t=mul(val(gain*_rate(model,src,site,extent)),
                  exp_interval((_rat(model.field_return_gain)*response[0],
                                _rat(model.field_return_gain)*response[1])))
            clutter=gain*_rat(law['clutter_rate'])
            intensity=add(val(clutter),t)
            void=exp_interval((-intensity[1],-intensity[0]))
            if src=='A':
                factor=mul(val(_rat(prm.report_empty)),void)
            else:
                mark=Q(1,4)  # frozen synthetic observed B scalar mark = 0.25
                bias=sign*_rat(prm.mark_bias[0])
                gc=gaussian_density(mark,_rat(law['clutter_mean'][0])+bias,
                                    _rat(law['clutter_covariance'][0][0]))
                idx=site*model.observation.E+extent
                gt=gaussian_density(mark,_rat(law['means'][idx][0])+bias,
                                    _rat(law['covariances'][idx][0][0]))
                mixture=add(mul(val(clutter),gc),mul(t,gt))
                factor=mul(val(_rat(prm.report_nonempty)),mul(void,mixture))
            if factor[0]<0:raise Refusal('D15 negative marked likelihood component')
            parts.append(factor)
        total=add(total,mul(val(prob),mul(parts[0],parts[1])))
    if total[0]<=0:raise Refusal('D15 source Gaussian marked likelihood positivity lost')
    return total


def _second_epoch_contribution(model,profile,f1,oldsite,oldext,child0,child1):
    r=_w_response(model,f1,child0[0],child0[1],child1[0],child1[1])
    total=val(0)
    for s1 in (0,1):
        spatial=_moving_spatial(model,r,oldsite,s1)
        modes=val(0)
        for e1 in (0,1):
            ex=_rat(model.extent_transition_by_site[s1][oldext][e1])
            modes=add(modes,mul(val(ex),_t1_marked_likelihood(model,profile,r,s1,e1)))
        total=add(total,mul(spatial,modes))
    return total


def _first_epoch_component(model,profile,f0,site,ext,lo0,hi0,lo1,hi1):
    r=_w_response(model,f0,lo0,hi0,lo1,hi1)
    return mul(_spatial(model,r,site),_t0_likelihood(model,profile,r,site,ext))


def _rational_sqrt_upper(x,decimal_digits=30):
    if x<=0:raise Refusal('positive square-root bound required')
    s=10**decimal_digits
    k=isqrt(x.numerator*s*s//x.denominator)
    return Q(k+1,s)


def _surrogate_lipschitz_budget(model,profile,epochs,n,pre,birth,survive):
    """Upper of |Z_true_survivor-Z_Bernstein_surrogate|.

    For K|W'~Binomial(n,W'), E|W'-K/n|<=1/(2sqrt(n)).
    For one entity, spatial total L1 derivative <= |h| |Delta R|.
    Selected Janossy Lipschitz bound <= D1 |g_return| |Delta R|,
    Janossy maximum <= C1. All source-normalization excess is preserved.
    """
    assert n>0
    (A0,B0)=(_janossy_source_uniform_bounds(model,epochs[0],src) for src in ('A','B'))
    (A1,B1)=(_janossy_source_uniform_bounds(model,epochs[1],src) for src in ('A','B'))
    C0=A0[0]*A1[0];C1=B0[0]*B1[0]
    D1=B0[1]*B1[0]+B0[0]*B1[1]
    field=model.group.base.field_values
    Fmax=[max(abs(_rat(row[j])) for row in field) for j in (0,1)]
    h=abs(_rat(model.group.base.field_motion_gain));g=abs(_rat(model.field_return_gain))
    derivative=(C1*h+D1*g)*sum(Fmax,Q(0))
    # Exact structural upper, without normalizing any stored binary64 row.
    b=model.group.base
    fieldmass=sum((_rat(b.field_initial[f])*sum(map(_rat,b.field_transition[f])) for f in (0,1)),Q(0))
    extent0=max(sum(map(_rat,row)) for row in model.extent_initial_by_site)
    extent1=max(sum(map(_rat,row)) for site in model.extent_transition_by_site for row in site)
    prefactor=birth[1]*max(x[1] for x in survive)*fieldmass*extent0*extent1*C0
    # Jensen/conditional binomial variance -> 1/(2sqrt n), rounded outward.
    sigma=_rational_sqrt_upper(Q(1,n))/2
    return prefactor*derivative*sigma,{'derivative_bound_exact':str(derivative),
        'prefix_upper_exact':str(prefactor),'binomial_deviation_per_coordinate_upper_exact':str(sigma),
        'first_epoch_likelihood_cap_exact':str(C0),'second_epoch_likelihood_cap_exact':str(C1),
        'second_epoch_derivative_cap_exact':str(D1),'field_row_mass_cap_exact':str(fieldmass),
        'first_extent_mass_cap_exact':str(extent0),'second_extent_mass_cap_exact':str(extent1)}



def _conditional_moment_box(model,j,parentlo,parenthi,radius):
    """Chebyshev sub-box for child Beta, uniformly over a parent W interval.

    S=alpha+beta+kappa does not vary. Mean and variance are exact rational
    functions of the parent w; the concave variance polynomial has an exact
    maximum at a clipped midpoint. P(child outside box)<=var_max/radius^2.
    This is NOT a normal approximation or an incomplete-Beta numerical CDF.
    """
    a0,b0,k=map(_rat,(*model.group.beta_initial[j],model.group.persistence[j]))
    if not (a0>0 and b0>0 and k>=0 and Q(0)<=parentlo<=parenthi<=Q(1)):
        raise Refusal('D15 nonnegative Beta Markov law and valid parent box required')
    S=a0+b0+k
    amin=a0+k*parentlo;amax=a0+k*parenthi
    apeak=min(amax,max(amin,S/2))
    variance=apeak*(S-apeak)/(S*S*(S+1))
    tail=min(Q(1),variance/(radius*radius))
    inner_lo=max(Q(0),amin/S-radius)
    inner_hi=min(Q(1),amax/S+radius)
    if not Q(0)<=inner_lo<inner_hi<=Q(1) or variance<0:
        raise Refusal('D15 invalid exact conditional mean/variance enclosure')
    return (inner_lo,inner_hi),tail,variance


def _chebyshev_survivor_enclosure(model,profile,epochs,den,birth,survive,extent,field0,fieldtr,radius):
    """Separate source-specific rigorous survivor interval using Beta moments.

    On parent box, the conditional Beta mean is in a known rational interval,
    and Chebyshev + the union bound guarantees child W lies in the narrower
    two-coordinate box with probability >= pmin. Combine the Janossy lower
    on that child box with the unconditional full-support lower; similarly
    for upper. This integrates the actual conditional NON-polynomial child
    distribution, not a surrogate or falsely polynomial CDF.
    """
    if radius not in (Q(1,4),Q(1,3),Q(2,5)):
        raise Refusal('D15 fixed rational Chebyshev sub-box radius required')
    shape=tuple(_half_integer_beta_cdf_polynomial(*row) for row in model.group.beta_initial)
    childfull={(f,s,e):_second_epoch_contribution(model,profile,f,s,e,(Q(0),Q(1)),(Q(0),Q(1)))
          for f in (0,1) for s in (0,1) for e in (0,1)}
    lower=upper=Q(0)
    pmin_low=Q(1);pmin_high=Q(0)
    for i in range(den):
        for j in range(den):
            wlo0,whi0=Q(i,den)**2,Q(i+1,den)**2
            wlo1,whi1=Q(j,den)**2,Q(j+1,den)**2
            mass=_cell_weight_mass(shape[0],Q(i,den),Q(i+1,den))*_cell_weight_mass(shape[1],Q(j,den),Q(j+1,den))
            box0,t0,v0=_conditional_moment_box(model,0,wlo0,whi0,radius)
            box1,t1,v1=_conditional_moment_box(model,1,wlo1,whi1,radius)
            pmin=max(Q(0),Q(1)-t0-t1)
            pmin_low=min(pmin,pmin_low);pmin_high=max(pmin,pmin_high)
            for f0 in (0,1):
                for site0 in (0,1):
                    for ext0 in (0,1):
                        outer=mul(val(mass*field0[f0]*_rat(extent[site0][ext0])),
                           mul(survive[site0],_first_epoch_component(model,profile,f0,site0,ext0,
                                 wlo0,whi0,wlo1,whi1)))
                        for f1 in (0,1):
                            full=childfull[f1,site0,ext0]
                            inner=_second_epoch_contribution(model,profile,f1,site0,ext0,box0,box1)
                            # Outward Fraction intervals sometimes differ by 1e-48 at
                            # equality. Cross-check only true nonnegative factors;
                            # use max(0,.) to avoid claiming a forced contraction.
                            strengthened_low=full[0]+pmin*max(Q(0),inner[0]-full[0])
                            strengthened_hi=full[1]-pmin*max(Q(0),full[1]-inner[1])
                            if not Q(0)<=strengthened_low<=strengthened_hi:
                                raise Refusal('D15 conditional Beta moment interval inconsistent')
                            part=mul(outer,mul(val(fieldtr[f0][f1]),(strengthened_low,strengthened_hi)))
                            lower+=part[0];upper+=part[1]
    lower*=birth[0];upper*=birth[1]
    if not Q(0)<lower<=upper:raise Refusal('D15 Chebyshev survivor enclosure invalid')
    return (lower,upper),{'moment_radius_exact':str(radius),
      'smallest_certified_child_inner_probability_exact':str(pmin_low),
      'largest_certified_child_inner_probability_exact':str(pmin_high),
      'derivation':'exact conditional Beta means and variance; Chebyshev + union bound; source Janossy interval on subset and full support'}

def certified_one_survivor(model,profile,epochs,*,parent_grid=2,bernstein_degree=4,moment_radius=None):
    """Complete one-birth/survive/no-further-birth likelihood stratum enclosure.

    All mathematical enclosing values are Fraction. No scipy/mpmath/float is
    used for a numerical inclusion step. Work budget intentionally finite.
    """
    if type(parent_grid) is not int or parent_grid not in (1,2,4,8):
        raise Refusal('D15 bounded parent y=sqrt(W) dyadic grid required')
    if type(bernstein_degree) is not int or bernstein_degree not in (1,2,4,9,16):
        raise Refusal('D15 finite polynomial surrogate degree required')
    _validate(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([x.to_dict() for x in epochs])) != (
       PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D15 frozen source/observations changed')
    # _validate establishes t0 A=M/B=empty, t1 statuses; explicitly freeze B=one mark.
    if any(op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='A') or [op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='B'] != [((.25,),)]:
        raise Refusal('D15 exact second-epoch B one-mark observation required')
    n=bernstein_degree;den=parent_grid
    birth,death,unused_mark,fieldmass,extent=_pre_constants(model,profile,epochs)
    survive=_survival_no_birth(model)
    b=model.group.base
    field0=tuple(map(_rat,b.field_initial)); fieldtr=tuple(tuple(map(_rat,row)) for row in b.field_transition)
    # Precompute exact beta-binomial joint masses on each dyadic parent Y cell.
    joints=[];betamass=[]
    for j in (0,1):
        temp=[];m=[]
        for v in range(den):
            mass,parent=_axis_joint_mass(model,j,Q(v,den),Q(v+1,den),n)
            temp.append(mass);m.append(parent)
        if sum(m,Q(0))!=1:raise Refusal('D15 source initial Beta cell total not normalized')
        joints.append(tuple(temp));betamass.append(tuple(m))
    # Child W grid used only in a mathematical Bernstein surrogate, not source code.
    child={}
    for f1 in (0,1):
        for s0 in (0,1):
            for e0 in (0,1):
                for k0 in range(n+1):
                    for k1 in range(n+1):
                        child[f1,s0,e0,k0,k1]=_second_epoch_contribution(model,profile,f1,s0,e0,
                           (Q(k0,n),Q(k0,n)),(Q(k1,n),Q(k1,n)))
    # Continuous child's valid global support is [0,1]^2; this gives a distinct
    # positive history enclosure independent of Bernstein approximation quality.
    child_all={(f,s,e):_second_epoch_contribution(model,profile,f,s,e,(Q(0),Q(1)),(Q(0),Q(1)))
       for f in (0,1) for s in (0,1) for e in (0,1)}
    surlo=surhi=directlo=directhi=Q(0)
    for i in range(den):
        for j in range(den):
            lo0,hi0=Q(i,den)**2,Q(i+1,den)**2
            lo1,hi1=Q(j,den)**2,Q(j+1,den)**2
            joint0=tuple(joints[0][i]);joint1=tuple(joints[1][j]);mass=betamass[0][i]*betamass[1][j]
            for f0 in (0,1):
                for s0 in (0,1):
                    for e0 in (0,1):
                        factor=mul(val(field0[f0]*_rat(extent[s0][e0])),
                               mul(survive[s0],_first_epoch_component(model,profile,f0,s0,e0,lo0,hi0,lo1,hi1)))
                        # Exact integrated conditional expectation of Bernstein child values,
                        # holding source t0 integrand enclosed over parent cell.
                        for f1 in (0,1):
                            fpart=mul(val(fieldtr[f0][f1]),factor)
                            for k0 in range(n+1):
                                for k1 in range(n+1):
                                    v=mul(val(joint0[k0]*joint1[k1]),mul(fpart,child[f1,s0,e0,k0,k1]))
                                    surlo+=v[0];surhi+=v[1]
                            full=mul(val(mass),mul(fpart,child_all[f1,s0,e0]))
                            directlo+=full[0];directhi+=full[1]
    surlo*=birth[0];surhi*=birth[1]
    directlo*=birth[0];directhi*=birth[1]
    surrogate_error,ingredients=_surrogate_lipschitz_budget(model,profile,epochs,n,None,birth,survive)
    # Both exact-real enclosures must hold. Intersect the W-support interval
    # and Bernstein surrogate ± a proven uniform binomial transport bound.
    moment_interval=None;moment_details=None
    if moment_radius is not None:
        moment_interval,moment_details=_chebyshev_survivor_enclosure(model,profile,epochs,den,birth,survive,
               extent,field0,fieldtr,moment_radius)
    true_lo=max(Q(0),directlo,surlo-surrogate_error,
                moment_interval[0] if moment_interval else Q(0))
    true_hi=min(directhi,surhi+surrogate_error,
                moment_interval[1] if moment_interval else directhi)
    if not 0<true_lo<=true_hi:raise Refusal('D15 independent certified survivor enclosures incompatible')
    oldfloor=Q(empty_population_path_evidence_floor(model,epochs,profile)['joint_evidence_density_lower_exact'])
    from .e7_e3g_d14_adaptive_stratum import source_pinned_adaptive_stratum
    # D14's frozen 64-leaf certificate is included in immutable ancestor, not recomputed.
    from pathlib import Path
    # No implicit external file read: invoke the D14 model proof for a small budget
    # only as a reproducible disjoint-history floor for this scoped theorem.
    d14=source_pinned_adaptive_stratum(model,profile,epochs,leaf_budget=16)
    deadlo=Q(d14['continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact'])
    total_floor=oldfloor+deadlo+true_lo
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_DISJOINT_SURVIVOR_STRATUM_ONLY',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([x.to_dict() for x in epochs]),
      'physical_history_event':'exactly one first-epoch birth ID0 survives to t1, no t1 new birth',
      'all_fields_sites_initial_and_transition_extents_and_shared_nuisance_summed':True,
      'survivor_beta_shapes_nonpolynomial_covered_by_exact_conditional_Beta_binomial_moments':True,
      'initial_Beta_y_CDF_polynomial_integrated_exactly':True,
      'parent_y_cells_per_axis':den,'Bernstein_polynomial_degree':n,
      'initial_parent_beta_mass_per_axis_exact':['1','1'],
      'Bernstein_conditional_joint_mass_per_axis_exact':['1','1'],
      'Bernstein_surrogate_density_lower_exact':str(surlo),
      'Bernstein_surrogate_density_upper_exact':str(surhi),
      'full_child_support_density_lower_exact':str(directlo),
      'full_child_support_density_upper_exact':str(directhi),
      'source_uniform_Bernstein_approximation_error_upper_exact':str(surrogate_error),
      'conditional_Beta_Chebyshev_density_lower_exact':str(moment_interval[0]) if moment_interval else None,
      'conditional_Beta_Chebyshev_density_upper_exact':str(moment_interval[1]) if moment_interval else None,
      'conditional_Beta_Chebyshev_budget':moment_details,
      'lipschitz_budget_details':ingredients,
      'continuous_W_survivor_stratum_density_lower_exact':str(true_lo),
      'continuous_W_survivor_stratum_density_upper_exact':str(true_hi),
      'survivor_lower_display':float(true_lo),'survivor_upper_display':float(true_hi),
      'survivor_enclosure_width_exact':str(true_hi-true_lo),'survivor_enclosure_width_display':float(true_hi-true_lo),
      'inherited_zero_birth_evidence_lower_exact':str(oldfloor),
      'D14_disjoint_extinct_history_lower_at_16_leaves_exact':str(deadlo),
      'full_evidence_lower_from_three_disjoint_histories_exact':str(total_floor),
      'full_evidence_lower_from_three_disjoint_histories_display':float(total_floor),
      'additional_evidence_lower_fraction_vs_D14_16leaves':float(true_lo/(oldfloor+deadlo)),
      'full_continuous_W_posterior_or_full_quadrature_bias_certified':False,
      'source_binary64_or_physical_calibration_certified':False,
      'mandatory_abstention':True}
