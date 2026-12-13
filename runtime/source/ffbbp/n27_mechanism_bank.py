"""N27 explicitly NEW finite-source rival-mechanism scientific experiment.

Scientific scope: synthetic two-fixed-response-agent histories (H), direct interaction
versus dynamic field or sensor-side common-cause (G), a Poisson exposure C law,
and a scalar Gaussian O observation. This is NOT N26's 100-state posterior,
not original B017, and NOT calibrated physical inference. Source-root custody
and model-law/claim authorization are validated before statistical inference.
"""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path

class Refusal(ValueError):pass
SCHEMA='FFBBP_N27_SOURCE_SEPARATED_OBSERVATION_V1'
LAW='FFBBP_N27_NEW_HGCO_RIVAL_T6_LAW_V1'
MODELS=('FIELD_PHYSICAL','SENSOR_COMMON_EQUIV','GROUP_INTERACTION','MISSINGNESS_ONLY','INDEPENDENT_NULL')
PARAM={
'FIELD_PHYSICAL': {'stay':.83,'ha':.78,'hb':.78,'count_beta':.50,'operator_beta':.80,'miss_minus':.25,'miss_plus':.25},
'SENSOR_COMMON_EQUIV': {'stay':.83,'ha':.78,'hb':.78,'count_beta':.50,'operator_beta':.80,'miss_minus':.25,'miss_plus':.25},
'GROUP_INTERACTION': {'stay':.78,'ha':.85,'hb':.78,'count_beta':.12,'operator_beta':.15,'miss_minus':.25,'miss_plus':.25},
'MISSINGNESS_ONLY': {'stay':.88,'ha':.50,'hb':.50,'count_beta':.0,'operator_beta':.0,'miss_minus':.12,'miss_plus':.80},
'INDEPENDENT_NULL': {'stay':.50,'ha':.50,'hb':.50,'count_beta':.0,'operator_beta':.0,'miss_minus':.35,'miss_plus':.35}
}
N=6
B_UNAVAILABLE_EPOCH=2
PREFIX=3
COUNT_BASE=2.0
O_SIGMA=1.0
THRESHOLD=.80
PRIOR={m:1/len(MODELS) for m in MODELS}
SOURCE_FAMILIES={'H':'two fixed physical-response channels; H/A-B binary report','G':'dynamic physical field, direct interaction or sensor-side common cause','C':'exposure-aware Poisson count','O':'scalar Gaussian operator evidence'}


def compact(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False)
def digest(x):return hashlib.sha256(compact(x).encode()).hexdigest()
def declared_law():return {'law':LAW,'model_bank':PARAM,'models':list(MODELS),'epochs':N,'b_unavailable_epoch':B_UNAVAILABLE_EPOCH,
                            'prefix_epochs':PREFIX,'count_base':COUNT_BASE,'o_sigma':O_SIGMA,'model_prior':PRIOR,'decision_threshold':THRESHOLD,
                            'families':SOURCE_FAMILIES,'source_role':'SYNTHETIC_NO_REAL_SENSOR_CALIBRATION'}
def law_digest():return digest(declared_law())

def validate_protocol(p):
    if not isinstance(p,dict) or set(p)!={'schema','precommit_date','law_definition','law_sha256','splits','code_sha256','allowed_claims','study_decision','protocol_sha256'}:raise Refusal('protocol schema changed')
    if p['schema']!='FFBBP_N27_PRECOMMITTED_SYNTHETIC_STUDY_V1' or p['law_definition']!=declared_law() or p['law_sha256']!=law_digest():raise Refusal('source model law mismatch')
    if p['study_decision']!='FROZEN_BEFORE_CONFIRM_NO_REFIT' or p['allowed_claims']!=['SYNTHETIC_PREDICTIVE_DIAGNOSTIC','EXACT_SYNTHETIC_OBSERVATIONAL_EQUIVALENCE','CAUSAL_ABSTAIN']:
        raise Refusal('invalid claim scope')
    if p['protocol_sha256']!=digest({k:v for k,v in p.items() if k!='protocol_sha256'}):raise Refusal('protocol content digest mismatch')
    if set(p['splits'])!={'TRAIN','SELECT','CONFIRM','AUDIT'}:raise Refusal('split not frozen')
    expected={'TRAIN':(270171,5),'SELECT':(270172,8),'CONFIRM':(270173,32),'AUDIT':(270174,16)}
    for k,(seed,n) in expected.items():
        if set(p['splits'][k])!={'seed','worlds_per_model','role'} or p['splits'][k]['seed']!=seed or p['splits'][k]['worlds_per_model']!=n or p['splits'][k]['role']!=k:raise Refusal('split or sample size changed')
    return True

