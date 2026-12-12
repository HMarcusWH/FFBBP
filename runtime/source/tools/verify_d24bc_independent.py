"""Independent D24BC *time/joint-update* reviewer.

The W3/W4 prior+likelihood is treated as a pinned conditional reference,
not re-proved from first principles. The new continuous-time integrals
are integrated directly by mpmath quadrature at 40 digits, not reusing
D24BC's error-function/completion-of-square implementation. The complete
update is then enumerated in reverse order, and its Gaussian-mixture
moments are independently reconstructed from pinned O conditionals.
"""
from __future__ import annotations
import math
import mpmath as mp
import numpy as np
from ffbbp import d24ba_native_joint as base
from ffbbp import d24bc_source_authority as auth
from ffbbp_research_reference import w4_count_family as cnt

class Refusal(ValueError):pass

def _gauss(y,t,sigma):
    return mp.exp(-mp.mpf('0.5')*((mp.mpf(str(y))-t)/mp.mpf(str(sigma)))**2)/(mp.sqrt(2*mp.pi)*mp.mpf(str(sigma)))

def clock_table_direct(src,kind):
    if kind not in ('SHARED_CONTINUOUS_TIME','INDEPENDENT_CONTINUOUS_TIME'):raise Refusal('unknown clock')
    ops={x['sensor']:x for x in src['opportunities']}
    sig=src['calibration'];a,b=ops['A'],ops['B']
    with mp.workdps(40):
        weightsA=[mp.quad(lambda t:_gauss(a['timestamp'],t,sig['sigma_A'])/2,[i,mp.mpf(i+1)]) for i in (0,1)]
        weightsB=([mp.quad(lambda t:_gauss(b['timestamp'],t,sig['sigma_B'])/2,[i,mp.mpf(i+1)]) for i in (0,1)]
                  if b['status']=='ACTIVE' else [mp.mpf('.5'),mp.mpf('.5')])
        if kind=='INDEPENDENT_CONTINUOUS_TIME':
            return {f'{i}:{j}':float(weightsA[i]*weightsB[j]) for i in (0,1) for j in (0,1)}
        if b['status']=='ACTIVE':
            return {str(i):float(mp.quad(lambda t:_gauss(a['timestamp'],t,sig['sigma_A'])*
                  _gauss(b['timestamp'],t,sig['sigma_B'])/2,[i,mp.mpf(i+1)])) for i in (0,1)}
        return {str(i):float(weightsA[i]) for i in (0,1)}

def review(native,envelope,kind,reported,trust):
    if envelope['attestation']['key_id'] not in trust:raise Refusal('unrecognized source signer')
    try:auth.validate_envelope(envelope,trust)
    except auth.Refusal as exc:raise Refusal(str(exc)) from exc
    src=envelope['unsigned_source'];ops={x['sensor']:x for x in src['opportunities']}
    times=clock_table_direct(src,kind)
    base_ref=base.calculate(native,return_joint=True)
    # Construct a fresh aggregate, with inner sensor factors in reverse order.
    raw={};clock_masses={k:0. for k in times}; sum_mass=0.
    for (s0,s1),weight in reversed(list(base_ref.joint.items())):
        xx=(s0,s1)
        a=[cnt.factor(int(s[1]==1),s[5],ops['A']) for s in xx]
        b=[cnt.factor(int(s[1]==1),s[5],ops['B']) for s in xx]
        if kind=='SHARED_CONTINUOUS_TIME':terms={str(i):times[str(i)]*b[i]*a[i] for i in (1,0)}
        else:terms={f'{i}:{j}':times[f'{i}:{j}']*b[j]*a[i] for j in (1,0) for i in (1,0)}
        likelihood=math.fsum(terms.values())
        raw[(s0,s1)]=weight*likelihood
        sum_mass+=weight*likelihood
        for k,v in terms.items():clock_masses[k]+=weight*v
    if sum_mass<=0 or not math.isfinite(sum_mass):raise Refusal('nonpositive normalizer')
    probs={k:v/sum_mass for k,v in raw.items()}
    sum_p=math.fsum(probs.values())
    if abs(sum_p-1)>1e-10:raise Refusal('normalization')
    tests={
        'F1_HIGH':lambda s0,s1:s1[1]==1,
        'GROUP1_TOGETHER':lambda s0,s1:s1[2]==1,
        'N1_0':lambda s0,s1:s1[0].bit_count()==0,
        'N1_1':lambda s0,s1:s1[0].bit_count()==1,
        'N1_2':lambda s0,s1:s1[0].bit_count()==2,
        'U1_POSITIVE':lambda s0,s1:s1[5]==1,
        'SURVIVOR_0':lambda s0,s1:bool((s0[0]&s1[0])&1),
        'SURVIVOR_1':lambda s0,s1:bool((s0[0]&s1[0])&2),
        'BOTH_LIVE_GROUPED':lambda s0,s1:s1[0]==3 and s1[2]==1}
    expected_marg={k:math.fsum(v for (s0,s1),v in probs.items() if fn(s0,s1)) for k,fn in tests.items()}
    gp={key:math.fsum(v for (_,s1),v in probs.items() if (s1[1],s1[2])==key)
        for key in ((-1,0),(-1,1),(1,0),(1,1))}
    eo=base.op.check(native['O'])
    gaussian={key:base.gaussian_conditional(eo,*key) for key in gp}
    mu=np.zeros(2)
    for key in gp:mu+=gp[key]*gaussian[key][1]
    cov=np.zeros((2,2))
    for key in gp:
        delta=gaussian[key][1]-mu
        cov+=gp[key]*(gaussian[key][2]+np.outer(delta,delta))
    expected={
       'evidence_density':base_ref.report['evidence_density']*sum_mass,
       'conditional_added_evidence_density':sum_mass,
       'posterior_marginals':expected_marg,
       'clock_posterior':{k:v/sum_mass for k,v in clock_masses.items()},
       'X_posterior_mean':mu.tolist(),'X_posterior_covariance':cov.tolist(),
       'clock_prior_weighted_bin_likelihoods':times,
       'posterior_path_mass_sum':sum_p,
    }
    if type(reported)!=dict or reported.get('scientific_claim_promotion_allowed') is not False or reported.get('operational_permission') is not False or reported.get('real_timestamp_calibrated') is not False or reported.get('real_identity_or_rights_authenticated') is not False or reported.get('continuous_Beta_error_certified') is not False:
        raise Refusal('scientific/operational claim improperly promoted')
    if reported.get('source_payload_sha256')!=src['source_sha256'] or reported.get('model_kind')!=kind or reported.get('source_revision')!=src['source_revision']:
        raise Refusal('source/model binding mismatch')
    def equal(a,b):
        if type(a)==dict and type(b)==dict:
            return set(a)==set(b) and all(equal(a[k],b[k]) for k in a)
        if type(a)==list and type(b)==list:return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
        if isinstance(a,(int,float)) and isinstance(b,(int,float)):
            return math.isclose(a,b,rel_tol=3e-10,abs_tol=2e-12)
        return a==b
    for name,value in expected.items():
        if not equal(reported.get(name),value):raise Refusal('independent time/joint update mismatch: '+name)
    return {'status':'PASS_INDEPENDENT_CONDITIONAL_TIME_AND_POSTERIOR_REVIEW',
      'kind':kind,'evidence_density':expected['evidence_density'],
      'path_support':len(probs),'time_bin_count':len(times),
      'source_conditional_not_complete_W3_W4_proof':True}
