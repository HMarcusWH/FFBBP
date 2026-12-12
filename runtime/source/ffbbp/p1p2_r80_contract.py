"""R8.0 source-identified, bounded *joint* H/G/C/O conditional observation law.

A synthetic research law, not a claim of authentic sensors, general PMBM closure,
scientific identification, operational authority, or production hard-assignment.
"""
from __future__ import annotations
import hashlib,json,math
from ffbbp import p1p2_r74_contract as H

SCHEMA='FFBBP_P1P2_R80_HGCO_JOINT_POISSON_TILTED_GAUSSIAN_V1'
PROFILE_ID='P1P2_R80_JOINT_HGCO_CONTINUOUS_FIELD_POISSON_TILT_SYNTHETIC'
MODEL_ID='FFBBP_P1P2_R80_HGCO_SEQUENTIAL_CONDITIONAL_GENERATIVE_V1'
RELEASE='DENY_FULL_RELEASE'
ROOT_KEYS=(*H.OPPORTUNITIES,'E1_G','E1_C','E1_O')
STATES=('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE')
GK={'status','marks','missing_prob','report_prob_pair','report_prob_unpaired','field_gain','nuisance_gain','pair_gain','noise_sd'}
CK={'status','count','missing_prob','exposure','log_rate','field_gain','nuisance_gain','operator_gain','pair_log_rate_gain'}
OK={'status','marks','missing_prob','report_prob','operator_mean','operator_sd','noise_sd','operator_gain','field_gain','nuisance_gain','residual_gain'}
CASE_FIELDS={'schema','profile_id','model_id','source_class','clock_model','h_case','g','c','o','source_roots','source_revision'}
class Refusal(ValueError):pass

def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def bound(x,key,lo,hi,strict_lower=False):
    if type(x) not in (int,float) or not math.isfinite(x):raise Refusal('R80_NONFINITE_OR_BAD_NUMBER:'+key)
    t=float(x)
    if (t<=lo if strict_lower else t<lo) or t>hi:raise Refusal('R80_PARAMETER_OUT_OF_SUPPORT:'+key)
    return t

def validate(raw):
    if type(raw) is not dict or set(raw)!=CASE_FIELDS:raise Refusal('R80_WRONG_CASE_SCHEMA')
    if (raw['schema'],raw['profile_id'],raw['model_id'],raw['source_class'],raw['clock_model'])!=(SCHEMA,PROFILE_ID,MODEL_ID,'SYNTHETIC_ONLY',H.CLOCK_MODEL):
        raise Refusal('R80_WRONG_PROFILE_CLOCK_OR_SOURCE')
    if type(raw['source_revision']) is not int or not (0<=raw['source_revision']<=10000):raise Refusal('R80_BAD_REVISION')
    roots=raw['source_roots']
    if type(roots) is not dict or set(roots)!=set(ROOT_KEYS) or any(type(v) is not str or not (3<=len(v)<=120) for v in roots.values()) or len(set(roots.values()))!=len(ROOT_KEYS):
        raise Refusal('R80_SOURCE_LINEAGE_COLLISION_OR_INCOMPLETE')
    h=H.validate(raw['h_case'])
    if set(raw['g'])!=GK or set(raw['c'])!=CK or set(raw['o'])!=OK:raise Refusal('R80_FAMILY_SCHEMA')
    for fam in ('g','c','o'):
        f=raw[fam]
        if f['status'] not in STATES:raise Refusal('R80_BAD_STATUS:'+fam)
        bound(f['missing_prob'],fam+'.missing_prob',0.01,0.95)
    g=raw['g']
    for k in ('report_prob_pair','report_prob_unpaired'):bound(g[k],'g.'+k,0.01,0.99)
    for k in ('field_gain','nuisance_gain','pair_gain'):bound(g[k],'g.'+k,-2,2)
    bound(g['noise_sd'],'g.noise_sd',0.05,3,True)
    c=raw['c']
    bound(c['exposure'],'c.exposure',0,3)
    bound(c['log_rate'],'c.log_rate',-3,1.5)
    for k in ('field_gain','nuisance_gain','operator_gain','pair_log_rate_gain'):bound(c[k],'c.'+k,-0.8,0.8)
    o=raw['o']
    bound(o['report_prob'],'o.report_prob',0.01,0.99)
    bound(o['operator_mean'],'o.operator_mean',-3,3)
    bound(o['operator_sd'],'o.operator_sd',0.05,2.5,True)
    for k in ('noise_sd','operator_gain','field_gain','nuisance_gain','residual_gain'):
        if type(o[k]) is not list or len(o[k])!=2:raise Refusal('R80_O_VECTOR_SHAPE:'+k)
        for j,v in enumerate(o[k]):bound(v,f'o.{k}.{j}',0.06 if k=='noise_sd' else -2,2.5 if k=='noise_sd' else 2,k=='noise_sd')
    def marks(f,name,expected):
        stat=f['status'];obs=f['marks']
        if stat!='ACTIVE':
            if obs is not None:raise Refusal('R80_NONACTIVE_MUST_BE_NULL:'+name)
        elif type(obs) is not list or len(obs) not in expected:
            raise Refusal('R80_ACTIVE_REPORT_LENGTH:'+name)
        else:
            for x in obs:bound(x,name+'.mark',-12,12)
    marks(g,'g',(0,1)); marks(o,'o',(0,2))
    if c['status']!='ACTIVE':
        if c['count'] is not None:raise Refusal('R80_NONACTIVE_C_COUNT')
    elif type(c['count']) is not int or not (0<=c['count']<=5):raise Refusal('R80_C_COUNT_LIMIT')
    if c['status']=='ACTIVE' and c['exposure']==0 and c['count']>0:raise Refusal('R80_IMPOSSIBLE_ZERO_EXPOSURE')
    return json.loads(canon(raw))

def model_identity(raw):
    c=validate(raw)
    def without_obs(x,typ):
        return {k:v for k,v in x.items() if k not in (('marks',) if typ!='c' else ('count',))}
    return sha({'schema':SCHEMA,'model_id':MODEL_ID,'h_model':H.model_identity(c['h_case']),
                'g':without_obs(c['g'],'g'),'c':without_obs(c['c'],'c'),'o':without_obs(c['o'],'o'),
                'source_roots':c['source_roots'],'source_revision':c['source_revision']})

def observation_identity(raw):
    c=validate(raw)
    return sha({'model':model_identity(c),'h_observation':H.observation_identity(c['h_case']),
                'g':c['g']['marks'],'c':c['c']['count'],'o':c['o']['marks']})
