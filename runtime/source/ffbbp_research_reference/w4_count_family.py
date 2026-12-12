"""W4-C0 finite latent field + exposure-aware marked-count observation reference.

This is a distinct normalized C-family MODEL. It is not the track-count PGF
and does not imply object identity, real data calibration or causal coordination.
"""
from __future__ import annotations
import math,hashlib,json
from dataclasses import dataclass
from itertools import product

class Refusal(ValueError):pass
CLAIM='SOFT_ONLY'; TYPE='W4_C0_SYNTHETIC_EXPOSURE_MARKED_COUNT'
SENSOR={'A':(0.6,0.9,0.25,0.55),'B':(0.38,1.15,-0.18,0.7)}
# (base intensity, field multiplier, mark bias, mark sigma)
R0=.80;RPOS=.90

def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def frozen(mode='UNAVAILABLE'):
 if mode not in ('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'):raise Refusal('unknown sensor mode')
 y={'schema':'FFBBP_W4C0_SOURCE_V1','model_id':TYPE,'source_class':'SYNTHETIC_TEST_ONLY',
    'epochs':[{'epoch':0,'time':0.0,'opportunities':[
       {'sensor':'A','status':'SCHEDULED_MISSING','exposure':1.1,'count':None,'marks':[],'source_id':'raw-count-A0'},
       {'sensor':'B','status':'ACTIVE','exposure':0.8,'count':1,'marks':[0.15],'source_id':'raw-count-B0'}]},
      {'epoch':1,'time':1.0,'opportunities':[
       {'sensor':'A','status':'ACTIVE','exposure':1.0,'count':0,'marks':[],'source_id':'raw-count-A1'},
       {'sensor':'B','status':mode,'exposure':0.0 if mode=='UNAVAILABLE' else 1.2,
         'count':(0 if mode=='ACTIVE' else None),'marks':[],
         'source_id':None if mode=='UNAVAILABLE' else 'raw-count-B1'}]}]}
 y['source_sha256']=digest(y);return y

def validate(y):
 if type(y)!=dict or set(y)!={'schema','model_id','source_class','epochs','source_sha256'} or y['schema']!='FFBBP_W4C0_SOURCE_V1' or y['model_id']!=TYPE or y['source_class']!='SYNTHETIC_TEST_ONLY':
  raise Refusal('wrong family, source role or schema')
 try: locked=digest({k:v for k,v in y.items() if k!='source_sha256'})
 except (ValueError,TypeError,OverflowError) as exc:raise Refusal('invalid or nonfinite source contents') from exc
 if y['source_sha256']!=locked:raise Refusal('changed source digest')
 if len(y['epochs'])!=2:raise Refusal('two physical epochs required')
 roots=set();old=-math.inf
 for i,ep in enumerate(y['epochs']):
  if set(ep)!={'epoch','time','opportunities'} or ep['epoch']!=i or type(ep['time']) not in (float,int) or not math.isfinite(ep['time']) or ep['time']<=old:raise Refusal('bad physical epoch/clock')
  old=ep['time']
  if len(ep['opportunities'])!=2 or {a.get('sensor') for a in ep['opportunities']}!={'A','B'}:raise Refusal('invalid sensor bundle')
  for a in ep['opportunities']:
   if set(a)!={'sensor','status','exposure','count','marks','source_id'}:raise Refusal('unknown source field')
   if a['status'] not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):raise Refusal('invalid opportunity status')
   if not isinstance(a['exposure'],(float,int)) or not math.isfinite(a['exposure']) or a['exposure']<0:raise Refusal('bad exposure')
   if a['status']=='UNAVAILABLE':
    if a['source_id'] is not None or a['count'] is not None or a['marks'] or a['exposure']!=0:raise Refusal('no source scheduled but evidence present')
   else:
    if not isinstance(a['source_id'],str) or not a['source_id'] or a['source_id'] in roots:raise Refusal('source duplicated')
    roots.add(a['source_id'])
    if a['exposure']<=0:raise Refusal('available requires exposure')
    if a['status']=='SCHEDULED_MISSING':
     if a['count'] is not None or a['marks']:raise Refusal('missing is not observed count=0')
    else:
     n=a['count']
     if type(n) is not int or n<0 or n>16 or len(a['marks'])!=n:raise Refusal('invalid marked count')
     if any(type(z) not in (float,int) or not math.isfinite(z) or abs(z)>20 for z in a['marks']):raise Refusal('invalid marks')
 # Seal exact test protocols; no arbitrary shift after digest update.
 mode=y['epochs'][1]['opportunities'][1]['status']
 if y!=frozen(mode):raise Refusal('no unregistered source revisions')
 return tuple({p['sensor']:p for p in e['opportunities']} for e in y['epochs'])

