"""P1/P2-R1: one bounded, genuinely joint synthetic H/G/C/O reference.

New, *separate* law from N29: one hidden binary reporting regime D_t shared
by H and C sensors with a Markov transition across two physical epochs.
Full discrete atoms include (s0,s1,d0,d1,H origins at t0/t1); an independent
Gaussian X is integrated analytically conditional on s1, with a retained
Gaussian-mixture representation. Neither real-source science nor unrestricted
TPMBM/continuous-W inference is claimed. Immutable N29/frozen W3 components
are building blocks, not reclassified as this new law.
"""
from __future__ import annotations
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from ffbbp import n29_variable_hgco as n29
from ffbbp import p1_f001_contracts as p1
from ffbbp_research_reference import w3_joint_tiny as h, w4_count_family as c

MODEL_ID = 'FFBBP_P1P2_R1_SHARED_REPORTING_HGCO_TWO_EPOCH_SYNTHETIC'
CASE_SCHEMA = 'FFBBP_P1P2_R1_SOURCE_CASE_V1'
CLAIM = 'PRIVATE_SOFT_ONLY_RESEARCH_SYNTHETIC'
REVISION = 'P1P2_R1_SYNTHETIC_SOURCE_REV_1'
SOURCE_CLASS = 'SYNTHETIC_OBSERVATION_ONLY'
SUPPORT = {'physical_states': 100, 'epochs': 2, 'labels_max': 2,
           'reporting_regime': [0,1], 'field': [-1,1], 'nuisance': [-1,1],
           'overlap_W_index': [-1,0,1,2], 'operator_X_dim': 2,
           'observations': 'N29 index-origin H; marked C; correlated linear-Gaussian O'}
# (p_report_if_zero, p_report_if_positive_count), per family, sensor, regime.
REPORT = {
 'H': {'A': ((.85,.90),(.53,.59)), 'B': ((.81,.88),(.49,.55))},
 'C': {'A': ((.80,.90),(.51,.56)), 'B': ((.77,.87),(.46,.52))},
}
BASE_HASHES = {
 'ffbbp/n29_variable_hgco.py':'538ed3f74f24c8a3bca1beb9afe75b4511ecdd50fca4363035422515cfb14daf',
 'ffbbp/p1_f001_contracts.py':'f8e4bac67a462053a70c7e81f07de78122ffd261330c3e118da8efd01a2f55c1',
 'ffbbp_research_reference/w3_joint_tiny.py':'f006d0ccebe410282fc0d3ca87e835fd107989089777a4e0945c043860efa804',
 'ffbbp_research_reference/w4_count_family.py':'e6a23b815e0a817054e24ffce9a2ee5569c19c0498005e33f649b5582a0d6f9b',
 'ffbbp_research_reference/w4_operator_family.py':'2c6238a4e5f2770f7e741e1e1602eaad7124798dbd5d36acc13ddc70a2d6b1d8',
}

class Refusal(ValueError):
    pass


def sha(x):
    # P1 canonical exact-binary64 framing, distinct from N29 legacy JSON hash.
    return p1.digest(x)


def model_contract():
    return {'schema': 'FFBBP_P1P2_R1_NAMED_MODEL_V1', 'model_id': MODEL_ID,
            'base_physical_model': h.MODEL_ID,
            'base_observation_contract': n29.MODEL_ID,
            'separate_new_model_law': True, 'family': 'JOINT_HGCO',
            'clock': {'kind':'EXACT_REGISTERED','times':[100.0,101.0],
                      'out_of_sequence':'NOT_ADMITTED'},
            'report_regime':{'prior':'P(D0=1|s0)=.30+.10*I(F0=1)+.05*I(U0=1)',
                             'transition':'P(D1=1|D0,s1)=.16+.45*D0+.10*I(F1=1)+.05*I(U1=1)',
                             'values':[0,1], 'report_probabilities':REPORT},
            'H':'W3 Poisson component rates, zero/one/2+ censored reports with origin and Gaussian single-mark density',
            'G':'W3 normalized 100-state prior and transition: birth/survival, exclusive partition, discrete nonexclusive time-varying response W, F and U',
            'C':'exposure-aware marked Poisson, same D_t reporting dependence as H',
            'O':'N29 correlated two-channel Gaussian with shared two-dimensional X, conditioned on final F/U',
            'conditional_independence':'H/C opportunities independent given full s_t,D_t; O independent given s1,X; D_t shared across both H/C families and two epochs',
            'base_measures':{'H':'sensor-indexed zero or >=2 count atoms / one marked continuous observation with origin',
                             'C':'nonnegative censored Poisson count or one mark density',
                             'O':'Lebesgue Gaussian readings conditional on active source; missingness atom',
                             'G':'finite counting; X Lebesgue Gaussian'},
            'support':SUPPORT,'source_hashes':BASE_HASHES,
            'status':'SCOPED_SYNTHETIC_REFERENCE','claim':'SOFT_ONLY',
            'real_source_qualified':False,'operational_authority':False}


