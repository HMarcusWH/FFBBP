"""P1/P2-R4 — *new*, bounded H/G/C/O shared-calibration generative law.

Two physical epochs, physical 100-state G/H path, Markov calibration K0,K1.
K changes H's count rate/mark distribution AND the correlated O sensor offset;
C keeps the independent N29 exposure-aware marked count law. The O latent
Gaussian X remains an exact conditional mixture, not a hard reconstruction.
This is a private synthetic reference, not physical sensor calibration.
"""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from ffbbp import p1p2_r1_shared_reporting as r1
from ffbbp import n29_variable_hgco as n29
from ffbbp import p1_f001_contracts as p1
from ffbbp_research_reference import w3_joint_tiny as h

MODEL_ID = 'FFBBP_P1P2_R4_SHARED_CALIBRATION_HO_TWO_EPOCH_SYNTHETIC'
CASE_SCHEMA = 'FFBBP_P1P2_R4_CALIBRATION_CASE_V1'
SOURCE_CLASS = 'SYNTHETIC_OBSERVATION_ONLY'
REVISION = 'P1P2_R4_SYNTHETIC_SOURCE_REV_1'
CLAIM = 'PRIVATE_SOFT_ONLY_RESEARCH_SYNTHETIC'
K_SHIFT_H = {'A':.22,'B':-.19}    # mean shifts per K sign
K_SHIFT_O = {'A':.26,'B':-.13}    # reading shifts per K sign
K_LOGRATE_CLUTTER = .105
K_LOGRATE_TARGET = .045
SUPPORT = {'physical_epochs':2,'physical_states':100,'entity_labels_max':2,
           'calibration_K':[0,1],'field':[-1,1],'nuisance':[-1,1],
           'overlap_W_index':[-1,0,1,2], 'operator_X_dim':2}
R1_SHA = '4422c4a08ffeab5f04212e5fc48200731be4ad71c390802942342e44659bb599'
BASE_HASHES = {**r1.BASE_HASHES,'ffbbp/p1p2_r1_shared_reporting.py':R1_SHA}

class Refusal(ValueError):pass


def source_lock():
    r1.source_lock()
    base=Path(__file__).resolve().parent.parent
    for rel,want in BASE_HASHES.items():
        fp=base/rel
        if not fp.is_file() or hashlib.sha256(fp.read_bytes()).hexdigest()!=want:
            raise Refusal('R4_SOURCE_LOCK_MISMATCH:'+rel)


def model_contract():
    return {'schema':'FFBBP_P1P2_R4_CALIBRATION_MODEL_V1','model_id':MODEL_ID,
       'family':'JOINT_HGCO','separate_from_R1':True,
       'R1_reporting_regime_inherited':False,
       'physical':'W3 normalized 100-state two-epoch H/G with birth, survival, partition, time-varying overlapping W, field and nuisance',
       'K_law':{'values':[0,1],
                'p_K0_1':'0.39+0.08 I(U0=1)+0.05 I(F0=1)',
                'p_K1_1':'0.19+0.48 I(K0=1)+0.07 I(G1=1)',
                'calibration_mean_shift_H':K_SHIFT_H,'calibration_mean_shift_O':K_SHIFT_O,
                'clutter_log_rate_per_sign':K_LOGRATE_CLUTTER,
                'target_log_rate_per_sign':K_LOGRATE_TARGET},
       'H':'W3 origin-resolved Poisson counts and marks, K-shifted rate and mark, N29 fixed zero/positive reporting',
       'G':'unchanged W3 normalized interacting finite population, exclusive partitions, nonexclusive weights, field',
       'C':'unchanged N29 exposure-aware marked Poisson C law; depends on shared F/U, not on K given physical state',
       'O':'N29 two-channel correlated Gaussian O law, common K-shift added before integrating X',
       'conditional_independence':'H and C independent given physical state,K; H/O dependent marginally through shared K; sensors conditionally independent only given full K,field,nuisance and X',
       'base_measures':{'physical_K_origin':'finite counting','H':'origin indexed count/censor atoms or single continuous mark','C':'Poisson count/censor atoms or mark density with exposure',
                        'O':'Gaussian Lebesgue density conditional on active channels and B reporting atom','X':'Lebesgue Gaussian'},
       'time':[100.0,101.0],'admission':'SYNTHETIC_ONLY', 'source_hashes':BASE_HASHES,
       'support':SUPPORT,'scientifically_calibrated':False,'real_source_qualified':False,
       'claim':'SOFT_ONLY','programme_release':'DENY_FULL_RELEASE'}


