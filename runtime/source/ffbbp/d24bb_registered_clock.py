"""D24BB: bounded registered source-law and shared/independent discrete-clock reference.

A new synthetic marked-count opportunity at recorded t=.5 can correspond to
physical epoch t=0 or t=1. Two separate raw sensor observations may share
ONE latent clock (SHARED_CLOCK), or have independent latent epoch assignments
(INDEPENDENT_CLOCK). Both are complete normalized priors on the unknown epoch
and use the W4-C0 source Poisson/mark *conditional* likelihood, with W3
field and nuisance states. The clock is summed out inside each path BEFORE
posterior normalization, never by averaging separate posterior scores.

The core W3/W4 joint law is D24BA's declared NEW synthetic coupling, not
historical W3/C/O standalone law equivalence. The only new source rows that
can vary are synthetic D24BB clocked count opportunities. Exact continuous
clock uncertainty, calibrated real sources, physical causal proof, and full
security/worker isolation are not claimed.
"""
from __future__ import annotations
import hashlib, json, math
from dataclasses import dataclass
from fractions import Fraction
from typing import Any
import numpy as np
from ffbbp_research_reference import w4_count_family as cnt
from . import d24ba_native_joint as base

CLAIM='PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL'
SCHEMA='FFBBP_D24BB_CLOCKED_MARKED_COUNT_SOURCE_V1'
PROFILE_SCHEMA='FFBBP_D24BB_REGISTERED_COMMON_LAW_V1'
REPORT_SCHEMA='FFBBP_D24BB_CLOCK_MARGINAL_JOINT_REPORT_V1'
ROLE='SYNTHETIC_GENERATED_NEW_RAW_COUNT_ONLY'
BASE_MEASURE='COUNTING_TIMES_MARK_LEBESGUE_WITH_REPORT_ATOM'
MODEL_KIND=('SHARED_CLOCK','INDEPENDENT_CLOCK')
CLOCK_EPOCHS=(0,1)
CLOCK_WEIGHTS=(Fraction(2,5),Fraction(3,5))

class Refusal(ValueError):pass

def stable(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))
def sha(x):return hashlib.sha256(stable(x).encode()).hexdigest()


def _model_card(kind):
    return {'schema':PROFILE_SCHEMA,'model_kind':kind,'decision':CLAIM,
      'source_roles':{'HG':'W3_NATIVE_SYNTHETIC_FROZEN','C':'W4_NATIVE_SYNTHETIC_FROZEN',
                      'O':'W4_NATIVE_SYNTHETIC_FROZEN','CC':'NEW_SYNTHETIC_SOURCE_WITH_GENERATOR_ONLY'},
      'base_measures':{**base.MEASURES,'CC':BASE_MEASURE},
      'latent_prior':'W3 normalized S0, K(S1|S0), one U_t per physical epoch',
      'original_joint_model_digest':base.MODEL_DIGEST,
      'native_source_sha256':{family:pin[1] for family,pin in base.PINS.items()},
      'conditional_law':'C0 exposure-dependent Poisson zero/nonzero report with normal marks; shares W3 F_t and U_t',
      'clock_support':[0,1],'clock_prior':[[2,5],[3,5]],'recorded_time':0.5,
      'clock_semantics':('one shared latent epoch for A and B' if kind=='SHARED_CLOCK' else
                         'two independent latent epochs A and B'),
      'C_count_max_admitted':8,'exposure_bounds':'0 < exposure <= 4 when available',
      'O_prior':'D24BA conditional Gaussian given terminal W3 field and group',
      'reporting':'UNAVAILABLE=1; SCHEDULED_MISSING has reporting atom; ACTIVE has marked-count density',
      'claim_cap':'synthetic conditional reference, no real clock or mechanism identification'}
CARDS={kind:_model_card(kind) for kind in MODEL_KIND}
CARD_SHA={kind:sha(card) for kind,card in CARDS.items()}

