"""Independent all-rational N17 Beta density and Poisson verification.

Does NOT import producer, use MPFR, call scipy gamma functions or reuse
math.lgamma/log1p. Beta normalizer uses positive incomplete-beta integrals
and integer directed powers. Log uses a rational atanh series with a
positive geometric remainder. Poisson uses an independent rational exp series.
"""
from __future__ import annotations
import hashlib,json,math,platform,sys
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.common import Refusal,digest
from ffbbp.b017_build3_source_bounds import admitted_case,MODEL,PROFILE,CASE_SHAS,PROTOCOL_SHA
from ffbbp.b017_build3b_survivor_quantile import _power_bounds,_integral_bounds
from ffbbp.e7_e3g_population_quadrature import beta_quantiles
from ffbbp.interacting_group import _poisson
from ffbbp.continuous_influence import _beta_logpdf
from tools.verify_b017_n16_independent import review as review_n16

SCHEMA='FFBBP_B017_N17_NATIVE_BETA_LOGPDF_POISSON_SCOPED_V1'
CERT_N16_SHA='cf8b45948dc0211493506bc15a9a6466f858c13ad31f5ae6f7b2176b1f74c305'
BETA_BOUND=Q(1,10**13)
POISSON_BOUND=Q(1,10**14)
CALC_SCALE=10**42
LN_TERMS=95
EXPECTED_SOURCE={
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/interacting_group.py':'7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a',
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':PROTOCOL_SHA,
 'ffbbp/b017_native_beta_n16.py':'13d79fa644915431d8c669be50a4343b04232d5ff36ff7aef20762dec33b2900',
 'tools/verify_b017_n16_independent.py':'3ef35f8a489fe7c56a0e9822c51b9c407bd2bd7db9c1968fa839c5c15d290787',
 'ffbbp/b017_native_exp15.py':'7931b62d8bc24da433c351e10b55d257456de545f232722e30b35bf8bde88500',
}

def canonical(d):return (json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()

def load(p):
 raw=Path(p).read_bytes()
 def pairs(p):
  d={}
  for a,b in p:
   if a in d:raise Refusal('N17 duplicate JSON field')
   d[a]=b
  return d
 try:d=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Refusal('nonfinite JSON')))
 except (ValueError,UnicodeError) as e:raise Refusal('N17 malformed JSON') from e
 if canonical(d)!=raw:raise Refusal('N17 noncanonical JSON')
 return d

