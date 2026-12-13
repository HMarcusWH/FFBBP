"""D24BB independent reverse-order source-law reference and reviewer.

Does not import D24BB producer or D24BA producer. Uses the separately
implemented D24BA W3/W4 reference (tools.verify_d24ba_independent) and its
own closed-form clock-source likelihood. No worker or journal backend imports.
Checks the NORMALIZED clock/count source formulas and refuses forged claims.
Numeric parity is floating diagnostic, not a rigorous interval certificate.
"""
from __future__ import annotations
import copy,hashlib,json,math,sys
from pathlib import Path
from itertools import product
from fractions import Fraction
from tools import verify_d24ba_independent as prev

CLAIM='PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL'
SCHEMA='FFBBP_D24BB_CLOCKED_MARKED_COUNT_SOURCE_V1'
REPORT='FFBBP_D24BB_CLOCK_MARGINAL_JOINT_REPORT_V1'
WEIGHT=(Fraction(2,5),Fraction(3,5))

class Refusal(ValueError):pass

def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(stable(x).encode()).hexdigest()

def normalize_checks():
    # Independent exact-rational clock mass plus continuous count/mark
    # normalization by the known Poisson and Gaussian identities.
    assert sum(WEIGHT)==1 and sum(a*b for a,b in product(WEIGHT,WEIGHT))==1
    assert abs(sum(prev.prior(s) for s in prev.STATES)-1)<3e-14
    for s in prev.STATES:
        if abs(sum(prev.transition(s,t) for t in prev.STATES)-1)>4e-13:
            raise Refusal('source Markov transition not normalized')
    for lam in (0.002,0.23,1.7,5.0,50.0):
        z=math.exp(-lam)
        observed=.8*z+.9*(1-z)
        unobserved=.2*z+.1*(1-z)
        if abs(observed+unobserved-1)>2e-14:raise Refusal('count/report observation law unnormalized')
    return True

def clock_source_checks(cc,native):
    if type(cc)!=dict or set(cc)!={'schema','source_class','source_revision','recorded_time',
           'possible_true_epochs','clock_prior','base_measure','opportunities','source_sha256'}:
        raise Refusal('clock source missing/noncanonical fields')
    if (cc['schema']!=SCHEMA or cc['source_class']!='SYNTHETIC_GENERATED_NEW_RAW_COUNT_ONLY'
        or cc['recorded_time']!=.5 or cc['possible_true_epochs']!=[0,1]
        or cc['clock_prior']!=[[2,5],[3,5]] or cc['base_measure']!='COUNTING_TIMES_MARK_LEBESGUE_WITH_REPORT_ATOM'
        or type(cc['source_revision'])!=int or cc['source_revision']<1):
        raise Refusal('unadmitted clock distribution/profile')
    if cc['source_sha256']!=digest({k:v for k,v in cc.items() if k!='source_sha256'}):raise Refusal('invalid source hash')
    o=cc['opportunities'];a={v.get('sensor'):v for v in o if type(v)==dict}
    if type(o)!=list or len(o)!=2 or set(a)!={'A','B'}:raise Refusal('clock sensor roles')
    prev.certified_source(native)
    native_roots=set()
    for f in ('HG','C'):
        for ep in native[f]['epochs']:
            for v in ep['opportunities']:
                root=v.get('raw_origin_id',v.get('source_id'))
                if root:native_roots.add(root)
    for v in native['O']['opportunities']:
        if v['raw_origin_id']:native_roots.add(v['raw_origin_id'])
    for sensor in ('A','B'):
        v=a[sensor];st=v['status']
        if set(v)!={'sensor','status','exposure','count','marks','raw_origin_id'} or st not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
            raise Refusal('invalid opportunity shape')
        if sensor=='A' and st!='ACTIVE':raise Refusal('A missing anchor')
        if st=='UNAVAILABLE':
            if v['exposure']!=0 or v['count'] is not None or v['marks']!=[] or v['raw_origin_id'] is not None:
                raise Refusal('unavailable incorrectly treated as measured')
            continue
        if type(v['exposure']) not in (int,float) or not math.isfinite(v['exposure']) or not 0<v['exposure']<=4:
            raise Refusal('clock exposure invalid')
        root=v['raw_origin_id']
        if type(root)!=str or not root.startswith('synthetic-D24BB-') or len(root)>128 or root in native_roots:
            raise Refusal('source root duplicate/invalid')
        native_roots.add(root)
        if st=='SCHEDULED_MISSING':
            if v['count'] is not None or v['marks']!=[]:raise Refusal('missing observation not empty')
        else:
            if type(v['count'])!=int or not 0<=v['count']<=8 or type(v['marks'])!=list or len(v['marks'])!=v['count']:
                raise Refusal('count and marks mismatch')
            if any(type(m) not in (int,float) or not math.isfinite(m) or abs(m)>8 for m in v['marks']):
                raise Refusal('bad marks')
    return a

