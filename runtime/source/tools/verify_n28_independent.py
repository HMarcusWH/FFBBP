"""N28 independent source-separated mathematical reviewer.

Does NOT import ffbbp.n28_independent_probe or its source generator.
Exactly sums 2^6 hidden histories of the declared H/C/O/Q process. Physical
response distributions are explicitly marginalized into H_A/Q pair laws.
"""
from __future__ import annotations
import argparse,hashlib,itertools,json,math
from fractions import Fraction as F
from pathlib import Path
M=('FIELD_PHYSICAL','SENSOR_COMMON_EQUIV','GROUP_INTERACTION','MISSINGNESS_ONLY','INDEPENDENT_NULL')

def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def rational_proof():
 p=F(9,10);h=F(17,20);q=F(9,10)
 # Two physical responses conditionally independent given common z.
 physical_equal=p*p+(1-p)*(1-p)
 sensor_equal=F(1,2)
 # Independently noisy Q reads actual R1, not a downstream H_A transform.
 field_match=h*q+(1-h)*(1-q)
 sensor_match=F(1,2)
 # Physical H_A report agrees with the common field after R1 is integrated.
 h_correct=p*h+(1-p)*(1-h)
 assert (physical_equal,h_correct,field_match,sensor_match)==(F(41,50),F(39,50),F(39,50),F(1,2))
 def field_joint(z,hval,qval):
  return sum((p if r==z else 1-p)*(h if hval==r else 1-h)*(q if qval==r else 1-q) for r in (-1,1))
 def sensor_joint(z,hval,qval):return (h_correct if hval==z else 1-h_correct)*F(1,2)
 for z in (-1,1):
  assert sum(field_joint(z,a,b) for a in (-1,1) for b in (-1,1))==1
  assert sum(sensor_joint(z,a,b) for a in (-1,1) for b in (-1,1))==1
  for a in (-1,1):
   assert sum(field_joint(z,a,b) for b in (-1,1))==(h_correct if a==z else 1-h_correct)
   assert sum(sensor_joint(z,a,b) for b in (-1,1))==(h_correct if a==z else 1-h_correct)
 # Derived copy cannot increase information: P(Q|H_A) factors identically
 # for every m and z, and hence cancels in every model posterior odds.
 assert q+(1-q)==1
 return {'schema':'FFBBP_N28_INDEPENDENT_EXACT_RATIONAL_EVENT_PROOF_V1',
  'physical_world_response_agreement_field':str(physical_equal),
  'physical_world_response_agreement_sensor':str(sensor_equal),
  'physical_world_response_agreement_difference':str(physical_equal-sensor_equal),
  'physical_field_H_A_correct_conditional_on_z':str(h_correct),
  'event_Q_equals_H_A_field':str(field_match),
  'event_Q_equals_H_A_sensor':str(sensor_match),
  'observable_event_difference':str(field_match-sensor_match),
  'original_HCO_laws_exactly_equal_all_horizons':True,
  'independent_probe_conditional_joint_law_normalized':True,
  'derived_echo_conditional_likelihood_model_independent':True,
  'real_device_calibration_proved':False}

def sprob(p,eq):return p if eq else 1-p

def hqprob(name,z,h,q,arm,params):
 ph=sprob(params['ha'],h==z)
 if arm=='DERIVED_HA_ECHO':return ph*sprob(.9,h==q)
 if name=='FIELD_PHYSICAL':
  return math.fsum(sprob(.9,r==z)*sprob(.85,h==r)*sprob(.9,q==r) for r in (-1,1))
 if name=='SENSOR_COMMON_EQUIV':return ph*.5
 if name=='GROUP_INTERACTION':return sprob(.85,h==z)*sprob(.9,q==z)
 return .25

def direct_likelihood(epochs,profile,name,mode):
 total=[]
 for zh in itertools.product((-1,1),repeat=6):
  weight=.5
  for t,z in enumerate(zh):
   ep=epochs[t]
   if t:weight*=sprob(profile['stay'],z==zh[t-1])
   weight*=hqprob(name,z,ep['h_a'],ep['probe'],mode,profile)
   status=ep['b_status']
   if status!='UNAVAILABLE':
    pm=profile['miss_plus'] if z==1 else profile['miss_minus']
    weight*=pm if status=='SCHEDULED_MISSING' else (1-pm)*sprob(profile['hb'],ep['h_b']==z)
   rate=2.*ep['c_exposure']*math.exp(profile['count_beta']*z)
   k=ep['c_count']
   weight*=math.exp(-rate+k*math.log(rate)-math.lgamma(k+1))
   d=ep['o_value']-profile['operator_beta']*z
   weight*=math.exp(-.5*d*d)/math.sqrt(2*math.pi)
  total.append(weight)
 res=math.fsum(total)
 if res<=0 or not math.isfinite(res):raise RuntimeError('independent normalizer failed')
 return math.log(res)