def model_digest():
    return p1.digest(model_contract())


def profile():
    return p1.ModelProfile(
        profile_id='P1P2_R1_SHARED_REPORTING_TWO_EPOCH_FINITE_SYNTHETIC',
        family='JOINT_HGCO',source_model_id=MODEL_ID,
        model_source_sha256=model_digest(), base_measure_id='H_INDEXED_JANOSSY_C_MARKS_O_GAUSSIAN_G_COUNTING_V1',
        prior_law_id='W3_FINITE_PHYSICAL_AND_D0_REGIME_V1',
        transition_law_id='W3_PHYSICAL_AND_MARKOV_D1_V1',
        observation_law_ids=('SHARED_REPORT_HC_H_COUNT_AND_ORIGINS_V1','SHARED_REPORT_C_EXPOSURE_MARKS_V1',
                             'CORRELATED_O_X_GAUSSIAN_V1'),clock_law_id='EXACT_100_101_V1',
        reporting_law_id='P1P2_R1_SHARED_HC_D_V1',acquisition_law_id='FIXED_SYNTHETIC_OPPORTUNITIES_V1',
        support_description='2 physical epochs; W3 100 finite physical states; D0,D1 two states; O continuous Gaussian X conditional',
        units=(('physical_time','synthetic_time_unit'),('H_mark','synthetic_mark_unit'),
               ('C_mark','synthetic_mark_unit'),('C_exposure','synthetic_exposure_unit'),
               ('O_reading','synthetic_operator_unit')),
        admission_status='SCOPED_SYNTHETIC_REFERENCE',
        target_quantities=('full_discrete_joint','evidence_density','H_origins',
                           'group_existence','W_and_field','reporting_regime','O_gaussian_mixture'))


def source_lock():
    n29.source_lock()
    base=Path(n29.__file__).resolve().parent.parent
    for rel,expected in BASE_HASHES.items():
        if not (base/rel).is_file() or hashlib.sha256((base/rel).read_bytes()).hexdigest()!=expected:
            raise Refusal('INHERITED_SOURCE_HASH_MISMATCH:'+rel)


def make_case(H,C,O,derived=None,case_id='JOINT_SOURCE_A'):
    case={'schema':CASE_SCHEMA,'model_id':MODEL_ID,'model_sha256':model_digest(),
          'case_id':case_id,'source_class':SOURCE_CLASS,'source_revision_id':REVISION,
          'partition':'RESEARCH','rights':'SYNTHETIC_ONLY','physical_times':[100.0,101.0],
          'H':json.loads(json.dumps(H)),'C':json.loads(json.dumps(C)),
          'O':json.loads(json.dumps(O)),
          'derived_proposals':json.loads(json.dumps(derived or [])),
          'claim':CLAIM}
    case['case_sha256']=sha(case)
    return case