def model_digest():return p1.digest(model_contract())

# Public case-identity helper required by the inherited transaction interface.
def sha(x):return p1.digest(x)


def profile():
    return p1.ModelProfile(profile_id='P1P2_R4_SHARED_CALIBRATION_HO_TWO_EPOCH_SYNTHETIC',
      family='JOINT_HGCO',source_model_id=MODEL_ID,model_source_sha256=model_digest(),
      base_measure_id='H_K_SHIFTED_ORIGINS_C_N29_MARKS_O_K_SHIFTED_GAUSSIAN_G_COUNTING_V1',
      prior_law_id='W3_PHYSICAL_AND_K0_CALIBRATION_V1',
      transition_law_id='W3_PHYSICAL_AND_K1_MARKOV_CALIBRATION_V1',
      observation_law_ids=('H_K_CALIBRATED_COUNT_MARKS_V1','C_N29_EXPOSURE_MARKS_V1','O_K_CORRELATED_GAUSSIAN_V1'),
      clock_law_id='EXACT_100_101_V1',reporting_law_id='N29_FIXED_H_C_AND_O_B_DROP_V1',
      acquisition_law_id='FIXED_SYNTHETIC_OPPORTUNITIES_V1',
      support_description='2 epochs; 100 W3 states; binary Markov K0,K1 shared by H and O; X Gaussian conditional',
      units=(('physical_time','synthetic_time_unit'),('H_mark','synthetic_mark_unit'),
             ('C_mark','synthetic_mark_unit'),('C_exposure','synthetic_exposure_unit'),
             ('O_reading','synthetic_operator_unit')),
      admission_status='SCOPED_SYNTHETIC_REFERENCE',
      target_quantities=('full_discrete_joint','evidence_density','H_origins','group_existence',
                         'W_and_field','K_calibration','O_gaussian_mixture'))


def make_case(H,C,O,derived=None,case_id='K_CALIBRATION_CASE_A'):
    case={'schema':CASE_SCHEMA,'model_id':MODEL_ID,'model_sha256':model_digest(),
          'case_id':case_id,'source_class':SOURCE_CLASS,'source_revision_id':REVISION,
          'partition':'RESEARCH','rights':'SYNTHETIC_ONLY','physical_times':[100.,101.],
          'H':deepcopy(H),'C':deepcopy(C),'O':deepcopy(O),
          'derived_proposals':deepcopy(derived or []),'claim':CLAIM}
    case['case_sha256']=p1.digest(case)
    return case


def validate(case):
    required={'schema','model_id','model_sha256','case_id','source_class','source_revision_id',
             'partition','rights','physical_times','H','C','O','derived_proposals','claim','case_sha256'}
    if type(case)!=dict or set(case)!=required:raise Refusal('INVALID_R4_SCHEMA')
    if (case['schema'],case['model_id'],case['model_sha256']) != (CASE_SCHEMA,MODEL_ID,model_digest()):
        raise Refusal('MODEL_LAW_MISMATCH')
    if type(case['case_id'])!=str or not 0<len(case['case_id'])<=90:raise Refusal('INVALID_CASE_ID')
    if (case['source_class'],case['source_revision_id'],case['partition'],case['rights'],case['claim'])!=(SOURCE_CLASS,REVISION,'RESEARCH','SYNTHETIC_ONLY',CLAIM):
        raise Refusal('REAL_SOURCE_OR_CLAIM_NOT_ADMITTED')
    if case['case_sha256']!=p1.digest({k:v for k,v in case.items() if k!='case_sha256'}):
        raise Refusal('SOURCE_CASE_DIGEST_MISMATCH')
    if case['physical_times']!=[100.,101.]:raise Refusal('UNSUPPORTED_PHYSICAL_CLOCK')
    source_lock()
    # Reuse the independently preserved R1 *parser and source semantics*.
    # R1's reporting-regime probabilistic law and posterior are never reused.
    parsed,_=r1.validate(r1.make_case(case['H'],case['C'],case['O'],case['derived_proposals']))
    ledger=p1.FactorLedger(REVISION)
    for epoch in (0,1):
        for family in ('H','C','O'):
            if family=='O' and epoch==0:continue
            row=parsed[family][epoch if family!='O' else 0]
            roots=tuple(sorted(v['raw_origin_id'] for v in row.values() if v['raw_origin_id']))
            if roots:
                ledger.admit(p1.FactorManifest(
                    factor_id=p1.digest([MODEL_ID,case['case_sha256'],family,epoch,roots]),
                    epoch_id=epoch,raw_event_ids=roots,source_revision_id=REVISION,
                    likelihood_model_id=MODEL_ID+'/'+family,
                    base_measure_id=model_contract()['base_measures'][family],
                    shared_nuisance_id=f'PHYSICAL_K_CALIBRATION_EPOCH_{epoch}',
                    joint_dependency_id=f'FULL_HGCO_K_AND_SHARED_FU_EPOCH_{epoch}'))
    return parsed,ledger


