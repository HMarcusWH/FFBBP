"""N26 finite synthetic H/G/C/O one-posterior-owner vertical slice.

NOT the original D24R B017 law and NOT a general H/G/C/O solver.
Source H/G dynamic states and origin law are the unchanged W3-TINY-1 fixture;
C contributes W4-C0 *likelihoods*, with its own latent z/u prior excluded;
O uses W4-O0 linear Gaussian matrices in a NEW, explicitly shifted
field/nuisance-dependent observation operator. The common joint law is
specified here; no independently fitted posterior is multiplied into it.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import hashlib, json, math
import numpy as np
from ffbbp_research_reference import w3_joint_tiny as h, w4_count_family as c, w4_operator_family as o

class Refusal(ValueError): pass
MODEL_ID='FFBBP_N26_JOINT_HGCO_TINY1_2_EPOCH_SHARED_FIELD_NUISANCE'
SCHEMA='FFBBP_N26_FROZEN_INFERENCE_CASE_V1'
SCOPE='SYNTHETIC_SOURCE_LOCKED_TINY_ONLY'
# Source coefficients are exact binary64 constants, not physical calibration.
O_SHIFT={'A':(.17,.05),'B':(-.11,.03)}  # shift = alpha*f + beta*u
CLOCK_TRANSFORM={'H':[0.0,0.0], 'C':[100.0,100.0], 'O':[99.0]}
PARENT_MODULE_SHA256={
 'ffbbp_research_reference/w3_joint_tiny.py':'f006d0ccebe410282fc0d3ca87e835fd107989089777a4e0945c043860efa804',
 'ffbbp_research_reference/w4_count_family.py':'e6a23b815e0a817054e24ffce9a2ee5569c19c0498005e33f649b5582a0d6f9b',
 'ffbbp_research_reference/w4_operator_family.py':'2c6238a4e5f2770f7e741e1e1602eaad7124798dbd5d36acc13ddc70a2d6b1d8',
}

def digest(o_):
    return hashlib.sha256(json.dumps(o_,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def model_digest():
    return digest({'model_id':MODEL_ID,'h':h.MODEL_ID,'c':c.TYPE,'o':o.TYPE,
       'source_files':PARENT_MODULE_SHA256,'operator_shift':O_SHIFT,
       'clock_transform':CLOCK_TRANSFORM,'sharing':'H provides F and U to C and O; C/O priors excluded'})

def build_case(h_mode='UNAVAILABLE',c_mode='SCHEDULED_MISSING',o_mode='ACTIVE'):
    obj={'schema':SCHEMA,'claim':'SOFT_ONLY','source_class':SCOPE,'model_id':MODEL_ID,
         'model_sha256':model_digest(),'physical_times':[100.0,101.0],
         'clock_map':CLOCK_TRANSFORM, 'h':h.build_case(h_mode), 'c':c.frozen(c_mode),'o':o.build(o_mode),
         'claim_admission':'RESEARCH_REFERENCE_ONLY_NO_CAUSAL_OR_ACTOR_OR_OPERATIONAL'}
    obj['case_sha256']=digest(obj)
    return obj

def validate(case):
    if not isinstance(case,dict) or set(case)!={'schema','claim','source_class','model_id','model_sha256','physical_times','clock_map','h','c','o','claim_admission','case_sha256'}:
        raise Refusal('unsupported schema / unregistered extra field')
    try: candidate=digest({k:v for k,v in case.items() if k!='case_sha256'})
    except (TypeError,OverflowError,ValueError) as exc:raise Refusal('noncanonical case content') from exc
    if case['case_sha256']!=candidate or case['model_sha256']!=model_digest() or case['model_id']!=MODEL_ID or case['source_class']!=SCOPE:
        raise Refusal('source/case/model digest mismatch')
    # Exact input source bytes of the original four-family reference modules.
    root=Path(__file__).resolve().parent.parent
    for path,expected in PARENT_MODULE_SHA256.items():
        if hashlib.sha256((root/path).read_bytes()).hexdigest()!=expected:
            raise Refusal('immutable numerical source altered: '+path)
    try:
        hrows=h.check_case(case['h']);crows=c.validate(case['c']);orows=o.check(case['o'])
    except (h.Refusal,c.Refusal,o.Refusal,KeyError,TypeError) as exc:
        raise Refusal('component source/custody refused: '+str(exc)) from exc
    modes=(hrows[1]['B']['status'],crows[1]['B']['status'],orows['B']['status'])
    if case!=build_case(*modes):raise Refusal('source outside immutable finite case bank')
    if case['physical_times']!=[100.0,101.0] or case['clock_map']!=CLOCK_TRANSFORM:
        raise Refusal('wrong clock alignment')
    for i in (0,1):
        if hrows[i]['A']['sensor']!='A' or hrows[i]['B']['sensor']!='B' or case['h']['epochs'][i]['time']!=case['physical_times'][i]:raise Refusal('H physical epochs disagree')
        if case['c']['epochs'][i]['time']+CLOCK_TRANSFORM['C'][i]!=case['physical_times'][i]:raise Refusal('C epoch alignment mismatch')
    if case['o']['event_time']+CLOCK_TRANSFORM['O'][0]!=case['physical_times'][1]:raise Refusal('O event alignment mismatch')
    # A derived proposal is not an independent sensor. Distinct raw origins only.
    roots=[];factor_ledger=[]
    for i in (0,1):
        for family,records,name in [('H',hrows[i],'raw_origin_id'),('C',crows[i],'source_id')]:
            origin_ids=tuple(sorted(v[name] for v in records.values() if v[name] is not None))
            roots+=list(origin_ids)
            factor_ledger.append({'epoch':i,'family':family,'factor_id':digest([candidate,family,i,origin_ids]),'raw_origin_ids':origin_ids,
                                  'source_sha256':case[family.lower()]['case_sha256' if family=='H' else 'source_sha256'],'same_epoch_nuisance_shared':True})
    ids=tuple(sorted(v['raw_origin_id'] for v in orows.values() if v['raw_origin_id'] is not None))
    roots+=list(ids)
    factor_ledger.append({'epoch':1,'family':'O','factor_id':digest([candidate,'O',1,ids]),'raw_origin_ids':ids,
                          'source_sha256':case['o']['source_sha256'],'same_epoch_covariance_shared':True})
    if len(roots)!=len(set(roots)) or len(factor_ledger)!=5 or len({f['factor_id'] for f in factor_ledger})!=5:raise Refusal('duplicate source or factor')
    if any(x['raw_origin_id'] not in roots or x.get('not_evidence') is not True for x in case['h']['derived_proposals']):raise Refusal('derived proposal source unknown or promoted')
    return (hrows,crows,orows,factor_ledger)

def w4_count_epoch(s,ops):
    # C's conditional observation law only. z and nuisance supplied by W3,
    # so C's old independent field prior/transition MUST NOT be multiplied.
    z=int(s[1]==1);u=s[5]
    return math.prod(c.factor(z,u,ops[sensor]) for sensor in ('A','B'))

def operator_conditional(s,ops):
    """Analytically integrate shared static X~N(W4 M0,P0) at H epoch 1.

    y | X,F,U ~ N(H X + shift(F,U), diag(VAR)+COMMON*11^T).
    Observed status density and missingness Bernoulli probabilities normalized
    jointly; common Gaussian nuisance correlated across active O sensors.
    """
    f,u=s[1],s[5]
    active=[k for k in ('A','B') if ops[k]['status']=='ACTIVE']
    if active!=['A'] and active!=['A','B']:raise Refusal('unsupported O sensor set')
    H=np.stack([o.H[k] for k in active]);ys=np.array([ops[k]['reading'] for k in active],dtype=float)
    offs=np.array([O_SHIFT[k][0]*f+O_SHIFT[k][1]*u for k in active])
    R=np.diag([o.VAR[k] for k in active])+o.COMMON*np.ones((len(active),len(active)))
    S=H@o.COV0@H.T+R
    means=H@o.MEAN0+offs
    residual=ys-means
    gain=o.COV0@H.T@np.linalg.solve(S,np.eye(len(active)))
    posterior_mean=o.MEAN0+gain@residual
    posterior_cov=o.COV0-gain@H@o.COV0
    evidence=o.evidence_nd(ys,means,S)
    status_mass=math.prod(o.DROP if ops[k]['status']=='SCHEDULED_MISSING' else 1-o.DROP for k in ('A','B') if ops[k]['status']!='UNAVAILABLE')
    p=float(evidence*status_mass)
    if not math.isfinite(p) or p<=0 or np.linalg.eigvalsh(posterior_cov).min()<=0:raise Refusal('invalid conditional O posterior')
    return p,posterior_mean,posterior_cov

def run(case):
    (hr,cr,op,ledger)=validate(case)
    h.assert_kernels_normalized()
    if not o.prior_and_likelihood_normalized():raise Refusal('invalid O Gaussian law')
    # Completely shared states across H/G/C/O. ONE joint posterior normalization.
    h0={s:h.epoch_factor(s,hr[0]) for s in h.STATES}
    h1={s:h.epoch_factor(s,hr[1]) for s in h.STATES}
    c0={s:w4_count_epoch(s,cr[0]) for s in h.STATES}
    c1={s:w4_count_epoch(s,cr[1]) for s in h.STATES}
    oo={(f,u):operator_conditional((0,f,0,-1,-1,u),op) for f in (-1,1) for u in (-1,1)}
    masses={}
    for s in h.STATES:
        first=h.prior(s)*c0[s]
        if first<=0:continue
        for t in h.STATES:
            transition=h.transition(s,t)
            if transition<=0:continue
            base=first*transition*c1[t]*oo[(t[1],t[5])][0]
            for a,la in h0[s]:
                for b,lb in h1[t]:
                    key=(s,t,a,b);m=base*la*lb
                    if m>0:masses[key]=m
    Z=math.fsum(masses.values())
    if not 0<Z<math.inf:raise Refusal('nonpositive composite evidence')
    joint={key:m/Z for key,m in masses.items()}
    if abs(math.fsum(joint.values())-1)>1e-12:raise Refusal('joint posterior not normalized')
    probs=defaultdict(float); oo_weight=defaultdict(float)
    for (s,t,a,b),v in joint.items():
        probs['N0:'+str(s[0].bit_count())]+=v
        probs['N1:'+str(t[0].bit_count())]+=v
        probs['F0:'+str(s[1])]+=v;probs['F1:'+str(t[1])]+=v
        probs['C1:'+str(t[2])]+=v
        probs['U1:'+str(t[5])]+=v
        probs['H:'+str((s[0],t[0]))]+=v
        probs['W1:'+str((t[3],t[4]))]+=v
        probs['ORIGIN0:'+a]+=v;probs['ORIGIN1:'+b]+=v
        probs['GROUP_AND_FIELD1:'+str((t[2],t[1]))]+=v
        if t[0]==3 and t[2]==1:probs['BOTH_EXIST_AND_GROUPED']+=v
        if t[0]==3:probs['BOTH_EXIST']+=v
        oo_weight[(t[1],t[5])]+=v
    # Gaussian mixture over source posterior (F1,U1).
    mean=sum((v*oo[fu][1] for fu,v in oo_weight.items()),np.zeros(2))
    second=sum((v*(oo[fu][2]+np.outer(oo[fu][1],oo[fu][1])) for fu,v in oo_weight.items()),np.zeros((2,2)))
    cov=(second-np.outer(mean,mean));cov=(cov+cov.T)*.5
    if np.linalg.eigvalsh(cov).min()<=0:raise Refusal('composite O covariance not positive')
    probs['P_GROUPED_GIVEN_BOTH_EXIST']=probs['BOTH_EXIST_AND_GROUPED']/probs['BOTH_EXIST'] if probs['BOTH_EXIST']>0 else float('nan')
    report={'schema':'FFBBP_N26_ONE_POSTERIOR_OWNER_TINY_V1','model_id':MODEL_ID,'model_sha256':case['model_sha256'],
       'case_sha256':case['case_sha256'],'source_class':SCOPE,'claim':'SOFT_ONLY','decision':'ABSTAIN_REAL_WORLD_CAUSAL_ACTOR_AND_OPERATIONAL',
       'physical_epochs':2,'physical_transitions':1,'family_profiles':{'H':'W3_HISTORY_AND_ORIGINS','G':'W3_GROUP_OVERLAP_FIELD','C':'W4_C0_CONDITIONAL_COUNT_LIKELIHOOD','O':'W4_O0_GAUSSIAN_OPERATOR_WITH_DECLARED_FU_OFFSET'},
       'posterior_owner_count':1,'single_evidence_normalizer':Z,'joint_support_entries':len(joint),
       'posterior_marginals':dict(sorted(probs.items())),'operator_X_posterior_mean':mean.tolist(),
       'operator_X_posterior_covariance':cov.tolist(),'factor_lineage':ledger,
       'same_time_sensor_reading_creates_physical_transition':False,
       'raw_derived_features_inserted_as_independent_evidence':False,
       'source_module_hashes':PARENT_MODULE_SHA256,
       'original_B017_or_general_HGCO_or_real_world_calibrated':False}
    return report,joint
