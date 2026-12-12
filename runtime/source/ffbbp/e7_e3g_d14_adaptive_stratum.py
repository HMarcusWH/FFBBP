"""D14: source-pinned, *partial-history* exact-real adaptive Beta integration.

Certifies the two-epoch likelihood mass of the complete disjoint structural
stratum with exactly one t0 birth, its death before t1, and no t1 births.
Sum over both fields, both sites, both initial extents and all nuisance signs.
No numerical quadrature point estimate is treated as a bound. The leftover
physical histories are NOT integrated, hence no complete evidence/posterior
or q2 quadrature-bias theorem. SOFT_ONLY / mandatory ABSTAIN.
"""
from __future__ import annotations
from fractions import Fraction as Q
from heapq import heappop, heappush
from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianProfile, SelectedGaussianEpoch
from .e7_e3g_d4_two_epoch_reference import _admit, fixed_world_any_epoch_binary64_subcertificate
from .e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256, PINNED_PROFILE_SHA256, PINNED_OBSERVATIONS_SHA256
from .e7_e3g_d_quantile_temporal import (_half_integer_beta_cdf_polynomial, _cdf_at_y,
    ideal_gauss_node_interval, exact_inverse_beta_bracket)
from .e7_e3g_d_gaussian_interval import val, add, sub, mul, div, exp_interval, _rat, _exp_real_bounds

SCHEMA='FFBBP_D14_SOURCE_PINNED_ADAPTIVE_ONE_BIRTH_THEN_EXTINCT_T2_JANOSSY_V1'

def _lohi(iv):
    if iv[0]>iv[1]:raise Refusal('invalid rational interval')
    return iv

def _rate(model,sensor,site,extent):
    return _rat(model.observation.sensors[sensor]['rates'][site*model.observation.E+extent])

def _safepos(iv):
    if iv[0]<0 or iv[1]<iv[0]:raise Refusal('negative source Janossy component interval')
    return iv