def validate_card(kind,card):
    if kind not in CARDS or type(card)!=dict or stable(card)!=stable(CARDS[kind]):
        raise Refusal('unregistered or altered source law/card')
    # These are exact rational clock priors, not estimated timestamp kernels.
    if sum(CLOCK_WEIGHTS)!=1 or min(CLOCK_WEIGHTS)<=0:raise Refusal('clock prior invalid')
    base.check_source_pins()
    return True

def make_clock_source(mode='ACTIVE', *, reading=0.20, count=1, exposure_a=0.90,
                      exposure_b=1.30, count_b=0, reading_b=0.0,
                      source_revision=1, root_a='synthetic-D24BB-clock-A',root_b='synthetic-D24BB-clock-B'):
    """New bounded synthetic source, not a native C0 frozen fixture.

    A always ACTIVE, B may be ACTIVE/MISSING/UNAVAILABLE. Distinct raw
    identities are required, and the source digest is not a signature.
    """
    a={'sensor':'A','status':'ACTIVE','exposure':exposure_a,'count':count,
       'marks':[reading]*count,'raw_origin_id':root_a}
    b={'sensor':'B','status':mode,'exposure':0. if mode=='UNAVAILABLE' else exposure_b,
       'count':count_b if mode=='ACTIVE' else None,
       'marks':[reading_b]*count_b if mode=='ACTIVE' else [],
       'raw_origin_id':None if mode=='UNAVAILABLE' else root_b}
    item={'schema':SCHEMA,'source_class':ROLE,'source_revision':source_revision,
          'recorded_time':0.5,'possible_true_epochs':[0,1],
          'clock_prior':[[2,5],[3,5]],'base_measure':BASE_MEASURE,
          'opportunities':[a,b]}
    item['source_sha256']=sha(item)
    validate_source(item)
    return item

def validate_source(x, *, existing_roots=()):
    if type(x)!=dict or set(x)!={'schema','source_class','source_revision','recorded_time',
          'possible_true_epochs','clock_prior','base_measure','opportunities','source_sha256'}:
        raise Refusal('clock source schema invalid')
    if x['schema']!=SCHEMA or x['source_class']!=ROLE or x['base_measure']!=BASE_MEASURE:
        raise Refusal('invalid source measure/role')
    if type(x['source_revision'])!=int or x['source_revision']<1:
        raise Refusal('invalid source revision')
    if (type(x['recorded_time']) not in (int,float) or x['recorded_time']!=0.5 or
            x['possible_true_epochs']!=[0,1] or x['clock_prior']!=[[2,5],[3,5]]):
        raise Refusal('unadmitted clock origin/support/prior')
    try: got=sha({k:v for k,v in x.items() if k!='source_sha256'})
    except (ValueError,OverflowError,TypeError) as exc:raise Refusal('nonfinite or uncanonical input') from exc
    if type(x['source_sha256'])!=str or x['source_sha256']!=got:
        raise Refusal('source content digest mismatch')
    ops=x['opportunities']
    if type(ops)!=list or len(ops)!=2 or {p.get('sensor') for p in ops if type(p)==dict}!={'A','B'}:
        raise Refusal('two distinct registered sensor rows required')
    found={p['sensor']:p for p in ops};roots=set(existing_roots)
    for sensor in ('A','B'):
        p=found[sensor]
        if type(p)!=dict or set(p)!={'sensor','status','exposure','count','marks','raw_origin_id'}:
            raise Refusal('clock source opportunity shape invalid')
        st=p['status']
        if st not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
            raise Refusal('invalid source status')
        if sensor=='A' and st!='ACTIVE':raise Refusal('A anchor must be active in registered synthetic profile')
        if type(p['exposure']) not in (int,float) or not math.isfinite(p['exposure']):
            raise Refusal('invalid exposure')
        if st=='UNAVAILABLE':
            if p['raw_origin_id'] is not None or p['exposure']!=0 or p['count'] is not None or p['marks']!=[]:
                raise Refusal('unavailable is not active-empty or scheduled missing')
            continue
        if not 0<p['exposure']<=4:raise Refusal('available exposure out of range')
        r=p['raw_origin_id']
        if type(r)!=str or not r.startswith('synthetic-D24BB-') or len(r)>128 or r in roots:
            raise Refusal('duplicate/raw/non-synthetic source root')
        roots.add(r)
        if type(p['marks'])!=list:raise Refusal('marks list required')
        if st=='SCHEDULED_MISSING':
            if p['count'] is not None or p['marks']!=[]:raise Refusal('missing must not carry observed count')
        else:
            if type(p['count'])!=int or not 0<=p['count']<=8 or len(p['marks'])!=p['count']:
                raise Refusal('observed marked count invalid')
            if any(type(z)not in (int,float) or not math.isfinite(z) or abs(z)>8 for z in p['marks']):
                raise Refusal('invalid measurement mark')
    return found