def _make_typed_record(fam,epoch,v):
    status=v['status']; raw=v['raw_origin_id']; mark=() if status!='ACTIVE' else (('m:'+raw,) if fam=='O' or v['event']=='SINGLE' else ())
    translated=(status if status!='ACTIVE' else ('ACTIVE_MARKED' if mark else ('ACTIVE_CENSORED' if fam!='O' and v['event']=='OVERFLOW_2PLUS' else 'ACTIVE_EMPTY')))
    if fam=='C':
        f=Fraction(str(v['exposure']));exp=f'{f.numerator}/{f.denominator}'
    else:exp=None
    return p1.OpportunityRecord(opportunity_id=f'{fam}/{epoch}/{v["sensor"]}',epoch_id=epoch,
        sensor_id=v['sensor'],channel_id=fam,status=translated,
        exposure=exp,exposure_unit='synthetic_exposure_unit' if exp is not None else None,
        reporting_law_id='P1P2_R1_SHARED_HC_D_V1' if fam in ('H','C') else 'O_N29_REPORTING_V1',
        clock_law_id='EXACT_100_101_V1',raw_event_id=raw,mark_ids=mark,
        censored_lower_bound=2 if translated=='ACTIVE_CENSORED' else None,
        exact_count=0 if translated=='ACTIVE_EMPTY' else (1 if translated=='ACTIVE_MARKED' else None))


def validate(case):
    needed={'schema','model_id','model_sha256','case_id','source_class','source_revision_id',
            'partition','rights','physical_times','H','C','O','derived_proposals','claim','case_sha256'}
    if type(case)!=dict or set(case)!=needed:raise Refusal('INVALID_CASE_SCHEMA')
    if case['schema']!=CASE_SCHEMA or case['model_id']!=MODEL_ID or case['model_sha256']!=model_digest():
        raise Refusal('MODEL_ID_MISMATCH')
    if type(case['case_id'])!=str or not case['case_id'] or len(case['case_id'])>90:
        raise Refusal('INVALID_CASE_ID')
    if case['source_class']!=SOURCE_CLASS or case['partition']!='RESEARCH' or case['rights']!='SYNTHETIC_ONLY' or case['claim']!=CLAIM:
        raise Refusal('REAL_SOURCE_OR_CLAIM_NOT_ADMITTED')
    if case['source_revision_id']!=REVISION:raise Refusal('STALE_REVISION')
    if case['case_sha256']!=sha({k:v for k,v in case.items() if k!='case_sha256'}):
        raise Refusal('CASE_SHA_MISMATCH')
    source_lock()
    # Reuse the N29 *source/opportunity parser only*, with a separate N29 case identity.
    # N29's inference law and posterior are NOT used or relabeled as the new law.
    bridge=n29.make_case(case['H'],case['C'],case['O'],case['derived_proposals'])
    bundles,_=n29.validate(bridge)
    if case['physical_times']!=[100.0,101.0]:raise Refusal('UNSUPPORTED_CLOCK')
    epochs=p1.EpochRegistry();ledger=p1.FactorLedger(case['source_revision_id'])
    for epoch in (0,1):
        rows=[]
        for fam in ('H','C','O'):
            if fam=='O' and epoch==0:continue
            source_rows=bundles[fam][epoch if fam!='O' else 0]
            for sensor in ('A','B'):
                rows.append(_make_typed_record(fam,epoch,source_rows[sensor]))
            roots=tuple(sorted(v['raw_origin_id'] for v in source_rows.values() if v['raw_origin_id']))
            if roots:
                ledger.admit(p1.FactorManifest(
                   factor_id=p1.digest([case['case_sha256'],fam,epoch,roots,model_digest()]),
                   epoch_id=epoch,raw_event_ids=roots,
                   source_revision_id=case['source_revision_id'],
                   likelihood_model_id=MODEL_ID+'/'+fam,
                   base_measure_id=model_contract()['base_measures'][fam],
                   shared_nuisance_id=f'FULL_SHARED_PHYSICAL_EPOCH_{epoch}',
                   joint_dependency_id=f'FULL_HGCO_S_D_X_JOINT_EPOCH_{epoch}'))
        epochs.admit(p1.EpochBundle(
             epoch=p1.PhysicalEpoch(epoch, f'{case["physical_times"][epoch]:.1f}',
                                   'EXACT_100_101_V1',case['source_revision_id']),
             opportunities=tuple(rows)))
    assert len(epochs.transitions())==2
    return bundles, ledger


def d0_prob(s):
    return .30+.10*(s[1]==1)+.05*(s[5]==1)


def d1_prob(d0,s1):
    return .16+.45*d0+.10*(s1[1]==1)+.05*(s1[5]==1)