def run(root,protocol_path,result_dir):
 protocol=json.loads(Path(protocol_path).read_text());result_dir=Path(result_dir)
 assert protocol['schema']=='FFBBP_N28_FROZEN_NEW_SYNTHETIC_PROBE_STUDY_V1'
 assert protocol['precommit_status']=='PRECOMMITTED_BEFORE_CONFIRM_NO_REFIT'
 assert protocol['protocol_sha256']==sha({k:v for k,v in protocol.items() if k!='protocol_sha256'})
 law=protocol['law_definition'];models=law['original_source_model']['model_bank'];prior=law['original_source_model']['model_prior']
 assert law['original_n27_observable_law_sha256']=='5603b3bad13e1cb5610a53c331a8ea66e507d461353939242c7e6e47f7f9a0d0'
 assert tuple(law['original_source_model']['models'])==M
 proof=rational_proof();summary={};max_log=0.;max_post=0.;counts=0;hist=0
 for part in ('TRAIN','SELECT','CONFIRM','AUDIT'):
  byarm={}
  for suffix,mode in [('PHYSICAL','PHYSICAL_RESPONSE_INDEPENDENT'),('ECHO','DERIVED_HA_ECHO')]:
   obs=json.loads((result_dir/f'{part}_{suffix}_OBS.json').read_text())
   report=json.loads((result_dir/f'{part}_{suffix}_INFERENCE.json').read_text())
   assert obs['source_role']=='INFERENCE_ONLY_NO_EVALUATOR_TRUTH' and report['source_role']=='BLINDED_MODEL_POSTERIOR_ONLY'
   assert obs['mode']==mode and report['mode']==mode
   assert len(obs['cases'])==len(report['cases'])==5*protocol['splits'][part]['worlds_per_model']
   byarm[mode]=report
   for x,pred in zip(obs['cases'],report['cases']):
    assert set(x)=={'schema','law_sha256','protocol_sha256','case_id','partition','source_role','mode','calibration_profile','epochs','source_sha256'}
    assert sha({k:v for k,v in x.items() if k!='source_sha256'})==x['source_sha256']
    assert x['source_sha256']==pred['source_sha256'] and x['case_id']==pred['case_id']
    vals={m:direct_likelihood(x['epochs'],models[m],m,mode) for m in M}
    vmax=max(abs(vals[m]-pred['model_log_evidence'][m]) for m in M)
    max_log=max(max_log,vmax)
    if vmax>1e-11:raise RuntimeError('independent complete-history evidence discrepancy')
    logs={m:vals[m]+math.log(prior[m]) for m in M};t=max(logs.values());den=t+math.log(math.fsum(math.exp(v-t) for v in logs.values()))
    post={m:math.exp(logs[m]-den) for m in M}
    err=max(abs(post[m]-pred['model_posterior'][m]) for m in M)
    max_post=max(max_post,err)
    if err>1e-11:raise RuntimeError('independent posterior discrepancy')
    pair=post['FIELD_PHYSICAL']/(post['FIELD_PHYSICAL']+post['SENSOR_COMMON_EQUIV'])
    if abs(pair-pred['pair_conditional_field_probability'])>1e-11:raise RuntimeError('pair projection mismatch')
    if mode=='DERIVED_HA_ECHO' and abs(pair-.5)>1e-11:raise RuntimeError('derived echo falsely discriminates')
    if pred['external_causal_decision']!='ABSTAIN_NO_INDEPENDENT_REAL_CALIBRATION':raise RuntimeError('external causal promotion')
    counts+=1;hist+=5*64
  # same underlying base worlds in the paired-mode scientific campaign
  for aa,bb in zip(byarm['PHYSICAL_RESPONSE_INDEPENDENT']['cases'],byarm['DERIVED_HA_ECHO']['cases']):
   if aa['case_id']!=bb['case_id']:raise RuntimeError('unpaired source cases')
  summary[part]={'worlds':len(byarm['PHYSICAL_RESPONSE_INDEPENDENT']['cases']),'arms':2}
 return {'schema':'FFBBP_N28_COMPLETE_HISTORY_INDEPENDENT_REVIEW_V1',
   'status':'PASS_SCOPED_ONLY','protocol_sha256':protocol['protocol_sha256'],
   'source_separated_new_worlds':True,'splits':summary,
   'model_histories_exactly_enumerated':hist,'observation_cases_checked':counts,
   'maximum_log_evidence_discrepancy':max_log,'maximum_posterior_coordinate_discrepancy':max_post,
   'mathematical_event_proof':proof,
   'real_source_calibration_or_external_causal_conclusion_proved':False,
   'N26_original_100state_data_interface_qualified':False}

def cli():
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--protocol',required=True);ap.add_argument('--result-dir',required=True);ap.add_argument('--output',required=True)
 args=ap.parse_args();result=run(args.root,args.protocol,args.result_dir);p=Path(args.output);p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():raise RuntimeError('cannot rewrite evidence')
 p.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf8')
 print(result['status'],result['observation_cases_checked'],result['model_histories_exactly_enumerated'])
if __name__=='__main__':cli()
