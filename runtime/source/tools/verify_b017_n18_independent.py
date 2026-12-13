"""Independent exact-rational verifier for frozen original B017 N18 Gibbs rows.

Does NOT import N18 producer or MPFR, and constructs 22 structural
first-epoch parent worlds separately from the producer's source enumeration.
Uses a positive rational exponential Taylor sum with an explicit tail.
"""
from __future__ import annotations
import hashlib,json,math
from fractions import Fraction as R
from functools import lru_cache
from itertools import product
from pathlib import Path
from ffbbp.common import Refusal
from ffbbp.b017_native_beta_n16 import get_model
from ffbbp.b017_build3_source_bounds import MODEL,PROFILE,PROTOCOL_SHA,CASE_SHAS
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.continuous_influence import _base_stub

SCHEMA='FFBBP_B017_N18_Q2_GIBBS_POPULATION_ALL_REACHABLE_ROWS_V1'
N17_PARENT='7b3f83b9d647f1546ea14885d5f02d5e3ea0dfcdcbd5672d5fa4d8f8d9d15d73'
N17_CERT='ca5a3f2112486b97ef6cccb120470e809127b81508521f0cb0a68a65ba0cd1f4'
SOURCE_EXPECT={
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/interacting_group.py':'7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/b017_build3_source_bounds.py':'3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e',
 'ffbbp/b017_native_beta_n16.py':'13d79fa644915431d8c669be50a4343b04232d5ff36ff7aef20762dec33b2900',
 'ffbbp/b017_native_beta_gamma_n17.py':'218858e7d222b7cebd3e21d4183a9f3b2a8bce41a2edc52ca258a14ad59b45d4',
 'ffbbp/e7_e3g_d4_two_epoch_reference.py':'5452c34166ef6102c51886826ec8342758412e6dbca59c069b281d0902bd9b19',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':PROTOCOL_SHA,
 'evidence/b017_n17/N17_NATIVE_LOGPDF_POISSON_CERTIFICATE.json':N17_CERT,
}
LIMIT=R(1,10**12)

def canon(d):return (json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')

def read(path):
 raw=Path(path).read_bytes()
 def pairs(a):
  d={}
  for k,v in a:
   if k in d:raise Refusal('N18 duplicate JSON key')
   d[k]=v
  return d
 try:d=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda n:(_ for _ in ()).throw(Refusal('nonfinite JSON')))
 except (ValueError,UnicodeError) as e:raise Refusal('N18 invalid certificate JSON') from e
 if canon(d)!=raw:raise Refusal('N18 noncanonical certificate bytes')
 return d

@lru_cache(maxsize=4)
def exp_rational(t:R):
 """Certified exp(t), 0<=t<=1, by a rational 135-term positive sum.

 For n=134, omitted first term = t^135/135!; each following ratio
 <= t/136, so remainder <= first/(1-t/136).
 """
 if not isinstance(t,R) or not 0<=t<=1:raise Refusal('rational exponential outside audited [0,1]')
 partial=R(1);term=R(1)
 for j in range(1,135):term=term*t/j;partial+=term
 residual=term*t/135/(1-t/R(136))
 assert residual>=0
 return partial,partial+residual

def structural_parents():
 p=[]
 for f in (0,1):
  p.append((f,0,(),()))
  for s in (0,1):p.append((f,1,((0,s,0),),((0,),)))
  for s0,s1 in product((0,1),repeat=2):
   for groups in (((0,1),),((0,),(1,))):
    p.append((f,2,((0,s0,0),(1,s1,0)),groups))
 assert len(p)==22 and len(set(p))==22
 return tuple(sorted(p,key=repr))

