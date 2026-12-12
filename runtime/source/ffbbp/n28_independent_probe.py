"""N28: synthetic independently anchored physical probe versus derived-sensor echo.

New, separate observation law. N27 and N26 are immutable. The word 'calibrated'
means stipulated synthetic 9/10 P(Q=R1), not real-device authentication.
Every real-world causal/operational decision remains ABSTAIN.
"""
from __future__ import annotations
import copy,hashlib,json,math
from ffbbp import n27_mechanism_bank as old

class Refusal(ValueError):pass
SCHEMA='FFBBP_N28_PHYSICAL_PROBE_OBSERVATION_V1'
PROTOCOL='FFBBP_N28_FROZEN_NEW_SYNTHETIC_PROBE_STUDY_V1'
LAW='FFBBP_N28_NEW_PHYSICAL_RESPONSE_PROBE_HGCO_LAW_V1'
MODES=('PHYSICAL_RESPONSE_INDEPENDENT','DERIVED_HA_ECHO')
PHYSICAL='PHYSICAL_RESPONSE_INDEPENDENT'
ECHO='DERIVED_HA_ECHO'
ACCURACY=.9
PAIR_THRESHOLD=.8
SPLITS={'TRAIN':(280281,5),'SELECT':(280282,8),'CONFIRM':(280283,32),'AUDIT':(280284,16)}
CODE_PATHS=('ffbbp/n28_independent_probe.py','ffbbp_research_reference/n28_probe_generator.py',
            'scripts/run_n28_study.py','tools/verify_n28_independent.py')
PRIOR=old.PRIOR
MODELS=old.MODELS