def validate_obs(obs,protocol,partition=None):
    validate_protocol(protocol)
    if type(obs) is not dict or set(obs)!={'schema','law_sha256','protocol_sha256','case_id','partition','source_role','epochs','source_sha256'}:
        raise Refusal('unadmitted input schema or oracle-truth leak')
    if obs['schema']!=SCHEMA or obs['law_sha256']!=law_digest() or obs['protocol_sha256']!=protocol['protocol_sha256'] or obs['source_role']!='INFERENCE_OBSERVATIONS_ONLY':raise Refusal('source/claim/protocol mismatch')
    if obs['partition'] not in protocol['splits'] or (partition is not None and partition!=obs['partition']):raise Refusal('wrong information partition')
    if type(obs['case_id']) is not str or len(obs['case_id'])>120 or not obs['case_id'].startswith(obs['partition']+'-'):
        raise Refusal('invalid source case identity')
    if obs['source_sha256']!=digest({k:v for k,v in obs.items() if k!='source_sha256'}):raise Refusal('source bytes/digest changed')
    e=obs['epochs'];seen=set()
    if type(e) is not list or len(e)!=N:raise Refusal('six physical epochs are required')
    for t,v in enumerate(e):
        if type(v) is not dict or set(v)!={'epoch','time','h_a','h_b','b_status','c_count','c_exposure','o_value','source_roots'}:raise Refusal('unexpected epoch/true-label field')
        if type(v['epoch']) is not int or v['epoch']!=t or type(v['time']) is not int or v['time']!=t:raise Refusal('physical-time mismatch or second transition')
        if v['h_a'] not in (-1,1) or type(v['h_a']) is not int:raise Refusal('bad A sign')
        if type(v['c_count']) is not int or v['c_count']<0 or v['c_count']>64:raise Refusal('bounded count admission refusal; not a truncated Poisson law')
        if type(v['c_exposure']) not in (float,int) or v['c_exposure'] != 1.0+.1*(t%3):raise Refusal('source-specific exposure changed')
        if type(v['o_value']) not in (float,int) or not math.isfinite(v['o_value']) or abs(v['o_value'])>50:raise Refusal('bad O reading')
        mode=v['b_status'];h=v['h_b']
        if mode not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):raise Refusal('invalid B reporting opportunity')
        if (t==B_UNAVAILABLE_EPOCH) != (mode=='UNAVAILABLE'):raise Refusal('unavailable schedule is an exogenous design, not a missing report')
        if (mode=='ACTIVE') != (type(h) is int and h in (-1,1)):raise Refusal('observed-empty/missing signal conflation')
        roots=v['source_roots'];expected={
            'H_A':f'{obs["case_id"]}:raw-H-A:{t}',
            'H_B':None if mode=='UNAVAILABLE' else f'{obs["case_id"]}:raw-H-B:{t}',
            'C':f'{obs["case_id"]}:raw-C:{t}',
            'O':f'{obs["case_id"]}:raw-O:{t}' }
        if type(roots) is not dict or roots!=expected:raise Refusal('source custody or raw-origin manipulation')
        for origin in roots.values():
            if origin is not None:
                if origin in seen:raise Refusal('double-counted raw source evidence')
                seen.add(origin)
    return True

def logadd(x,y):
    if x==-math.inf:return y
    if y==-math.inf:return x
    m=max(x,y);return m+math.log(math.exp(x-m)+math.exp(y-m))
