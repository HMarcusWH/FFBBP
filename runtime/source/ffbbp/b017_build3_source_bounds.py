"""Build 3: narrow exact-rational B017 source-law assurance (PRIVATE/SOFT_ONLY).

Applies ONLY to the immutable D24R C06 and C08 cases. Proves a strictly
positive *mathematical exact-real* evidence submeasure by restricting to the
no-birth-at-either-epoch histories. It does not bound binary64 evaluation error.

Separately brackets initial two-node Beta(2,2) and Beta(5/2,2) inverse CDF
nodes for the exact Gauss-Legendre uniform nodes by rational inequalities.
This does NOT certify survival-conditioned Beta shapes or full quadrature error.

Mathematical premises: input float values are interpreted as exact dyadic
rationals; exp(x) <= 1/(1-x) for 0<=x<1, exp(-x)>=1-x for x>=0,
0<pi<4, exact source normalized field/Gibbs/site/extent laws. The report
never promotes an empirical, model identification, or operational claim.
"""
from __future__ import annotations

from fractions import Fraction as Q
from math import isqrt, isfinite
from pathlib import Path
import hashlib
import json

from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile
from .e7_e3g_population_quadrature import beta_quantiles, unit_gauss

PROTOCOL_SHA = 'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
MODEL = 'cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE = '4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
CASE_SHAS = {'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
             'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'}
M = 10**70
NODE_RADIUS = Q(1,10**13)


def dyadic(value):
    if type(value) not in (int,float) or not isfinite(float(value)):
        raise Refusal('nonfinite exact dyadic input')
    return Q.from_float(float(value))