def conditional_factor(s,op):
    return cnt.factor(1 if s[1]==1 else 0,s[5],op)

def clock_terms(a,b,ops,kind):
    """Unnormalized clock-origin terms P(clock) * P(extra obs|S_clock).

    For shared clock, A and B likelihoods are multiplied before clock
    marginalization. For independent clocks, they are separately averaged.
    """
    validate_card(kind,CARDS[kind])
    l={0:{k:conditional_factor(a,v) for k,v in ops.items()},
       1:{k:conditional_factor(b,v) for k,v in ops.items()}}
    if kind=='SHARED_CLOCK':
        return {str(k):float(CLOCK_WEIGHTS[k])*l[k]['A']*l[k]['B'] for k in CLOCK_EPOCHS}
    return {f'{i}:{j}':float(CLOCK_WEIGHTS[i]*CLOCK_WEIGHTS[j])*l[i]['A']*l[j]['B']
            for i in CLOCK_EPOCHS for j in CLOCK_EPOCHS}


def calculate(native_bundle:dict,clock_source:dict,kind='SHARED_CLOCK',*,return_joint=False):
    validate_card(kind,CARDS[kind])
    _,_,_,lineage=base.inspect_bundle(native_bundle)
    roots={v['root'] for v in lineage if v['root'] is not None}
    ops=validate_source(clock_source,existing_roots=roots)
    old=base.calculate(native_bundle,return_joint=True)
    # The original D24BA law has one normalized posterior on native path
    # states, and evidence density measured on its own original observations.
    # New source likelihoods are multiplied at PATH level, then renormalized.
    weighted={};branch={}
    for (s0,s1),mass in old.joint.items():
        terms=clock_terms_fast(s0,s1,ops,kind)
        mass_extra=math.fsum(terms.values())
        if mass_extra<0 or not math.isfinite(mass_extra):raise Refusal('invalid extra source likelihood')
        weighted[(s0,s1)]=mass*mass_extra
        for k,v in terms.items():branch[k]=branch.get(k,0.)+mass*v
    normalizer=math.fsum(weighted.values())
    if normalizer<=0 or not math.isfinite(normalizer):raise Refusal('NUMERIC_INCONCLUSIVE: nonpositive clock normalizer')
    posterior={p:w/normalizer for p,w in weighted.items()}
    total=math.fsum(posterior.values())
    if abs(total-1)>3e-12:raise Refusal('not a normalized path posterior')
    evidence=old.report['evidence_density']*normalizer
    marg={
      'F1_HIGH':math.fsum(p for (_,s1),p in posterior.items() if s1[1]==1),
      'GROUP1_TOGETHER':math.fsum(p for (_,s1),p in posterior.items() if s1[2]==1),
      'N1_0':math.fsum(p for (_,s1),p in posterior.items() if s1[0].bit_count()==0),
      'N1_1':math.fsum(p for (_,s1),p in posterior.items() if s1[0].bit_count()==1),
      'N1_2':math.fsum(p for (_,s1),p in posterior.items() if s1[0].bit_count()==2),
      'U1_POSITIVE':math.fsum(p for (_,s1),p in posterior.items() if s1[5]==1),
      'SURVIVOR_0':math.fsum(p for (s0,s1),p in posterior.items() if bool((s0[0]&s1[0])&1)),
      'SURVIVOR_1':math.fsum(p for (s0,s1),p in posterior.items() if bool((s0[0]&s1[0])&2)),
      'BOTH_LIVE_GROUPED':math.fsum(p for (_,s1),p in posterior.items() if s1[0]==3 and s1[2]==1),
    }
    # The extra synthetic C observation affects only S0/S1, not X conditional
    # on S1 and O, so the original O conditional Gaussian formula remains valid.
    eo=base.op.check(native_bundle['O'])
    g={key:base.gaussian_conditional(eo,*key) for key in ((-1,0),(-1,1),(1,0),(1,1))}
    grp={key:math.fsum(p for (_,s),p in posterior.items() if (s[1],s[2])==key) for key in g}
    mu=sum((p*g[key][1] for key,p in grp.items()),np.zeros(2))
    cov=sum((p*(g[key][2]+np.outer(g[key][1]-mu,g[key][1]-mu)) for key,p in grp.items()),np.zeros((2,2)))
    if min(np.linalg.eigvalsh(cov))<=0:raise Refusal('nonpositive Gaussian mixture covariance')
    bmass={k:v/normalizer for k,v in sorted(branch.items())}
    report={'schema':REPORT_SCHEMA,'decision':CLAIM,'status':'PASS_SYNTHETIC_DISCRETE_CLOCK_ONLY',
       'model_kind':kind,'model_card_sha256':CARD_SHA[kind],
       'core_joint_model_digest':base.MODEL_DIGEST,
       'native_source_sha256':old.report['family_source_hashes'],
       'extra_raw_clock_source_sha256':clock_source['source_sha256'],
       'extra_source_revision':clock_source['source_revision'],
       'raw_roots_used_once':True,'clock_support':[0,1],
       'clock_posterior':bmass,'evidence_density':evidence,
       'clock_conditional_normalizer':normalizer,
       'posterior_marginals':marg,'terminal_field_group_masses':{f'{k[0]}:{k[1]}':v for k,v in sorted(grp.items())},
       'X_posterior_mean':mu.tolist(),'X_posterior_covariance':cov.tolist(),
       'state_path_support':len(posterior),'posterior_path_mass_sum':total,
       'base_measure':{**base.MEASURES,'CC':BASE_MEASURE},
       'clock_model_calibrated_with_real_timestamp_data':False,
       'clock_uncertainty_integrated_over_discrete_registered_epochs':True,
       'clock_independence_vs_shared_identified_from_one_episode':False,
       'continuous_timestamp_error_model_qualified':False,
       'worker_sandbox_or_signed_source_qualified':False,
       'real_world_actor_causality_operational_authority':False,
       'scientific_claim_promotion_allowed':False}
    return report,(posterior if return_joint else {})


