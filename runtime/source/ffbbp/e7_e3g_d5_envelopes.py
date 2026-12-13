"""E7/E3G-D5: exact-real marked-evidence UPPER and bounded posterior slices.

This is an additive, deliberately non-promoting research calculation. Every
numeric interval here is exact Fraction, including Taylor remainder enclosures
for exp, pi and Gaussian normalization. The full interacting two-epoch B017
population law is assumed normalized; we do not replace its transitions.

A posterior lower bound on the zero-birth physical-history EVENT follows from
an exact-rational prior*Janossy witness lower and an independently justified
all-world observation-density upper. This is NOT a bound on the rounded q2
posterior, nor a tight full-model posterior approximation, nor evidence of
physical source calibration. Requires source-frozen 2 epoch 2 sensor profile.
"""
from __future__ import annotations

from fractions import Fraction as F
from math import factorial
from typing import Mapping

from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile
from .e7_e3g_d4_two_epoch_reference import _admit, empty_population_path_evidence_floor
from .e7_e3g_d_gaussian_interval import _rat, _exp_real_bounds, gaussian_density

SCHEMA = 'FFBBP_E7_E3G_D5_EXACT_REAL_MARKED_POSTERIOR_EVENT_ENVELOPE_V1'


def _positive(x, desc):
    if not isinstance(x, F) or x<=0:
        raise Refusal(desc+' must be positive exact rational')
    return x


def exact_source_observation_upper(model:GaussianGroupBridgeModel,
                                   epochs:tuple[SelectedGaussianEpoch,...],
                                   profile:SelectedGaussianProfile):
    """Source-model-wide positive upper on P(Y[0:2]|any admissible G,W).

    The bound is *pointwise Janossy-density* for scalar marked observations.
    Gaussian component means/covariances are from the entire finite E3/G
    catalogue and all three shared sign values; no source W/path is given.
    For m observed marks, use both e^{-lambda_min}lambda_max^m and
    sup_{lambda>=0} e^{-lambda}lambda^m=(m/e)^m. Choosing smaller rigorous
    upper bounds is valid, and includes all Poisson origin allocations.
    """
    _admit(model,profile,epochs,1)
    if model.observation.M != 1 or len(epochs)!=2:
        raise Refusal('D5 upper bound requires scalar Gaussian marks, 2 epochs')
    b=model.group.base
    response_max=max(sum(abs(_rat(a)) for a in f) for f in b.field_values)
    max_return_exp=_exp_real_bounds(abs(_rat(model.field_return_gain))*response_max)[1]
    total_upper=F(1)
    entries=[]
    for ep in epochs:
        epoch_upper=F(1)
        for op in sorted(ep.epoch.opportunities,key=lambda op:op.sensor_id):
            s=model.observation.sensors[op.sensor_id]
            prm=profile.sensors[op.sensor_id]
            r0,rp=_rat(prm.report_empty),_rat(prm.report_nonempty)
            eta=_rat(prm.relative_count_gain)
            c=_rat(s['clutter_rate'])
            if not 0<=eta<1 or c<0:
                raise Refusal('D5 source intensity positivity and bounded gain required')
            lam_min=(1-eta)*c
            rmax=max(map(_rat,s['rates']),default=F(0))
            lam_max=(1+eta)*(c+F(b.max_live)*rmax*max_return_exp)
            if lam_max>24:raise Refusal('D5 Poisson total intensity bound >24 requires new proof')
            qlo=_exp_real_bounds(-lam_max)[0]
            qhi=_exp_real_bounds(-lam_min)[1]
            status=ep.status(op.sensor_id)
            if status=='UNAVAILABLE':
                u=F(1)
                method='exogenous unscheduled, factor one'
            elif status=='SCHEDULED_MISSING':
                # P(M|lambda)=1-r+ +(r+-r0)*exp(-lambda).
                # Increasing/decreasing linear function of q0: upper at an endpoint.
                coeff=rp-r0
                u=F(1)-rp+coeff*(qhi if coeff>=0 else qlo)
                method='exact-rational affine missingness over source Poisson void interval'
            elif status=='ACTIVE':
                m=len(op.marks)
                if m>2 or any(len(mark)!=1 for mark in op.marks):
                    raise Refusal('D5 at most two scalar source marks')
                if m==0:
                    u=r0*qhi
                    method='empty-return upper via guaranteed minimum clutter intensity'
                else:
                    hprod=F(1)
                    for mark in op.marks:
                        h=F(0)
                        for sign in (-1,0,1):
                            bias=sign*_rat(prm.mark_bias[0])
                            h=max(h,gaussian_density(mark[0],_rat(s['clutter_mean'][0])+bias,
                                                     s['clutter_covariance'][0][0])[1])
                            for mean,cov in zip(s['means'],s['covariances']):
                                h=max(h,gaussian_density(mark[0],_rat(mean[0])+bias,cov[0][0])[1])
                        if h<=0:raise Refusal('invalid Gaussian catalogue density upper')
                        hprod*=h
                    # Factor exp(-lambda) prod_i Σ_k lambda_k gaussian_ki
                    # <= hprod exp(-lambda) lambda^m, since sum_k rates=lambda.
                    # Both lambda_min <= lambda <= lambda_max apply to all G,W,U.
                    simple=_exp_real_bounds(-lam_min)[1]*lam_max**m
                    peak=_exp_real_bounds(-F(m))[1]*F(m)**m
                    u=rp*hprod*min(simple,peak)
                    method='Gaussian catalogue maxima times Poisson total-rate/peak envelope'
            else:raise Refusal('D5 refuses unknown selected source status')
            if u<=0:raise Refusal('nonpositive source upper; refuse posterior')
            epoch_upper*=u
            entries.append({'epoch':ep.epoch.epoch,'source':op.sensor_id,
                'status':status,'marks':len(op.marks),'upper_exact':str(u),
                'upper_display':float(u),'proof':method})
        total_upper*=epoch_upper
    if total_upper<=0:raise Refusal('cannot establish nonzero upper')
    return {'source_factors':entries,'joint_evidence_density_upper_exact':str(total_upper),
            'joint_evidence_density_upper_display':float(total_upper),
            'applies_to_continuous_W_and_ideal_normalized_q_grid':True,
            'is_bounded_real_sensor_likelihood':False}