def prob_regime(d,p):
    return p if d==1 else 1-p


def _parts_counts(lam,a,b,status,event,mark_density_by_origin=None):
    p0=math.exp(-lam)
    if status=='UNAVAILABLE':return (('UNOBSERVED',1.),)
    if status=='SCHEDULED_MISSING':return (('REPORT_MISSING',(1-a)*p0+(1-b)*(1-p0)),)
    if event=='EMPTY':return (('OBSERVED_EMPTY',a*p0),)
    if event=='OVERFLOW_2PLUS':return (('CENSORED_TWO_PLUS',b*n29._p2plus(lam)),)
    if mark_density_by_origin is None:raise Refusal('MISSING_MARK_DENSITY')
    return tuple((name,b*p0*rate*density) for name,rate,density in mark_density_by_origin)


def h_parts(s,op,d):
    sensor=op['sensor'];a,b=REPORT['H'][sensor][d]
    if op['status']=='UNAVAILABLE':return (('UNOBSERVED',1.),)
    rates=h.component_rates(s,sensor)
    lam=math.fsum(t[1] for t in rates)
    densities=None
    if op['status']=='ACTIVE' and op['event']=='SINGLE':
        spec=h.SENSORS[sensor];f,u=s[1],s[5];densities=[]
        for origin,rate,_ in rates:
            if origin=='CLUTTER':mu=spec['bias']+.04*u;sig=.9
            else:
                i=int(origin.split('_')[1]);mu=spec['bias']+.35*f*h.WEIGHT_VALUE[s[3+i]]+.04*u;sig=spec['noise']
            densities.append((origin,rate,h.gaussian(op['mark'],mu,sig)))
    return _parts_counts(lam,a,b,op['status'],op['event'],densities)


def h_epoch(s,ops,d):
    aa=h_parts(s,ops['A'],d);bb=h_parts(s,ops['B'],d)
    return tuple(('A:'+a+'|B:'+b,pa*pb) for a,pa in aa for b,pb in bb)


def c_factor(s,op,d):
    if op['status']=='UNAVAILABLE':return 1.
    sensor=op['sensor'];a,b=REPORT['C'][sensor][d]
    lam=c.intensity(int(s[1]==1),s[5],{'sensor':sensor,'exposure':op['exposure']})
    density=None
    if op['status']=='ACTIVE' and op['event']=='SINGLE':
        bias=c.SENSOR[sensor][2];std=c.SENSOR[sensor][3]
        mean=bias+(.35 if s[1]==1 else -.30)+.03*s[5]
        density=(('C_MARK',lam,c.normal(op['mark'],mean,std)),)
    return _parts_counts(lam,a,b,op['status'],op['event'],density)[0][1]


def local_probability_normalizer(lam,family,sensor,d):
    a,b=REPORT[family][sensor][d];p0=math.exp(-lam)
    tail=n29._p2plus(lam)
    return ((1-a)*p0+(1-b)*(1-p0)) + a*p0 + b*lam*p0 + b*tail


