"""N28 independent synthetic physical generator (imports no FFBBP estimator).

The physical probe Q is measured from R1 with an independent 9/10 noise coin;
the negative control is a noisy copy of observed H_A with an independent coin.
This establishes synthetic assumptions, NOT authentication of real devices.
"""
from __future__ import annotations
import hashlib, json, math, random
MECHANISMS=('FIELD_PHYSICAL','SENSOR_COMMON_EQUIV','GROUP_INTERACTION','MISSINGNESS_ONLY','INDEPENDENT_NULL')
WORLD={
 'FIELD_PHYSICAL':(.83,.50,.80,.25,.25),
 'SENSOR_COMMON_EQUIV':(.83,.50,.80,.25,.25),
 'GROUP_INTERACTION':(.78,.12,.15,.25,.25),
 'MISSINGNESS_ONLY':(.88,.0,.0,.12,.80),
 'INDEPENDENT_NULL':(.50,.0,.0,.35,.35),
}

def compact(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False)
def sha(x):return hashlib.sha256(compact(x).encode()).hexdigest()
def coin(r,p):return r.random()<p
def sign(r):return 1 if coin(r,.5) else -1

def poiss(r,lam):
 # Knuth's independent full-support sampler, no fixed-N Poisson truncation.
 lim=math.exp(-lam);prod=1.;k=0
 while True:
  prod*=r.random()
  if prod<=lim:return k
  k+=1
  if k>10000:raise RuntimeError('Poisson work budget exceeded')

def generate(protocol,mechanism,partition,i):
 if mechanism not in MECHANISMS or partition not in protocol['splits']:raise ValueError('unsupported generator')
 if i<0 or i>=protocol['splits'][partition]['worlds_per_model']:raise ValueError('sample budget')
 case_id=f'{partition}-{mechanism}-{i:03d}'
 seed=int(hashlib.sha256(f'{protocol["protocol_sha256"]}/{protocol["splits"][partition]["seed"]}/{case_id}'.encode()).hexdigest()[:16],16)
 r=random.Random(seed)
 extra=random.Random(int(hashlib.sha256(f'{case_id}/PHYSICAL/PROBE/{protocol["protocol_sha256"]}'.encode()).hexdigest()[:16],16))
 echo_rng=random.Random(int(hashlib.sha256(f'{case_id}/DERIVED/ECHO/{protocol["protocol_sha256"]}'.encode()).hexdigest()[:16],16))
 stay,cb,ob,missneg,misspos=WORLD[mechanism]
 z=sign(r);common=[];p_obs=[];e_obs=[];physical_truth=[]
 for t in range(6):
  if t and not coin(r,stay):z=-z
  if mechanism=='FIELD_PHYSICAL':
   ra=z if coin(r,.90) else -z;rb=z if coin(r,.90) else -z
   ha=ra if coin(r,.85) else -ra
  elif mechanism=='SENSOR_COMMON_EQUIV':
   ra=sign(r);rb=sign(r);ha=z if coin(r,.78) else -z
  elif mechanism=='GROUP_INTERACTION':
   ra=z;rb=ra if coin(r,.90) else -ra;ha=ra if coin(r,.85) else -ra
  else:ra=sign(r);rb=sign(r);ha=sign(r)
  if t==2:status='UNAVAILABLE';hb=None
  else:
   miss=misspos if z==1 else missneg
   if coin(r,miss):status='SCHEDULED_MISSING';hb=None
   else:
    status='ACTIVE'
    if mechanism in ('FIELD_PHYSICAL','GROUP_INTERACTION'):
     hb=rb if coin(r,.85) else -rb
    elif mechanism=='SENSOR_COMMON_EQUIV':hb=z if coin(r,.78) else -z
    else:hb=sign(r)
  ex=1+.1*(t%3)
  count=poiss(r,2.*ex*math.exp(cb*z))
  y_o=r.gauss(ob*z,1.)
  q_physical=ra if coin(extra,.90) else -ra
  q_echo=ha if coin(echo_rng,.90) else -ha
  roots={'H_A':f'{case_id}:raw-H-A:{t}', 'H_B':None if status=='UNAVAILABLE' else f'{case_id}:raw-H-B:{t}',
         'C':f'{case_id}:raw-C:{t}','O':f'{case_id}:raw-O:{t}'}
  original={'epoch':t,'time':t,'h_a':ha,'h_b':hb,'b_status':status,'c_count':count,
            'c_exposure':ex,'o_value':y_o,'source_roots':roots}
  p_obs.append(dict(original, probe=q_physical,probe_root=f'{case_id}:raw-PHYSICAL-R1:{t}'))
  e_obs.append(dict(original, probe=q_echo,probe_root=f'{case_id}:derived-H-A:{t}'))
  physical_truth.append({'epoch':t,'physical_response_R1':ra,'physical_response_R2':rb,'hidden_common_process':z,
                         'physical_probe_result':q_physical,'derived_echo_result':q_echo})
 def pack(mode,cal,epochs):
  x={'schema':'FFBBP_N28_PHYSICAL_PROBE_OBSERVATION_V1','law_sha256':protocol['law_sha256'],
    'protocol_sha256':protocol['protocol_sha256'],'case_id':case_id,'partition':partition,
    'source_role':'INFERENCE_OBSERVATIONS_ONLY','mode':mode,'calibration_profile':cal,'epochs':epochs}
  x['source_sha256']=sha(x)
  return x
 physical=pack('PHYSICAL_RESPONSE_INDEPENDENT','ASSUMED_INDEPENDENT_9_10_SYNTHETIC_PHYSICAL_R1',p_obs)
 echo=pack('DERIVED_HA_ECHO','DERIVED_HA_ONLY_NEVER_INDEPENDENT_PHYSICAL_EVIDENCE',e_obs)
 truth={'schema':'FFBBP_N28_EVALUATOR_ONLY_PHYSICAL_TRUTH_V1','case_id':case_id,'partition':partition,
        'true_mechanism':mechanism,'physical_history':physical_truth,
        'physical_probe_observation_sha256':physical['source_sha256'],
        'echo_observation_sha256':echo['source_sha256'],
        'source_role':'EVALUATOR_ONLY_NEVER_TO_INFERENCE'}
 truth['truth_sha256']=sha(truth)
 return physical,echo,truth