def posterior_zero_birth_event_envelope(model,epochs,profile):
    """Exact-real posterior P(no births at both epochs | fixed marked Y).

    For source model: 0 < N_B_lower <= P(Y,B) <= P(Y) <= U_Y. Thus
    P(B|Y)>=N_B_lower/U_Y; denominator positivity is established by D4.
    This is a *categorical event* bound, NOT a closeness certificate between
    continuous-W and source binary64 finite-grid posterior outputs.
    """
    upper=exact_source_observation_upper(model,epochs,profile)
    path=empty_population_path_evidence_floor(model,epochs,profile)
    numerator_lower=F(path['joint_evidence_density_lower_exact'])
    denom_upper=F(upper['joint_evidence_density_upper_exact'])
    if numerator_lower<=0 or denom_upper<=0 or numerator_lower>denom_upper:
        raise Refusal('D5 inconsistent full-likelihood evidence bounds')
    lower=numerator_lower/denom_upper
    if not 0<lower<=1:raise Refusal('D5 exact posterior event bracket invalid')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY',
        'decision':'ABSTAIN_NUMERIC_TRANSITION_AND_MARKED_QUADRATURE_UNCERTIFIED',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([x.to_dict() for x in epochs]),
        'zero_birth_joint_numerator_lower_exact':str(numerator_lower),
        'all_world_evidence_upper_exact':str(denom_upper),
        'zero_birth_two_epoch_posterior_lower_exact':str(lower),
        'zero_birth_two_epoch_posterior_lower_display':float(lower),
        'at_least_one_birth_posterior_upper_exact':str(1-lower),
        'at_least_one_birth_posterior_upper_display':float(1-lower),
        'measurement_upper':upper,
        'source_real_exact_source_normalized_law_only':True,
        'ideal_continuous_W_and_normalized_q_grid_covered':True,
        'rounded_source_two_epoch_q2_posterior_error_certified':False,
        'source_transition_binary64_all_arcs_certified':False,
        'physical_sources_calibrated':False,
        'real_world_causal_group_detection':False}