def clock_terms_fast(s0,s1,ops,kind):
    l00=conditional_factor(s0,ops['A']);l01=conditional_factor(s1,ops['A'])
    l10=conditional_factor(s0,ops['B']);l11=conditional_factor(s1,ops['B'])
    a,b=(float(CLOCK_WEIGHTS[0]),float(CLOCK_WEIGHTS[1]))
    if kind=='SHARED_CLOCK':return {'0':a*l00*l10,'1':b*l01*l11}
    if kind=='INDEPENDENT_CLOCK':return {'0:0':a*a*l00*l10,'0:1':a*b*l00*l11,
                                        '1:0':b*a*l01*l10,'1:1':b*b*l01*l11}
    raise Refusal('unregistered clock law')

def compare_models(native_bundle,clock_source):
    """Evidence diagnostics for models with SAME observed-data base measure.

    A Bayes factor is NOT a causal identification or test with power/coverage.
    """
    a=calculate(native_bundle,clock_source,'SHARED_CLOCK')[0]
    b=calculate(native_bundle,clock_source,'INDEPENDENT_CLOCK')[0]
    return {'schema':'FFBBP_D24BB_SAME_MEASURE_MODEL_EVIDENCE_DIAGNOSTIC_V1',
      'claim':CLAIM,'shared_evidence':a['evidence_density'],
      'independent_evidence':b['evidence_density'],
      'bayes_factor_shared_over_independent':a['evidence_density']/b['evidence_density'],
      'observational_mechanism_identification':False,
      'field_existence_vs_field_free_null_test':False,'same_observed_data_measure':True}