def lsum(values):
    m=max(values)
    return m+math.log(math.fsum(math.exp(v-m) for v in values))

def emission_log(z,ep,params):
    # Reference measure: counting over binary H signs and reported B status;
    # Poisson count measure for C; Lebesgue scalar Gaussian measure for O.
    ll=math.log(params['ha'] if ep['h_a']==z else 1-params['ha'])
    if ep['b_status']!='UNAVAILABLE':
        pm=params['miss_plus'] if z==1 else params['miss_minus']
        if ep['b_status']=='SCHEDULED_MISSING':ll+=math.log(pm)
        else:
            ll+=math.log(1-pm)+math.log(params['hb'] if ep['h_b']==z else 1-params['hb'])
    rate=COUNT_BASE*ep['c_exposure']*math.exp(params['count_beta']*z)
    k=ep['c_count']
    ll+=-rate+k*math.log(rate)-math.lgamma(k+1)
    diff=(ep['o_value']-params['operator_beta']*z)/O_SIGMA
    ll+=-.5*diff*diff-math.log(O_SIGMA*math.sqrt(2*math.pi))
    return ll

def evidence(obs,params,horizon):
    if not 1<=horizon<=N:raise Refusal('unsupported horizon')
    ep0=obs['epochs'][0]
    alpha={z:math.log(.5)+emission_log(z,ep0,params) for z in (-1,1)}
    for t in range(1,horizon):
        ep=obs['epochs'][t]
        alpha={z:emission_log(z,ep,params)+logadd(*(alpha[zz]+math.log(params['stay'] if zz==z else 1-params['stay']) for zz in (-1,1))) for z in (-1,1)}
    return lsum(list(alpha.values()))

def infer(obs,protocol,partition=None):
    validate_obs(obs,protocol,partition)
    le={m:evidence(obs,PARAM[m],N) for m in MODELS}
    pre={m:evidence(obs,PARAM[m],PREFIX) for m in MODELS}
    den=lsum([le[m]+math.log(PRIOR[m]) for m in MODELS])
    preden=lsum([pre[m]+math.log(PRIOR[m]) for m in MODELS])
    prob={m:math.exp(le[m]+math.log(PRIOR[m])-den) for m in MODELS}
    if abs(math.fsum(prob.values())-1)>1e-12:raise Refusal('model posterior normalization failed')
    if abs(prob['FIELD_PHYSICAL']-prob['SENSOR_COMMON_EQUIV'])>5e-14:raise Refusal('exact observational equivalence broken')
    paired=prob['FIELD_PHYSICAL']+prob['SENSOR_COMMON_EQUIV']
    # No evidence from the admitted observation sigma-field can resolve
    # this causal field / sensor-side pair; a high pair score is NOT a causal decision.
    report={'schema':'FFBBP_N27_COMPETING_MODEL_POSTERIOR_V1','case_id':obs['case_id'],'partition':obs['partition'],
       'protocol_sha256':protocol['protocol_sha256'],'law_sha256':law_digest(),'source_sha256':obs['source_sha256'],
       'model_evidence_log':le,'posterior':prob,'shared_observable_pair_probability':paired,
       'shared_observable_pattern_threshold':THRESHOLD,'shared_observable_pattern_crossed':paired>=THRESHOLD,
       'predictive_log_density_heldout_last_three':den-preden,
       'null_predictive_log_density_heldout_last_three':le['INDEPENDENT_NULL']-pre['INDEPENDENT_NULL'],
       'posterior_owner_count':1,'physical_epochs':N,'physical_transitions':N-1,
       'causal_field_decision':'ABSTAIN_EXACT_OBSERVATIONAL_EQUIVALENCE',
       'claim':'SOFT_ONLY','source_role':'INFERENCE_OBSERVATIONS_ONLY',
       'experiment_scope':'NEW_SYNTHETIC_N27_RIVAL_LAW_NOT_N26_NATIVE_FULL_JOINT_NOT_ORIGINAL_B017'}
    return report