def p_k0(s):return .39+.08*(s[5]==1)+.05*(s[1]==1)

def p_k1(k0,s1):return .19+.48*(k0==1)+.07*(s1[2]==1)

def prob(k,p):return p if k==1 else 1.-p


def h_parts(s,op,k):
    if op['status']=='UNAVAILABLE':return (('UNOBSERVED',1.),)
    sn=op['sensor'];ks=2*k-1;spec=h.SENSORS[sn];f,u=s[1],s[5]
    rates=[]
    for name,rate,_ in h.component_rates(s,sn):
        factor=math.exp((K_LOGRATE_CLUTTER if name=='CLUTTER' else K_LOGRATE_TARGET)*ks)
        rates.append((name,rate*factor))
    lam=math.fsum(v for _,v in rates);p0=math.exp(-lam)
    if op['status']=='SCHEDULED_MISSING':
        return (('REPORT_MISSING',(1-n29.H_REPORT_ZERO)*p0+(1-n29.H_REPORT_NONZERO)*(1-p0)),)
    if op['event']=='EMPTY':return (('OBSERVED_EMPTY',n29.H_REPORT_ZERO*p0),)
    if op['event']=='OVERFLOW_2PLUS':return (('CENSORED_TWO_PLUS',n29.H_REPORT_NONZERO*n29._p2plus(lam)),)
    out=[]
    for origin,rate in rates:
        if origin=='CLUTTER':mu=spec['bias']+.04*u;std=.9
        else:
            i=int(origin.split('_')[1]);mu=spec['bias']+.35*f*h.WEIGHT_VALUE[s[3+i]]+.04*u;std=spec['noise']
        mu+=K_SHIFT_H[sn]*ks
        out.append((origin,n29.H_REPORT_NONZERO*p0*rate*h.gaussian(op['mark'],mu,std)))
    return tuple(out)


def h_epoch(s,ops,k):
    A=h_parts(s,ops['A'],k);B=h_parts(s,ops['B'],k)
    return tuple(('A:'+a+'|B:'+b,pa*pb) for a,pa in A for b,pb in B)


def o_conditional(s,ops,k):
    ks=2*k-1
    local=deepcopy(ops)
    for sn in ('A','B'):
        if local[sn]['status']=='ACTIVE':
            local[sn]['reading']-=K_SHIFT_O[sn]*ks
    # Analytic Gaussian marginal and posterior of X at the shifted readings.
    return n29.O_conditional(s,local)


def h_probability_mass(lam):
    p0=math.exp(-lam)
    return ((1-n29.H_REPORT_ZERO)*p0+(1-n29.H_REPORT_NONZERO)*(1-p0)
            +n29.H_REPORT_ZERO*p0+n29.H_REPORT_NONZERO*lam*p0
            +n29.H_REPORT_NONZERO*n29._p2plus(lam))


