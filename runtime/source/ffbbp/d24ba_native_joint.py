"""D24BA: one source-locked W3/W4 synthetic joint H/G/C/O reference.

NEW conditional finite/Gaussian law, not a claim that the three historical
standalone posterior distributions are the same law.  No raw/source class other
than sealed synthetic examples, no general PMBM, no empirical inference.

For S_t=(H_t,F_t,G_t,W_t,U_t), X in R^2:
 p(S0,S1,X,D) = p_W3(S0) K_W3(S1|S0)
   * Normal(X; m(F1,G1), P_W4)
   * prod_t L_W3(D_HG,t|S_t) L_W4C(D_C,t|F_t,U_t)
   * L_W4O(D_O|X),
with the *same* W3 binary nuisance U used by C and an independent W4O
Gaussian shared reading nuisance already marginalized into R.  The W4
standalone C field/nuisance priors and O unconditional mean prior are NOT
multiplied; their conditional laws are reused under the new declared joint law.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Mapping
import hashlib
import json
import math

import numpy as np
from ffbbp_research_reference import w3_joint_tiny as hg
from ffbbp_research_reference import w4_count_family as cnt
from ffbbp_research_reference import w4_operator_family as op

CLAIM = 'PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL'
MODEL = 'FFBBP_D24BA_W3_W4_CONDITIONAL_FINITE_GAUSSIAN_JOINT_V1'
FAMILIES = ('HG','C','O')
MEASURES = {'HG':'MARKED_POINT_PROCESS_MIXED_DISCRETE_LEBESGUE',
            'C':'COUNTING_TIMES_MARK_LEBESGUE',
            'O':'ACTIVE_READINGS_LEBESGUE_WITH_REPORT_MASS'}
# Byte pins to the dev50 W3 and W4 reference family source, not authenticity.
PINS = {'HG':('w3_joint_tiny.py','f006d0ccebe410282fc0d3ca87e835fd107989089777a4e0945c043860efa804'),
        'C':('w4_count_family.py','e6a23b815e0a817054e24ffce9a2ee5569c19c0498005e33f649b5582a0d6f9b'),
        'O':('w4_operator_family.py','2c6238a4e5f2770f7e741e1e1602eaad7124798dbd5d36acc13ddc70a2d6b1d8')}
TIME_MAP = {'HG':'t_joint = t_source - 100','C':'t_joint = t_source','O':'t_joint = t_source = 2'}
# New *registered synthetic coupling*.  Conditional O prior shifts with W3
# field and group.  P and H, correlated reading covariance and reporting law
# remain W4-O0 native.  O is a continuous Gaussian mixture, not a binary toy.
SHIFT_F = np.array([.20,.10], dtype=float)
SHIFT_G = np.array([.00,.07], dtype=float)

class Refusal(ValueError):pass

def stable(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)

def digest(obj):return hashlib.sha256(stable(obj).encode()).hexdigest()

PROFILE = {'schema':MODEL,'model_hg':hg.MODEL_ID,'model_c':cnt.TYPE,'model_o':op.TYPE,
    'prior_owner':'W3 H/G full joint S0 and transition only',
    'C_z':'(F == +1) -> z=1; (F == -1) -> z=0',
    'C_u':'W3 U_t (one prior; W4-C0 u prior deliberately not multiplied)',
    'O_conditional_prior':'Normal(W4O.MEAN0 + [0.20,0.10]*F1 + [0,0.07]*G1,W4O.COV0)',
    'O_additive_shared_nuisance':'W4O COMMON=0.09 integrated into R',
    'conditional_independence':'HG and C independent only conditional on full S_t including shared U_t; O readings conditionally independent given X and shared normal noise integrated JOINTLY',
    'time_map':TIME_MAP,'measures':MEASURES,'source_files_sha256':{k:p[1] for k,p in PINS.items()},
    'decision':CLAIM}
MODEL_DIGEST=digest(PROFILE)

def check_source_pins():
    mods={'HG':hg,'C':cnt,'O':op}
    for family, (fname, expected) in PINS.items():
        loc=Path(mods[family].__file__)
        if loc.name != fname or hashlib.sha256(loc.read_bytes()).hexdigest()!=expected:
            raise Refusal('unqualified native source byte identity: '+family)
    return True

def native_case(family,mode='ACTIVE'):
    if family=='HG':return hg.build_case(mode)
    if family=='C':return cnt.frozen(mode)
    if family=='O':return op.build(mode)
    raise Refusal('unregistered observation family')

def family_source_sha(family,case):
    return case['case_sha256'] if family=='HG' else case['source_sha256']

def inspect_bundle(bundle:Mapping):
    check_source_pins()
    if type(bundle) is not dict or set(bundle)!=set(FAMILIES):raise Refusal('all three native families required')
    try:
        cases={f:bundle[f] for f in FAMILIES}
        eh=hg.check_case(cases['HG'])
        ec=cnt.validate(cases['C'])
        eo=op.check(cases['O'])
    except (hg.Refusal,cnt.Refusal,op.Refusal,KeyError,TypeError,ValueError) as exc:
        raise Refusal('native fixture/ref/source refusal: '+str(exc)) from exc
    # This is an explicitly new synthetic clock alignment, not inherited real
    # calibration.  Original W3 times 100,101 map to common 0,1.
    if [ep['time']-100 for ep in cases['HG']['epochs']] != [0.,1.]:raise Refusal('W3 clock mapping invalid')
    if [ep['time'] for ep in cases['C']['epochs']] != [0.,1.]:raise Refusal('C clock mapping invalid')
    if cases['O']['event_time']!=2.:raise Refusal('O clock mapping invalid')
    roots=set();lineage=[]
    for family,epochs in (('HG',eh),('C',ec)):
        for t,row in enumerate(epochs):
            for s in ('A','B'):
                p=row[s];r=p['raw_origin_id'] if family=='HG' else p['source_id']
                if r is not None:
                    if r in roots:raise Refusal('duplicate physical root across families')
                    roots.add(r)
                lineage.append({'family':family,'epoch':t,'sensor':s,'status':p['status'],
                                'root':r,'base_measure':MEASURES[family]})
    for s in ('A','B'):
        p=eo[s];r=p['raw_origin_id']
        if r is not None:
            if r in roots:raise Refusal('duplicate O source root')
            roots.add(r)
        lineage.append({'family':'O','epoch':2,'sensor':s,'status':p['status'],
                        'root':r,'base_measure':MEASURES['O']})
    return eh,ec,eo,tuple(lineage)

def gaussian_conditional(ops:dict, field:int, group:int):
    """W4 O0 standard Gaussian identity conditional on NEW W3 field/group shift.

    The continuous X prior integrates analytically.  Density is relative to
    Lebesgue measure on the ACTIVE reading dimensions, while missingness
    contributes a discrete reporting-event probability.
    """
    if field not in (-1,1) or group not in (0,1):raise Refusal('unadmitted joint state')
    sensors=tuple(s for s in ('A','B') if ops[s]['status']=='ACTIVE')
    if not sensors:raise Refusal('no active O reading in frozen profile')
    prior_mean=op.MEAN0+SHIFT_F*field+SHIFT_G*group
    H=np.stack([op.H[s] for s in sensors])
    y=np.array([ops[s]['reading'] for s in sensors], dtype=float)
    R=np.diag([op.VAR[s] for s in sensors])+op.COMMON*np.ones((len(sensors),len(sensors)))
    total=H@op.COV0@H.T+R
    cross=op.COV0@H.T
    post_mu=prior_mean+cross@np.linalg.solve(total,y-H@prior_mean)
    post_cov=op.COV0-cross@np.linalg.solve(total,cross.T)
    report_prob=math.prod(op.DROP if ops[s]['status']=='SCHEDULED_MISSING' else (1-op.DROP)
                         for s in ('A','B') if ops[s]['status']!='UNAVAILABLE')
    L=report_prob*op.evidence_nd(y,H@prior_mean,total)
    if not math.isfinite(L) or L<=0 or np.linalg.eigvalsh(post_cov).min()<=0:raise Refusal('bad Gaussian evidence or posterior covariance')
    return L, post_mu, post_cov

@dataclass(frozen=True)
class Result:
    report:dict
    joint:dict # keys are W3 state-pairs; values are posterior path probabilities


def calculate(bundle:dict, *, return_joint=True, worker_proposals=None)->Result:
    eh,ec,eo,lineage=inspect_bundle(bundle)
    if worker_proposals is None:worker_proposals={}
    if type(worker_proposals) is not dict or not set(worker_proposals)<=set(('C','O')):
        raise Refusal('unauthorized worker family or result')
    if worker_proposals:
        # Evidence is only a worker PROPOSAL. Owner independently checks the
        # native conditional factors and remains responsible for one posterior.
        from .d24ba_isolated_ports import verify_proposal
        for fam,reply in worker_proposals.items():verify_proposal(reply,fam,bundle[fam])
    states=hg.STATES
    # All listed W4 measurement conditional factors are used on W3 states;
    # their own original priors are *not* imported or multiplied.
    joint_local=[]
    for t in range(2):
        per={}
        for idx,s in enumerate(states):
            l_hg=math.fsum(q for _,q in hg.epoch_factor(s,eh[t]))
            if 'C' in worker_proposals:
                l_c=worker_proposals['C']['values']['epoch_count_factors'][t][idx]
            else:
                l_c=math.prod(cnt.factor(1 if s[1]==1 else 0,s[5],ec[t][sensor]) for sensor in ('A','B'))
            if not (math.isfinite(l_hg) and math.isfinite(l_c) and l_hg>=0 and l_c>=0):raise Refusal('invalid native likelihood')
            per[s]=l_hg*l_c
        joint_local.append(per)
    if 'O' in worker_proposals:
        wt=worker_proposals['O']['values']['conditional_gaussians']
        gauss={(f,g):(wt[f'{f}:{g}']['density'],np.array(wt[f'{f}:{g}']['mean']),
                      np.array(wt[f'{f}:{g}']['covariance'])) for f in (-1,1) for g in (0,1)}
    else:
        gauss={(f,g):gaussian_conditional(eo,f,g) for f in (-1,1) for g in (0,1)}
    prior={s:hg.prior(s) for s in states}
    prediction={s:prior[s]*joint_local[0][s] for s in states}
    weights={}
    for s0 in states:
        if prediction[s0]==0:continue
        for s1 in states:
            k=hg.transition(s0,s1)
            if k==0:continue
            w=prediction[s0]*k*joint_local[1][s1]*gauss[(s1[1],s1[2])][0]
            if w>0:weights[(s0,s1)]=w
    evidence=math.fsum(weights.values())
    if not math.isfinite(evidence) or evidence<=0:raise Refusal('NUMERIC_INCONCLUSIVE: zero/nonfinite joint evidence')
    joint={key:w/evidence for key,w in weights.items()}
    total=math.fsum(joint.values())
    if abs(total-1)>5e-12:raise Refusal('joint normalization failure')
    # Mixed discrete-continuous posterior = sum_{s0,s1} p(s0,s1|data)
    #   Normal(X | conditional posterior given terminal f/group and O readings).
    probs={k:math.fsum(p for (s0,s1),p in joint.items() if selector(s0,s1)) for k,selector in {
        'F1_HIGH': lambda a,b:b[1]==1,
        'GROUP1_TOGETHER':lambda a,b:b[2]==1,
        'N1_0':lambda a,b:b[0].bit_count()==0,
        'N1_1':lambda a,b:b[0].bit_count()==1,
        'N1_2':lambda a,b:b[0].bit_count()==2,
        'BOTH_LIVE_GROUPED':lambda a,b:b[0]==3 and b[2]==1,
        'U1_POSITIVE':lambda a,b:b[5]==1,
        'SURVIVOR_0':lambda a,b:bool((a[0]&b[0])&1),
        'SURVIVOR_1':lambda a,b:bool((a[0]&b[0])&2),
       }.items()}
    # Gaussian mixture moments using the full (not MAP) path posterior.
    prior_probs={(f,g):math.fsum(p for (_,s1),p in joint.items() if (s1[1],s1[2])==(f,g))
                 for f,g in gauss}
    means={k:gauss[k][1] for k in gauss}
    mu=sum((p*means[k] for k,p in prior_probs.items()),np.zeros(2))
    cov=sum((p*(gauss[k][2]+np.outer(means[k]-mu,means[k]-mu)) for k,p in prior_probs.items()),np.zeros((2,2)))
    if min(np.linalg.eigvalsh(cov))<=0:raise Refusal('nonpositive mixed covariance')
    report={'schema':'FFBBP_D24BA_NATIVE_HGCO_JOINT_WITNESS_V1',
        'model':MODEL,'model_digest':MODEL_DIGEST,'claim':CLAIM,'status':'PASS_SCOPED_SYNTHETIC_REFERENCE_ONLY',
        'posterior_owner':'ONE_W3_W4_CONDITIONAL_FINITE_GAUSSIAN_OWNER',
        'source_class':'SYNTHETIC_TEST_ONLY',
        'family_source_hashes':{f:family_source_sha(f,bundle[f]) for f in FAMILIES},
        'family_native_file_sha256':{k:v[1] for k,v in PINS.items()},
        'source_opportunities':list(lineage),'raw_roots_used_once':True,
        'times_aligned_only_under_new_synthetic_clock_map':True,
        'w3_100_states':len(states),'path_support':len(joint),
        'evidence_density':evidence,
        'posterior_marginals':probs,
        'terminal_field_group_masses':{f'{f}:{g}':p for (f,g),p in sorted(prior_probs.items())},
        'X_posterior_mean':mu.tolist(),'X_posterior_covariance':cov.tolist(),
        'full_joint_discrete_sum':total,
        'complete_continuous_gaussian_mixture_integral':total,
        'base_measure':MEASURES,
        'prior_counted_once':True,'continuous_O_not_discretized':True,
        'origin_labels_integrated_not_collapsed':True,
        'worker_factor_proposal_used':sorted(worker_proposals),
        'standalone_native_W3_W4_posteriors_not_multiplied':True,
        'clock_uncertainty_integrated':False,
        'native_W3_W4_original_model_bayesian_equivalence_claim':False,
        'general_HGCO_or_empirical_operational_authority':False}
    return Result(report,joint if return_joint else {})
