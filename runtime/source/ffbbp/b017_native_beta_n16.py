"""N16: frozen C06/C08 q2 source-issued SciPy inverse-Beta node enclosure.

Proof is a-posteriori on 20 SCALAR inverse-CDF outputs: four newborn
(axis,node) and sixteen survivor (parent pair,axis,node).  Uses a rational
incomplete-beta series and correctly rounded MPFR 256-bit pow bounds.
Propagates the proved parent-node bracket to the true conditional-survivor
shape, including rounding of the *source issued* alpha,beta. Not a bound for
arbitrary SciPy inputs, quadrature bias, or the whole posterior.
"""
from __future__ import annotations
import ctypes, hashlib, json, math
from fractions import Fraction as F
from pathlib import Path
from .common import Refusal, digest
from .b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, MODEL, PROFILE, CASE_SHAS
from .e7_e3g_population_quadrature import unit_gauss, beta_quantiles
from .b017_native_exp15 import SOURCE_SHA as N15_SHA

SCHEMA='FFBBP_B017_N16_SOURCE_BETAINCINV_FINITE_Q2_V1'
SCALE_PREC=256
TERMS=96
PARENT_RADIUS=F(1,10**14)
CHILD_RADIUS=F(1,10**14)
CDF_SCALE=10**55

def lower_display(v):return F((v*CDF_SCALE).numerator//(v*CDF_SCALE).denominator,CDF_SCALE)
def upper_display(v):return -lower_display(-v)
SOURCE_SHA={**N15_SHA,
 'ffbbp/b017_build3b_survivor_quantile.py':'f8c3f54f5803c3d52cbb4f7e70ac4d2f27b7803c0e7288cf0e21e37b5b5bae95',
 'ffbbp/b017_native_exp15.py':'7931b62d8bc24da433c351e10b55d257456de545f232722e30b35bf8bde88500',
}

def canonical(doc):
 return (json.dumps(doc,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')

def check_sources(root):
 for name,want in SOURCE_SHA.items():
  p=Path(root)/name
  if not p.is_file() or (want is not None and hashlib.sha256(p.read_bytes()).hexdigest()!=want):
   raise Refusal('N16 frozen source SHA mismatch: '+name)
 # N15 source is checked by SHA in the release manifest plus existing N15 zip.

class MPFR:
 """Directed MPFR powers, decoded to *exact* dyadic Fraction endpoints."""
 class T(ctypes.Structure):
  _fields_=[('prec',ctypes.c_long),('sign',ctypes.c_int),('exp',ctypes.c_long),('limb',ctypes.POINTER(ctypes.c_ulong))]
 def __init__(self):
  self.lib=ctypes.CDLL('libmpfr.so.6');p=ctypes.POINTER(self.T); l=self.lib
  specs={'mpfr_init2':([p,ctypes.c_long],None),'mpfr_clear':([p],None),
   'mpfr_set_str':([p,ctypes.c_char_p,ctypes.c_int,ctypes.c_int],ctypes.c_int),
   'mpfr_div':([p,p,p,ctypes.c_int],ctypes.c_int),
   'mpfr_pow':([p,p,p,ctypes.c_int],ctypes.c_int),
   'mpfr_get_str':([ctypes.c_void_p,ctypes.POINTER(ctypes.c_long),ctypes.c_int,ctypes.c_size_t,p,ctypes.c_int],ctypes.c_void_p),
   'mpfr_free_str':([ctypes.c_void_p],None)}
  for n,(args,ret) in specs.items():
   fn=getattr(l,n);fn.argtypes=args
   if ret is not None:fn.restype=ret
  l.mpfr_get_version.restype=ctypes.c_char_p
  self.version=l.mpfr_get_version().decode('ascii')
 def __enter__(self):return self
 def __exit__(self,*args):return None
 def _rat(self,val,mode):
  if val.denominator<=0 or max(abs(val.numerator).bit_length(),val.denominator.bit_length())>=250:
   raise Refusal('N16 MPFR rational input exceeds exact integer admission')
  l=self.lib;vals=[self.T() for _ in range(3)]
  for v in vals:l.mpfr_init2(ctypes.byref(v),SCALE_PREC)
  try:
   for i,x in enumerate((val.numerator,val.denominator)):
    if l.mpfr_set_str(ctypes.byref(vals[i]),str(x).encode(),10,mode):raise Refusal('MPFR integer import failed')
   l.mpfr_div(ctypes.byref(vals[2]),ctypes.byref(vals[0]),ctypes.byref(vals[1]),mode)
   return vals[2],vals[:2]  # Caller owns all handles.
  except Exception:
   for v in vals:l.mpfr_clear(ctypes.byref(v))
   raise
 def _read(self,v):
  l=self.lib;e=ctypes.c_long(0)
  p=l.mpfr_get_str(None,ctypes.byref(e),2,0,ctypes.byref(v),0)
  if not p:raise Refusal('MPFR dyadic extraction failed')
  try:s=ctypes.string_at(p).decode('ascii')
  finally:l.mpfr_free_str(p)
  neg=s.startswith('-');s=s.lstrip('-')
  if not s or len(s)<2 or any(x not in '01' for x in s):raise Refusal('MPFR not finite binary')
  z=F(int(s,2))*F(2)**(e.value-len(s))
  return -z if neg else z
 def power(self,x,a):
  if not all(isinstance(t,F) for t in (x,a)) or not(0<x<=1 and 1<a<20):
   raise Refusal('MPFR power domain')
  l=self.lib;allv=[]
  try:
   xl,t=self._rat(x,3);allv.extend(t+[xl])  # rounding downward
   xu,t=self._rat(x,2);allv.extend(t+[xu])
   al,t=self._rat(a,3);allv.extend(t+[al])
   au,t=self._rat(a,2);allv.extend(t+[au])
   v=[self.T(),self.T()]
   for item in v:l.mpfr_init2(ctypes.byref(item),SCALE_PREC)
   allv+=v
   l.mpfr_pow(ctypes.byref(v[0]),ctypes.byref(xl),ctypes.byref(au),3)
   l.mpfr_pow(ctypes.byref(v[1]),ctypes.byref(xu),ctypes.byref(al),2)
   lower,upper=self._read(v[0]),self._read(v[1])
   if not 0<lower<=upper<=1:raise Refusal('MPFR power interval invalid')
   return lower,upper
  finally:
   for item in allv:l.mpfr_clear(ctypes.byref(item))

def incomplete(mp,a,b,x):
 """Exact-rational finite Beta series and rigorous tail + MPFR-directed x**a.

 J_x = x**a * sum_{k>=0} (-1)^k binom(b-1,k)*x**k/(a+k).
 For K>=b>1, |c_{k+1}|/|c_k|<=1 for k>=K. Therefore the
 tail magnitude <= |c_K|*x**K/((a+K)*(1-x)).
 """
 if not 1<a<20 or not 1<b<20 or not 0<x<=F(1,2):raise Refusal('incomplete-beta series unsupported domain')
 c=F(1);xpow=F(1);s=F(0)
 for k in range(TERMS):
  s+=c*xpow/(a+k)
  c*=F(k+1)-b;c/=k+1;xpow*=x
 if TERMS<b:raise Refusal('beta tail condition violated')
 rem=abs(c)*xpow/((a+TERMS)*(1-x))
 if s<=rem:raise Refusal('beta incomplete integral not positive')
 lo,hi=mp.power(x,a)
 return lo*(s-rem),hi*(s+rem)

def beta_cdf(mp,a,b,x):
 if not 1<a<20 or not 1<b<20 or not 0<x<1:raise Refusal('Beta CDF domain')
 d1=incomplete(mp,a,b,F(1,2));d2=incomplete(mp,b,a,F(1,2))
 d0,dU=d1[0]+d2[0],d1[1]+d2[1]
 if d0<=0:raise Refusal('Beta evidence denominator floor absent')
 if x<=F(1,2):
  lo,hi=incomplete(mp,a,b,x)
  v=(max(F(0),lo/dU),min(F(1),hi/d0))
 else:
  lo,hi=incomplete(mp,b,a,1-x)
  v=(max(F(0),1-hi/d0),min(F(1),1-lo/dU))
 if not 0<=v[0]<=v[1]<=1:raise Refusal('Beta CDF rational interval failed')
 return v

def sqrt_bracket(q,scale=10**83):
 from math import isqrt
 k=isqrt(q.numerator*scale*scale//q.denominator)
 low,high=F(k,scale),F(k+1,scale)
 if not low*low<=q<high*high:raise Refusal('sqrt interval invalid')
 return low,high

def gauss_u_brackets():
 # Ideal exact u=(1 +/- 1/sqrt(3))/2. Cover also the ACTUAL binary64
 # node from numpy.legendre.leggauss(2), a distinct source-issued input.
 sl,su=sqrt_bracket(F(3));inv=(1/su,1/sl)
 exact=(((1-inv[1])/2,(1-inv[0])/2),((1+inv[0])/2,(1+inv[1])/2))
 issued,w=unit_gauss(2)
 if len(issued)!=2 or tuple(w)!=(.5,.5) or not (0<issued[0]<issued[1]<1):raise Refusal('q2 Gauss nodes changed')
 vals=[]
 for j in range(2):
  src=F.from_float(issued[j]);lo=min(exact[j][0],src);hi=max(exact[j][1],src)
  vals.append((lo,hi))
 return tuple(vals),tuple(issued),exact

def get_model(root):
 check_sources(root)
 protocol=Path(root)/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 _,a,p,ea=admitted_case(protocol,'C06_B1_unavailable_unscheduled')
 _,b,p2,eb=admitted_case(protocol,'C08_B1_shift_minus025')
 if a.to_dict()!=b.to_dict() or digest(p.to_dict())!=PROFILE or digest(p2.to_dict())!=PROFILE:
  raise Refusal('N16 frozen source model/profile conflict')
 if a.group.beta_initial!=((2.,2.),(2.5,2.)) or a.group.persistence!=(9.,8.):raise Refusal('N16 Beta source law drift')
 return a

def produce(root):
 root=Path(root);m=get_model(root)
 birth=beta_quantiles(m,None,0,2)
 if len(birth)!=4 or any(z!=.25 for _,z in birth):raise Refusal('original q2 birth combinations wrong')
 u,issued,ideal=gauss_u_brackets()
 rows=[];smallest=None;largest_src_round=F(0)
 with MPFR() as mp:
  for axis,(af,bf) in enumerate(m.group.beta_initial):
   shape=(F.from_float(af),F.from_float(bf))
   for j,src in enumerate(sorted({w[axis] for w,p in birth})):
    z=F.from_float(src);xl,xh=z-PARENT_RADIUS,z+PARENT_RADIUS
    if not 0<xl<z<xh<1:raise Refusal('initial float node invalid')
    fl=upper_display(beta_cdf(mp,*shape,xl)[1]);fh=lower_display(beta_cdf(mp,*shape,xh)[0])
    if not fl<u[j][0]<=u[j][1]<fh:raise Refusal('initial source/ideal uniform inverse not enclosed')
    margin=min(u[j][0]-fl,fh-u[j][1]);smallest=margin if smallest is None else min(smallest,margin)
    rows.append(dict(kind='birth',parent_index=None,axis=axis,node=j,
      source_parent_w_hex=None,source_beta_shape_hex=[af.hex(),bf.hex()],
      source_quantile_hex=src.hex(),source_uniform_hex=issued[j].hex(),
      u_lower=str(u[j][0]),u_upper=str(u[j][1]),true_x_lower=str(xl),true_x_upper=str(xh),
      CDF_at_lower_upper=str(fl),CDF_at_upper_lower=str(fh),strict_margin=str(margin),
      shape_absolute_source_float_error='0'))
  for parent_index,(w,pr) in enumerate(birth):
   old=((0,1,((0,0,w),),((0,),)),((0,0),))
   children=beta_quantiles(m,old,0,2)
   if len(children)!=4 or any(weight!=.25 for _,weight in children):raise Refusal('invalid conditional survivor q2 support')
   issued_shapes=m.group.influence_shapes(old[0],0)
   for axis,(af,bf) in enumerate(m.group.beta_initial):
    af0=F.from_float(af);bf0=F.from_float(bf);k=F.from_float(m.group.persistence[axis]);oldw=F.from_float(w[axis]);pl=oldw-PARENT_RADIUS;pu=oldw+PARENT_RADIUS
    if not 0<pl<pu<1 or k<0:raise Refusal('N16 parent out of support')
    a_lo,a_hi=af0+k*pl,af0+k*pu
    b_lo,b_hi=bf0+k*(1-pu),bf0+k*(1-pl)
    ai,bi=issued_shapes[axis];ai,bi=F.from_float(ai),F.from_float(bi)
    if not(a_lo<=ai<=a_hi and b_lo<=bi<=b_hi):raise Refusal('native rounded shape outside rigorous propagated range')
    ideal_given_issued=(af0+k*oldw,bf0+k*(1-oldw))
    round_error=max(abs(ai-ideal_given_issued[0]),abs(bi-ideal_given_issued[1]))
    largest_src_round=max(largest_src_round,round_error)
    for j,src in enumerate(sorted({wchild[axis] for wchild,weight in children})):
     z=F.from_float(src);xl,xh=z-CHILD_RADIUS,z+CHILD_RADIUS
     if not 0<xl<z<xh<1:raise Refusal('N16 survivor float node invalid')
     # Beta CDF decreases in alpha and increases in beta.
     fl=upper_display(beta_cdf(mp,a_lo,b_hi,xl)[1])
     fh=lower_display(beta_cdf(mp,a_hi,b_lo,xh)[0])
     if not fl<u[j][0]<=u[j][1]<fh:raise Refusal('survivor source/ideal inversion outside propagated shape enclosure')
     margin=min(u[j][0]-fl,fh-u[j][1]);smallest=min(smallest,margin)
     rows.append(dict(kind='survivor',parent_index=parent_index,axis=axis,node=j,
       source_parent_w_hex=[z.hex() for z in w],source_beta_shape_hex=[float(ai).hex(),float(bi).hex()],
       source_quantile_hex=src.hex(),source_uniform_hex=issued[j].hex(),
       u_lower=str(u[j][0]),u_upper=str(u[j][1]),true_x_lower=str(xl),true_x_upper=str(xh),
       CDF_at_lower_upper=str(fl),CDF_at_upper_lower=str(fh),strict_margin=str(margin),
       shape_absolute_source_float_error=str(round_error),
       exact_shape_interval=[[str(a_lo),str(a_hi)],[str(b_lo),str(b_hi)]]))
 if len(rows)!=20 or sum(r['kind']=='survivor' for r in rows)!=16:raise Refusal('N16 scalar node support incomplete')
 doc={'schema':SCHEMA,'claim':'SOFT_ONLY','status':'PASS_SCOPED_ONLY',
   'model_sha256':MODEL,'profile_sha256':PROFILE,'protocol_sha256':PROTOCOL_SHA,
   'case_observation_sha256':CASE_SHAS,
   'source_lock_sha256':{k:hashlib.sha256((root/k).read_bytes()).hexdigest() for k in sorted(SOURCE_SHA)},
   'MPFR_version':mp.version,'MPFR_precision_bits':SCALE_PREC,
   'independent_source_birth_axis_nodes':4,'parent_q2_pair_combinations':4,
   'parent_conditioned_survivor_axis_nodes':16,'total_unique_scalar_beta_inverse_checks':20,
   'parent_error_upper_exact':str(PARENT_RADIUS),'survivor_error_upper_exact':str(CHILD_RADIUS),
   'max_source_shape_binary64_rounding_abs':str(largest_src_round),
   'minimum_strict_source_and_ideal_u_CDF_margin':str(smallest),
   'gauss_native_u_hex':[z.hex() for z in issued],
   'gauss_ideal_u_enclosures':[[str(z) for z in r] for r in ideal],
   'all_real_source_or_ideal_inverses_within_1e14_of_issued_float':True,
   'source_scipy_betaincinv_accuracy_on_this_frozen_grid_certified':True,
   'source_initial_parent_to_survivor_shape_uncertainty_propagated':True,
   'scipy_arbitrary_shape_domain_accuracy_certified':False,
   'general_floating_gaussian_gibbs_janossy_error_certified':False,
   'continuous_beta_quadrature_bias_certified':False,
   'native_entire_indexed_posterior_numeric_error_certified':False,
   'real_world_or_operational_qualification':False,'rows':rows}
 return doc
