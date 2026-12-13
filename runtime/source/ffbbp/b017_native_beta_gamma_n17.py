"""N17: a posteriori rigorous bounds for two DISTINCT source real-function paths.

1. continuous_influence._beta_logpdf at 20 already source-issued scalar q2
   points; NOT executed in finite q2 transition_row.
2. interacting_group._poisson(k, birth_rate), k=0,1,2, which IS
   executed in the original finite-q2 B016 population transition.

The original binary64 input floats are treated as exact dyadic rationals.
Directed MPFR 256-bit log/log1p/lngamma/exp encloses the real formulas;
this does not assert the libm rounding behavior on other inputs/builds.
"""
from __future__ import annotations
import ctypes, hashlib, json, math, platform, sys
from pathlib import Path
from fractions import Fraction as Q
from .common import Refusal, digest
from .continuous_influence import _beta_logpdf
from .interacting_group import _poisson
from .b017_native_beta_n16 import get_model
from .b017_build3_source_bounds import MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS

SCHEMA='FFBBP_B017_N17_NATIVE_BETA_LOGPDF_POISSON_SCOPED_V1'
PREC=256
MAX_BETA=Q(1,10**13)
MAX_POISSON=Q(1,10**14)
N16_SHA='cf8b45948dc0211493506bc15a9a6466f858c13ad31f5ae6f7b2176b1f74c305'
SOURCE_LOCK={
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/interacting_group.py':'7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a',
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/b017_native_beta_n16.py':'13d79fa644915431d8c669be50a4343b04232d5ff36ff7aef20762dec33b2900',
 'tools/verify_b017_n16_independent.py':'3ef35f8a489fe7c56a0e9822c51b9c407bd2bd7db9c1968fa839c5c15d290787',
 'ffbbp/b017_native_exp15.py':'7931b62d8bc24da433c351e10b55d257456de545f232722e30b35bf8bde88500',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':PROTOCOL_SHA,
}