def admitted_case(protocol: str | Path, case_id: str):
    if case_id not in CASE_SHAS:
        raise Refusal('Build3 unadmitted case')
    raw=Path(protocol).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('Build3 frozen source bytes invalid')
    data=json.loads(raw)
    if data.get('pre_execution_digest')!='5a2058d33630e36eaf334c17d44f4e7b08eff5ac3f0f1fe48c2c316829a53dd8':
        raise Refusal('Build3 frozen pre-execution digest invalid')
    records=[x for x in data['cases'] if x['id']==case_id]
    if len(records)!=1:raise Refusal('Build3 missing/duplicate case')
    c=records[0]
    m=GaussianGroupBridgeModel.from_dict(c['model'])
    p=SelectedGaussianProfile.from_dict(c['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in c['epochs'])
    if (m.model_digest,digest(p.to_dict()),digest([e.to_dict() for e in epochs]))!=(MODEL,PROFILE,CASE_SHAS[case_id]):
        raise Refusal('Build3 changed model, profile or observation')
    if len(epochs)!=2 or [e.epoch.epoch for e in epochs]!=[0,1]:
        raise Refusal('Build3 requires two epochs')
    schedule0=epochs[0].scheduled_missing_sensors
    if schedule0!=('A',) or epochs[0].status('B')!='ACTIVE' or len(epochs[0].epoch.opportunities[1].marks)!=0:
        raise Refusal('Build3 initial selection law wrong')
    if epochs[1].status('A')!='ACTIVE' or len(epochs[1].epoch.opportunities[0].marks)!=0:
        raise Refusal('Build3 second-epoch A selection wrong')
    if case_id.startswith('C06'):
        if epochs[1].status('B')!='UNAVAILABLE' or epochs[1].scheduled_missing_sensors or epochs[1].epoch.opportunities[1].marks:
            raise Refusal('Build3 C06 missingness changed')
    else:
        if epochs[1].status('B')!='ACTIVE' or epochs[1].scheduled_missing_sensors or epochs[1].epoch.opportunities[1].marks!=((-0.25,),):
            raise Refusal('Build3 C08 marked likelihood changed')
    return c,m,p,epochs


def sqrt_interval(x:Q,scale=M):
    """Exact integer proof: lower**2 <= x < upper**2."""
    if not isinstance(x,Q) or x<0 or not isinstance(scale,int) or scale<=0:
        raise Refusal('invalid square-root interval')
    k=isqrt((x.numerator*scale*scale)//x.denominator)
    lo=Q(k,scale);hi=Q(k+1,scale)
    if not (lo*lo<=x<hi*hi):raise Refusal('square-root certificate invalid')
    return lo,hi


def exact_uniform_u_bounds():
    slo,shi=sqrt_interval(Q(3))
    invlo,invhi=1/shi,1/slo
    return (((1-invhi)/2,(1-invlo)/2), ((1+invlo)/2,(1+invhi)/2))


def beta_cdf_interval(shape,x:Q):
    """Exact rational B(2,2), or sqrt enclosure of B(5/2,2)."""
    if not isinstance(x,Q) or x<0 or x>1:raise Refusal('CDF input outside [0,1]')
    if shape==(Q(2),Q(2)):
        c=x*x*(3-2*x)
        return c,c
    if shape==(Q(5,2),Q(2)):
        slo,shi=sqrt_interval(x)
        # F(x)=x^(5/2) (7-5x)/2, with 7-5x>=2.
        fact=x*x*(7-5*x)/2
        return fact*slo,fact*shi
    raise Refusal('unproved Beta CDF shape')


def initial_quantile_certificates(model):
    """Checks 4 unique newborn coordinate nodes against exact algebraic u."""
    shapes=tuple(tuple(dyadic(x) for x in pair) for pair in model.group.beta_initial)
    if shapes!=((Q(2),Q(2)),(Q(5,2),Q(2))):
        raise Refusal('initial beta shape not in proved analytic CDF family')
    nodes,weights=unit_gauss(2)
    if len(nodes)!=2 or tuple(weights)!=(0.5,0.5):raise Refusal('two-node quadrature weights changed')
    # Source's INITIAL Beta quantile routine: 4 cartesian combinations.
    rows=beta_quantiles(model,None,0,2)
    reported=(tuple(sorted({w[0] for w,p in rows})),tuple(sorted({w[1] for w,p in rows})))
    if len(rows)!=4 or any(len(x)!=2 for x in reported):
        raise Refusal('initial quantile support changed')
    u_exact=exact_uniform_u_bounds()
    certificates=[]
    for d,shape in enumerate(shapes):
        for i,w in enumerate(reported[d]):
            center=Q.from_float(w)
            lo=center-NODE_RADIUS;hi=center+NODE_RADIUS
            if not 0<lo<center<hi<1:raise Refusal('initial quantile out of interior')
            flo=flo_l,flo_u=beta_cdf_interval(shape,lo)
            fhi=fhi_l,fhi_u=beta_cdf_interval(shape,hi)
            ul,uu=u_exact[i]
            if not (flo_u<ul<=uu<fhi_l):
                raise Refusal('analytic CDF cannot prove initial quantile bracket')
            if not (lo<center<hi):raise Refusal('source quantile outside bracket')
            certificates.append({'coordinate':d,'node_index':i,'shape':[str(x) for x in shape],
                'source_beta_quantile_float':w,'source_uniform_u_float':nodes[i],
                'proved_abs_error_upper':str(NODE_RADIUS),
                'lower_bracket':str(lo),'upper_bracket':str(hi),
                'CDF_lower_hi_lt_exact_u_lower':True,'CDF_upper_lo_gt_exact_u_upper':True})
    return certificates


def no_birth_evidence_floor(case_id,c,model,profile):
    """A positive exact-real submeasure; never claims float/continuum error."""
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch,base.site_count,len(base.field_initial))!=(2,2,2,2,2):
        raise Refusal('not frozen B017 small-world cap')
    field_rows=(base.field_initial,*base.field_transition)
    if not all(abs(sum(dyadic(v) for v in row)-1) < Q(1,10**12) for row in field_rows):
        raise Refusal('field rows outside frozen stochastic normalization tolerance')
    # Use one permitted F0 -> F0 path. Normalize its exact rational
    # frozen dyadic potentials independently (the source float rows sum to 1
    # only within the declared 1e-12 tolerance). This is an explicit
    # mathematical model premise, not a binary64 execution guarantee.
    f0=dyadic(base.field_initial[0])/sum(dyadic(v) for v in base.field_initial)
    t00=dyadic(base.field_transition[0][0])/sum(dyadic(v) for v in base.field_transition[0])
    field_path=f0*t00
    if not 0<field_path<1:raise Refusal('invalid positive field path')
    b=dyadic(base.birth_rate);coupling=dyadic(base.population_coupling)
    if not 0<=coupling<1 or b<=0:raise Refusal('Gibbs/population bound inapplicable')
    # The common Poisson exp(-b) cancels from the Gibbs-normalized birth score.
    # With no extant entities, weights for k=0,1,2 are 1,b,(b²/2)*exp(coupling).
    # exp(coupling) <= 1/(1-coupling) from its nonnegative Taylor series.
    population_normalizer_upper=1+b+b*b/(2*(1-coupling))
    pop_no_birth_lower=1/population_normalizer_upper
    if not 0<pop_no_birth_lower<1:raise Refusal('positive normalized population bound absent')
    sensors=c['model']['observation']['sensors']
    prof=c['profile']['sensors']
    A=prof['A'];B=prof['B']
    def gap_report(z):return min(1-dyadic(z['report_empty']),1-dyadic(z['report_nonempty']))
    def gain(z):return dyadic(z['relative_count_gain'])
    def clutter(s):return dyadic(s['clutter_rate'])
    def empty_floor(s,z):
        # P(active empty|no births,U) = r_empty*exp(-clutter*(1+U*gain)).
        val=1-clutter(s)*(1+gain(z))
        if val<=0:raise Refusal('linear exp lower bound vacuous')
        return dyadic(z['report_empty'])*val
    initial_missing=gap_report(A)
    initial_B=empty_floor(sensors['B'],B)
    terminal_A=empty_floor(sensors['A'],A)
    factors={'t0_A_scheduled_missing':initial_missing,'t0_B_active_empty':initial_B,'t1_A_active_empty':terminal_A}
    if case_id.startswith('C06'):
        factors['t1_B_unscheduled_unavailable']=Q(1)
    else:
        mark=dyadic(c['epochs'][1]['epoch']['opportunities'][1]['marks'][0][0])
        mu=dyadic(sensors['B']['clutter_mean'][0]);bias=dyadic(B['mark_bias'][0])
        variance=dyadic(sensors['B']['clutter_covariance'][0][0])
        if variance<=0:raise Refusal('invalid clutter Gaussian covariance')
        # pi<4. Integer K²>8*variance=2*4*variance gives 1/sqrt(2*pi*variance)>1/K.
        denom=1
        while Q(denom*denom)<=8*variance:denom+=1
        x=(abs(mark-mu)+abs(bias))**2/(2*variance)
        density_lower=(1-x)/denom
        if not 0<density_lower:raise Refusal('Gaussian lower bound vacuous')
        # Source case one mark: clutter is a legal origin; its contribution is
        # r_nonempty*exp(-clutter*g)*clutter*g*N(y;mu+U*bias,var).
        factors['t1_B_one_mark_clutter_origin']=(dyadic(B['report_nonempty'])
           *(1-clutter(sensors['B'])*(1+gain(B)))
           *clutter(sensors['B'])*(1-gain(B))*density_lower)
    if any(q<=0 for q in factors.values()):raise Refusal('no-birth witness factor nonpositive')
    lower=pop_no_birth_lower*pop_no_birth_lower*field_path
    for q in factors.values():lower*=q
    if lower<=0 or lower>=1:raise Refusal('unexpected evidence floor')
    return {'positive_evidence_lower_exact':str(lower),'positive_evidence_lower_decimal':float(lower),
       'population_no_birth_one_epoch_lower_exact':str(pop_no_birth_lower),
       'field_F0_to_F0_normalized_path_mass_exact':str(field_path),
       'Gibbs_no_birth_normalizer_upper_exact':str(population_normalizer_upper),
       'factors_exact':{k:str(v) for k,v in factors.items()},
       'witness':'NO_BIRTH_EPOCH0_AND_EPOCH1; CLUTTER_ORIGIN_FOR_C08_B_MARK',
       'physical_epochs':2,'transitions':1,
       'source_real_law_evidence_floor_proved_under_stated_inequalities':True,
       'source_binary64_evidence_error_bound_proved':False}


def conditional_common_measure_tv_upper(raw_l1_error: Q, positive_evidence_floor: Q):
    """If f,g>=0 on a COMMON dominating measure, Z_f>=floor>0, and
    integral |f-g|<=eps, then TV(f/Z_f, g/Z_g)<=min(1,eps/floor).

    Does NOT apply to continuous-W vs atomized finite-q2 full-state TV,
    where no common small L1 error has been certified (indeed they are
    mutually singular in W). The caller must supply a separately certified
    raw L1 bound on the SAME declared marginal/quotient measure.
    """
    if not isinstance(raw_l1_error,Q) or not isinstance(positive_evidence_floor,Q):
        raise Refusal('exact rational normalization premise required')
    if not 0<=raw_l1_error or not 0<positive_evidence_floor:
        raise Refusal('nonpositive/inadmissible normalization premise')
    return min(Q(1),raw_l1_error/positive_evidence_floor)


def source_scoped_required_l1_for_tv(floor:Q, tv_target:Q):
    if not isinstance(floor,Q) or not isinstance(tv_target,Q) or not 0<floor or not 0<tv_target<1:
        raise Refusal('valid exact-rational target required')
    return floor*tv_target


def certificate(protocol: str|Path,case_id: str,source_evidence: float|None=None):
    c,m,p,eps=admitted_case(protocol,case_id)
    floor=no_birth_evidence_floor(case_id,c,m,p)
    values=initial_quantile_certificates(m)
    if source_evidence is not None:
        if type(source_evidence) is not float or not isfinite(source_evidence) or source_evidence<=0:
            raise Refusal('invalid source evidence')
        if Q.from_float(source_evidence) < Q(floor['positive_evidence_lower_exact']):
            raise Refusal('source evidence contradicts exact-real no-birth floor')
    return {'schema':'FFBBP_B017_BUILD3_PARTIAL_SOURCE_NUMERICAL_ASSURANCE_V1',
      'handling':'PRIVATE','claim':'SOFT_ONLY',
      'case_id':case_id,'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,
      'profile_sha256':PROFILE,'observation_sha256':CASE_SHAS[case_id],
      'mathematical_real_parameter_convention':'FROZEN_BINARY64_COEFFICIENTS_AS_EXACT_DYADIC_RATIONAL_POTENTIALS_WITH_FIELD_ROW_NORMALIZATION',
      'no_birth_evidence_submeasure':floor,
      'initial_beta_quantile_nodes':values,
      'initial_beta_inverse_error_certified_for_exact_Gauss2_nodes':True,
      'initial_beta_inverse_error_upper':str(NODE_RADIUS),
      'survivor_beta_inverse_error_certified':False,
      'all_source_transcendental_float_operations_bounded':False,
      'all_C06_C08_complete_history_integrands_certified':False,
      'joint_continuous_to_q2_error_certified':False,
      'joint_full_W_total_variation_small':False,
      'source_float_evidence_observed':source_evidence,
      'conditional_common_measure_tv_rule':'TV<=min(1, raw_L1_mass_error / proved_exact_real_evidence_floor); no raw_L1_mass_error established',
      'raw_L1_mass_error_required_for_TV_at_most_1pct':str(source_scoped_required_l1_for_tv(Q(floor['positive_evidence_lower_exact']),Q(1,100))),
      'decision':'SCOPED_EXACT_REAL_POSITIVE_FLOOR_AND_NEWBORN_Q2_NODES_ONLY__CONTINUOUS_ERROR_OPEN',
      'operational_claim_authorized':False}
