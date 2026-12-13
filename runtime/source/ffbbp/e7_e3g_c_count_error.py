"""E7/E3G-C: a ONE-EPOCH model-ideal coarsened-count TV bound.

Extends the original B017 G population/selected E3G observation only at the
*first* physical epoch, with q=1..3 for up to TWO interacting entities.
For the ideal-real conditional Beta quantile quadrature, a provable conservative
TOTAL VARIATION bound applies to the joint distribution of the finite G state
*excluding W itself* and scheduled source count categories {E,P,M}.

NOT a bound for the continuous Gaussian Janossy density, W itself, multi-epoch
filtering, source binary64/betaincinv numerical error, true sensors or decisions.
The numeric PMF values are diagnostics and do not carry an independent float
error certificate. All output strictly SOFT_ONLY, unconditional abstention.
"""
from __future__ import annotations
from fractions import Fraction
from math import exp,fsum,isfinite
from itertools import product
from .common import Refusal,NumericInconclusive,digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianProfile
from .e7_e3g_population_quadrature import transition_row

_SCHEMA='FFBBP_E7_E3G_C_T1_COARSENED_COUNT_QUANTIZATION_V1'
_RESULT='FFBBP_E7_E3G_C_T1_MODEL_IDEAL_TV_BUDGET_V1'
_Q_WEIGHTS={1:(Fraction(1),),2:(Fraction(1,2),Fraction(1,2)),
            3:(Fraction(5,18),Fraction(4,9),Fraction(5,18))}
# The Gaussian-Legendre abscissae u_i lie inside cumulative-weight intervals
# [0,w1],[w1,w1+w2],... at q=1,2,3; this has a short exact radical proof.

def _f(x):
    if type(x) not in (int,float) or not isfinite(float(x)):
        raise Refusal('finite source coefficient required')
    # Exact binary rational representing the frozen runtime coefficient.
    return Fraction.from_float(float(x))


def ideal_one_epoch_tv_upper(model:GaussianGroupBridgeModel,order:int,active_sensor_count:int):
    """Analytic universal upper bound, as an EXACT Fraction.

    Given n <= n_max and |field_j| <= F_j:
      TV <= w_max * n_max * sum_j (|motion| + S*|return|/2)*F_j.

    This couples U ~ Uniform with a discrete Gaussian-Legendre node assigned
    to a cell of exact measure w_i. Beta quantiles are monotone, hence
    E|Q(U)-Q(node_i)| <= max_i w_i * (Q(1)-Q(0)) <= max_i w_i.
    The Gibbs spatial softmax has TV coordinate Lipschitz |motion*F_j|.
    Given unchanged sites, Poisson void probabilities have coordinate
    Lipschitz <= |return*F_j|/e <= |return*F_j|/2 per scheduled sensor,
    and the selected E/P/M reporting map contracts total variation.
    The bounded group and extent kernels are independent of W at t=0.

    The result certifies the *specified ideal-real source probability law*
    and ideal quantile quadrature, not the source's binary64 implementation.
    """
    if type(order) is not int or order not in _Q_WEIGHTS:raise Refusal('order 1,2,3 only')
    if type(active_sensor_count) is not int or not 0<=active_sensor_count<=2:
        raise Refusal('0..2 categorical sensors')
    b=model.group.base
    if b.max_live not in (1,2) or b.max_ever_born!=b.max_live or len(b.field_values)!=2 or any(len(row)!=2 for row in b.field_values):
        raise Refusal('registered one/two-target two-field two-coordinate source only')
    F=[max(abs(_f(row[j])) for row in b.field_values) for j in (0,1)]
    lip=abs(_f(b.field_motion_gain))+Fraction(active_sensor_count,2)*abs(_f(model.field_return_gain))
    raw=max(_Q_WEIGHTS[order])*b.max_live*lip*sum(F)
    return min(Fraction(1),raw)


def _cats(model,world,profile,sensor_id,sign):
    s=model.observation.sensors[sensor_id]
    prm=profile.sensors[sensor_id]
    gain=1.+sign*prm.relative_count_gain
    if gain<=0:raise Refusal('positive rate scaling required')
    lam=gain*(float(s['clutter_rate'])+fsum(rate for i,z,rate in model.target_rates(world,sensor_id)))
    if not isfinite(lam) or not 0<=lam<=500:raise NumericInconclusive('invalid coarsened intensity')
    q=exp(-lam)
    E=prm.report_empty*q
    P=prm.report_nonempty*(1-q)
    M=(1-prm.report_empty)*q+(1-prm.report_nonempty)*(1-q)
    if min(E,P,M)<-1e-14 or abs(E+P+M-1)>1e-12:
        raise NumericInconclusive('coarsened observation law not normalized')
    return {'E':E,'P':P,'M':M}