def canonical(doc):
 return (json.dumps(doc,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()

def read_strict(path):
 raw=Path(path).read_bytes()
 def pair(p):
  d={}
  for k,v in p:
   if k in d:raise Refusal('duplicate JSON field')
   d[k]=v
  return d
 try:d=json.loads(raw,object_pairs_hook=pair,parse_constant=lambda k:(_ for _ in ()).throw(Refusal('nonfinite JSON')))
 except (ValueError,UnicodeError,json.JSONDecodeError) as e:raise Refusal('bad JSON') from e
 if canonical(d)!=raw:raise Refusal('noncanonical evidence')
 return d

def freeze(root):
 root=Path(root)
 for name,sha in SOURCE_LOCK.items():
  p=root/name
  if not p.is_file() or (sha is not None and hashlib.sha256(p.read_bytes()).hexdigest()!=sha):
   raise Refusal('N17 frozen source drift '+name)
 n16=root/'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json'
 if hashlib.sha256(n16.read_bytes()).hexdigest()!=N16_SHA:raise Refusal('N16 parent certificate changed')
 # Independent N16 check is run before using its 20 shape/node declarations.
 from tools.verify_b017_n16_independent import review
 if review(root,n16)['result']!='PASS_SCOPED_ONLY':raise Refusal('N16 independent source-CDF proof invalid')
 m=get_model(root)
 if m.group.base.birth_rate!=.95 or m.group.beta_initial!=((2.,2.),(2.5,2.)) or m.group.persistence!=(9.,8.):
  raise Refusal('N17 original source birth/Beta parameters changed')
 return m,read_strict(n16)

class MPFR:
 """Single-input directed functions returning exact dyadic rational endpoints."""
 class T(ctypes.Structure):
  _fields_=[('prec',ctypes.c_long),('sign',ctypes.c_int),('exp',ctypes.c_long),('limb',ctypes.POINTER(ctypes.c_ulong))]
 def __init__(self):
  l=self.lib=ctypes.CDLL('libmpfr.so.6');p=ctypes.POINTER(self.T)
  specs={'mpfr_init2':([p,ctypes.c_long],None), 'mpfr_clear':([p],None),
    'mpfr_set_str':([p,ctypes.c_char_p,ctypes.c_int,ctypes.c_int],ctypes.c_int),
    'mpfr_div':([p,p,p,ctypes.c_int],ctypes.c_int),
    'mpfr_log':([p,p,ctypes.c_int],ctypes.c_int),
    'mpfr_log1p':([p,p,ctypes.c_int],ctypes.c_int),
    'mpfr_lngamma':([p,p,ctypes.c_int],ctypes.c_int),
    'mpfr_exp':([p,p,ctypes.c_int],ctypes.c_int),
    'mpfr_get_str':([ctypes.c_void_p,ctypes.POINTER(ctypes.c_long),ctypes.c_int,ctypes.c_size_t,p,ctypes.c_int],ctypes.c_void_p),
    'mpfr_free_str':([ctypes.c_void_p],None)}
  for n,(args,ret) in specs.items():
   f=getattr(l,n);f.argtypes=args
   if ret is not None:f.restype=ret
  l.mpfr_get_version.restype=ctypes.c_char_p
  self.version=l.mpfr_get_version().decode()
 def __enter__(self):return self
 def __exit__(self,*exc):return None
 def _read(self,p):
  ep=ctypes.c_long();l=self.lib
  addr=l.mpfr_get_str(None,ctypes.byref(ep),2,0,ctypes.byref(p),0)
  if not addr:raise Refusal('nonfinite MPFR output')
  try:s=ctypes.string_at(addr).decode('ascii')
  finally:l.mpfr_free_str(addr)
  neg=s.startswith('-');bits=s.lstrip('-')
  if not bits or any(c not in '01' for c in bits):raise Refusal('MPFR nonfinite result')
  q=Q(int(bits,2))*Q(2)**(ep.value-len(bits))
  return -q if neg else q
 def one(self,fn:str,x:Q,rnd:int)->Q:
  if fn not in ('mpfr_log','mpfr_log1p','mpfr_lngamma','mpfr_exp') or rnd not in (2,3) or not isinstance(x,Q):
   raise Refusal('MPFR operation not allowed')
  if max(abs(x.numerator).bit_length(),x.denominator.bit_length())>2800:raise Refusal('MPFR excessive operand')
  v=[self.T() for _ in range(4)];l=self.lib
  for item in v:l.mpfr_init2(ctypes.byref(item),PREC)
  try:
   for target,n in zip(v[:2],(x.numerator,x.denominator)):
    if l.mpfr_set_str(ctypes.byref(target),str(n).encode(),10,rnd):raise Refusal('MPFR integer input failed')
   l.mpfr_div(ctypes.byref(v[2]),ctypes.byref(v[0]),ctypes.byref(v[1]),rnd)
   operand=self._read(v[2])
   # For exact source binary64 inputs, ensure no 256-bit conversion error.
   # For derived interval endpoints, directed conversion is legitimate.
   if (rnd==3 and operand>x) or (rnd==2 and operand<x):raise Refusal('MPFR rational conversion wrong-direction')
   getattr(l,fn)(ctypes.byref(v[3]),ctypes.byref(v[2]),rnd)
   return self._read(v[3])
  finally:
   for item in v:l.mpfr_clear(ctypes.byref(item))
 def bounds(self,fn,x):
  a=self.one(fn,x,3);b=self.one(fn,x,2)
  if a>b:raise Refusal('MPFR outward function failed')
  return a,b

def audit_beta(mp,x,a,b):
 X,A,B=map(Q.from_float,(x,a,b))
 if not(0<X<1 and 1<A<20 and 1<B<20):raise Refusal('N17 Beta density finite input outside certified support')
 lnx=mp.bounds('mpfr_log',X)
 ln1mx=mp.bounds('mpfr_log1p',-X)
 g_a=mp.bounds('mpfr_lngamma',A)
 g_b=mp.bounds('mpfr_lngamma',B)
 g_sum=mp.bounds('mpfr_lngamma',A+B)
 lo=(A-1)*lnx[0]+(B-1)*ln1mx[0]-g_a[1]-g_b[1]+g_sum[0]
 hi=(A-1)*lnx[1]+(B-1)*ln1mx[1]-g_a[0]-g_b[0]+g_sum[1]
 if lo>hi:raise Refusal('N17 beta interval reversed')
 return lo,hi

def audit_poisson(mp,rate,k):
 R=Q.from_float(rate)
 if not 0<R<=4 or k not in (0,1,2):raise Refusal('N17 Poisson rate/count out of scope')
 log=mp.bounds('mpfr_log',R)
 lg=mp.bounds('mpfr_lngamma',Q(k+1))
 lo=-R+k*log[0]-lg[1];hi=-R+k*log[1]-lg[0]
 xlo=mp.one('mpfr_exp',lo,3);xhi=mp.one('mpfr_exp',hi,2)
 if not 0<xlo<=xhi<=1:raise Refusal('N17 Poisson envelope malformed')
 return xlo,xhi

def maximum_distance(native,lo,hi):
 v=Q.from_float(native)
 return max(abs(v-lo),abs(v-hi))

def produce(root):
 root=Path(root);m,n16=freeze(root)
 rows=[];big=Q(0);bigpoi=Q(0)
 with MPFR() as mp:
  for prior in n16['rows']:
   x=float.fromhex(prior['source_quantile_hex'])
   a,b=map(float.fromhex,prior['source_beta_shape_hex'])
   src=_beta_logpdf(x,a,b)
   if not math.isfinite(src):raise Refusal('N17 source Beta logpdf nonfinite')
   lo,hi=audit_beta(mp,x,a,b);err=maximum_distance(src,lo,hi)
   if err>=MAX_BETA:raise Refusal('N17 native Beta log-density cannot meet 1e-13 scoped bound')
   big=max(big,err)
   rows.append({'kind':prior['kind'],'parent_index':prior['parent_index'],'axis':prior['axis'],'node':prior['node'],
     'x_hex':x.hex(),'shape_hex':[a.hex(),b.hex()],'source_logpdf_hex':src.hex(),
     'reference_logpdf_lower':str(lo),'reference_logpdf_upper':str(hi),
     'absolute_error_upper_exact':str(err)})
  rate=m.group.base.birth_rate
  poi=[]
  for k in range(3):
   src=_poisson(k,rate);lo,hi=audit_poisson(mp,rate,k);err=maximum_distance(src,lo,hi)
   if err>=MAX_POISSON:raise Refusal('N17 native Poisson path exceeds scoped 1e-14 bound')
   bigpoi=max(bigpoi,err)
   poi.append({'count':k,'rate_hex':rate.hex(),'source_probability_hex':src.hex(),
     'real_probability_lower':str(lo),'real_probability_upper':str(hi),
     'absolute_error_upper_exact':str(err)})
  version=mp.version
 return {'schema':SCHEMA,'claim':'SOFT_ONLY','status':'PASS_SCOPED_ONLY',
  'model_sha256':MODEL,'profile_sha256':PROFILE,'protocol_sha256':PROTOCOL_SHA,'case_observation_sha256':CASE_SHAS,
  'source_lock_sha256':{n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in SOURCE_LOCK},
  'N16_parent_certificate_sha256':N16_SHA,'MPFR_version':version,'MPFR_precision_bits':PREC,
  'binary64_runtime':{'python':sys.version.split()[0],'libc':platform.libc_ver()[0]+' '+platform.libc_ver()[1]},
  'birth_rate_source_hex':m.group.base.birth_rate.hex(),
  'beta_logpdf_scalar_probe_count':len(rows),'poisson_count_support':[0,1,2],
  'source_beta_logpdf_error_abs_strict_upper':str(MAX_BETA),
  'source_poisson_error_abs_strict_upper':str(MAX_POISSON),
  'maximum_mpfr_beta_absolute_error_upper':str(big),
  'maximum_mpfr_poisson_absolute_error_upper':str(bigpoi),
  'beta_logpdf_on_continuous_density_probe_not_executed_in_finite_q2_transition_row':True,
  'poisson_birth_count_primitive_executed_in_finite_q2_transition_row':True,
  'source_model_normalization_inherited_not_newly_proved':True,
  'N16_parent_quantile_and_shape_errors_not_composed':True,
  'full_native_fsum_gibbs_gaussian_janossy_error_certified':False,
  'native_entire_indexed_posterior_numeric_error_certified':False,
  'continuous_beta_quadrature_error_certified':False,
  'real_world_or_operational_qualification':False,
  'rows_beta':rows,'rows_poisson':poi}