def poisson(n,lam):
 if n<0 or lam<=0:raise Refusal('invalid Poisson event')
 return math.exp(-lam+n*math.log(lam)-math.lgamma(n+1))

def normal(z,m,s):return math.exp(-.5*((z-m)/s)**2)/(s*math.sqrt(2*math.pi))

def intensity(z,u,op):
 base,effect,bias,sigma=SENSOR[op['sensor']]
 return op['exposure']*base*math.exp((.35 if z==1 else -.20)*effect+.08*u)

def factor(z,u,op):
 if op['status']=='UNAVAILABLE':return 1.0
 lam=intensity(z,u,op);e0=math.exp(-lam)
 if op['status']=='SCHEDULED_MISSING':
  return (1-R0)*e0+(1-RPOS)*(1-e0)
 n=op['count'];weight=R0 if n==0 else RPOS
 m=SENSOR[op['sensor']][2]+(.35 if z else -.30)+.03*u
 sig=SENSOR[op['sensor']][3]
 return weight*poisson(n,lam)*math.prod(normal(v,m,sig) for v in op['marks'])

def forward(y):
 epochs=validate(y)
 pr_z={0:.45,1:.55};pr_u={-1:.35,1:.65}
 weight={};states=tuple(product((0,1),(-1,1)))
 for z0,u0 in states:
  l0=math.prod(factor(z0,u0,epochs[0][s]) for s in ('A','B'))
  for z1,u1 in states:
   tr=.76 if z0==z1 else .24
   l1=math.prod(factor(z1,u1,epochs[1][s]) for s in ('A','B'))
   weight[(z0,u0,z1,u1)]=pr_z[z0]*pr_u[u0]*tr*pr_u[u1]*l0*l1
 e=math.fsum(weight.values())
 if e<=0 or not math.isfinite(e):raise Refusal('invalid count evidence')
 joint={k:v/e for k,v in weight.items()}
 return {'schema':'FFBBP_W4C0_COMPLETE_NORMALIZED_POSTERIOR_V1','family':'C','scope':'SYNTHETIC_FINITE_Z_AND_U_EXPOSURE_COUNTS','claim':CLAIM,
    'case_sha256':y['source_sha256'],'evidence':e,'posterior':{str(k):v for k,v in sorted(joint.items())},
    'P_field_t1_high':sum(p for (z0,u0,z1,u1),p in joint.items() if z1==1),
    'physical_epochs':2,'physical_transitions':1,'no_entity_labels_or_tracker_PGF':True,'real_world_inference_authorized':False},joint


def independent_oracle(y):
 # Independent chronological exhaustive evidence / posterior factorization.
 epochs=validate(y)
 weights={}
 for c in product((0,1),(-1,1),(0,1),(-1,1)):
  a,b,d,e=c
  prior=(.55 if a else .45)*(.65 if b==1 else .35)
  tr=(.76 if a==d else .24)*(.65 if e==1 else .35)
  like=1.
  for j,(z,u) in enumerate(((a,b),(d,e))):
   for sensor in ('B','A'):
    op=epochs[j][sensor]
    # Independent direct special-case probability, same analytic generative law.
    if op['status']=='UNAVAILABLE':continue
    base,effect,bias,std=SENSOR[sensor];L=base*op['exposure']*math.exp((.35 if z else -.20)*effect+.08*u)
    eL=math.exp(-L)
    if op['status']=='SCHEDULED_MISSING':prob=.1+.1*eL
    elif op['count']==0:prob=.8*eL
    else:
     n=op['count'];mu=bias+(.35 if z else -.30)+.03*u
     density=math.prod(math.exp(-.5*((v-mu)/std)**2)/(std*math.sqrt(2*math.pi)) for v in op['marks'])
     prob=.9*math.exp(-L)*L**n/math.factorial(n)*density
    like*=prob
  weights[c]=prior*tr*like
 ev=sum(weights.values())
 return ev,{k:v/ev for k,v in weights.items()}

def analytic_count_normalization(lam):
 # This holds for every lam>0 and any normalized mark density (by integration).
 if lam<=0:raise Refusal('must positive')
 p0=math.exp(-lam)
 return (R0*p0+RPOS*(1-p0)) + ((1-R0)*p0+(1-RPOS)*(1-p0))