def likelihood(st,op):
    if op['status']=='UNAVAILABLE':return 1.
    f,u=st[1],st[5];sensor=op['sensor']
    base,effect,bias,std=prev.SPEC_C[sensor]
    lam=base*op['exposure']*math.exp(((.35 if f==1 else -.20)*effect)+.08*u)
    zero=math.exp(-lam)
    if op['status']=='SCHEDULED_MISSING':return .1+.1*zero
    n=op['count'];mu=bias+(.35 if f==1 else -.30)+.03*u
    pmf=math.exp(-lam)*lam**n/math.factorial(n)
    return (.8 if n==0 else .9)*pmf*math.prod(prev.gaussian(v,mu,std) for v in op['marks'])

def clock_buckets(s0,s1,ops,kind):
    es=(s0,s1)
    if kind=='SHARED_CLOCK':
        return {str(j):float(WEIGHT[j])*likelihood(es[j],ops['A'])*likelihood(es[j],ops['B'])
                for j in (0,1)}
    if kind=='INDEPENDENT_CLOCK':
        return {f'{j}:{k}':float(WEIGHT[j]*WEIGHT[k])*likelihood(es[j],ops['A'])*likelihood(es[k],ops['B'])
                for j,k in product((0,1),repeat=2)}
    raise Refusal('unregistered clock model')

def check_close(name,a,b):
    if not math.isclose(a,b,rel_tol=4e-10,abs_tol=4e-14):
        raise Refusal(f'posterior mismatch {name}: {a} != {b}')