def run(case):
    observed,ledger=validate(case)
    H,C,O=observed['H'],observed['C'],observed['O'][0]
    hlike={};clike={}
    for epoch in (0,1):
        for state in h.STATES:
            clike[(epoch,state)]=n29.C_factor(state,C[epoch]['A'])*n29.C_factor(state,C[epoch]['B'])
            for k in (0,1):
                hlike[(epoch,state,k)]=h_epoch(state,H[epoch],k)
    gaussian={(f,u,k):o_conditional((0,f,0,-1,-1,u),O,k)
              for f in (-1,1) for u in (-1,1) for k in (0,1)}
    mass={}
    for x in h.STATES:
        px=h.prior(x)*clike[(0,x)]
        for k0 in (0,1):
            z0=px*prob(k0,p_k0(x))
            for y in h.STATES:
                qt=h.transition(x,y)
                if qt<=0:continue
                initial=z0*qt*clike[(1,y)]
                for k1 in (0,1):
                    e=initial*prob(k1,p_k1(k0,y))*gaussian[(y[1],y[5],k1)][0]
                    for a0,v0 in hlike[(0,x,k0)]:
                        for a1,v1 in hlike[(1,y,k1)]:
                            v=e*v0*v1
                            if v>0:mass[(x,y,k0,k1,a0,a1)]=v
    evidence=math.fsum(mass.values())
    if evidence<=0 or not math.isfinite(evidence):raise Refusal('NONPOSITIVE_EVIDENCE')
    joint={key:v/evidence for key,v in mass.items()}
    if abs(math.fsum(joint.values())-1)>2e-11:raise Refusal('NOT_NORMALIZED')
    marg=defaultdict(float);gweight=defaultdict(float)
    for (s0,s1,k0,k1,a0,a1),p in joint.items():
        marg['N0:'+str(s0[0].bit_count())]+=p;marg['N1:'+str(s1[0].bit_count())]+=p
        marg['FIELD_1:'+str(s1[1])]+=p;marg['GROUP_1:'+str(s1[2])]+=p
        marg['NUISANCE_1:'+str(s1[5])]+=p
        marg['K0:'+str(k0)]+=p;marg['K1:'+str(k1)]+=p
        marg['K_PATH:'+str((k0,k1))]+=p
        marg['H_PATH:'+str((s0[0],s1[0]))]+=p
        marg['W1:'+str((s1[3],s1[4]))]+=p
        marg['H_ORIGIN_0:'+a0]+=p;marg['H_ORIGIN_1:'+a1]+=p
        gweight[(s1[1],s1[5],k1)]+=p
        if s1[0]==3:
            marg['BOTH_EXIST']+=p
            if s1[2]==1:marg['BOTH_EXIST_AND_GROUPED']+=p
    marg['P_GROUP_GIVEN_BOTH']=(marg['BOTH_EXIST_AND_GROUPED']/marg['BOTH_EXIST']) if marg['BOTH_EXIST'] else None
    mix=[{'field':f,'nuisance':u,'calibration_K1':k,
          'weight':float(gweight[(f,u,k)]),'mean':gaussian[(f,u,k)][1].tolist(),
          'covariance':gaussian[(f,u,k)][2].tolist()}
         for f in (-1,1) for u in (-1,1) for k in (0,1)]
    m=sum((c['weight']*np.array(c['mean']) for c in mix),np.zeros(2))
    covariance=sum((c['weight']*(np.asarray(c['covariance'])+np.outer(c['mean'],c['mean'])) for c in mix),np.zeros((2,2)))-np.outer(m,m)
    covariance=(covariance+covariance.T)*.5
    if np.linalg.eigvalsh(covariance).min()<=0:raise Refusal('COVARIANCE_NOT_POSITIVE')
    result={'schema':'FFBBP_P1P2_R4_CALIBRATION_FULL_JOINT_RESULT_V1',
        'case_sha256':case['case_sha256'],'model_sha256':model_digest(),
        'profile_sha256':profile().identity,'source_revision_id':REVISION,
        'evidence_density':evidence,'joint_size':len(joint),
        'full_discrete_joint_coordinates':True,
        'conditional_operator_X':'ANALYTIC_EIGHT_COMPONENT_GAUSSIAN_MIXTURE',
        'marginals':dict(sorted(marg.items())),'operator_mean':m.tolist(),
        'operator_covariance':covariance.tolist(),'operator_mixture_components':mix,
        'operator_atom_mapping':'each full discrete atom uses Gaussian component indexed by final field,nuisance,K1',
        'factor_ledger_commitment':ledger.commitment(),
        'factor_ledger':[p1.digest(x.__dict__) for x in ledger.snapshot()],
        'one_physical_transition':True,'source_class':SOURCE_CLASS,
        'claim':'SOFT_ONLY','real_source_admission':'DENIED',
        'physical_calibration_verified':False,'causal_attribution':'ABSTAIN',
        'full_programme_release':'DENY_FULL_RELEASE'}
    return result,joint
