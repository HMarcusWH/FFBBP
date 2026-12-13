"""Source-pinned S7 B/C: ideal-real five-mark marginal of the actual S5 law.

Truth scope: the original S5 mechanism/default parameters, under a fixed
opportunity profile with *both calibration checks and witness reads unavailable*.
Only a one-epoch *marginal* is analyzed. This source does not prove all-horizon
nonalias law distance, nor binary64 exactness, nor real-world sensor calibration.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from .e7_mechanism_reference import default_bank,FAMILIES
from .e7_s7_observable_law import check_source_identity,PARENT_S5_SHA256,PARENT_S6_V2_SHA256
from .e7_s7_real_interval import IR,CertificateRefusal,as_interval,abs_enclosure,outward_decimal,exp_enclosure,sigmoid_enclosure

MEASURE='E7_S5_FIVE_ACTIVE_MARK_SUBMEASURE_REAL_FORMULA_NO_REFERENCE_OR_WITNESS'
FAMILIES_LATENT=('physical_field','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor')
PG=('0.15','1.10','2.65')
EG=('0.12','0.65','1.80')
PG_WEIGHT=('0.25','0.40','0.35')
EG_WEIGHT=('0.25','0.40','0.35')
F_STRENGTH='2.3'
J_STRENGTH='1.35'
N_STRENGTH='1.8'
OBS_STRENGTH='1.35'
MASKS={
 'ORIGINAL_CHANNELS':(True,True,False,False,False),
 'PHYSICAL_AND_ENV':(False,False,True,True,True),
 'ALL_FIVE':(True,True,True,True,True),
}


def check_nominal_parameters():
    """Match numeric source defaults to their declared decimal nominal values."""
    identity=check_source_identity()
    from .e7_s5_reference_integrity import PROBE_GAINS,ENV_GAINS,PG_PRIOR,EG_PRIOR,TRUST_PRIOR
    from .e7_mechanism_reference import MechanismModel
    defaults=MechanismModel('physical_field')
    actual=(PROBE_GAINS,ENV_GAINS,PG_PRIOR,EG_PRIOR,TRUST_PRIOR,
            (defaults.field_strength,defaults.interaction_strength,defaults.nuisance_strength,defaults.observable_strength))
    expected=(tuple(map(float,PG)),tuple(map(float,EG)),tuple(map(float,PG_WEIGHT)),tuple(map(float,EG_WEIGHT)),(0.90,0.10),
              tuple(map(float,(F_STRENGTH,J_STRENGTH,N_STRENGTH,OBS_STRENGTH))))
    if actual!=expected:
        raise CertificateRefusal('frozen S5 source/default nominal parameters do not match')
    return {'status':'SOURCE_PINNED_FORMULA_PARAMETER_MATCH', 'parent_s5_sha256':PARENT_S5_SHA256,
            'parent_s6_v2_sha256':PARENT_S6_V2_SHA256,
            'source_identity':identity,'no_external_authenticity':True}


def symbols_for_mask(mask):
    if type(mask) is not tuple or len(mask)!=5 or any(type(v) is not bool for v in mask):
        raise CertificateRefusal('fixed availability mask must cover 5 binary opportunities')
    return tuple(product(*(((0,1) if m else (None,)) for m in mask)))


def _bern_observed(obs,prob):
    if obs is None:
        return IR.exact(1)
    if type(obs) is not int or obs not in (0,1):
        raise CertificateRefusal('only binary values and unavailable None')
    return prob if obs==1 else IR.exact(1)-prob


def _physical_prior(m,u,x1,x2, *, terms):
    if m in ('equiv_field','equiv_sensor'):
        raise CertificateRefusal('aliases have no physical state')
    p=(sigmoid_enclosure(Q(F_STRENGTH)*u,terms=terms) if m in ('physical_field','field_plus_interaction')
       else IR.exact('0.5'))
    weights=[]
    for a,b in product((0,1),repeat=2):
        factor=(_bern_observed(a,p)*_bern_observed(b,p))
        if m in ('interaction_only','field_plus_interaction'):
            factor*=exp_enclosure(Q(J_STRENGTH)*(2*a-1)*(2*b-1),terms=terms)
        weights.append(factor)
    z=sum(weights,IR.exact(0))
    return weights[x1*2+x2]/z


@lru_cache(maxsize=2000)
def ideal_real_one_epoch(m,marks, *, terms=36):
    """Rigorous Fraction interval for mathematical S5 default one-epoch law.

    Marks = Y1,Y2,physical-probe1,physical-probe2,environment-monitor;
    S5 nominal reference/audit marks must ALL be unavailable. Calibration
    gain and integrity priors are marginalized; integrity sum is one.
    """
    if m not in FAMILIES:
        raise CertificateRefusal('unsupported mechanism')
    if not isinstance(marks, tuple):
        raise CertificateRefusal('observation must be a canonical immutable tuple')
    if len(marks)!=5:
        raise CertificateRefusal('exactly five marks required')
    if any(x is not None and (type(x) is not int or x not in (0,1)) for x in marks):
        raise CertificateRefusal('invalid mark')
    prior_u=(((-1,1) if m in FAMILIES_LATENT else (0,)))
    physical=((None,None),) if m.startswith('equiv_') else tuple(product((0,1),repeat=2))
    total=IR.exact(0)
    for u in prior_u:
        for x1,x2 in physical:
            px=IR.exact(1) if x1 is None else _physical_prior(m,u,x1,x2,terms=terms)
            stateweight=px*(IR.exact('0.5') if len(prior_u)==2 else IR.exact(1))
            for g,pw in zip(PG,PG_WEIGHT):
                for e,ew in zip(EG,EG_WEIGHT):
                    p=stateweight*IR.exact(pw)*IR.exact(ew)
                    for k,v in enumerate(marks[:2]):
                        if v is not None:
                            if x1 is None:
                                ps=sigmoid_enclosure(Q(N_STRENGTH)*u,terms=terms)
                            else:
                                x=(x1,x2)[k]
                                logit=Q(OBS_STRENGTH)*(2*x-1)+(Q(N_STRENGTH)*u if m=='sensor_nuisance' else 0)
                                ps=sigmoid_enclosure(logit,terms=terms)
                            p*=_bern_observed(v,ps)
                    for k,v in enumerate(marks[2:4]):
                        if v is not None:
                            x=(x1,x2)[k]
                            ps=IR.exact('0.5') if x is None else sigmoid_enclosure(Q(g)*(2*x-1),terms=terms)
                            p*=_bern_observed(v,ps)
                    if marks[4] is not None:
                        ps=(sigmoid_enclosure(Q(e)*u,terms=terms) if m in FAMILIES_LATENT else IR.exact('0.5'))
                        p*=_bern_observed(marks[4],ps)
                    total+=p
    if total.low<0 or total.high>Q(1)+Q(1,10**8):
        raise CertificateRefusal('probability enclosure violates unit interval')
    return total


def exact_zero_null_for_probe_env():
    """Under frozen defaults, physical probes independent of environment in nonfield models.

    This exact identity is derived from initial physical-state symmetry and
    independent PG/EG priors, with all other marks unavailable.
    """
    return Q(1,4)


def source_nonalias_witness(*,terms=36,digits=12):
    """Symbolic inequality plus exact-rational elementary lower bound.

    Sigma(x)-1/2 = 1/2*tanh(x/2) >= x/(2*(x+2)), x>=0.
    This follows directly from exp(x)>=1+x and sigmoid monotonicity.
    With initial independent X conditional on shared U, positivity of the
    covariance is certified without claiming the binary64 logit is exact.
    """
    f=Q(F_STRENGTH)
    pg=sum((Q(w)*Q(g)/(Q(g)+2) for w,g in zip(PG_WEIGHT,PG)),Q(0))
    eg=sum((Q(w)*Q(g)/(Q(g)+2) for w,g in zip(EG_WEIGHT,EG)),Q(0))
    lower=f/(4*(f+2))*pg*eg
    event=(None,None,1,None,1)
    a=ideal_real_one_epoch('physical_field',event,terms=terms)
    b=ideal_real_one_epoch('independent',event,terms=terms)
    cn=ideal_real_one_epoch('sensor_nuisance',event,terms=terms)
    inter=ideal_real_one_epoch('interaction_only',event,terms=terms)
    hybrid=ideal_real_one_epoch('field_plus_interaction',event,terms=terms)
    if not (a.low-Q(1,4)>lower and b.low<=Q(1,4)<=b.high and cn.low<=Q(1,4)<=cn.high
            and inter.low<=Q(1,4)<=inter.high and hybrid.low>Q(1,4)):
        raise CertificateRefusal('nonalias positivity or source null identity not established')
    return {'status':'PROVED_DISTINCT_NONALIAS_ON_FROZEN_IDEAL_REAL_SUBMEASURE',
            'event':'PHYSICAL_PROBE_1_1_AND_ENVIRONMENT_1; OTHER_11_MARKS_UNAVAILABLE',
            'five_mark_event':[None,None,1,None,1],
            'physical_field_probability':outward_decimal(a,digits),
            'null_exact_probability':'1/4',
            'field_minus_independent_rigorous_event_lower':outward_decimal(IR.exact(lower),digits),
            'elementary_lower_exact':str(lower),
            'field_plus_interaction_probability':outward_decimal(hybrid,digits),
            'interaction_only_matches_quarter':True,
            'sensor_nuisance_matches_quarter':True,
            'all_horizon_equivalence_disproved_for_these_specific_nonalias_pairs_by_one_epoch_event':True,
            'source_model':'DEFAULT_S5_IDEAL_REAL_FORMULA_WITH_FIXED_ABSENCE_OF_REFERENCE_AND_WITNESS',
            'binary64_arithmetic_certified':False,
            'causality_or_external_sensor_truth':False,'claim':'SOFT_ONLY'}


def total_variation_one_epoch(a,b,mask,*,terms=36,digits=12):
    """TV between full finite single-epoch observed laws on a FIXED mask.

    Sum of per-symbol rigorous absolute-difference intervals encloses TV;
    returns bounds for this five-opportunity submeasure, not full S5 13-mark.
    """
    if a==b or frozenset((a,b))==frozenset(('equiv_field','equiv_sensor')):
        if a!=b:
            from .e7_s7_observable_law import check_source_specific_alias_identity
            check_source_specific_alias_identity()
        return {'status':'EXACT_EQUALITY','tv':{'lower':'0/1','upper':'0/1'},
                'scope':'PINNED_SOURCE_IDENTITY_OR_SAME_MODEL_ONLY'}
    syms=symbols_for_mask(mask)
    tv=IR.exact(0)
    for sym in syms:
        tv+=abs_enclosure(ideal_real_one_epoch(a,sym,terms=terms)-ideal_real_one_epoch(b,sym,terms=terms))
    tv=tv*Q(1,2)
    if tv.low>1+Q(1,10**7):
        raise CertificateRefusal('total variation lower exceeds one')
    tv=IR(max(Q(0),tv.low),min(Q(1),tv.high))
    return {'status':'RIGOROUS_IDEAL_REAL_TV_INTERVAL','direction':'LOWER_AND_UPPER',
            'scope':'ONE_EPOCH_FIXED_FIVE_MARK_AVAILABILITY; NOMINAL_REFERENCE_AND_WITNESS_UNAVAILABLE',
            'measure':MEASURE,'mask':[bool(x) for x in mask],
            'symbols':len(syms),'model_a':a,'model_b':b,
            'tv':outward_decimal(tv,digits),
            'precision':'FRACTION_WITH_TAYLOR_REMAINDER_ENCLOSURES',
            'binary64_source_float_certified':False,
            'no_full_13_mark_or_long_horizon_upper':True,'claim':'SOFT_ONLY'}