def review(native,cc,kind,expected=None):
    normalize_checks();clock_ops=clock_source_checks(cc,native)
    if kind not in ('SHARED_CLOCK','INDEPENDENT_CLOCK'):raise Refusal('unregistered model')
    modes=prev.certified_source(native)
    hg=native['HG']['epochs'];counts=native['C']['epochs']
    g={(f,k):prev.o_conditional(f,k,native['O']) for f in (-1,1) for k in (0,1)}
    # Build all mass by TERMINAL state first (distinct from the producer's
    # normalized-posterior reweighting). No producer or clock native factor.
    L0={s:prev.hg_likelihood(s,hg[0])*prev.c_likelihood(s,counts[0]) for s in prev.STATES}
    L1={s:prev.hg_likelihood(s,hg[1])*prev.c_likelihood(s,counts[1]) for s in prev.STATES}
    masses={};clock_masses={}
    for s1 in prev.STATES:
        end=L1[s1]*g[(s1[1],s1[2])][0]
        for s0 in prev.STATES:
            prior=prev.prior(s0)*L0[s0]*prev.transition(s0,s1)*end
            if prior<=0:continue
            terms=clock_buckets(s0,s1,clock_ops,kind)
            w=prior*math.fsum(terms.values())
            if w>0:masses[(s0,s1)]=w
            for branch,m in terms.items():clock_masses[branch]=clock_masses.get(branch,0.)+prior*m
    Z=math.fsum(masses.values())
    if not Z>0 or not math.isfinite(Z):raise Refusal('nonpositive model evidence')
    p={k:v/Z for k,v in masses.items()};tot=math.fsum(p.values())
    funcs={
     'F1_HIGH':lambda a,b:b[1]==1,
     'GROUP1_TOGETHER':lambda a,b:b[2]==1,
     'N1_0':lambda a,b:b[0].bit_count()==0,
     'N1_1':lambda a,b:b[0].bit_count()==1,
     'N1_2':lambda a,b:b[0].bit_count()==2,
     'U1_POSITIVE':lambda a,b:b[5]==1,
     'SURVIVOR_0':lambda a,b:bool((a[0]&b[0])&1),
     'SURVIVOR_1':lambda a,b:bool((a[0]&b[0])&2),
     'BOTH_LIVE_GROUPED':lambda a,b:b[0]==3 and b[2]==1}
    marg={k:math.fsum(q for (a,b),q in p.items() if f(a,b)) for k,f in funcs.items()}
    fields={(f,k):math.fsum(q for (_,b),q in p.items() if (b[1],b[2])==(f,k)) for f,k in g}
    mu=[math.fsum(q*g[t][1][i] for t,q in fields.items()) for i in (0,1)]
    cov=[[math.fsum(q*(g[t][2][i][j]+(g[t][1][i]-mu[i])*(g[t][1][j]-mu[j])) for t,q in fields.items())
          for j in (0,1)] for i in (0,1)]
    res={'schema':'FFBBP_D24BB_INDEPENDENT_FULL_JOINT_CLOCK_REVIEW_V1',
         'decision':CLAIM,'model_kind':kind,'case_modes':modes,
         'clock_source_sha256':cc['source_sha256'],'evidence_density':Z,
         'path_support':len(p),'normalization':tot,'posterior_marginals':marg,
         'clock_posterior':{k:v/Z for k,v in sorted(clock_masses.items())},
         'X_posterior_mean':mu,'X_posterior_covariance':cov}
    if expected is not None:
        if (expected.get('schema')!=REPORT or expected.get('decision')!=CLAIM or
            expected.get('model_kind')!=kind or expected.get('scientific_claim_promotion_allowed') is not False or
            expected.get('clock_model_calibrated_with_real_timestamp_data') is not False or
            expected.get('worker_sandbox_or_signed_source_qualified') is not False):
            raise Refusal('producer claim/model outside scoped reference')
        if expected['extra_raw_clock_source_sha256']!=cc['source_sha256']:
            raise Refusal('source snapshot binding failure')
        check_close('evidence',Z,expected['evidence_density'])
        check_close('normalization',tot,expected['posterior_path_mass_sum'])
        if len(p)!=expected['state_path_support']:raise Refusal('posterior support size mismatch')
        for k,v in marg.items():check_close('marg '+k,v,expected['posterior_marginals'][k])
        for k,v in res['clock_posterior'].items():check_close('clock '+k,v,expected['clock_posterior'][k])
        for i in range(2):
            check_close('mean '+str(i),mu[i],expected['X_posterior_mean'][i])
            for j in range(2):check_close('cov '+str(i)+str(j),cov[i][j],expected['X_posterior_covariance'][i][j])
    return res

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: verify_d24bb_independent.py WITNESS.json')
    witness=json.loads(Path(sys.argv[1]).read_text())
    if witness.get('schema')!='FFBBP_D24BB_REGISTERED_CLOCK_WITNESS_V1' or witness.get('claim')!=CLAIM:
        raise SystemExit('unrecognized D24BB witness')
    outcomes=[]
    for case in witness['scenarios']:
        r=review(case['native'],case['clocked'],case['model_kind'],case['producer'])
        outcomes.append({'id':case['id'],'posterior_sha256':digest(r),'evidence_density':r['evidence_density']})
    print(stable({'status':'PASS_SCOPED_D24BB_INDEPENDENT_FULL_JOINT',
          'scenarios_reviewed':len(outcomes),'outcomes':outcomes,
          'clock_prior_and_count_report_normalization_checked':True,
          'not_rigorous_interval_accuracy_or_real_clock_calibration':True}))