def compact(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def digest(x):return hashlib.sha256(compact(x).encode()).hexdigest()
def declared_law():return {
 'law':LAW,'original_n27_observable_law_sha256':old.law_digest(),
 'original_N27_frozen_protocol_sha256':'3d5145b885f2ddf017e2b8687445d316148f1611a4060075b954179d19c4de90',
 'original_source_model':old.declared_law(),'physical_probe_accuracy':ACCURACY,
 'probe_source':'SYNTHETIC_PHYSICAL_R1_WITH_INDEPENDENT_NOISE',
 'control':'SYNTHETIC_NOISY_COPY_OF_RAW_H_A',
 'modes':list(MODES),'pair_threshold':PAIR_THRESHOLD,
 'calibration_status':'ASSUMED_SYNTHETIC_NOT_EXTERNALLY_VERIFIED',
 'claim_limit':'PRIVATE_SOFT_ONLY_NO_REAL_CAUSAL_OR_OPERATIONAL_CLAIMS'}
def law_digest():return digest(declared_law())

def validate_protocol(p,root=None):
 if type(p) is not dict or set(p)!={'schema','date','law_definition','law_sha256','splits','code_sha256',
  'parent_release_sha256','allowed_claims','precommit_status','protocol_sha256'}:raise Refusal('protocol schema/claim changed')
 if p['schema']!=PROTOCOL or p['law_definition']!=declared_law() or p['law_sha256']!=law_digest():raise Refusal('N28 law identity invalid')
 if p['date']!='2026-10-27' or p['parent_release_sha256']!='37e8c94369e2e3b28cbd7a191eb0e23932300ff827be404ad89dfbe332e981a4':raise Refusal('parent/date mismatch')
 if p['precommit_status']!='PRECOMMITTED_BEFORE_CONFIRM_NO_REFIT' or p['allowed_claims']!=['SYNTHETIC_PROBE_DISTINGUISHABILITY','SYNTHETIC_SENSOR_ECHO_NO_GAIN','REAL_CAUSAL_ABSTAIN']:
  raise Refusal('unauthorized claim promotion')
 if type(p['code_sha256']) is not dict or set(p['code_sha256'])!=set(CODE_PATHS):raise Refusal('source code digest set wrong')
 if type(p['splits']) is not dict or set(p['splits'])!=set(SPLITS):raise Refusal('source partitions wrong')
 for k,(seed,n) in SPLITS.items():
  if p['splits'][k]!={'seed':seed,'worlds_per_model':n,'role':k}:raise Refusal('sample budget/seed changed')
 if p['protocol_sha256']!=digest({k:v for k,v in p.items() if k!='protocol_sha256'}):raise Refusal('protocol tampering')
 if root is not None:
  from pathlib import Path
  for file,h in p['code_sha256'].items():
   if hashlib.sha256((Path(root)/file).read_bytes()).hexdigest()!=h:raise Refusal('frozen code changed after protocol')
 return True

def _n27_epoch_validate(ep,case_id,t,seen):
 if type(ep) is not dict or set(ep)!={'epoch','time','h_a','h_b','b_status','c_count','c_exposure','o_value','source_roots','probe','probe_root'}:
  raise Refusal('nonadmitted observation fields or oracle truth')
 if type(ep['epoch']) is not int or ep['epoch']!=t or type(ep['time']) is not int or ep['time']!=t:raise Refusal('duplicate physical transition / clock mismatch')
 if type(ep['h_a']) is not int or ep['h_a'] not in (-1,1):raise Refusal('bad H_A sign')
 if type(ep['c_count']) is not int or not 0<=ep['c_count']<=64:raise Refusal('unbounded count')
 if type(ep['c_exposure']) not in (float,int) or ep['c_exposure']!=1.0+.1*(t%3):raise Refusal('exposure source changed')
 if type(ep['o_value']) not in (int,float) or not math.isfinite(ep['o_value']) or abs(ep['o_value'])>50:raise Refusal('bad O source')
 st=ep['b_status']
 if st not in ('ACTIVE','UNAVAILABLE','SCHEDULED_MISSING') or (st=='UNAVAILABLE')!=(t==2):raise Refusal('missingness/availability conflation')
 if (st=='ACTIVE')!=(type(ep['h_b']) is int and ep['h_b'] in (-1,1)):raise Refusal('H_B origin mismatch')
 er={'H_A':f'{case_id}:raw-H-A:{t}', 'H_B':None if st=='UNAVAILABLE' else f'{case_id}:raw-H-B:{t}',
     'C':f'{case_id}:raw-C:{t}', 'O':f'{case_id}:raw-O:{t}'}
 if ep['source_roots']!=er:raise Refusal('raw H/C/O source ancestry mutated')
 for root in er.values():
  if root is not None:
   if root in seen:raise Refusal('double-counted origin')
   seen.add(root)

def validate_obs(obs,p,mode=None):
 validate_protocol(p)
 if type(obs) is not dict or set(obs)!={'schema','law_sha256','protocol_sha256','case_id','partition',
 'source_role','mode','calibration_profile','epochs','source_sha256'}:raise Refusal('oracle truth or unadmitted source schema')
 if obs['schema']!=SCHEMA or obs['law_sha256']!=law_digest() or obs['protocol_sha256']!=p['protocol_sha256']:raise Refusal('source law/protocol mismatch')
 if obs['source_role']!='INFERENCE_OBSERVATIONS_ONLY':raise Refusal('source permission wrong')
 if obs['partition'] not in SPLITS or type(obs['case_id']) is not str or not obs['case_id'].startswith(obs['partition']+'-') or len(obs['case_id'])>128:raise Refusal('case/partition identity invalid')
 if obs['mode'] not in MODES or (mode and obs['mode']!=mode):raise Refusal('invalid physical/echo mode')
 expected_cal='ASSUMED_INDEPENDENT_9_10_SYNTHETIC_PHYSICAL_R1' if obs['mode']==PHYSICAL else 'DERIVED_HA_ONLY_NEVER_INDEPENDENT_PHYSICAL_EVIDENCE'
 if obs['calibration_profile']!=expected_cal:raise Refusal('unverified calibration claim')
 if obs['source_sha256']!=digest({k:v for k,v in obs.items() if k!='source_sha256'}):raise Refusal('source content hash changed')
 if type(obs['epochs']) is not list or len(obs['epochs'])!=6:raise Refusal('six physical epochs required')
 seen=set()
 for t,ep in enumerate(obs['epochs']):
  _n27_epoch_validate(ep,obs['case_id'],t,seen)
  if type(ep['probe']) is not int or ep['probe'] not in (-1,1):raise Refusal('probe value invalid')
  root=(f'{obs["case_id"]}:raw-PHYSICAL-R1:{t}' if obs['mode']==PHYSICAL else f'{obs["case_id"]}:derived-H-A:{t}')
  if ep['probe_root']!=root or root in seen:raise Refusal('physical/derived factor root wrong')
  seen.add(root)
 return True

def _binary(p,success):return p if success else 1.-p

def _physical_pair_likelihood(m,z,h,q):
 # P(H_A=h,Q=q|z) under the fully specified physical response law.
 if m=='FIELD_PHYSICAL':
  return math.fsum(_binary(.9,r==z)*_binary(.85,h==r)*_binary(.9,q==r) for r in (-1,1))
 if m=='SENSOR_COMMON_EQUIV':
  return _binary(.78,h==z)*.5
 if m=='GROUP_INTERACTION':
  return _binary(.85,h==z)*_binary(.9,q==z)
 return .25

def emission_log(z,ep,m,mode):
 pars=old.PARAM[m]
 ll=old.emission_log(z,ep,pars)
 if mode==ECHO:
  return ll+math.log(_binary(.9,ep['probe']==ep['h_a']))
 pair=_physical_pair_likelihood(m,z,ep['h_a'],ep['probe'])
 base_ha=_binary(pars['ha'],ep['h_a']==z)
 if pair<=0 or base_ha<=0:raise Refusal('nonpositive conditional response probability')
 return ll+math.log(pair/base_ha)

def evidence(obs,m,mode,horizon=6):
 if horizon not in range(1,7):raise Refusal('horizon invalid')
 params=old.PARAM[m]
 a={z:math.log(.5)+emission_log(z,obs['epochs'][0],m,mode) for z in (-1,1)}
 for t in range(1,horizon):
  ep=obs['epochs'][t]
  a={z:emission_log(z,ep,m,mode)+old.logadd(*(a[z0]+math.log(_binary(params['stay'],z0==z)) for z0 in (-1,1))) for z in (-1,1)}
 return old.lsum(list(a.values()))

def infer(obs,p):
 validate_obs(obs,p)
 mode=obs['mode'];ev={m:evidence(obs,m,mode) for m in MODELS}
 base={m:old.evidence(obs,old.PARAM[m],6) for m in MODELS}
 den=old.lsum([ev[m]+math.log(PRIOR[m]) for m in MODELS]);base_den=old.lsum([base[m]+math.log(PRIOR[m]) for m in MODELS])
 post={m:math.exp(ev[m]+math.log(PRIOR[m])-den) for m in MODELS}
 base_post={m:math.exp(base[m]+math.log(PRIOR[m])-base_den) for m in MODELS}
 pair_den=post['FIELD_PHYSICAL']+post['SENSOR_COMMON_EQUIV']
 if pair_den<=0 or abs(math.fsum(post.values())-1)>1e-12:raise Refusal('nonpositive/misnormalized posterior')
 conditional=post['FIELD_PHYSICAL']/pair_den
 baseline=base_post['FIELD_PHYSICAL']/(base_post['FIELD_PHYSICAL']+base_post['SENSOR_COMMON_EQUIV'])
 if mode==ECHO and (abs(conditional-.5)>1e-12 or abs(max(abs(post[m]-base_post[m]) for m in MODELS))>1e-12):
  raise Refusal('derived echo added false causal evidence')
 if conditional>=PAIR_THRESHOLD:stage='SYNTHETIC_FIELD_PREFERRED_WITHIN_PAIR'
 elif conditional<=1-PAIR_THRESHOLD:stage='SYNTHETIC_SENSOR_PREFERRED_WITHIN_PAIR'
 else:stage='SYNTHETIC_PAIR_AMBIGUOUS'
 if mode==ECHO:stage='ABSTAIN_DERIVED_EVIDENCE_NO_INFORMATION_GAIN'
 return {'schema':'FFBBP_N28_PROBE_RESTRICTED_POSTERIOR_V1','case_id':obs['case_id'],'partition':obs['partition'],
  'mode':mode,'source_sha256':obs['source_sha256'],'protocol_sha256':p['protocol_sha256'],
  'model_log_evidence':ev,'model_posterior':post,'no_probe_model_posterior':base_post,
  'pair_conditional_field_probability':conditional,'no_probe_pair_conditional_field_probability':baseline,
  'pair_log_bayes_factor_field_vs_sensor':ev['FIELD_PHYSICAL']-ev['SENSOR_COMMON_EQUIV'],
  'synthetic_pair_decision':stage,'external_causal_decision':'ABSTAIN_NO_INDEPENDENT_REAL_CALIBRATION',
  'claim':'PRIVATE_SOFT_ONLY','source_role':'BLINDED_INFERENCE_NO_PHYSICAL_TRUTH',
  'scope':'NEW_SYNTHETIC_N28_PROBE_OBSERVATION_LAW_NOT_N26_100STATE_ORIGINAL_B017'}