def run(case):
    bundles,ledger=validate(case)
    H,C,O=bundles['H'],bundles['C'],bundles['O'][0]
    # Source-first algorithm: precompute all per-epoch state/regime observations,
    # then advance the physical state ONCE per epoch independent of sensor count.
    hterm={}; cterm={}
    for epoch in (0,1):
        for s in h.STATES:
            for d in (0,1):
                hterm[(epoch,s,d)]=h_epoch(s,H[epoch],d)
                cterm[(epoch,s,d)]=c_factor(s,C[epoch]['A'],d)*c_factor(s,C[epoch]['B'],d)
    op={(f,u):n29.O_conditional((0,f,0,-1,-1,u),O) for f in (-1,1) for u in (-1,1)}
    masses={}
    for s0 in h.STATES:
        p0=h.prior(s0)
        if not p0:continue
        for d0 in (0,1):
            initial=p0*prob_regime(d0,d0_prob(s0))*cterm[(0,s0,d0)]
            for s1 in h.STATES:
                q=h.transition(s0,s1)
                if q<=0:continue
                base=initial*q*op[(s1[1],s1[5])][0]
                for d1 in (0,1):
                    pres=base*prob_regime(d1,d1_prob(d0,s1))*cterm[(1,s1,d1)]
                    for a0,like0 in hterm[(0,s0,d0)]:
                        for a1,like1 in hterm[(1,s1,d1)]:
                            v=pres*like0*like1
                            if v>0:masses[(s0,s1,d0,d1,a0,a1)]=v
    evidence=math.fsum(masses.values())
    if not math.isfinite(evidence) or evidence<=0:raise Refusal('NONPOSITIVE_EVIDENCE')
    joint={k:v/evidence for k,v in masses.items()}
    if abs(math.fsum(joint.values())-1)>2e-11:raise Refusal('JOINT_NOT_NORMALIZED')
    marg=defaultdict(float);op_weight=defaultdict(float)
    for (s0,s1,d0,d1,a0,a1),p in joint.items():
        marg['N0:'+str(s0[0].bit_count())]+=p
        marg['N1:'+str(s1[0].bit_count())]+=p
        marg['FIELD_1:'+str(s1[1])]+=p
        marg['GROUP_1:'+str(s1[2])]+=p
        marg['NUISANCE_1:'+str(s1[5])]+=p
        marg['D0:'+str(d0)]+=p;marg['D1:'+str(d1)]+=p
        marg['D_PATH:'+str((d0,d1))]+=p
        marg['H_PATH:'+str((s0[0],s1[0]))]+=p
        marg['W1:'+str((s1[3],s1[4]))]+=p
        marg['H_ORIGIN_0:'+a0]+=p;marg['H_ORIGIN_1:'+a1]+=p
        op_weight[(s1[1],s1[5])]+=p
        if s1[0]==3:
            marg['BOTH_EXIST']+=p
            if s1[2]==1:marg['BOTH_EXIST_AND_GROUPED']+=p
    marg['P_GROUP_GIVEN_BOTH']=marg['BOTH_EXIST_AND_GROUPED']/marg['BOTH_EXIST'] if marg['BOTH_EXIST'] else None
    mean=sum((w*op[fu][1] for fu,w in op_weight.items()), np.zeros(2))
    cov=sum((w*(op[fu][2]+np.outer(op[fu][1],op[fu][1])) for fu,w in op_weight.items()),np.zeros((2,2)))-np.outer(mean,mean)
    cov=(cov+cov.T)*.5
    if np.linalg.eigvalsh(cov).min()<=0:raise Refusal('MIXTURE_COVARIANCE_NOT_PSD')
    # The complete X-conditioned density is determined by each discrete atom's
    # final (F,U) and this fixed four-component Gaussian table, not only moments.
    mixtures=[{'field':f,'nuisance':u,'weight':float(op_weight[(f,u)]),
               'mean':op[(f,u)][1].tolist(),'covariance':op[(f,u)][2].tolist()}
              for f in (-1,1) for u in (-1,1)]
    result={'schema':'FFBBP_P1P2_R1_FULL_JOINT_RESULT_V1',
       'case_sha256':case['case_sha256'],'model_sha256':model_digest(),
       'profile_sha256':profile().identity,'source_revision_id':REVISION,
       'evidence_density':evidence,'joint_size':len(joint),
       'full_discrete_joint_coordinates':True,'conditional_operator_X':'ANALYTIC_GAUSSIAN_MIXTURE',
       'marginals':dict(sorted(marg.items())),'operator_mean':mean.tolist(),
       'operator_covariance':cov.tolist(),
       'operator_mixture_components':mixtures,
       'operator_atom_mapping':'each discrete atom (s0,s1,d0,d1,orig0,orig1) uses Gaussian X component indexed by s1.field,s1.nuisance',
       'factor_ledger_commitment':ledger.commitment(),
       'factor_ledger':[p1.digest(x.__dict__) for x in ledger.snapshot()],
       'one_physical_transition':True,
       'source_class':SOURCE_CLASS,'claim':'SOFT_ONLY',
       'real_source_admission':'DENIED','causal_attribution':'ABSTAIN',
       'independent_physical_calibration':False,'full_programme_release':'DENY_FULL_RELEASE'}
    return result,joint