def finite_partition_interval_posterior(terms:list[dict], *, expected_count:int):
    """Exact algebra for a COMPLETE, already proved positive interval path ledger.

    This does not generate missing transition factor certificates: callers must
    independently establish that every path weight is enclosed by [lo,hi].
    The returned bounds are conditional on that explicit mathematical premise.
    """
    if type(expected_count)!=int or expected_count<=0 or not isinstance(terms,list) or len(terms)!=expected_count:
        raise Refusal('complete finite reference path count required; no partial ledger')
    seen=set(); nums=[F(0),F(0)]; highs=[F(0),F(0)]
    for t in terms:
        if not isinstance(t,dict) or set(t)!={'id','event','lower','upper'}:
            raise Refusal('exact complete path envelope schema required')
        if type(t['id'])!=str or not t['id'] or t['id'] in seen or type(t['event'])!=bool:
            raise Refusal('unique path ID and actual boolean event required')
        seen.add(t['id'])
        try:lo=F(t['lower']);hi=F(t['upper'])
        except (TypeError,ValueError,ZeroDivisionError) as exc:raise Refusal('invalid rational path factor') from exc
        if lo<0 or hi<lo:raise Refusal('nonnegative outward path interval required')
        j=int(t['event']);nums[j]+=lo;highs[j]+=hi
    if nums[0]+nums[1]<=0 or highs[0]+highs[1]<=0:
        raise Refusal('positive lower joint evidence required')
    nlo,nhi=nums[1],highs[1]
    zlo,zhi=nums[0],highs[0]
    lower=nlo/(nlo+zhi) if nlo+zhi else F(0)
    upper=nhi/(nhi+zlo) if nhi+zlo else F(1)
    if not 0<=lower<=upper<=1:
        raise Refusal('inconsistent posterior interval')
    return {'schema':'FFBBP_D5_EXACT_RATIONAL_COMPLETE_PATH_POSTERIOR_TRANSFER_V1',
        'lower_exact':str(lower),'upper_exact':str(upper),
        'completeness_is_a_required_external_proof_obligation':True,
        'source_all_1153156_arcs_have_bounds':False,
        'claim':'SOFT_ONLY','decision':'ABSTAIN_EXCEPT_TOY_CERTIFIED_LEDGER'}


def _count_conditioned_epoch_upper(model,ep,profile,n):
    """Supremum of the selected Janossy across all G,W with exactly n live.

    The one shared U sign is integrated ONCE. Spatial/extent/field unknowns
    disappear into a finite catalogue max; no false conditional independence of
    sources is assumed after nuisance marginalization.
    """
    if type(n) is not int or n not in (0,1,2):
        raise Refusal('D5 live count 0..2 only')
    b=model.group.base
    mf=max(sum(abs(_rat(x)) for x in row) for row in b.field_values)
    gl=_rat(model.field_return_gain)
    emin=_exp_real_bounds(-abs(gl)*mf)[0]
    emax=_exp_real_bounds(abs(gl)*mf)[1]
    rho=_rat(profile.shared_state_probability)
    epoch=F(0)
    for sign,prob in ((0,F(1)-rho),(-1,rho/2),(1,rho/2)):
        if prob<=0:continue
        cond=F(1)
        for op in ep.epoch.opportunities:
            status=ep.status(op.sensor_id)
            cat=model.observation.sensors[op.sensor_id]
            prm=profile.sensors[op.sensor_id]
            gain=F(1)+sign*_rat(prm.relative_count_gain)
            if gain<=0:raise Refusal('source sign gain not positive')
            c=_rat(cat['clutter_rate'])
            rmin=min(map(_rat,cat['rates']),default=F(0))
            rmax=max(map(_rat,cat['rates']),default=F(0))
            lmin=gain*(c+n*rmin*emin)
            lmax=gain*(c+n*rmax*emax)
            if not 0<=lmin<=lmax<=24:raise Refusal('outside count-conditional intensity certificate domain')
            qmin=_exp_real_bounds(-lmax)[0]
            qmax=_exp_real_bounds(-lmin)[1]
            r0=_rat(prm.report_empty);rp=_rat(prm.report_nonempty)
            if status=='UNAVAILABLE':
                u=F(1)
            elif status=='SCHEDULED_MISSING':
                bcoef=rp-r0
                u=1-rp+bcoef*(qmax if bcoef>=0 else qmin)
            elif status=='ACTIVE':
                m=len(op.marks)
                if m==0:u=r0*qmax
                else:
                    if m>2 or any(len(mark)!=1 for mark in op.marks):
                        raise Refusal('source supports at most 2 scalar marks for D5')
                    hs=F(1)
                    for mark in op.marks:
                        h=gaussian_density(mark[0],_rat(cat['clutter_mean'][0])+
                                           sign*_rat(prm.mark_bias[0]),
                                           cat['clutter_covariance'][0][0])[1]
                        for mean,var in zip(cat['means'],cat['covariances']):
                            h=max(h,gaussian_density(mark[0],_rat(mean[0])+
                                                sign*_rat(prm.mark_bias[0]),var[0][0])[1])
                        hs*=h
                    x=max(lmin,min(F(m),lmax))
                    u=rp*hs*x**m*_exp_real_bounds(-x)[1]
            else:raise Refusal('invalid source status')
            if u<=0:raise Refusal('invalid source observation envelope')
            cond*=u
        epoch+=prob*cond
    if not epoch>0:raise Refusal('no positive source likelihood supremum')
    return epoch


