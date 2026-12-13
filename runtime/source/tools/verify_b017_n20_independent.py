"""N20 standalone independent integer/rational reviewer (no N20 producer import).

Uses its own integer fixed-point positive Taylor exponential bounds, rational
Machin-pi brackets, integer-square-root Gaussian normalization and a complete
Cartesian superset of frozen two-epoch q2 emissions.  The producer uses MPFR
log/exp Gaussian/void enclosures; this reviewer does not use MPFR.
"""
from __future__ import annotations
import hashlib,itertools,json,math,sys
from fractions import Fraction as R
from pathlib import Path
from math import isqrt
from ffbbp.common import Refusal,digest
from ffbbp.b017_build3_source_bounds import admitted_case,MODEL,PROFILE,CASE_SHAS,PROTOCOL_SHA
from ffbbp.b017_native_exp15 import w_closure
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood

PARENT='d5811d967a2d32131fc20c4e1be544bfbf5e6a6659bbbe50d92cf042c00792b6'
N15_PATH='evidence/b017_native_exp15/NATIVE_EXP15_RATE_ENCLOSURE.json'
SCALE=10**32
CEILING=R(1,10**13)
LOCK={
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

def read(path):
 raw=Path(path).read_bytes()
 def pair(seq):
  d={}
  for k,v in seq:
   if k in d:raise Refusal('N20 reviewer duplicate JSON key')
   d[k]=v
  return d
 try:data=json.loads(raw,object_pairs_hook=pair,parse_constant=lambda k:(_ for _ in ()).throw(Refusal('N20 nonfinite JSON')))
 except (UnicodeError,ValueError) as e:raise Refusal('N20 invalid JSON') from e
 if raw!=(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii'):
  raise Refusal('N20 noncanonical JSON bytes')
 return data

def q(x):return R.from_float(x) if isinstance(x,float) else R(x)
def down(x):return x.numerator*SCALE//x.denominator
def up(x):return -down(-x)
def imul(a,b):return a*b//SCALE
def imul_hi(a,b):return (a*b+SCALE-1)//SCALE

def neg_exp_native(value):
 """Outward fixed-point exp(-x) for 0<=x<=20 via 32nd power.

 At t=x/32<=0.625, exp(t) has positive Taylor terms. Recurrence
 floors/ceils each term, and 2/51!<1/SCALE bounds omitted tail.
 Reciprocal and five squarings enclose exp(-x). No MPFR or float exp.
 """
 if not isinstance(value,R) or not 0<=value<=20:raise Refusal('N20 reviewer exponential domain')
 if value==0:return (R(1),R(1))
 t=value/32;v=down(t);w=up(t)
 lo=hi=SCALE;tl=tu=SCALE
 for k in range(1,51):
  tl=tl*v//(SCALE*k)
  tu=(tu*w+(SCALE*k)-1)//(SCALE*k)
  lo+=tl;hi+=tu
 if 2*SCALE>=math.factorial(51):raise Refusal('N20 reviewer Taylor tail premise failed')
 hi+=1
 a=SCALE*SCALE//hi
 b=(SCALE*SCALE+lo-1)//lo
 for j in range(5):
  a=imul(a,a);b=imul_hi(b,b)
 return R(a,SCALE),R(b,SCALE)

def pi_bounds():
 # Independent 46/21 Machin formula, with strict alternating-series tails.
 def arctan(x,n):
  total=R();p=x
  for k in range(n):
   total+=(1 if k%2==0 else -1)*p/(2*k+1)
   p*=x*x
  tail=p/(2*n+1)
  return (total,total+tail) if n%2==0 else (total-tail,total)
 a=arctan(R(1,5),46);b=arctan(R(1,239),21)
 L=16*a[0]-4*b[1];H=16*a[1]-4*b[0]
 if not 3<L<H<4:raise Refusal('N20 reviewer pi theorem failed')
 return L,H

def sqrt_lo(x):
 if x<=0:raise Refusal('N20 reviewer invalid sqrt input')
 return R(isqrt((x.numerator*SCALE*SCALE)//x.denominator),SCALE)

def sqrt_hi(x):
 if x<=0:raise Refusal('N20 reviewer invalid sqrt input')
 return R(isqrt((x.numerator*SCALE*SCALE+x.denominator-1)//x.denominator)+1,SCALE)

def gauss_ref(model,profile):
 pilo,pihi=pi_bounds();tab={};s=model.observation.sensors['B'];bias=q(profile.sensors['B'].mark_bias[0]);y=R(-1,4)
 for sign in (0,-1,1):
  for z in ('clutter',0,1,2,3):
   if z=='clutter':mu=q(float(s['clutter_mean'][0]));v=q(float(s['clutter_covariance'][0,0]))
   else:mu=q(float(s['means'][z][0]));v=q(float(s['covariances'][z][0,0]))
   exact_mu=mu+sign*bias;arg=(y-exact_mu)**2/(2*v)
   eL,eH=neg_exp_native(arg)
   lo=eL/sqrt_hi(2*pihi*v)
   hi=eH/sqrt_lo(2*pilo*v)
   if not 0<lo<=hi:raise Refusal('N20 reviewer Gaussian enclosure malformed')
   tab[(sign,str(z))]=(lo,hi)
 return tab,pilo,pihi

def source_catalog(root):
 d=read(Path(root)/N15_PATH)
 if d.get('field_site_extent_sensor_w_crossproduct_count')!=320 or len(d.get('rows',[]))!=320:
  raise Refusal('N20 reviewer inherited rate catalog incomplete')
 if d.get('model_sha256')!=MODEL or d.get('profile_sha256')!=PROFILE or d.get('observation_sha256')!=CASE_SHAS:
  raise Refusal('N20 reviewer inherited rate law changed')
 out={}
 for rec in d['rows']:
  k=(tuple(rec['w_hex']),rec['field'],rec['site'],rec['extent'],rec['sensor'])
  a,b=R(rec['exact_real_return_rate_lower']),R(rec['exact_real_return_rate_upper'])
  native=float.fromhex(rec['source_issued_target_rate_hex'])
  if k in out or not 0<=a<=b or native<0:raise Refusal('N20 reviewer invalid/doubled rate')
  out[k]=(a,b,native)
 return out

def worlds(ws):
 if len(ws) not in (4,20):raise Refusal('N20 reviewer changed W support')
 basic=list(itertools.product(range(2),range(2),sorted(ws)))
 for field in range(2):
  for n in range(3):
   for row in itertools.product(basic,repeat=n):
    state=(field,n,tuple((i,site,w) for i,(site,ex,w) in enumerate(row)),tuple((i,) for i in range(n)))
    ext=tuple((i,ex) for i,(site,ex,w) in enumerate(row))
    yield state,ext

def intensity(model,profile,catalog,gs,world,sign,sensor):
 cfg=model.observation.sensors[sensor];sp=profile.sensors[sensor]
 exact_g=1+sign*q(sp.relative_count_gain)
 native_g=1+sign*sp.relative_count_gain
 cn=float(cfg['clutter_rate'])
 floats=[cn*native_g]
 low=q(cn)*exact_g;high=low
 marklo=markhi=R()
 if sensor=='B':
  a,b=gs[(sign,'clutter')]
  marklo=low*a;markhi=high*b
 for (i,site,w),(ii,ex) in zip(world[0][2],world[1]):
  key=(tuple(float(v).hex() for v in w),world[0][0],site,ex,sensor)
  if key not in catalog:raise Refusal('N20 reviewer source W/extent missing')
  a,b,r=catalog[key]
  floats.append(r*native_g);low+=a*exact_g;high+=b*exact_g
  if sensor=='B':
   x,y=gs[(sign,str(site*2+ex))]
   marklo+=a*exact_g*x;markhi+=b*exact_g*y
 lam=math.fsum(floats)
 if not math.isfinite(lam) or not (0<=low<=high<=20):raise Refusal('N20 reviewer Poisson rate outside support')
 delta=max(abs(q(lam)-low),abs(q(lam)-high))
 vl,vh=neg_exp_native(q(lam))
 return max(R(),vl-delta),min(R(1),vh+delta),marklo,markhi

def bound(model,profile,epochs,catalog,gs,world,epoch):
 ep=epochs[epoch];rho=q(profile.shared_state_probability)
 L=H=R()
 for sign,pr in ((0,1-rho),(-1,rho/2),(1,rho/2)):
  l=h=R(1)
  for op in ep.epoch.opportunities:
   status=ep.status(op.sensor_id)
   if status=='UNAVAILABLE':continue
   if status not in ('ACTIVE','SCHEDULED_MISSING'):raise Refusal('N20 reviewer unknown opportunity')
   qL,qH,mL,mH=intensity(model,profile,catalog,gs,world,sign,op.sensor_id)
   sp=profile.sensors[op.sensor_id]
   if status=='SCHEDULED_MISSING':
    a=(1-q(sp.report_nonempty))*(1-qH)+(1-q(sp.report_empty))*qL
    b=(1-q(sp.report_nonempty))*(1-qL)+(1-q(sp.report_empty))*qH
   elif not op.marks:
    a=q(sp.report_empty)*qL;b=q(sp.report_empty)*qH
   elif op.sensor_id=='B' and op.marks==((-0.25,),):
    a=q(sp.report_nonempty)*qL*mL;b=q(sp.report_nonempty)*qH*mH
   else:raise Refusal('N20 reviewer mismatched marked measure')
   if not 0<=a<=b:raise Refusal('N20 reviewer interval factor bad')
   l*=a;h*=b
  L+=pr*l;H+=pr*h
 if not 0<=L<=H<=3:raise Refusal('N20 reviewer wrong final law')
 return L,H

def review(root,cert_path):
 root=Path(root);d=read(cert_path)
 if (d.get('schema')!='FFBBP_B017_N20_Q2_SELECTED_JANOSSY_NATIVE_V1' or d.get('status')!='PASS_SCOPED_ONLY' or d.get('classification')!='PRIVATE' or d.get('claim')!='SOFT_ONLY' or d.get('parent_N19_sha256')!=PARENT):
  raise Refusal('N20 reviewer wrong claim/parent')
 if d.get('model_sha256')!=MODEL or d.get('profile_sha256')!=PROFILE or d.get('protocol_sha256')!=PROTOCOL_SHA or d.get('case_sha256')!=CASE_SHAS:
  raise Refusal('N20 reviewer frozen case identity')
 if d.get('full_original_D4_native_posterior_numeric_certified') is not False or d.get('continuous_W_integral_error_certified') is not False or d.get('real_world_causal_actor_privacy_or_operational_qualification') is not False:
  raise Refusal('N20 reviewer forbidden claim promotion')
 for name,sha in LOCK.items():
  if not (root/name).is_file() or hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:
   raise Refusal('N20 reviewer inherited source drift '+name)
 if d.get('source_sha256')!=LOCK:raise Refusal('N20 reviewer substituted source manifest')
 p=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 _,m,profile,e06=admitted_case(p,'C06_B1_unavailable_unscheduled')
 _,m8,p8,e08=admitted_case(p,'C08_B1_shift_minus025')
 if m.model_digest!=m8.model_digest or p8.to_dict()!=profile.to_dict() or e06[0].to_dict()!=e08[0].to_dict() or not(e06[1].status('B')=='UNAVAILABLE' and e08[1].status('B')=='ACTIVE' and e08[1].epoch.opportunities[1].marks==((-0.25,),)):
  raise Refusal('N20 reviewer nonaliased source case changed')
 first,birth,survive,shapes=w_closure(m)
 if len(first)!=1058 or len(birth)!=4 or len(survive)!=16 or len(birth|survive)!=20:
  raise Refusal('N20 reviewer W support changed')
 gc,_,_=gauss_ref(m,profile)
 if len(d.get('gaussian_mark_primitives',[]))!=15 or len(gc)!=15:
  raise Refusal('N20 reviewer Gaussian count incomplete')
 for item in d['gaussian_mark_primitives']:
  lo=R(item['ideal_gauss_lower']);hi=R(item['ideal_gauss_upper'])
  a,b=gc[(item['sign'],item['component'])]
  if not 0<a<=b or not a<=hi or not lo<=b:
   raise Refusal('N20 reviewer producer Gaussian interval disjoint')
 source_rates=source_catalog(root)
 plan=[('EPOCH0',e06,birth,0),('C06_EPOCH1',e06,birth|survive,1),('C08_EPOCH1',e08,birth|survive,1)]
 if len(d.get('positive_case_emission_records',[]))!=3:raise Refusal('N20 reviewer missing case')
 allmax=R();records=[];tested=0
 for (label,ep,ws,t),rec in zip(plan,d['positive_case_emission_records']):
  expect=546 if t==0 else 12962
  if rec['case_or_epoch']!=label or rec['cartesian_superset_states']!=expect:raise Refusal('N20 reviewer source signature census wrong')
  mx=R();count=0
  for world in worlds(ws):
   m.validate_world(world)
   a,b=bound(m,profile,ep,source_rates,gc,world,t)
   src=selected_epoch_likelihood(m,world,ep[t],profile,'A')
   if not math.isfinite(src) or src<=0:raise Refusal('N20 reviewer observed zero/nonfinite likelihood')
   err=max(abs(q(src)-a),abs(q(src)-b))
   mx=max(mx,err);count+=1
  if count!=expect:raise Refusal('N20 reviewer incomplete signature set')
  allmax=max(allmax,mx);tested+=count
  records.append({'case_or_epoch':label,'independent_states':count,'independent_max_abs_error_upper_exact':str(mx)})
 if tested!=26470 or d.get('total_emission_signature_probes')!=tested or not allmax<CEILING:
  raise Refusal('N20 reviewer uniform error ceiling not proved')
 if R(d['global_emission_max_absolute_error_upper'])>=CEILING or R(d['strict_uniform_emission_error_ceiling'])<CEILING:
  raise Refusal('N20 reviewer overclaimed strict bound')
 return {'schema':'FFBBP_N20_INDEPENDENT_INTEGER_RATIONAL_REVIEW_V1','classification':'PRIVATE','claim':'SOFT_ONLY','result':'PASS_SCOPED_ONLY',
  'parent_N19_sha256':PARENT,'producer_certificate_sha256':hashlib.sha256(Path(cert_path).read_bytes()).hexdigest(),
  'rechecked_sources':len(LOCK),'gaussian_components':len(gc),'independent_case_results':records,
  'independent_full_support_probes':tested,'independent_max_absolute_error_upper_exact':str(allmax),
  'certified_joint_uniform_absolute_error_strict_upper':str(CEILING),
  'source_C06_B1_unavailable_not_active_empty':True,'source_C08_marked_negative_quarter':True,
  'one_shared_nuisance_per_epoch':True,'full_native_posterior_certified':False,
  'no_MPFR_or_N20_producer_code_used':True}
