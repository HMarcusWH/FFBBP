"""W4-O0 exact normalized linear Gaussian inverse observation operator.

Distinct O-family; a posterior on a static 2D latent scientific vector under
known linear observation operators, plus a shared normal nuisance intercept.
No entity histories, group labels, calibrations or field causality claimed.
"""
from __future__ import annotations
import math,json,hashlib
import numpy as np

class Refusal(ValueError):pass
TYPE='W4_O0_SYNTHETIC_LINEAR_GAUSSIAN_OPERATOR'
MEAN0=np.array([.25,-.5]);COV0=np.array([[1.2,.3],[.3,.8]])
H={'A':np.array([1.0,.35]),'B':np.array([-.2,1.1])}
VAR={'A':.12,'B':.20};COMMON=.09;DROP=.12

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def build(mode='ACTIVE'):
 if mode not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):raise Refusal('unknown B mode')
 a={'sensor':'A','status':'ACTIVE','raw_origin_id':'raw-OA','reading':.85}
 b={'sensor':'B','status':mode,'raw_origin_id':None if mode=='UNAVAILABLE' else 'raw-OB',
    'reading':-.15 if mode=='ACTIVE' else None}
 x={'schema':'FFBBP_W4O0_SOURCE_V1','model_id':TYPE,'source_class':'SYNTHETIC_TEST_ONLY',
    'event_time':2.,'opportunities':[a,b]}
 x['source_sha256']=digest(x);return x

def check(x):
 if type(x)!=dict or set(x)!={'schema','model_id','source_class','event_time','opportunities','source_sha256'}:raise Refusal('bad input')
 if x['schema']!='FFBBP_W4O0_SOURCE_V1' or x['model_id']!=TYPE or x['source_class']!='SYNTHETIC_TEST_ONLY':raise Refusal('wrong model')
 try: locked=digest({k:v for k,v in x.items() if k!='source_sha256'})
 except (ValueError,TypeError,OverflowError) as exc:raise Refusal('invalid or nonfinite source contents') from exc
 if x['source_sha256']!=locked:raise Refusal('changed source digest')
 if x['event_time']!=2. or len(x['opportunities'])!=2:raise Refusal('bad source time')
 d={v.get('sensor'):v for v in x['opportunities']}
 if set(d)!={'A','B'}:raise Refusal('unsupported opportunities')
 for sensor,op in d.items():
  if set(op)!={'sensor','status','raw_origin_id','reading'}:raise Refusal('unknown field')
  if op['status'] not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):raise Refusal('unsupported status')
  if op['status']=='ACTIVE' and (type(op['reading']) not in (int,float) or not math.isfinite(op['reading'])):raise Refusal('nonfinite reading')
  if op['status']!='ACTIVE' and op['reading'] is not None:raise Refusal('missing is not observed-zero')
  if op['raw_origin_id']!=(None if op['status']=='UNAVAILABLE' else 'raw-O'+sensor):raise Refusal('raw origin dependency failure')
 mode=d['B']['status']
 if x!=build(mode):raise Refusal('source not frozen')
 return d

def evidence_nd(y,mean,cov):
 d=len(y);center=y-mean;sign,ldet=np.linalg.slogdet(cov)
 if sign<=0:raise Refusal('not positive definite')
 q=np.linalg.solve(cov,center)
 return float(math.exp(-.5*(d*math.log(2*math.pi)+ldet+float(center@q))))

def posterior(x):
 ops=check(x)
 sensors=[s for s in ('A','B') if ops[s]['status']=='ACTIVE']
 if not sensors:raise Refusal('no informative operator')
 M=np.stack([H[s] for s in sensors]);y=np.array([ops[s]['reading'] for s in sensors])
 S0=np.diag([VAR[s] for s in sensors])+COMMON*np.ones((len(sensors),len(sensors)))
 total=M@COV0@M.T+S0
 cov_cross=COV0@M.T
 new_mu=MEAN0+cov_cross@np.linalg.solve(total,y-M@MEAN0)
 new_cov=COV0-cov_cross@np.linalg.solve(total,cov_cross.T)
 # The reporting component is a source observation probability, not normalisation of the density.
 sel=math.prod(DROP if ops[s]['status']=='SCHEDULED_MISSING' else 1-DROP for s in ('A','B') if ops[s]['status']!='UNAVAILABLE')
 evid=sel*evidence_nd(y,M@MEAN0,total)
 if evid<=0 or not np.isfinite(evid):raise Refusal('bad evidence')
 return {'schema':'FFBBP_W4O0_NORMALIZED_REFERENCE_V1','family':'O','model':TYPE,'source_sha256':x['source_sha256'],
  'posterior_mean':new_mu.tolist(),'posterior_covariance':new_cov.tolist(),'marginal_evidence_density':evid,
  'shared_sensor_nuisance_integrated_jointly':True,'num_active_readings':len(sensors),
  'claim':'SOFT_ONLY','decision':'ABSTAIN_REAL_WORLD_AND_CAUSAL','no_entity_or_group_claim':True}

def independent_precision_oracle(x):
 ops=check(x);sens=[s for s in ('A','B') if ops[s]['status']=='ACTIVE']
 R=np.array([[VAR[s] if i==j else 0. for j,s in enumerate(sens)] for i,_ in enumerate(sens)])+COMMON*np.ones((len(sens),len(sens)))
 D=np.array([H[s] for s in sens]);yy=np.array([ops[s]['reading'] for s in sens]);m=MEAN0;P=COV0
 invP=np.linalg.inv(P);invR=np.linalg.inv(R)
 Pstar=np.linalg.inv(invP+D.T@invR@D)
 mstar=Pstar@(invP@m+D.T@invR@yy)
 dy=yy-D@m
 S=D@P@D.T+R
 sign,ldet=np.linalg.slogdet(S)
 npdf=math.exp(-.5*(len(sens)*math.log(2*math.pi)+ldet+dy@np.linalg.inv(S)@dy))
 admission=math.prod(DROP if ops[s]['status']=='SCHEDULED_MISSING' else 1-DROP for s in ('A','B') if ops[s]['status']!='UNAVAILABLE')
 return mstar,Pstar,admission*npdf

def prior_and_likelihood_normalized():
 # For any x, each sensor scheduled status includes an observed density with
 # integral 1-DROP and a MISSING mass DROP. Unscheduled contributes unity.
 return bool(np.linalg.eigvalsh(COV0).min()>0 and COMMON>=0 and 0<DROP<1 and all(v>0 for v in VAR.values()))