def count_category_model(model:GaussianGroupBridgeModel,profile:SelectedGaussianProfile,order:int,sensor_schedule:dict):
    if not isinstance(model,GaussianGroupBridgeModel) or not isinstance(profile,SelectedGaussianProfile):
        raise Refusal('registered B017/E3G model and shared profile required')
    if not isinstance(sensor_schedule,dict) or set(sensor_schedule)!=set(profile.sensors) or set(profile.sensors)!=set(model.observation.sensors) or len(profile.sensors)!=2:
        raise Refusal('both registered sources must have explicit scheduling')
    if any(type(x)!=str or x not in ('SCHEDULED','UNAVAILABLE') for x in sensor_schedule.values()):
        raise Refusal('explicit SCHEDULED or UNAVAILABLE required; missingness is different')
    b=model.group.base
    if (b.max_live,b.max_ever_born) not in ((1,1),(2,2)) or b.site_count!=2 or len(b.field_values)!=2 or model.observation.E!=2 or model.observation.M!=1:
        raise Refusal('bounded original B017/E3G source shape only')
    if type(order) is not int or order not in _Q_WEIGHTS:
        raise Refusal('ideal quadrature order 1,2,3 required')
    if len(profile.sensors)!=2:raise Refusal('exactly two registered sensors required')
    # Phase B transition_row already builds the mathematically relevant finite
    # initial G + beta-quantile node row for interacting n=2, q=2/3; Phase B's
    # longer-horizon verifier limitation is *not* relaxed by this method.
    source_ids=tuple(sorted(profile.sensors))
    row=transition_row(model,None,order)
    joint={f'{a}:{ca}|{z}:{cz}':0. for a,z in [source_ids] for ca in ('E','P','M','U') for cz in ('E','P','M','U')
          if (ca=='U')==(sensor_schedule[a]=='UNAVAILABLE') and (cz=='U')==(sensor_schedule[z]=='UNAVAILABLE')}
    probs=[(0.,1.-profile.shared_state_probability),(-1.,profile.shared_state_probability/2),(1.,profile.shared_state_probability/2)]
    prior_count=[0.,0.,0.]
    grouped_initial=0.
    for world,p in row:
        entities=world[0][2]
        prior_count[len(entities)]+=p
        grouped_initial+=p*int(any(len(g)==2 for g in world[0][3]))
        for sign,pi in probs:
            if pi==0:continue
            masses=[_cats(model,world,profile,s,sign) if sensor_schedule[s]=='SCHEDULED' else {'U':1.} for s in source_ids]
            for c,d in product(masses[0],masses[1]):
                joint[f'{source_ids[0]}:{c}|{source_ids[1]}:{d}']+=p*pi*masses[0][c]*masses[1][d]
    mass=fsum(joint.values())
    if not isfinite(mass) or abs(mass-1)>3e-12 or abs(fsum(prior_count)-1)>3e-12:
        raise NumericInconclusive('finite integrated G/category row not normalized')
    active=sum(v=='SCHEDULED' for v in sensor_schedule.values())
    bnd=ideal_one_epoch_tv_upper(model,order,active)
    return {
      'schema':_RESULT,'claim':'SOFT_ONLY',
      'decision':'ABSTAIN_UNQUALIFIED_BETA_QUANTILE_NUMERICS_SOURCE_CUSTODY_AND_MECHANISM',
      'epochs':1,'quadrature_order':order,'max_entities':b.max_live,
      'G_worlds':len(row),'G_row_probability_sum_numeric':fsum(p for _,p in row),
      'source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED':dict(sorted(joint.items())),
      'source_category_probability_sum_numeric':mass,
      'G_initial_population_count_pmf_numeric':prior_count,
      'G_initial_grouped_pair_probability_numeric':grouped_initial,
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'schedule_sha256':digest(dict(sorted(sensor_schedule.items()))),
      'ideal_quantile_quadrature_TV_upper_fraction':str(bnd),
      'ideal_quantile_quadrature_TV_upper_float_DISPLAY_ONLY':float(bnd),
      'ideal_quantile_theorem_scope':'ONE_EPOCH_DISCRETE_G_EXCLUDING_W_AND_COARSENED_E_P_M_U_CATEGORIES',
      'mathematical_assumptions':'EXACT_IDEAL_BETA_QUANTILE_NODES_AND_EXACT_REAL_SOURCE_COEFFICIENTS',
      'numeric_source_report_has_certified_IEEE754_or_betaincinv_error':False,
      'continuous_Gaussian_marks_or_Janossy_density_bound':False,
      'multi_epoch_G_continuous_W_posterior_bound':False,
      'physically_calibrated_source_or_reporting_profile':False,
      'prior_E7_sensitivity_or_risk_transfer':False,
      'higher_order_T2_interacting_population_supported':False}