def _validate(model,profile,epochs):
    if type(epochs) is not tuple or len(epochs)!=2:
        raise Refusal('D14 exact two-epoch record only')
    _admit(model,profile,epochs,1)
    sig=(model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs]))
    if sig!=(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D14 source/observations changed')
    b=model.group.base
    if b.max_live!=2 or b.max_ever_born!=2 or b.max_births_per_epoch!=2 or b.site_count!=2:
        raise Refusal('D14 two-entity structural source cap required')
    if not all(len(row)==2 for row in b.field_values) or model.observation.M!=1 or model.observation.E!=2:
        raise Refusal('D14 two-dimensional W, one mark coordinate, two extents required')
    if any(b.birth_site[k]<=0 for k in (0,1)):
        raise Refusal('D14 strictly positive birth sites')
    if b.birth_rate<=0 or any(not 0<p<1 for p in b.survival_by_site):
        raise Refusal('D14 positive Poisson birth rate and interior site survival required')
    if b.field_motion_gain<0 or model.field_return_gain<0 or b.population_coupling<0:
        raise Refusal('D14 monotone-positive source rate/gain contract required')
    if [epochs[t].status('A') for t in (0,1)]!=['SCHEDULED_MISSING','ACTIVE'] or [epochs[t].status('B') for t in (0,1)]!=['ACTIVE','ACTIVE']:
        raise Refusal('D14 exact selected missingness contract required')
    for src in ('A','B'):
        op=next(x for x in epochs[0].epoch.opportunities if x.sensor_id==src)
        if op.marks:raise Refusal('D14 initial zero-mark conditional stratum only')
    if any(_rat(p.report_empty)<_rat(p.report_nonempty) for p in profile.sensors.values()):
        raise Refusal('D14 monotone reporting assumption changed')
    for j,(a,bb) in enumerate(model.group.beta_initial):
        _half_integer_beta_cdf_polynomial(a,bb)


def _pre_constants(model,profile,epochs):
    b=model.group.base
    lam=_rat(b.birth_rate)
    eta=_rat(b.population_coupling)
    ex=_exp_real_bounds(eta)
    # At t0 n=0, cardinality k=0,1,2 have raw masses 1,lambda,
    # lambda^2 exp(eta)/2. Shared exp(-lambda) Poisson factor cancels.
    denom=add(val(1+lam),mul(val(lam*lam/2),ex))
    birth_one=div(val(lam),denom)
    # At t1, next_id=1, so at most one additional birth and two outcomes
    # of the source survival-by-site Bernoulli. The zero-birth/zero-survivor
    # raw mass is (1-p); normalizer is (1-p)(1+lambda) +p(1+lambda exp(eta)).
    death=[]
    for p0 in b.survival_by_site:
        p=_rat(p0)
        den=add(val((1-p)*(1+lam)),mul(val(p*lam),ex))
        den=add(den,val(p))
        death.append(div(val(1-p),den))
    # Exactly zero entities at t1 -> source marked Janossy is clutter-only.
    empty=((0,1,(),()),())
    z=fixed_world_any_epoch_binary64_subcertificate(model,epochs[1],profile,empty)
    mark=(Q(z['true_fixed_binary_W_density_lower_exact']),Q(z['true_fixed_binary_W_density_upper_exact']))
    if mark[0]<=0:raise Refusal('nonpositive exact-real second-epoch clutter Janossy')
    field=[]
    for f in (0,1):
        field.append(_rat(b.field_initial[f])*sum(map(_rat,b.field_transition[f])))
    if any(v<=0 for v in field):raise Refusal('nonpositive source field mass')
    extent=tuple(tuple(map(_rat,row)) for row in model.extent_initial_by_site)
    # Preserve exact binary-rational row masses; do not falsely renormalize.
    if any(v<=0 for row in extent for v in row):raise Refusal('strict extent positivity required')
    return birth_one,tuple(death),mark,tuple(field),extent


def _t0_likelihood(model,profile,response_interval,site,extent):
    """Interval of exact-real shared-nuisance likelihood at t0 (A=M,B=empty).

    All W dependence enters through r=field dot W. Exponents are monotone in
    r for the PINNED positive gain/rate case; interval endpoints enclose all
    possible beta coordinates. Negative M coefficient handled by interval mul.
    """
    gret=_rat(model.field_return_gain)
    er=exp_interval((gret*response_interval[0],gret*response_interval[1]))
    rho=_rat(profile.shared_state_probability)
    total=val(0)
    for sign,weight in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if not weight:continue
        factors=[]
        for src in ('A','B'):
            p=profile.sensors[src]
            gain=1+sign*_rat(p.relative_count_gain)
            if gain<=0:raise Refusal('nonpositive shared nuisance count gain')
            clutter=_rat(model.observation.sensors[src]['clutter_rate'])
            rate=_rate(model,src,site,extent)
            mean_count=add(val(gain*clutter),mul(val(gain*rate),er))
            void=exp_interval((-mean_count[1],-mean_count[0]))
            if src=='A':
                # Scheduled missing is NOT zero returned marks.
                factor=add(val(1-_rat(p.report_nonempty)),
                     mul(val(_rat(p.report_nonempty)-_rat(p.report_empty)),void))
            else:
                factor=mul(val(_rat(p.report_empty)),void)
            factors.append(_safepos(factor))
        total=add(total,mul(val(weight),mul(*factors)))
    return _safepos(total)


def _spatial(model,response_interval,site):
    b=model.group.base
    a=_rat(b.birth_site[0]);c=_rat(b.birth_site[1]);h=_rat(b.field_motion_gain)
    # Two sites: P(site 1|r) = 1/[1+(a/c) exp(-2*h*r)].
    v=exp_interval((-2*h*response_interval[1],-2*h*response_interval[0]))
    p1=div(val(1),add(val(1),mul(val(a/c),v)))
    if not 0<=p1[0]<=p1[1]<=1:
        raise Refusal('invalid certified spatial softmax interval')
    return p1 if site==1 else sub(val(1),p1)


def _response_for_cell(model,field,k0,k1,den):
    row=model.group.base.field_values[field]
    lows=(Q(k0,den)**2,Q(k1,den)**2)
    highs=(Q(k0+1,den)**2,Q(k1+1,den)**2)
    return (sum((_rat(a)*(lo if a>=0 else hi) for a,lo,hi in zip(row,lows,highs)),Q(0)),
            sum((_rat(a)*(hi if a>=0 else lo) for a,lo,hi in zip(row,lows,highs)),Q(0)))


def _cell_weight_mass(shape,lo,hi):
    terms,norm=shape
    return _cdf_at_y(hi,(terms,norm))-_cdf_at_y(lo,(terms,norm))


def _w_response(model,field,w0lo,w0hi,w1lo,w1hi):
    vals=((w0lo,w0hi),(w1lo,w1hi))
    c=tuple(map(_rat,model.group.base.field_values[field]))
    return (sum((a*(v[0] if a>=0 else v[1]) for a,v in zip(c,vals)),Q(0)),
            sum((a*(v[1] if a>=0 else v[0]) for a,v in zip(c,vals)),Q(0)))


def _integrand_interval(model,profile,pre,w_bounds):
    (birth,death,mark,fieldmass,extent)=pre
    total=val(0)
    for f in (0,1):
        r=_w_response(model,f,*w_bounds)
        field=val(fieldmass[f])
        for site in (0,1):
            sp=_spatial(model,r,site)
            part=val(0)
            for e in (0,1):
                part=add(part,mul(val(extent[site][e]),_t0_likelihood(model,profile,r,site,e)))
            total=add(total,mul(field,mul(death[site],mul(sp,part))))
    return mul(birth,mul(mark,total))


def _cell(model,profile,pre,shapes,k0,k1,den):
    lo0,hi0=Q(k0,den),Q(k0+1,den)
    lo1,hi1=Q(k1,den),Q(k1+1,den)
    beta_mass=_cell_weight_mass(shapes[0],lo0,hi0)*_cell_weight_mass(shapes[1],lo1,hi1)
    if beta_mass<=0:raise Refusal('nonpositive exact Beta-cell mass')
    iv=_integrand_interval(model,profile,pre,(lo0**2,hi0**2,lo1**2,hi1**2))
    return mul(val(beta_mass),iv),beta_mass


def _ideal_q2_stratum(model,profile,pre):
    # Gauss--Legendre on uniform-beta quantiles, mathematically exact nodes
    # enclosed by rational bisection; no SciPy betaincinv assumption.
    rows=[]
    for a,b in model.group.beta_initial:
        r=[]
        for j in (0,1):
            ulo,uhi=ideal_gauss_node_interval(2,j)
            r.append(exact_inverse_beta_bracket(a,b,ulo,uhi,steps=100))
        rows.append(r)
    total=val(0)
    for i in (0,1):
        for j in (0,1):
            bounds=(rows[0][i][0],rows[0][i][1],rows[1][j][0],rows[1][j][1])
            total=add(total,mul(val(Q(1,4)),_integrand_interval(model,profile,pre,bounds)))
    return total


def _grid(model,profile,epochs,den):
    if type(den) is not int or den not in (1,2,4,8,16,32,64):
        raise Refusal('D14 exact dyadic y-grid 1..64 only')
    _validate(model,profile,epochs)
    pre=_pre_constants(model,profile,epochs)
    shapes=tuple(_half_integer_beta_cdf_polynomial(*row) for row in model.group.beta_initial)
    low=Q(0);high=Q(0);mass=Q(0)
    for i in range(den):
        for j in range(den):
            iv,p=_cell(model,profile,pre,shapes,i,j,den)
            low+=iv[0];high+=iv[1];mass+=p
    if mass!=1:raise Refusal('D14 dyadic Beta partition mass not exactly one')
    q2lo,q2hi=_ideal_q2_stratum(model,profile,pre)
    q2diff=max(abs(q2lo-high),abs(q2hi-low))
    if not 0<low<=high:raise Refusal('D14 invalid integrated Janossy enclosure')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_PARTIAL_HISTORY_ONLY',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'beta_partition':'y=sqrt(W), dyadic rational y edges; exact polynomial Beta CDF cell masses',
      'cells_per_axis':den,'certified_cell_count':den*den,
      'exact_beta_probability_partition_sum':str(mass),
      'continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact':str(low),
      'continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_upper_exact':str(high),
      'lower_display':float(low),'upper_display':float(high),
      'ideal_finite_q2_same_history_density_lower_exact':str(q2lo),
      'ideal_finite_q2_same_history_density_upper_exact':str(q2hi),
      'ideal_finite_q2_same_history_density_display':float((q2lo+q2hi)/2),
      'continuous_vs_ideal_q2_one_history_absolute_error_upper_exact':str(q2diff),
      'continuous_vs_ideal_q2_one_history_absolute_error_upper_display':float(q2diff),
      'enclosure_width_exact':str(high-low),'width_display':float(high-low),
      'disjoint_valid_two_epoch_physical_history':True,
      'complete_evidence_density_lower_from_this_stratum_exact':str(low),
      'all_other_history_contributions_nonnegative':True,
      'full_continuous_W_evidence_or_posterior_certified':False,
      'finite_q2_quadrature_bias_certified_for_this_one_stratum_only':True,
      'full_finite_q2_quadrature_bias_certified':False,
      'posterior_claim_allowed':False,
      'physical_calibration_or_deployment_allowed':False}


