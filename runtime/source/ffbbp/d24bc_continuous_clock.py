"""D24BC two-epoch continuous-time toy likelihood, conditional on pinned W3/W4 H/G/C/O.

True event time T has density 1/2 on [0,2], with a piecewise-constant
physical state S0 on [0,1) and S1 on [1,2]. Observed ACTIVE timestamps
Y_s|T ~ Normal(T,sigma_s^2); UNAVAILABLE/MISSING have no Y observation.
For SHARED, all active/scheduled sensors reference the same T. For
INDEPENDENT, each sensor's T is independently Uniform[0,2]. In each
case the time and W4 count/mark/report likelihoods are integrated
JOINTLY before the single posterior normalization.

This is a NEW toy physical law, not interpolation of W3 dynamics or
calibration of a real clock. Float CDF does not provide interval-certified
numerical error or continuous-Beta posterior accuracy guarantees.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
import numpy as np
from . import d24ba_native_joint as base
from . import d24bc_source_authority as auth
from ffbbp_research_reference import w4_count_family as cnt

CLAIM=auth.CLAIM
SCHEMA='FFBBP_D24BC_CONTINUOUS_TIMESTAMP_JOINT_REFERENCE_V1'
KINDS=('SHARED_CONTINUOUS_TIME','INDEPENDENT_CONTINUOUS_TIME')
Refusal=auth.Refusal

MODEL_CARDS={k:{'schema':'D24BC_CLOCK_MODEL_CARD_V1','kind':k,'claim':CLAIM,
    'prior':'T UNIFORM [0,2] DENSITY 1/2; W3 S0,S1 PINNED',
    'timestamp_model':'ACTIVE Y|T NORMAL(T,SIGMA_S^2)',
    'missing_time':'SCHEDULED_MISSING NO TIMESTAMP; UNAVAILABLE FACTOR 1',
    'dependence':('SAME T FOR BOTH SENSORS' if k==KINDS[0] else 'INDEPENDENT T_A,T_B'),
    'latent_field':'W3_FROZEN','C_count_operator':'W4_C0_FROZEN','O_operator':'W4_O0_FROZEN',
    'source_rights':'SIGNED_SYNTHETIC_ONLY','accuracy_guarantee':False} for k in KINDS}
MODEL_SHA={k:auth.digest(v) for k,v in MODEL_CARDS.items()}

def _cdf(x):return .5*math.erfc(-x/math.sqrt(2))

def _cdf_diff(lo,hi):
    # Use complement near the positive tail to avoid subtracting nearly-ones.
    if lo>0:return .5*(math.erfc(lo/math.sqrt(2))-math.erfc(hi/math.sqrt(2)))
    return _cdf(hi)-_cdf(lo)

def _prob_bin(y,sigma,lo,hi):
    return _cdf_diff((lo-y)/sigma,(hi-y)/sigma)

def timestamp_weights(ops,calibration,kind):
    """Return prior-times-Gaussian-timestamp integrated density per epoch cell."""
    if kind not in KINDS:raise Refusal('unregistered continuous timestamp model')
    auth.validate_calibration(calibration)
    a,b=ops['A'],ops['B']
    ya=a['timestamp']; sa=calibration['sigma_A']
    sb=calibration['sigma_B']
    wa=[.5*_prob_bin(ya,sa,i,i+1) for i in (0,1)]
    if b['status']=='ACTIVE':
        yb=b['timestamp']
        wb=[.5*_prob_bin(yb,sb,i,i+1) for i in (0,1)]
    else:wb=[.5,.5] # B has no timestamp density; its reporting atom remains.
    if kind==KINDS[1]:
        weights={f'{i}:{j}':wa[i]*wb[j] for i in (0,1) for j in (0,1)}
    elif b['status']=='ACTIVE':
        yb=b['timestamp']
        var=sa*sa+sb*sb
        tau2=sa*sa*sb*sb/var
        tau=math.sqrt(tau2)
        mu=(ya*sb*sb+yb*sa*sa)/var
        pref=math.exp(-.5*(ya-yb)**2/var)/math.sqrt(2*math.pi*var)
        weights={str(i):.5*pref*_prob_bin(mu,tau,i,i+1) for i in (0,1)}
    else:
        weights={str(i):wa[i] for i in (0,1)}
    if not weights or any(v<0 or not math.isfinite(v) for v in weights.values()) or math.fsum(weights.values())<=0:
        raise Refusal('NUMERIC_INCONCLUSIVE: timestamp integral not positive finite')
    return weights

def _factor(s,op):return cnt.factor(int(s[1]==1),s[5],op)

def factor_terms(s0,s1,ops,kind,bin_weights):
    sa=(s0,s1)
    fa=(_factor(s0,ops['A']),_factor(s1,ops['A']))
    fb=(_factor(s0,ops['B']),_factor(s1,ops['B']))
    if kind==KINDS[0]:return {str(i):bin_weights[str(i)]*fa[i]*fb[i] for i in (0,1)}
    if kind==KINDS[1]:return {f'{i}:{j}':bin_weights[f'{i}:{j}']*fa[i]*fb[j] for i in (0,1) for j in (0,1)}
    raise Refusal('unregistered continuous timestamp model')

def calculate(native_bundle,envelope,*,kind='SHARED_CONTINUOUS_TIME',trust_registry=None,return_joint=False):
    if kind not in KINDS:raise Refusal('unknown source-time law')
    if trust_registry is None:raise Refusal('no pinned signing trust registry')
    _,_,_,lineage=base.inspect_bundle(native_bundle)
    roots={row['root'] for row in lineage if row['root'] is not None}
    ops=auth.validate_envelope(envelope,trust_registry,roots)
    src=envelope['unsigned_source']
    w=timestamp_weights(ops,src['calibration'],kind)
    old=base.calculate(native_bundle,return_joint=True)
    # The old posterior is proportional to the original joint likelihood; multiplying
    # it by the conditional observation likelihood is Bayesian updating with one prior.
    a_b={s:(_factor(s,ops['A']),_factor(s,ops['B'])) for p in old.joint for s in p}
    updated={};branches={k:0. for k in w}
    for (s0,s1),mass in old.joint.items():
        (a0,b0),(a1,b1)=a_b[s0],a_b[s1]
        if kind==KINDS[0]:terms={'0':w['0']*a0*b0,'1':w['1']*a1*b1}
        else:terms={'0:0':w['0:0']*a0*b0,'0:1':w['0:1']*a0*b1,
                    '1:0':w['1:0']*a1*b0,'1:1':w['1:1']*a1*b1}
        v=math.fsum(terms.values()); updated[s0,s1]=mass*v
        for key,value in terms.items():branches[key]+=mass*value
    normalizer=math.fsum(updated.values())
    if not math.isfinite(normalizer) or normalizer<=0:raise Refusal('NUMERIC_INCONCLUSIVE: nonpositive evidence')
    posterior={pair:weight/normalizer for pair,weight in updated.items()}
    mass=math.fsum(posterior.values())
    if abs(mass-1)>5e-12:raise Refusal('posterior not normalized')
    marg={
      'F1_HIGH':math.fsum(p for (_,s),p in posterior.items() if s[1]==1),
      'GROUP1_TOGETHER':math.fsum(p for (_,s),p in posterior.items() if s[2]==1),
      'N1_0':math.fsum(p for (_,s),p in posterior.items() if s[0].bit_count()==0),
      'N1_1':math.fsum(p for (_,s),p in posterior.items() if s[0].bit_count()==1),
      'N1_2':math.fsum(p for (_,s),p in posterior.items() if s[0].bit_count()==2),
      'U1_POSITIVE':math.fsum(p for (_,s),p in posterior.items() if s[5]==1),
      'SURVIVOR_0':math.fsum(p for (s0,s),p in posterior.items() if bool((s0[0]&s[0])&1)),
      'SURVIVOR_1':math.fsum(p for (s0,s),p in posterior.items() if bool((s0[0]&s[0])&2)),
      'BOTH_LIVE_GROUPED':math.fsum(p for (_,s),p in posterior.items() if s[0]==3 and s[2]==1)}
    e_o=base.op.check(native_bundle['O'])
    gaussian={(f,g):base.gaussian_conditional(e_o,f,g) for f in (-1,1) for g in (0,1)}
    grp={key:math.fsum(p for (_,s),p in posterior.items() if (s[1],s[2])==key) for key in gaussian}
    mu=sum((v*gaussian[key][1] for key,v in grp.items()),np.zeros(2))
    cov=sum((v*(gaussian[key][2]+np.outer(gaussian[key][1]-mu,gaussian[key][1]-mu))
             for key,v in grp.items()),np.zeros((2,2)))
    if min(np.linalg.eigvalsh(cov))<=0:raise Refusal('nonpositive Gaussian mixture covariance')
    report={'schema':SCHEMA,'claim':CLAIM,'status':'PASS_SYNTHETIC_SIGNED_CONTINUOUS_TIMESTAMP_TOY_ONLY',
      'model_kind':kind,'model_card_sha256':MODEL_SHA[kind],
      'source_payload_sha256':src['source_sha256'],'source_revision':src['source_revision'],
      'signing_key_id':envelope['attestation']['key_id'],
      'calibration_sha256':auth.digest(src['calibration']),
      'family_source_sha256':old.report['family_source_hashes'],
      'base_measures':{**base.MEASURES,'CC':auth.BASE_MEASURE},
      'temporal_prior':'UNIFORM_0_2_SYNTHETIC','time_bins':[[0,1],[1,2]],
      'timestamp_observation_density_integrated':True,
      'clock_prior_weighted_bin_likelihoods':w,
      'clock_posterior':{key:v/normalizer for key,v in sorted(branches.items())},
      'evidence_density':old.report['evidence_density']*normalizer,
      'conditional_added_evidence_density':normalizer,
      'posterior_marginals':marg,
      'terminal_field_group_masses':{f'{f}:{g}':p for (f,g),p in sorted(grp.items())},
      'X_posterior_mean':mu.tolist(),'X_posterior_covariance':cov.tolist(),
      'state_path_support':len(posterior),'posterior_path_mass_sum':mass,
      'signature_verified_against_explicit_test_key':True,
      'real_identity_or_rights_authenticated':False,
      'real_timestamp_calibrated':False,'worker_sandbox_certified':False,
      'continuous_Beta_error_certified':False,'operational_permission':False,
      'scientific_claim_promotion_allowed':False}
    return report,(posterior if return_joint else {})