def _exact_population_unnormalized_rows(b,sites,groups,everborn):
    """Source B016 joint S,k support with outward rational Gibbs exponentials.

    e^-lambda cancels from the normalized Poisson mass. Each term is an
    outward lower/upper enclosure for Bernoulli(survival)*lambda^k/k!
    * exp(gamma*(choose(new_count,2)+old_surviving_group_pairs)).
    """
    from itertools import product
    n=len(sites)
    if not 0<=n<=2 or type(everborn)!=int or n>everborn or everborn>2:
        raise Refusal('restricted first-epoch old state cardinalities only')
    lam=_rat(b.birth_rate);gamma=_rat(b.population_coupling)
    rows=[]
    for mask in product((0,1),repeat=n):
        survivor_ids=tuple(i for i,m in enumerate(mask) if m)
        surv=F(1)
        for site,m in zip(sites,mask):
            p=_rat(b.survival_by_site[site]);surv*=p if m else F(1)-p
        if not surv:continue
        allowed_births=min(b.max_births_per_epoch, b.max_live-len(survivor_ids),
                           b.max_ever_born-everborn)
        for k in range(allowed_births+1):
            birth=lam**k/F(factorial(k))
            if not birth:continue
            newborn_count=len(survivor_ids)+k
            old_pairs=sum((len(set(group)&set(survivor_ids))*(len(set(group)&set(survivor_ids))-1)//2)
                          for group in groups)
            potential=gamma*(newborn_count*(newborn_count-1)//2+old_pairs)
            exp_lo,exp_hi=_exp_real_bounds(potential)
            rows.append((newborn_count, surv*birth*exp_lo, surv*birth*exp_hi))
    if not rows or sum(v for n,v,w in rows)<=0:
        raise Refusal('empty population transition support')
    return rows


def _population_weighted_upper(rows, cardinality_upper):
    denlo=sum(lo for n,lo,hi in rows)
    numhi=sum(hi*cardinality_upper[n] for n,lo,hi in rows)
    if denlo<=0:raise Refusal('population normalizer no positive lower')
    return numhi/denlo


def structural_cardinality_evidence_upper(model,epochs,profile):
    """Sharper full two-epoch Janossy density bound, no W approximation.

    Initial B016 birth-count law is exact (up to outward rational Taylor
    enclosures). For each possible first count, maximize the *normalized*
    second-epoch count-conditional observation expectation across all old
    site and partition configurations. Conditional spatial/field/W distributions
    integrate to one; worst-case spatial/group is an upper and never asserts
    that a hidden entity is at a particular site. This is a valid upper for
    continuous-W B017 and every ideal normalized finite quantile grid.
    """
    from itertools import product
    _admit(model,profile,epochs,1)
    b=model.group.base
    y0={n:_count_conditioned_epoch_upper(model,epochs[0],profile,n) for n in (0,1,2)}
    y1={n:_count_conditioned_epoch_upper(model,epochs[1],profile,n) for n in (0,1,2)}
    init=_exact_population_unnormalized_rows(b,(),(),0)
    initden=sum(lo for n,lo,hi in init)
    if initden<=0:raise Refusal('initial structural population normalizer invalid')
    result=F(0);record=[]
    for n in (0,1,2):
        first_upper=sum(hi for nn,lo,hi in init if nn==n)/initden
        if not first_upper:continue
        # n=2 partitions of identities 0,1; n=0/1 unique partition.
        configurations=[()] if n==0 else [((0,),)] if n==1 else [((0,),(1,)),((0,1),)]
        worst=F(0)
        for sites in product(range(b.site_count),repeat=n):
            for groups in configurations:
                trans=_exact_population_unnormalized_rows(b,sites,groups,n)
                bound=_population_weighted_upper(trans,y1)
                worst=max(worst,bound)
        term=first_upper*y0[n]*worst
        result+=term
        record.append({'n_first':n,'first_count_probability_upper_exact':str(first_upper),
                       'first_likelihood_upper_exact':str(y0[n]),
                       'worst_second_conditional_upper_exact':str(worst),
                       'joint_contribution_upper_exact':str(term)})
    if result<=0:raise Refusal('nonpositive structural evidence upper')
    return {'schema':'FFBBP_D5_STRUCTURAL_COUNT_MARKED_JANOSSY_UPPER_V1',
        'evidence_upper_exact':str(result),'evidence_upper_display':float(result),
        'source_model_sha256':model.model_digest,
        'observations_sha256':digest([e.to_dict() for e in epochs]),
        'conditional_epoch_count_upper':{str(t):{str(n):str(x) for n,x in xx.items()}
                                  for t,xx in enumerate((y0,y1))},
        'first_epoch_count_contribution_envelopes':record,
        'covers_actual_two_entity_B017_prior_and_all_continuous_W_states':True,
        'source_binary64_error_certified':False,'decision':'ABSTAIN'}


def sharpened_zero_birth_posterior_envelope(model,epochs,profile):
    base=posterior_zero_birth_event_envelope(model,epochs,profile)
    structural=structural_cardinality_evidence_upper(model,epochs,profile)
    global_upper=F(base['all_world_evidence_upper_exact'])
    upper=min(global_upper,F(structural['evidence_upper_exact']))
    numlo=F(base['zero_birth_joint_numerator_lower_exact'])
    if not 0<numlo<=upper:
        raise Refusal('new structural upper contradicts exact-rational no-birth history lower')
    lower=numlo/upper
    base['simple_upper_evidence_exact']=str(global_upper)
    base['all_world_evidence_upper_exact']=str(upper)
    base['all_world_evidence_upper_display']=float(upper)
    base['zero_birth_two_epoch_posterior_lower_exact']=str(lower)
    base['zero_birth_two_epoch_posterior_lower_display']=float(lower)
    base['at_least_one_birth_posterior_upper_exact']=str(1-lower)
    base['at_least_one_birth_posterior_upper_display']=float(1-lower)
    base['structural_count_upper']=structural
    base['uses_structural_count_weighted_envelope']=True
    return base


def from_observation_only_scenario(scenario):
    """Admit only the inherited source-owned Phase-B model/observation contract.

    No oracle paths, private truth, guessed calibration or extra run directives.
    An indicated quadrature order is NOT used to compute these exact-real
    population bounds; every ideal normalized q1..3 and true continuous W are
    covered by the same distributional inequalities.
    """
    if (not isinstance(scenario,dict) or set(scenario)!={
        'schema','research_claim','model','profile','epochs','quadrature_order'} or
        scenario.get('schema')!='FFBBP_E7_E3G_B_INPUT_V1' or
        scenario.get('research_claim')!='SOFT_ONLY' or
        type(scenario.get('quadrature_order'))!=int or
        scenario['quadrature_order'] not in (1,2,3)):
        raise Refusal('D5 requires exact source observation-only Phase-B scenario')
    try:
        model=GaussianGroupBridgeModel.from_dict(scenario['model'])
        profile=SelectedGaussianProfile.from_dict(scenario['profile'])
        epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in scenario['epochs'])
    except (KeyError,TypeError,ValueError) as exc:
        raise Refusal('D5 source schema/observation invalid') from exc
    return sharpened_zero_birth_posterior_envelope(model,epochs,profile)
