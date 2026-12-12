"""N18. Frozen B017 finite-q2 native Gibbs population row numerical audit.

A-posteriori finite-support comparison, not a floating-point implementation theorem.
For each SOURCE-issued population_kernel row, compare its exact dyadic outputs
with the mathematically normalized Gibbs/Poisson/Bernoulli law for exact dyadic
source parameters. MPFR round-down/up exponentials bound all possible exact
positive weights; no substitution of a different population source law.
"""
from __future__ import annotations
import hashlib, json, math, platform, sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from .common import Refusal
from .b017_native_beta_n16 import get_model
from .b017_native_beta_gamma_n17 import MPFR
from .b017_build3_source_bounds import MODEL,PROFILE,PROTOCOL_SHA,CASE_SHAS
from .e7_e3g_population_quadrature import transition_row
from .continuous_influence import _base_stub

SCHEMA='FFBBP_B017_N18_Q2_GIBBS_POPULATION_ALL_REACHABLE_ROWS_V1'
N17_ZIP='7b3f83b9d647f1546ea14885d5f02d5e3ea0dfcdcbd5672d5fa4d8f8d9d15d73'
N17_CERT='ca5a3f2112486b97ef6cccb120470e809127b81508521f0cb0a68a65ba0cd1f4'
SOURCE_LOCK={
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
ROW_L1_CEILING=F(1,10**12)
MAX_SUPPORTED_PARENT_ROWS=32

def canonical(obj):
 return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')

def source_preflight(root):
 root=Path(root)
 for name,sha in SOURCE_LOCK.items():
  if not (root/name).is_file() or hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:
   raise Refusal('N18 source/parent drift '+name)
 m=get_model(root)
 b=m.group.base
 if (m.model_digest!=MODEL or b.birth_rate.hex()!='0x1.e666666666666p-1'
     or b.population_coupling.hex()!='0x1.ccccccccccccdp-2'
     or tuple(x.hex() for x in b.survival_by_site)!=('0x1.b333333333333p-1','0x1.dc28f5c28f5c3p-1')
     or (b.max_live,b.max_ever_born,b.max_births_per_epoch)!=(2,2,2)):
  raise Refusal('N18 unsupported model parameter or capacity')
 return m

def first_structural_support(model):
 first=transition_row(model,None,2)
 if len(first)!=1058 or any(not p>0 for _,p in first):raise Refusal('N18 frozen first-q2-world support mismatch')
 worlds=tuple(sorted({_base_stub(model.group,w[0]) for w,p in first},key=repr))
 if len(worlds)!=22:raise Refusal('N18 expected 22 source structural first parents')
 if len(worlds)+1>MAX_SUPPORTED_PARENT_ROWS:raise Refusal('N18 parent row resource cap')
 return worlds,len(first)

def keys_and_weights(base,old,mpfr):
 live=() if old is None else old[2]
 part=() if old is None else old[3]
 nxt=0 if old is None else old[1]
 lam=F.from_float(base.birth_rate)
 coupling=F.from_float(base.population_coupling)
 entries=[]
 for mask in product((0,1),repeat=len(live)):
  survivors=tuple(v[0] for v,m in zip(live,mask) if m)
  surv=F(1)
  for (_,site,_),m in zip(live,mask):
   p=F.from_float(base.survival_by_site[site])
   if not 0<p<1:raise Refusal('N18 survival at strict positive boundary')
   surv*=p if m else 1-p
  kmax=min(base.max_births_per_epoch,base.max_live-len(survivors),base.max_ever_born-nxt)
  oldpairs=sum((n*(n-1)//2 for b in part for n in [sum(i in survivors for i in b)]))
  for k in range(kmax+1):
   pop=len(survivors)+k
   exponent=coupling*(pop*(pop-1)//2+oldpairs)
   if exponent not in (F(0),coupling,2*coupling):raise Refusal('N18 unsupported exponent')
   el,eh=mpfr.bounds('mpfr_exp',exponent)
   scale=surv*lam**k/math.factorial(k)
   if not 0<el<=eh or scale<=0:raise Refusal('N18 invalid exact-positive weight')
   entries.append((survivors,k,scale*el,scale*eh))
 return entries

def native_row_cert(base,old,mp):
 base.validate_world(old)
 raw=base.population_kernel(old)
 terms=keys_and_weights(base,old,mp)
 if len(raw)!=len(terms) or not 1<=len(raw)<=6:raise Refusal('N18 unexpected population branch support')
 zlo=sum((x[2] for x in terms),F());zhi=sum((x[3] for x in terms),F())
 if not 0<zlo<=zhi:raise Refusal('N18 no positive exact-real Gibbs denominator')
 result=[];l1=F()
 for (surv,k,p),(s,k2,wl,wu) in zip(raw,terms):
  if (surv,k)!=(s,k2) or not math.isfinite(p) or p<=0:raise Refusal('N18 wrong or nonpositive source row')
  lo=wl/zhi;hi=wu/zlo
  pf=F.from_float(p)
  err=max(abs(pf-lo),abs(pf-hi))
  l1+=err
  result.append({'survivors':list(s),'births':k,'source_probability_hex':p.hex(),
   'exact_real_probability_lower':str(lo),'exact_real_probability_upper':str(hi),
   'absolute_source_error_upper':str(err)})
 rawsum=sum((F.from_float(x[2]) for x in raw),F())
 normalized=[F.from_float(x[2])/rawsum for x in raw]
 tv_bound=sum((max(abs(q-F(x['exact_real_probability_lower'])),abs(q-F(x['exact_real_probability_upper']))) for q,x in zip(normalized,result)),F())/2
 if not 0<rawsum or l1>=ROW_L1_CEILING or tv_bound>=ROW_L1_CEILING:
  raise Refusal('N18 positive-normalizer or 1e-12 absolute bound not certified')
 return {'parent_structural_stub':None if old is None else [old[0],old[1],list(map(list,old[2])),list(map(list,old[3]))],
  'source_parent_repr':repr(old),'branch_count':len(raw),'branches':result,
  'exact_weight_denominator_lower':str(zlo),'exact_weight_denominator_upper':str(zhi),
  'source_raw_probability_sum_exact':str(rawsum),
  'source_raw_mass_defect_exact':str(rawsum-1),
  'source_row_l1_to_ideal_upper_exact':str(l1),
  'exact_renormalized_source_row_tv_to_ideal_upper':str(tv_bound)}

def produce(root):
 root=Path(root);m=source_preflight(root);worlds,first_n=first_structural_support(m)
 rows=[]
 with MPFR() as mp:
  for old in (None,*worlds):rows.append(native_row_cert(m.group.base,old,mp))
  version=mp.version
 if len(rows)!=23 or sum(x['branch_count'] for x in rows)>200:raise Refusal('N18 row completeness')
 return {'schema':SCHEMA,'date':'2026-10-27','claim':'SOFT_ONLY','classification':'PRIVATE',
   'status':'PASS_SCOPED_ONLY','model_sha256':MODEL,'profile_sha256':PROFILE,'protocol_sha256':PROTOCOL_SHA,
   'case_observation_sha256':CASE_SHAS,'parent_N17_zip_sha256':N17_ZIP,
   'N17_parent_certificate_sha256':N17_CERT,
   'frozen_source_sha256':SOURCE_LOCK,'python_runtime':sys.version.split()[0],
   'libc':platform.libc_ver()[0]+' '+platform.libc_ver()[1],
   'MPFR_version':version,'MPFR_precision_bits':256,
   'first_epoch_q2_worlds':first_n,'unique_source_parent_structural_stubs':len(worlds),
   'rows_including_initial_none':len(rows),'total_population_branches':sum(x['branch_count'] for x in rows),
   'uniform_source_raw_l1_error_strict_upper':str(ROW_L1_CEILING),
   'max_source_raw_l1_error_upper_exact':str(max(F(x['source_row_l1_to_ideal_upper_exact']) for x in rows)),
   'max_abs_raw_row_mass_defect_exact':str(max(abs(F(x['source_raw_mass_defect_exact'])) for x in rows)),
   'min_positive_real_gibbs_denominator_lower':str(min(F(x['exact_weight_denominator_lower']) for x in rows)),
   'method':'a_posteriori_finite_support_source_issued_binary64_vs_exact_dyadic_gibbs_born_survive_capped_poisson',
   'N17_poisson_and_native_log_exp_fsum_source_effects_included_in_final_row_comparison':True,
   'source_nonzero_normalization_defects_preserved':True,
   'population_kernel_only_no_group_spatial_emission_or_native_posterior':True,
   'full_native_transition_row_tv_certified':False,
   'full_native_fsum_gaussian_janossy_certified':False,
   'native_entire_indexed_posterior_numeric_error_certified':False,
   'continuous_beta_quadrature_error_certified':False,
   'real_world_or_operational_qualification':False,'rows':rows}