def reconstruct_weights(base,old):
 live=() if old is None else old[2]
 groups=() if old is None else old[3]
 used=0 if old is None else old[1]
 birth=R.from_float(base.birth_rate);interaction=R.from_float(base.population_coupling)
 if birth!=R.from_float(.95) or interaction!=R.from_float(.45):raise Refusal('N18 unexpected frozen source rate/coupling')
 out=[]
 for mask in product((0,1),repeat=len(live)):
  surviving=tuple(item[0] for item,keep in zip(live,mask) if keep)
  bern=R(1)
  for v,keep in zip(live,mask):
   p=R.from_float(base.survival_by_site[v[1]])
   if not 0<p<1:raise Refusal('N18 unsupported survival boundary')
   bern*=p if keep else (1-p)
  cap=min(base.max_births_per_epoch,base.max_live-len(surviving),base.max_ever_born-used)
  within=sum(1 for g in groups if len(set(g).intersection(surviving))==2)
  for k in range(cap+1):
   size=len(surviving)+k
   exponent=interaction*(size*(size-1)//2+within)
   if exponent>1:raise Refusal('N18 unsupported coupling exponent')
   e_lo,e_hi=exp_rational(exponent)
   q=bern*birth**k/math.factorial(k)
   out.append((surviving,k,q*e_lo,q*e_hi))
 return out

def old_of_row(row):
 a=row['parent_structural_stub']
 if a is None:return None
 if not isinstance(a,list) or len(a)!=4:raise Refusal('N18 bad parent row structural schema')
 try:return (a[0],a[1],tuple(tuple(v) for v in a[2]),tuple(tuple(v) for v in a[3]))
 except (TypeError,ValueError) as e:raise Refusal('N18 bad parent row') from e

def review(root,certpath):
 root=Path(root);c=read(certpath)
 if (c.get('schema')!=SCHEMA or c.get('claim')!='SOFT_ONLY' or c.get('status')!='PASS_SCOPED_ONLY' or c.get('classification')!='PRIVATE'
    or c.get('model_sha256')!=MODEL or c.get('profile_sha256')!=PROFILE or c.get('protocol_sha256')!=PROTOCOL_SHA
    or c.get('case_observation_sha256')!=CASE_SHAS or c.get('parent_N17_zip_sha256')!=N17_PARENT
    or c.get('N17_parent_certificate_sha256')!=N17_CERT or c.get('frozen_source_sha256')!=SOURCE_EXPECT
    or c.get('MPFR_precision_bits')!=256 or c.get('uniform_source_raw_l1_error_strict_upper')!=str(LIMIT)):
  raise Refusal('N18 source/certificate identity or error threshold promoted')
 for name,sha in SOURCE_EXPECT.items():
  if not (root/name).is_file() or hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:
   raise Refusal('N18 source hash drift '+name)
 for name in ('full_native_transition_row_tv_certified','full_native_fsum_gaussian_janossy_certified',
  'native_entire_indexed_posterior_numeric_error_certified','continuous_beta_quadrature_error_certified','real_world_or_operational_qualification'):
  if c.get(name) is not False:raise Refusal('N18 forbidden full posterior/operational claim')
 if not c.get('N17_poisson_and_native_log_exp_fsum_source_effects_included_in_final_row_comparison') or not c.get('source_nonzero_normalization_defects_preserved') or not c.get('population_kernel_only_no_group_spatial_emission_or_native_posterior'):
  raise Refusal('N18 model path misstatement')
 m=get_model(root);base=m.group.base
 parents=structural_parents()
 original=transition_row(m,None,2)
 if len(original)!=1058:raise Refusal('N18 frozen 1058 first worlds changed')
 observed={_base_stub(m.group,w[0]) for w,p in original if p>0}
 if observed!=set(parents):raise Refusal('N18 structural parent enumeration incomplete')
 rows=c.get('rows',[])
 if not isinstance(rows,list) or len(rows)!=23 or c.get('first_epoch_q2_worlds')!=1058 or c.get('unique_source_parent_structural_stubs')!=22 or c.get('rows_including_initial_none')!=23:
  raise Refusal('N18 missing first-source-world coverage')
 branches=0;maxdiff=R(0);maxmass=R(0);lowestsupport=None
 for idx,old in enumerate((None,*parents)):
  row=rows[idx]
  if old_of_row(row)!=old or row.get('source_parent_repr')!=repr(old):raise Refusal('N18 changed parent structural identity')
  native=base.population_kernel(old)
  ref=reconstruct_weights(base,old)
  if len(native)!=len(ref) or row.get('branch_count')!=len(ref) or len(row.get('branches',[]))!=len(ref):raise Refusal('N18 dropped outcome')
  low=sum((r[2] for r in ref),R());high=sum((r[3] for r in ref),R())
  if not 0<low<=high:raise Refusal('N18 nonpositive joint row mass')
  if (R(row['exact_weight_denominator_lower'])>low or R(row['exact_weight_denominator_upper'])<high):raise Refusal('N18 unsupported Gibbs denominator')
  lo_best=low if lowestsupport is None else min(lowestsupport,low);lowestsupport=lo_best
  unnorm=R(0);rawsum=sum((R.from_float(p) for _,_,p in native),R())
  if R(row['source_raw_probability_sum_exact'])!=rawsum or R(row['source_raw_mass_defect_exact'])!=rawsum-1:
   raise Refusal('N18 hidden source-row mass defect')
  maxmass=max(maxmass,abs(rawsum-1))
  normalized=[R.from_float(p)/rawsum for _,_,p in native]
  tv=R(0)
  for i,((s,k,p),(sr,kr,a,b)) in enumerate(zip(native,ref)):
   note=row['branches'][i];branches+=1
   if (s,k)!=(sr,kr) or note.get('survivors')!=list(s) or note.get('births')!=k or note.get('source_probability_hex')!=p.hex():raise Refusal('N18 wrong source output branch')
   if not a>0 or not a<=b:raise Refusal('N18 invalid positive exact weight')
   reference_lo=a/high;reference_hi=b/low
   producer_lo=R(note['exact_real_probability_lower']);producer_hi=R(note['exact_real_probability_upper'])
   if producer_lo>reference_hi or reference_lo>producer_hi:raise Refusal('N18 producer mathematical interval disagrees with independent rational')
   pfrac=R.from_float(p)
   err=max(abs(pfrac-reference_lo),abs(pfrac-reference_hi))
   if R(note['absolute_source_error_upper'])<err:raise Refusal('N18 falsely narrow source row error')
   unnorm+=err
   tv+=max(abs(normalized[i]-reference_lo),abs(normalized[i]-reference_hi))/2
  if R(row['source_row_l1_to_ideal_upper_exact'])<unnorm or R(row['exact_renormalized_source_row_tv_to_ideal_upper'])<tv:
   raise Refusal('N18 underreported full row L1/renormalized TV')
  if unnorm>=LIMIT or tv>=LIMIT:raise Refusal('N18 population row error strict cap failed')
  maxdiff=max(maxdiff,unnorm)
 if branches!=89 or c.get('total_population_branches')!=89 or c.get('max_abs_raw_row_mass_defect_exact')!=str(maxmass) or R(c['max_source_raw_l1_error_upper_exact'])<maxdiff or R(c['min_positive_real_gibbs_denominator_lower'])>lowestsupport:
  raise Refusal('N18 missing source branch, incorrect maxima or false positive floor')
 return {'schema':'FFBBP_B017_N18_INDEPENDENT_RATIONAL_REVIEW_V1',
   'status':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','certificate_sha256':hashlib.sha256(Path(certpath).read_bytes()).hexdigest(),
   'first_q2_world_count':1058,'initial_plus_structural_parent_rows':23,'source_population_outcomes_checked':branches,
   'independent_rational_exponential_method':'positive_135_term_taylor_exp_with_geometric_tail',
   'independent_max_native_row_l1_error_upper_at_1e30_grid':str(R((maxdiff.numerator*10**30+maxdiff.denominator-1)//maxdiff.denominator,10**30)),
   'independent_max_source_mass_defect':str(maxmass),
   'full_posterior_numeric_error_certified':False}

if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('root');a.add_argument('certificate');a.add_argument('--out');x=a.parse_args()
 report=review(x.root,x.certificate)
 if x.out:Path(x.out).write_bytes(canon(report))
 print(json.dumps({'status':report['status'],'rows':report['initial_plus_structural_parent_rows'],'branches':report['source_population_outcomes_checked'],'scope':'POPULATION_ONLY'},sort_keys=True))
