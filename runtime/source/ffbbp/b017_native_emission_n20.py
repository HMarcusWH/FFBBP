"""N20: exhaustive finite-q2 conditional Gaussian/Poisson/Janossy likelihood audit.

Only the two frozen B017 C06/C08 observations and their issued binary64 q2 W
nodes are admitted.  Every possible field/entity/site/extent/W combination
is covered by a Cartesian SUPERSET of the actual q2 state support, avoiding
claims that an unavailable sensor produces an observed-zero likelihood.

The exact-real comparator uses the issued source constants as dyadic rationals,
mathematical pi, exact source rate exp(gain * response), exactly conditioned
shared nuisance and the sorted-simplex (no 1/n!) Janossy density.  N15's
certified source rate intervals are inherited, then the *actual* Python
selected_epoch_likelihood output is compared to an MPFR-outward interval for
that mathematical source law.  This is a finite-support a-posteriori bound,
not a general Python/libm/SciPy or integrated D4 posterior error theorem.
"""
from __future__ import annotations
import hashlib, itertools, json, math, platform, sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from .common import Refusal, digest
from .b017_build3_source_bounds import admitted_case, MODEL, PROFILE, CASE_SHAS, PROTOCOL_SHA
from .b017_native_exp15 import w_closure
from .b017_native_beta_gamma_n17 import MPFR
from .e7_e3g_selected_gaussian import selected_epoch_likelihood

SCHEMA='FFBBP_B017_N20_Q2_SELECTED_JANOSSY_NATIVE_V1'
N19_PARENT='d5811d967a2d32131fc20c4e1be544bfbf5e6a6659bbbe50d92cf042c00792b6'
N15_PATH='evidence/b017_native_exp15/NATIVE_EXP15_RATE_ENCLOSURE.json'
SOURCE_FILES=(
 'ffbbp/e7_e3g_selected_gaussian.py',
 'ffbbp/gaussian_group_bridge.py',
 'ffbbp/finite_extent_reference.py',
 'ffbbp/e7_e3g_population_quadrature.py',
 'ffbbp/continuous_influence.py',
 'ffbbp/variable_group.py',
 'ffbbp/interacting_group.py',
 'ffbbp/gaussian_multisensor_reference.py',
 'ffbbp/common.py',
 'ffbbp/b017_build3_source_bounds.py',
 'ffbbp/b017_native_exp15.py',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',
 N15_PATH,
)
EXPECTED_SHA={
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/finite_extent_reference.py':'6f45516d00ced5ef90f7563eb9b61db83ef66d92578f4904d633bb61d7439fb2',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/interacting_group.py':'7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a',
 'ffbbp/gaussian_multisensor_reference.py':'43fffbe6b7f5a39b70881143add4455ab8f5c5d65ec5ebba7fc8b2febfa9f0ae',
 'ffbbp/common.py':'743bb3c251324041042b3d057fade5d1685fd98066322a988e3b8401829fda84',
 'ffbbp/b017_build3_source_bounds.py':'3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e',
 'ffbbp/b017_native_exp15.py':'7931b62d8bc24da433c351e10b55d257456de545f232722e30b35bf8bde88500',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0',
 'evidence/b017_native_exp15/NATIVE_EXP15_RATE_ENCLOSURE.json':'f7466ffc17e1c47f28a01c4043ad74a643e4298073aa47181fdf05a9427b98c8',
}
MAX_STATES_PER_CASE=14000
MAX_RECORDS=30000
CEILING=F(1,10**13)