def source_pinned_one_birth_extinct_interval(model,profile,epochs,den=8):
    return _grid(model,profile,epochs,den)


def _rectangle(model,profile,pre,shapes,a0,b0,a1,b1):
    if not (Q(0)<=a0<b0<=Q(1) and Q(0)<=a1<b1<=Q(1)):
        raise Refusal('adaptive source Beta boxes must partition the unit y square')
    beta_mass=_cell_weight_mass(shapes[0],a0,b0)*_cell_weight_mass(shapes[1],a1,b1)
    if beta_mass<=0:raise Refusal('positive exact adaptive Beta box required')
    iv=_integrand_interval(model,profile,pre,(a0*a0,b0*b0,a1*a1,b1*b1))
    return mul(val(beta_mass),iv),beta_mass


def source_pinned_adaptive_stratum(model,profile,epochs,leaf_budget=64):
    """Proof-preserving greedy dyadic rectangular refinement.

    Heap priority uses floating heuristics *only to choose the next cell*;
    every reported enclosure and cell mass uses exact Fraction arithmetic.
    Ties broken deterministically. All final leaves partition [0,1]^2.
    """
    if type(leaf_budget) is not int or leaf_budget not in (1,2,4,8,16,32,64,128,256,512):
        raise Refusal('D14 finite adaptive dyadic leaf budget required')
    _validate(model,profile,epochs)
    pre=_pre_constants(model,profile,epochs)
    shapes=tuple(_half_integer_beta_cdf_polynomial(*row) for row in model.group.beta_initial)
    def make(a0,b0,a1,b1):
        iv,mass=_rectangle(model,profile,pre,shapes,a0,b0,a1,b1)
        return (a0,b0,a1,b1,iv,mass)
    root=make(Q(0),Q(1),Q(0),Q(1))
    serial=0;queue=[(-float(root[4][1]-root[4][0]),serial,root)]
    total_lo,total_hi=root[4];mass=root[5]
    for serial in range(1,leaf_budget):
        _,_,old=heappop(queue)
        a0,b0,a1,b1,old_iv,old_mass=old
        # Split along axis expected to give the larger response contraction.
        # This heuristic has no bearing on inclusion validity.
        s0=float((b0*b0-a0*a0))*1.0
        s1=float((b1*b1-a1*a1))*0.5
        # Restrict dyadic depth in each coordinate: exact Fraction numerator
        # complexity must not explode from repeatedly subdividing one tail.
        d0=(b0-a0).denominator; d1=(b1-a1).denominator
        if d0>=64:s0=-1.0
        if d1>=64:s1=-1.0
        if s0<0 and s1<0:raise Refusal('D14 adaptive dyadic depth cap reached')
        if s0>=s1:
            mid=(a0+b0)/2
            new=(make(a0,mid,a1,b1),make(mid,b0,a1,b1))
        else:
            mid=(a1+b1)/2
            new=(make(a0,b0,a1,mid),make(a0,b0,mid,b1))
        total_lo=total_lo-old_iv[0]+sum((x[4][0] for x in new),Q(0))
        total_hi=total_hi-old_iv[1]+sum((x[4][1] for x in new),Q(0))
        mass=mass-old_mass+sum((x[5] for x in new),Q(0))
        for j,entry in enumerate(new):
            heappush(queue,(-float(entry[4][1]-entry[4][0]),2*serial+j,entry))
    # Independent summation over final disjoint boxes ensures the update
    # recurrence has not drifted; never trust heap selection for correctness.
    audit_lo=sum((x[2][4][0] for x in queue),Q(0))
    audit_hi=sum((x[2][4][1] for x in queue),Q(0))
    audit_mass=sum((x[2][5] for x in queue),Q(0))
    if (audit_mass,mass)!=(Q(1),Q(1)) or (audit_lo,audit_hi)!=(total_lo,total_hi):
        raise Refusal('adaptive Beta leaf partition/accumulator validation failed')
    if not 0<total_lo<=total_hi:raise Refusal('adaptive stratum enclosure not strictly positive')
    q2lo,q2hi=_ideal_q2_stratum(model,profile,pre)
    q2diff=max(abs(q2lo-total_hi),abs(q2hi-total_lo))
    from .e7_e3g_d4_two_epoch_reference import empty_population_path_evidence_floor
    emptyfloor=Q(empty_population_path_evidence_floor(model,epochs,profile)['joint_evidence_density_lower_exact'])
    if emptyfloor<=0:raise Refusal('previous independent zero-birth witness invalid')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_PARTIAL_HISTORY_ONLY',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([e.to_dict() for e in epochs]),
        'integration_mode':'adaptive-largest-certified-gap dyadic y=sqrt(W) rectangles',
        'adaptive_leaf_budget':leaf_budget,'certified_final_leaf_count':len(queue),
        'exact_beta_probability_partition_sum':str(audit_mass),
        'continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact':str(total_lo),
        'continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_upper_exact':str(total_hi),
        'lower_display':float(total_lo),'upper_display':float(total_hi),
        'enclosure_width_exact':str(total_hi-total_lo),'width_display':float(total_hi-total_lo),
        'ideal_finite_q2_same_history_density_lower_exact':str(q2lo),
        'ideal_finite_q2_same_history_density_upper_exact':str(q2hi),
        'continuous_vs_ideal_q2_one_history_absolute_error_upper_exact':str(q2diff),
        'continuous_vs_ideal_q2_one_history_absolute_error_upper_display':float(q2diff),
        'inherited_independent_zero_birth_evidence_floor_exact':str(emptyfloor),
        'improved_global_evidence_lower_from_TWO_DISJOINT_HISTORIES_exact':str(emptyfloor+total_lo),
        'improved_global_evidence_lower_display':float(emptyfloor+total_lo),
        'additional_partial_history_evidence_fraction_of_old_floor_display':float(total_lo/emptyfloor),
        'dyadic_bin_masses_exact_polynomial_in_sqrt_W':True,
        'Gaussian_Poisson_exp_and_spatial_softmax_exact_rational_enclosed':True,
        'all_field_site_extent_nuisance_strata_summed':True,
        'structural_event':'one birth at t0, extinction and zero birth at t1',
        'disjoint_valid_two_epoch_physical_history':True,
        'complete_evidence_error_or_conditional_posterior_certified':False,
        'full_continuous_W_vs_q2_bias_certified':False,
        'continuous_W_vs_q2_bias_only_for_this_stratum':True,
        'source_binary64_arithmetic_or_real_sensor_calibration_qualified':False,
        'mandatory_abstention':True}