def low(q):return Q((q*CALC_SCALE).numerator//(q*CALC_SCALE).denominator,CALC_SCALE)
def high(q):return -low(-q)

def _ln_1_to_2(q):
 if not 1<=q<=2:raise Refusal('range reduction failure')
 t=(q-1)/(q+1)
 if t==0:return Q(0),Q(0)
 z=t*t;term=t;s=Q(0)
 for j in range(LN_TERMS):
  s+=term/(2*j+1)
  term*=z
 rem=2*term/((2*LN_TERMS+1)*(1-z))
 return 2*s,2*s+rem

LN2=_ln_1_to_2(Q(2))

def log_interval(q):
 """100% rational rigor, with finite explicit atanh remainder."""
 if type(q) is not Q or q<=0:raise Refusal('log rational domain')
 k=q.numerator.bit_length()-q.denominator.bit_length()
 y=q/(Q(2)**k)
 if y<1:k-=1;y*=2
 if y>2:k+=1;y/=2
 a,b=_ln_1_to_2(y)
 if k>=0:return a+k*LN2[0],b+k*LN2[1]
 return a+k*LN2[1],b+k*LN2[0]

def beta_logpdf_bounds(x,a,b):
 """pdf = x**(a-1)*(1-x)**(b-1) / B(a,b), independent of lgamma."""
 if not(0<x<1 and 1<a<20 and 1<b<20):raise Refusal('rational Beta PDF domain')
 n1=_power_bounds(x,a-1);n2=_power_bounds(1-x,b-1)
 d1=_integral_bounds(a,b,Q(1,2));d2=_integral_bounds(b,a,Q(1,2))
 denlo=d1[0]+d2[0];denhi=d1[1]+d2[1]
 if denlo<=0:raise Refusal('Beta normalizer not positive')
 p_lo=n1[0]*n2[0]/denhi;p_hi=n1[1]*n2[1]/denlo
 pl,ph=low(p_lo),high(p_hi)
 if not 0<pl<=p_lo<=p_hi<=ph:raise Refusal('invalid independent pdf interval')
 lo,hi=log_interval(pl)[0],log_interval(ph)[1]
 if not lo<=hi:raise Refusal('invalid independent log PDF interval')
 return lo,hi

def poisson_bounds(rate,k):
 """Poisson pmf by Taylor expansion of exp(rate), exact rationals."""
 if not(0<rate<=4 and type(k) is int and 0<=k<=2):raise Refusal('Poisson support')
 t=Q(1);s=Q(1)
 for n in range(1,110):
  t=t*rate/n;s+=t
 rem=(t*rate/110)/(1-rate/111)
 if rem<=0 or rem>Q(1,10**80):raise Refusal('Poisson Taylor remainder not small')
 p=rate**k/math.factorial(k)
 return p/(s+rem),p/s

def run(root,cert):
 root=Path(root);d=load(cert)
 if d.get('schema')!=SCHEMA or d.get('claim')!='SOFT_ONLY' or d.get('status')!='PASS_SCOPED_ONLY':raise Refusal('wrong N17 claim')
 for key in ('N16_parent_quantile_and_shape_errors_not_composed','full_native_fsum_gibbs_gaussian_janossy_error_certified','native_entire_indexed_posterior_numeric_error_certified','continuous_beta_quadrature_error_certified','real_world_or_operational_qualification'):
  if key=='N16_parent_quantile_and_shape_errors_not_composed':
   if d.get(key) is not True:raise Refusal('uncomposed N16 status misrepresented')
  elif d.get(key) is not False:raise Refusal('scope promotion '+key)
 if d.get('poisson_birth_count_primitive_executed_in_finite_q2_transition_row') is not True or d.get('beta_logpdf_on_continuous_density_probe_not_executed_in_finite_q2_transition_row') is not True:
  raise Refusal('source dataflow provenance misrepresented')
 if d.get('MPFR_precision_bits')!=256 or d.get('MPFR_version')!='4.2.2':raise Refusal('MPFR pinned environment mismatch')
 if d.get('binary64_runtime')!={'python':sys.version.split()[0],'libc':platform.libc_ver()[0]+' '+platform.libc_ver()[1]}:
  raise Refusal('runtime/ABI identity mismatch')
 if d.get('N16_parent_certificate_sha256')!=CERT_N16_SHA or d.get('model_sha256')!=MODEL or d.get('profile_sha256')!=PROFILE or d.get('protocol_sha256')!=PROTOCOL_SHA or d.get('case_observation_sha256')!=CASE_SHAS:raise Refusal('parent or case identity mismatch')
 for name,sha in EXPECTED_SOURCE.items():
  if not (root/name).is_file() or hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:raise Refusal('source changes '+name)
 expected_sha={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in EXPECTED_SOURCE}
 if d.get('source_lock_sha256')!=expected_sha:raise Refusal('unlocked source digest or new source')
 n16=root/'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json'
 if hashlib.sha256(n16.read_bytes()).hexdigest()!=CERT_N16_SHA:raise Refusal('N16 certificate changed')
 if review_n16(root,n16)['result']!='PASS_SCOPED_ONLY':raise Refusal('N16 CDF not verified')
 n16d=load(n16)
 _,m,p,ep=admitted_case(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json','C06_B1_unavailable_unscheduled')
 _,m2,p2,ep2=admitted_case(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json','C08_B1_shift_minus025')
 if m.to_dict()!=m2.to_dict() or digest(p.to_dict())!=PROFILE or digest(p2.to_dict())!=PROFILE:raise Refusal('case law mismatch')
 if m.group.base.birth_rate.hex()!=d.get('birth_rate_source_hex') or m.group.beta_initial!=((2.,2.),(2.5,2.)) or m.group.persistence!=(9.,8.):raise Refusal('birth law changed')
 if d.get('source_beta_logpdf_error_abs_strict_upper')!=str(BETA_BOUND) or d.get('source_poisson_error_abs_strict_upper')!=str(POISSON_BOUND):raise Refusal('error envelope was altered')
 if d.get('beta_logpdf_scalar_probe_count')!=20 or d.get('poisson_count_support')!=[0,1,2]:raise Refusal('missing finite support')
 rows=d.get('rows_beta');poi=d.get('rows_poisson')
 if not isinstance(rows,list) or len(rows)!=20 or not isinstance(poi,list) or len(poi)!=3:raise Refusal('incomplete N17 rows')
 maxb=Q(0)
 for a_row,b_row in zip(n16d['rows'],rows):
  signature=(a_row['kind'],a_row['parent_index'],a_row['axis'],a_row['node'])
  if (b_row.get('kind'),b_row.get('parent_index'),b_row.get('axis'),b_row.get('node'))!=signature:raise Refusal('row kind/node mismatch')
  if b_row.get('x_hex')!=a_row['source_quantile_hex'] or b_row.get('shape_hex')!=a_row['source_beta_shape_hex']:raise Refusal('native x/shape substitution')
  x=Q.from_float(float.fromhex(b_row['x_hex']));a,b=map(lambda v:Q.from_float(float.fromhex(v)),b_row['shape_hex'])
  native=_beta_logpdf(float(x),float(a),float(b))
  if not math.isfinite(native) or b_row.get('source_logpdf_hex')!=native.hex():raise Refusal('source Beta logpdf changed')
  l,u=beta_logpdf_bounds(x,a,b)
  v=Q.from_float(native)
  if not l<=u or max(abs(v-l),abs(v-u))>=BETA_BOUND:raise Refusal('pure-rational Beta certificate unsuccessful')
  mp_lo,mp_hi=Q(b_row['reference_logpdf_lower']),Q(b_row['reference_logpdf_upper'])
  if not l<=mp_lo<=mp_hi<=u:raise Refusal('MPFR logpdf interval contradicts independent proof')
  err=Q(b_row['absolute_error_upper_exact'])
  if err<max(abs(v-mp_lo),abs(v-mp_hi)) or err>=BETA_BOUND:raise Refusal('overstated native Beta error bound')
  maxb=max(maxb,err)
 if d.get('maximum_mpfr_beta_absolute_error_upper')!=str(maxb):raise Refusal('incorrect Beta worst-case summary')
 maxp=Q(0)
 rate=m.group.base.birth_rate;R=Q.from_float(rate)
 for k,row in enumerate(poi):
  if row.get('count')!=k or row.get('rate_hex')!=rate.hex():raise Refusal('native Poisson index/rate mismatch')
  val=_poisson(k,rate)
  if not math.isfinite(val) or row.get('source_probability_hex')!=val.hex():raise Refusal('source Poisson calculation changed')
  lo,hi=poisson_bounds(R,k)
  mp_lo,mp_hi=Q(row['real_probability_lower']),Q(row['real_probability_upper'])
  if not (mp_lo<=mp_hi and max(lo,mp_lo)<=min(hi,mp_hi)):
   raise Refusal('MPFR Poisson interval has empty intersection with independent exact-positive series')
  err=Q(row['absolute_error_upper_exact'])
  v=Q.from_float(val)
  if err<max(abs(v-mp_lo),abs(v-mp_hi)) or err>=POISSON_BOUND:raise Refusal('native Poisson error bound forged')
  if max(abs(v-lo),abs(v-hi))>=POISSON_BOUND:raise Refusal('independent Poisson bound failure')
  maxp=max(maxp,err)
 if d.get('maximum_mpfr_poisson_absolute_error_upper')!=str(maxp):raise Refusal('Poisson worst-case summary wrong')
 return {'schema':'FFBBP_B017_N17_INDEPENDENT_RATIONAL_REVIEW_V1',
   'status':'PASS_SCOPED_ONLY','source_poisson_count_checks':3,'source_beta_logpdf_point_checks':20,
   'source_beta_density_executed_in_q2_filter':False,'native_entire_indexed_posterior_numeric_error_certified':False,
   'certificate_sha256':hashlib.sha256(Path(cert).read_bytes()).hexdigest(),'claim':'SOFT_ONLY'}

if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('python -m tools.verify_b017_n17_independent SOURCE_ROOT CERTIFICATE')
 print(json.dumps(run(sys.argv[1],sys.argv[2]),sort_keys=True,separators=(',',':')))