def canonical(j):
 return (json.dumps(j,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')

def q(v):
 if isinstance(v,F):return v
 if type(v) in (float,int) and math.isfinite(v):return F(v)
 raise Refusal('N20 exact dyadic scalar required')

def atan_interval(x,n):
 if not 0<x<1 or type(n) is not int or not n>=2:raise Refusal('N20 arctangent domain')
 s=F();power=x
 for k in range(n):
  s+=(-1 if k%2 else 1)*power/(2*k+1);power*=x*x
 err=power/(2*n+1)
 return (s,s+err) if n%2==0 else (s-err,s)

def pi_interval():
 a=atan_interval(F(1,5),55);b=atan_interval(F(1,239),18)
 lo=16*a[0]-4*b[1];hi=16*a[1]-4*b[0]
 if not F(3)<lo<hi<F(4):raise Refusal('N20 pi proof invalid')
 return lo,hi

def preflight(root):
 root=Path(root)
 p=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 _,m,profile,e06=admitted_case(p,'C06_B1_unavailable_unscheduled')
 _,m8,profile8,e08=admitted_case(p,'C08_B1_shift_minus025')
 if m.model_digest!=MODEL or m8.model_digest!=MODEL or digest(profile.to_dict())!=PROFILE or profile.to_dict()!=profile8.to_dict():
  raise Refusal('N20 frozen model/profile changed')
 if not (e06[0].to_dict()==e08[0].to_dict() and e06[1].status('B')=='UNAVAILABLE' and e08[1].status('B')=='ACTIVE' and e08[1].epoch.opportunities[1].marks==((-0.25,),)):
  raise Refusal('N20 C06/C08 source opportunities changed')
 observed={f:hashlib.sha256((root/f).read_bytes()).hexdigest() for f in SOURCE_FILES if (root/f).is_file()}
 if len(observed)!=len(SOURCE_FILES):raise Refusal('N20 inherited input absent')
 for f,h in EXPECTED_SHA.items():
  if observed.get(f)!=h:raise Refusal('N20 inherited input drift '+f)
 if hashlib.sha256((root/N15_PATH).read_bytes()).hexdigest()!=observed[N15_PATH]:raise Refusal('N20 invalid rate archive')
 return m,profile,(e06,e08),observed

def rate_catalog(root,m):
 path=Path(root)/N15_PATH
 d=json.loads(path.read_bytes())
 if (d.get('model_sha256'),d.get('profile_sha256'),d.get('observation_sha256'))!=(MODEL,PROFILE,CASE_SHAS) or d.get('field_site_extent_sensor_w_crossproduct_count')!=320:
  raise Refusal('N20 N15 frozen rate certificate changed')
 if len(d.get('rows',[]))!=320:raise Refusal('N20 rate nodes missing')
 out={}
 for a in d['rows']:
  k=(tuple(a['w_hex']),a['field'],a['site'],a['extent'],a['sensor'])
  if k in out:raise Refusal('N20 duplicate rate support entry')
  low=F(a['exact_real_return_rate_lower']);high=F(a['exact_real_return_rate_upper'])
  issued=float.fromhex(a['source_issued_target_rate_hex'])
  if not 0<=low<=high or not math.isfinite(issued):raise Refusal('N20 source rate nonpositive/nonfinite')
  out[k]=(low,high,issued)
 return out

def mp_outward(mp,fn,x,direction):
 """Force exact dyadic input before using inherited N17 MPFR wrapper.

 Its rational quotient direction test is not a monotone two-input division
 enclosure for an arbitrary non-dyadic quotient; quantize independently.
 """
 scale=1<<160
 k=x.numerator*scale//x.denominator if direction==3 else -((-x.numerator*scale)//x.denominator)
 y=F(k,scale)
 return mp.one(fn,y,direction)

def gaussian_catalog(model,profile,mp):
 """All 15 actual C08/B/mark -1/4 source-conditional Gaussian components."""
 pil,pih=pi_interval();sensor='B';s=model.observation.sensors[sensor];bias=q(profile.sensors[sensor].mark_bias[0]);y=F(-1,4)
 table={};records=[];worst=F();
 for sign in (0,-1,1):
  pairs=[('clutter',q(float(s['clutter_mean'][0])),q(float(s['clutter_covariance'][0,0])))]+[(str(z),q(float(s['means'][z][0])),q(float(s['covariances'][z][0,0]))) for z in range(4)]
  for label,mu,v in pairs:
   if not F(0)<v<F(10):raise Refusal('N20 scalar variance outside domain')
   exact_mu=mu+sign*bias
   log_lo=mp_outward(mp,'mpfr_log',2*pil*v,3)
   log_hi=mp_outward(mp,'mpfr_log',2*pih*v,2)
   expo=-(y-exact_mu)**2/(2*v)
   lo=mp_outward(mp,'mpfr_exp',expo-log_hi/2,3)
   hi=mp_outward(mp,'mpfr_exp',expo-log_lo/2,2)
   native_mu=float(mu)+sign*float(bias)
   nat=model.observation.gaussian((-0.25,),(native_mu,),[[float(v)]])
   if not (0<lo<=hi and math.isfinite(nat) and nat>0):raise Refusal('N20 invalid Gaussian')
   err=max(abs(q(nat)-lo),abs(q(nat)-hi));worst=max(worst,err)
   table[(sign,label)]=(lo,hi,nat)
   records.append({'sign':sign,'component':label,'variance_hex':float(v).hex(),'source_mean_hex':float(mu).hex(),
    'native_gauss_hex':nat.hex(),'ideal_gauss_lower':str(lo),'ideal_gauss_upper':str(hi),'absolute_error_upper':str(err)})
 if len(records)!=15:raise Refusal('N20 wrong Gaussian catalog')
 return table,records,worst,(pil,pih)

def overapprox_worlds(weights):
 """2*(1+80+80**2)=12962 candidate worlds: strict superset of source q2.

 Epoch 0 uses the four birth q2 W vectors, 2*(1+16+16**2)=546.
 Includes impossible cross-parent W pairings as an intentional conservative
 support enlargement; never called an exact count of physically reachable states.
 """
 if len(weights) not in (4,20):raise Refusal('N20 unexpected source W closure')
 for field in range(2):
  items=tuple((site,ext,w) for site,ext,w in itertools.product(range(2),range(2),sorted(weights)))
  for n in range(3):
   for choice in itertools.product(items,repeat=n):
    ids=tuple(range(n))
    core=(field,n,tuple((i,site,w) for i,(site,ex,w) in enumerate(choice)),tuple((i,) for i in ids))
    yield (core,tuple((i,ex) for i,(site,ex,w) in enumerate(choice)))

def source_key(world):
 c,ex=world
 return (c[0],tuple((site,extent,tuple(w)) for (i,site,w),(ii,extent) in zip(c[2],ex)))

def source_hex_key(world):
 return [world[0][0],[[site,extent,[float(v).hex() for v in w]] for site,extent,w in source_key(world)[1]]]

def make_component(model,profile,rates,gauss,world,sign,sensor):
 # Build BOTH native intensity and exact-real interval directly from the
 # same SOURCE-issued target rates and separate N15 certified real rate bounds.
 p=profile.sensors[sensor];gain=q(1)+sign*q(p.relative_count_gain)
 gn=float(1+sign*p.relative_count_gain)
 s=model.observation.sensors[sensor];cl=float(s['clutter_rate'])
 nl=[cl*gn];il=[q(cl)*gain];ih=[q(cl)*gain]
 marked_low=marked_high=F()
 if sensor=='B':
  gl,gh,_=gauss[(sign,'clutter')]
  marked_low=il[0]*gl;marked_high=ih[0]*gh
 for (i,site,w),(_,extent) in zip(world[0][2],world[1]):
  k=(tuple(float(v).hex() for v in w),world[0][0],site,extent,sensor)
  if k not in rates:raise Refusal('N20 W support source rate absent')
  lo,hi,nat=rates[k]
  # independently replay the original rate value for this exact world.
  source=float(model.observation.sensors[sensor]['rates'][site*2+extent])*math.exp(model.field_return_gain*model.group.response(world[0][0],w))
  if source.hex()!=nat.hex():raise Refusal('N20 original source rate drift')
  nl.append(nat*gn);il.append(lo*gain);ih.append(hi*gain)
  if sensor=='B':
   a,b,_=gauss[(sign,str(site*2+extent))]
   marked_low+=lo*gain*a;marked_high+=hi*gain*b
 if not(0<gain and all(x>=0 for x in il) and all(x>=0 for x in ih)):
  raise Refusal('N20 physical Poisson intensity domain')
 return (math.fsum(nl),sum(il,F()),sum(ih,F()),marked_low,marked_high,tuple(nl))

def q0_interval(mp,lam_native,lo,hi,native_parts):
 # One exact native fsum output is compared to the exact sum of the issued
 # native floating parts, plus their certified exact-real factor enclosures.
 if not math.isfinite(lam_native) or not (0<=lo<=hi<=F(20)):
  raise Refusal('N20 unsupported total Poisson intensity domain')
 if F.from_float(lam_native)!=F.from_float(math.fsum(native_parts)):
  raise Refusal('N20 wrong native intensity reduction')
 delta=max(abs(q(lam_native)-lo),abs(q(lam_native)-hi))
 e0=mp.one('mpfr_exp',-q(lam_native),3)
 e1=mp.one('mpfr_exp',-q(lam_native),2)
 return max(F(),e0-delta),min(F(1),e1+delta)

def likelihood_interval(mp,model,profile,epochs,case,world,rates,gauss):
 e=epochs[0] if case=='EPOCH0' else epochs[1]
 if case=='EPOCH0' and e.epoch.epoch!=0:raise Refusal('N20 wrong epoch0')
 if case!='EPOCH0' and e.epoch.epoch!=1:raise Refusal('N20 wrong epoch1')
 rho=q(profile.shared_state_probability)
 states=((0,1-rho),(-1,rho/2),(1,rho/2))
 L=H=F()
 for sign,prior in states:
  left=right=F(1)
  for op in e.epoch.opportunities:
   mode=e.status(op.sensor_id)
   if mode=='UNAVAILABLE':continue
   if mode not in ('ACTIVE','SCHEDULED_MISSING'):raise Refusal('N20 unsupported observation')
   p=profile.sensors[op.sensor_id]
   lam,lo,hi,mlo,mhi,parts=make_component(model,profile,rates,gauss,world,sign,op.sensor_id)
   qlo,qhi=q0_interval(mp,lam,lo,hi,parts)
   if mode=='SCHEDULED_MISSING':
    # Positive mixture of missing N=0 and missing N>=1: no zero-count alias.
    rl=(1-q(p.report_nonempty))*(1-qhi)+(1-q(p.report_empty))*qlo
    rh=(1-q(p.report_nonempty))*(1-qlo)+(1-q(p.report_empty))*qhi
   elif not op.marks:
    rl=q(p.report_empty)*qlo;rh=q(p.report_empty)*qhi
   elif op.sensor_id=='B' and op.marks==((-0.25,),):
    rl=q(p.report_nonempty)*qlo*mlo;rh=q(p.report_nonempty)*qhi*mhi
   else:raise Refusal('N20 unregistered mark or origin')
   if not 0<=rl<=rh:raise Refusal('N20 invalid positive Janossy factor')
   left*=rl;right*=rh
  L+=prior*left;H+=prior*right
 if not(0<=L<=H and H<=F(3)):raise Refusal('N20 likelihood interval invalid')
 return L,H

def produce(root):
 root=Path(root);m,profile,(ep06,ep08),source_sha=preflight(root)
 rates=rate_catalog(root,m)
 first,birth,survivors,shapes=w_closure(m)
 universe=birth|survivors
 if len(first)!=1058 or len(birth)!=4 or len(survivors)!=16 or len(universe)!=20:
  raise Refusal('N20 changed source q2 W support')
 groups=[('EPOCH0',ep06,tuple(overapprox_worlds(birth))),
   ('C06_EPOCH1',ep06,tuple(overapprox_worlds(universe))),
   ('C08_EPOCH1',ep08,tuple(overapprox_worlds(universe)))]
 if tuple(len(v) for _,_,v in groups)!=(546,12962,12962):raise Refusal('N20 finite support cover changed')
 checks=[];overall=F();count=0
 with MPFR() as mp:
  gauss,grecs,gmax,pibounds=gaussian_catalog(m,profile,mp)
  for label,eps,worlds in groups:
   maxerr=F();minl=None;maxh=F();worst=None;positives=0;rawmin=None;rawmax=F()
   for idx,world in enumerate(worlds):
    m.validate_world(world)
    case='EPOCH0' if label=='EPOCH0' else 'EPOCH1'
    low,high=likelihood_interval(mp,m,profile,eps,case,world,rates,gauss)
    native=selected_epoch_likelihood(m,world,eps[0 if case=='EPOCH0' else 1],profile,'A')
    if native<0 or not math.isfinite(native):raise Refusal('N20 nonfinite source Janossy')
    err=max(abs(q(native)-low),abs(q(native)-high))
    if err>maxerr:maxerr=err;worst=source_hex_key(world)
    minl=low if minl is None else min(minl,low)
    maxh=max(maxh,high);rawmin=native if rawmin is None else min(rawmin,native);rawmax=max(rawmax,native)
    positives+=native>0
    count+=1
   if positives!=len(worlds):raise Refusal('N20 original source empty positive support')
   overall=max(overall,maxerr)
   checks.append({'case_or_epoch':label,'cartesian_superset_states':len(worlds),
       'max_native_source_vs_exact_real_emission_absolute_error_upper':str(maxerr),
       'worst_state':worst,'exact_real_likelihood_lower_min':str(minl),
       'exact_real_likelihood_upper_max':str(maxh),
       'source_emission_float_min':float(rawmin).hex(),'source_emission_float_max':float(rawmax).hex()})
 if count!=26470 or len(checks)!=3 or overall>=CEILING:
  raise Refusal('N20 positive finite-support emission certificate ceiling unavailable')
 return {'schema':SCHEMA,'status':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','classification':'PRIVATE',
   'model_sha256':MODEL,'profile_sha256':PROFILE,'case_sha256':CASE_SHAS,'protocol_sha256':PROTOCOL_SHA,
   'parent_N19_sha256':N19_PARENT,'source_sha256':source_sha,
   'prior_N15_complete_scalar_rate_input_count':320,'issued_q2_W_support_count':20,
   'finite_first_worlds':1058,'gaussian_mark_primitive_input_count':len(grecs),
   'gaussian_mark_primitives':grecs,'pi_lower_proved':str(pibounds[0]),'pi_upper_proved':str(pibounds[1]),
   'maximum_gaussian_source_float_vs_ideal_real_absolute_error_upper':str(gmax),
   'cartesian_full_source_support_envelope_is_superset_not_reachable_world_count':True,
   'positive_case_emission_records':checks,'total_emission_signature_probes':count,
   'global_emission_max_absolute_error_upper':str(overall),
   'strict_uniform_emission_error_ceiling':str(CEILING),
   'single_shared_nuisance_per_physical_epoch':True,
   'source_sensor_statuses_distinct':True,
   'comparator_uses_source_issued_q2_weights_and_dyadic_model_constants_with_mathematical_pi':True,
   'fixed_case_shared_nuisance_correctness_is_conditional_on_source_law':True,
   'full_original_D4_native_posterior_numeric_certified':False,
   'continuous_W_integral_error_certified':False,
   'real_world_causal_actor_privacy_or_operational_qualification':False,
   'mpfr_version':MPFR().version,'python_version':sys.version.split()[0]}