def from_scenario(s):
    if not isinstance(s,dict) or set(s)!={'schema','claim','model','profile','quadrature_order','sensor_schedule'} or s.get('schema')!=_SCHEMA or s.get('claim')!='SOFT_ONLY':
        raise Refusal('exact Phase C count-category scenario required, with no hidden oracle/truth')
    return count_category_model(GaussianGroupBridgeModel.from_dict(s['model']),SelectedGaussianProfile.from_dict(s['profile']),s['quadrature_order'],s['sensor_schedule'])

# A distinct ONE-EPOCH POINTWISE JANOSSY-DENSITY ERROR theorem.
# It bounds the difference between the *ideal-real* continuous-W evidence
# and exact finite-node Gaussian-Legendre / ideal Beta-quantile quadrature,
# including continuous Gaussian marks. Its numerical evaluation remains FLOAT
# and is NOT enclosed by a certified machine-roundoff interval.
_J_SCHEMA='FFBBP_E7_E3G_C_T1_JANOSSY_QUANTIZATION_INPUT_V1'
_J_RESULT='FFBBP_E7_E3G_C_T1_JANOSSY_IDEAL_ERROR_THEOREM_V1'


def _positive_sqrt_upper(value:Fraction):
    """Rational upper approximation to sqrt(value); exact integer proof."""
    from math import isqrt
    if value<=0:raise Refusal('positive rational sqrt required')
    scale=10**9
    num=value.numerator*scale*scale
    den=value.denominator
    n=isqrt(num//den)
    if n*n*den<num:n+=1
    assert n*n*den>=num
    return Fraction(n,scale)


def _janossy_source_uniform_bounds(model,ep,source):
    """(C,D) with L_s <= C, |d L_s/d w_ij| <= D * |g_return * field_j|.

    e > 8/3 follows from 1+1+1/2+1/6; hence exp(-x)x^m <=
    (3*m/8)^m for nonnegative integer m. The maximum 1D Gaussian
    density is at most 1/sqrt(6*variance) because pi>3.
    """
    state=ep.status(source)
    if state=='UNAVAILABLE':return Fraction(1),Fraction(0)
    if state=='SCHEDULED_MISSING':return Fraction(1),Fraction(3,8)
    if state!='ACTIVE':raise Refusal('unsupported selected Gaussian observation')
    op=next(v for v in ep.epoch.opportunities if v.sensor_id==source)
    n=len(op.marks)
    if n==0:return Fraction(1),Fraction(3,8)
    cat=model.observation.sensors[source]
    variances=[_f(float(cat['clutter_covariance'][0][0]))]
    variances.extend(_f(float(c[0][0])) for c in cat['covariances'])
    if min(variances)<=0:raise Refusal('positive Gaussian variance required')
    H=_positive_sqrt_upper(Fraction(1,1)/(6*min(variances)))
    c=(H**n)*(Fraction(3*n,8)**n)
    d=(H**n)*(Fraction(3*(n+1),8)**(n+1)+n*Fraction(3*n,8)**n)
    return c,d


def ideal_janossy_t1_absolute_error_upper(model,epoch,order):
    """Finite model-ideal bound on ABSOLUTE continuous Janossy evidence error.

    For each ACTIVE sensor with n return marks, write intensity Lambda and
    S_l=sum_j lambda_j phi_j(y_l); with H=max peak Gaussian component density,
    observed Janossy r_n exp(-Lambda) prod(S_l) <= H^n(n/e)^n.
    Differentiation in any target W_ij and lambda_i<=Lambda gives
    |d L_s/d W_ij| <= |return_gain * field_j| H^n
                    [((n+1)/e)^(n+1)+n(n/e)^n].
    Missing/observed empty factors have C=1,D<=1/e; unavailable C=1,D=0.
    One common U is marginalized once; Gaussian mark shifts depend on U,
    not W, and hence do not affect H. Source-specific factors combine by
    product rule. Gibbs site law TV derivative <= |motion*field_j|;
    coupling differing site draws costs at most L_max = C_A*C_B.
    Integrate the conditional Beta quantile coupling as in count theorem:
    E|W_ij-W_ij^(q)| <= max quadrature weight. Total error <=
      maxWeight*nmax*sum_j F_j *
         (motion*C_A*C_B + return*(D_A*C_B + D_B*C_A)).

    This concerns the SINGLE GIVEN point-configuration density only, not a
    posterior ratio, all observation events, multiepoch or binary64 results.
    """
    from .e7_e3g_selected_gaussian import SelectedGaussianEpoch
    if not isinstance(epoch,SelectedGaussianEpoch):raise Refusal('typed source epoch required')
    if type(order) is not int or order not in _Q_WEIGHTS:raise Refusal('order 1..3')
    if model.observation.M!=1 or model.group.base.max_live not in (1,2):
        raise Refusal('bounded scalar selected-Gaussian extent catalog required')
    sensors=tuple(sorted(model.observation.sensors))
    if len(sensors)!=2:raise Refusal('two sensors only')
    C0,D0=_janossy_source_uniform_bounds(model,epoch,sensors[0])
    C1,D1=_janossy_source_uniform_bounds(model,epoch,sensors[1])
    f=model.group.base
    vmax=sum(max(abs(_f(row[j])) for row in f.field_values) for j in range(2))
    raw=max(_Q_WEIGHTS[order])*f.max_live*vmax*(
      abs(_f(f.field_motion_gain))*C0*C1 +
      abs(_f(model.field_return_gain))*(D0*C1+D1*C0))
    return raw, (C0,D0), (C1,D1)


def from_janossy_scenario(s):
    from .e7_e3g_selected_gaussian import SelectedGaussianEpoch,_validated,selected_epoch_likelihood
    if not isinstance(s,dict) or set(s)!={'schema','claim','model','profile','epoch','quadrature_order'} or s.get('schema')!=_J_SCHEMA or s.get('claim')!='SOFT_ONLY':
        raise Refusal('exact one-epoch Gaussian density input required; hidden G truth refused')
    model=GaussianGroupBridgeModel.from_dict(s['model']);profile=SelectedGaussianProfile.from_dict(s['profile'])
    epoch=SelectedGaussianEpoch.from_dict(s['epoch'])
    if epoch.epoch.epoch!=0:raise Refusal('one zero-based physical epoch required')
    _validated(model,epoch,profile)
    q=s['quadrature_order']
    if type(q) is not int or q not in _Q_WEIGHTS:raise Refusal('one-epoch quadrature order 1..3 only')
    b=model.group.base
    if (b.max_live,b.max_ever_born) not in ((1,1),(2,2)) or b.site_count!=2 or model.observation.E!=2 or model.observation.M!=1:
        raise Refusal('registered bounded two-site/source mark law only')
    row=transition_row(model,None,q)
    evidence=fsum(p*selected_epoch_likelihood(model,world,epoch,profile,'A') for world,p in row)
    if not isfinite(evidence) or evidence<0:raise NumericInconclusive('invalid quadrature evidence')
    error,(c0,d0),(c1,d1)=ideal_janossy_t1_absolute_error_upper(model,epoch,q)
    return {'schema':_J_RESULT,'claim':'SOFT_ONLY',
        'decision':'ABSTAIN_UNQUALIFIED_IDEAL_REAL_JANOSSY_QUADRATURE_AND_PHYSICAL_SOURCE',
        'epochs':1,'G_worlds':len(row),'quadrature_order':q,
        'source_janossy_evidence_density_NUMERIC_NO_ROUNDOFF_CERTIFICATE':evidence,
        'absolute_error_upper_ideal_real_exact_fraction':str(error),
        'absolute_error_upper_ideal_real_float_DISPLAY_ONLY':float(error),
        'source_sensor_uniform_density_C_D_rational':[[str(c0),str(d0)],[str(c1),str(d1)]],
        'source_ideal_Gaussian_e_bound_used':'e>8/3,pi>3; rational sqrt is OUTWARD',
        'model_sha256':model.model_digest,'observation_sha256':digest(epoch.to_dict()),
        'profile_sha256':digest(profile.to_dict()),
        'continuous_point_configuration_density_ideal_quadrature_error_theorem':True,
        'source_float_gaussian_beta_inverse_error_certified':False,
        'continuous_W_or_T2_posterior_integral_error_certified':False,
        'external_sensors_reporting_and_source_authenticated':False,
        'G_population_or_actor_detection_qualified':False}
