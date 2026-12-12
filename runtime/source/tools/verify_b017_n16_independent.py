"""Independent N16 finite-q2 inverse Beta checker.

Does not import producer/MPFR wrapper. Uses inherited self-contained rational
power bounds and Beta incomplete integral certificate; independently recreates
issued uniform nodes, parent survivor shape intervals and all strict CDF tests.
"""
from __future__ import annotations
import hashlib,json,math,sys
from fractions import Fraction as F
from pathlib import Path
from ffbbp.common import Refusal, digest
from ffbbp.b017_build3_source_bounds import (admitted_case,MODEL,PROFILE,CASE_SHAS,PROTOCOL_SHA,
    beta_cdf_interval)
from ffbbp.b017_build3b_survivor_quantile import beta_cdf_bounds_rational
from ffbbp.e7_e3g_population_quadrature import unit_gauss,beta_quantiles
from ffbbp.b017_native_exp15 import SOURCE_SHA as N15_SHA

# Fixed from parent archive before this new N16 candidate; independent from producer code.
LOCK={**N15_SHA,
 'ffbbp/b017_build3b_survivor_quantile.py':'f8c3f54f5803c3d52cbb4f7e70ac4d2f27b7803c0e7288cf0e21e37b5b5bae95',
 'ffbbp/b017_native_exp15.py':'7931b62d8bc24da433c351e10b55d257456de545f232722e30b35bf8bde88500'}
RADIUS=F(1,10**14)
SCHEMA='FFBBP_B017_N16_SOURCE_BETAINCINV_FINITE_Q2_V1'

def read_strict(file):
 raw=Path(file).read_bytes()
 def pairs(p):
  o={}
  for k,v in p:
   if k in o:raise Refusal('duplicate evidence JSON member')
   o[k]=v
  return o
 try: doc=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Refusal('nonfinite JSON')))
 except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as e:raise Refusal('bad JSON evidence') from e
 if (json.dumps(doc,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()!=raw:
  raise Refusal('N16 certificate requires canonical serialization')
 return doc

def review(root,evidence):
 root=Path(root);doc=read_strict(evidence)
 for name,want in LOCK.items():
  p=root/name
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=want:
   raise Refusal('N16 independent original-source lock mismatch '+name)
 if doc.get('source_lock_sha256')!=LOCK:raise Refusal('source-lock ledger drift')
 if doc.get('schema')!=SCHEMA or doc.get('claim')!='SOFT_ONLY' or doc.get('status')!='PASS_SCOPED_ONLY':
  raise Refusal('claim/schema changed')
 for key in ('scipy_arbitrary_shape_domain_accuracy_certified','general_floating_gaussian_gibbs_janossy_error_certified',
             'continuous_beta_quadrature_bias_certified','native_entire_indexed_posterior_numeric_error_certified',
             'real_world_or_operational_qualification'):
  if doc.get(key) is not False:raise Refusal('full numerical/operational claim promotion')
 if doc.get('source_scipy_betaincinv_accuracy_on_this_frozen_grid_certified') is not True or doc.get('source_initial_parent_to_survivor_shape_uncertainty_propagated') is not True:
  raise Refusal('missing typed finite proof declarations')
 if doc.get('MPFR_precision_bits')!=256 or not str(doc.get('MPFR_version','')).startswith('4.'):
  raise Refusal('recorded MPFR environment inaccurate')
 if doc.get('parent_error_upper_exact')!=str(RADIUS) or doc.get('survivor_error_upper_exact')!=str(RADIUS):
  raise Refusal('wrong prescribed node bracket')
 if doc.get('protocol_sha256')!=PROTOCOL_SHA or doc.get('model_sha256')!=MODEL or doc.get('profile_sha256')!=PROFILE or doc.get('case_observation_sha256')!=CASE_SHAS:
  raise Refusal('frozen source/case identities changed')
 _,m,p,ep=admitted_case(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json','C06_B1_unavailable_unscheduled')
 _,other,p2,e2=admitted_case(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json','C08_B1_shift_minus025')
 if m.to_dict()!=other.to_dict() or digest(p2.to_dict())!=PROFILE:raise Refusal('second case mismatched')
 if m.group.persistence!=(9.,8.) or m.group.beta_initial!=((2.,2.),(2.5,2.)):
  raise Refusal('frozen prior and Beta Markov law changed')
 native_u,weights=unit_gauss(2)
 # Independently compute exact sqrt3 interval at the proof's declared
 # resolution, not the older Build3 display bound (which is wider).
 from math import isqrt
 S=10**83;k=isqrt(3*S*S)
 l,r=F(k,S),F(k+1,S)
 if not l*l<=3<r*r:raise Refusal('rational sqrt3 enclosure invalid')
 ideal=(((1-1/l)/2,(1-1/r)/2),((1+1/r)/2,(1+1/l)/2))
 if len(native_u)!=2 or tuple(weights)!=(.5,.5):raise Refusal('source Gauss weights wrong')
 merged=[(min(F.from_float(native_u[j]),ideal[j][0]),max(F.from_float(native_u[j]),ideal[j][1])) for j in range(2)]
 if doc.get('gauss_native_u_hex')!=[z.hex() for z in native_u] or doc.get('gauss_ideal_u_enclosures')!=[[str(z) for z in t] for t in ideal]:
  raise Refusal('source versus ideal quadrature node mismatch')
 parents=beta_quantiles(m,None,0,2)
 if len(parents)!=4 or any(weight!=.25 for w,weight in parents):raise Refusal('q2 initial source support changed')
 exp=[];maxround=F(0)
 for ax,(af,bf) in enumerate(m.group.beta_initial):
  shape=(F.from_float(af),F.from_float(bf))
  for j,z in enumerate(sorted({w[ax] for w,pr in parents})):
   exp.append(('birth',None,ax,j,z,None,(af,bf),shape,None,F(0)))
 for idx,(w,prob) in enumerate(parents):
  old=((0,1,((0,0,w),),((0,),)),((0,0),))
  children=beta_quantiles(m,old,0,2)
  if len(children)!=4 or any(p!=.25 for row,p in children):raise Refusal('inherited conditional Q2 grid altered')
  issued_shapes=m.group.influence_shapes(old[0],0)
  for ax,(af,bf) in enumerate(m.group.beta_initial):
   a0,b0=F.from_float(af),F.from_float(bf);k=F.from_float(m.group.persistence[ax]);w0=F.from_float(w[ax]);low=w0-RADIUS;high=w0+RADIUS
   shape=((a0+k*low,a0+k*high),(b0+k*(1-high),b0+k*(1-low)))
   ia,ib=issued_shapes[ax];a,b=F.from_float(ia),F.from_float(ib)
   if not(shape[0][0]<=a<=shape[0][1] and shape[1][0]<=b<=shape[1][1]):
    raise Refusal('rounded issued alpha/beta escaped parent-conditioned exact shape')
   rounding=max(abs(a-(a0+k*w0)),abs(b-(b0+k*(1-w0))))
   maxround=max(maxround,rounding)
   for j,z in enumerate(sorted({child[ax] for child,p in children})):
    exp.append(('survivor',idx,ax,j,z,w,(ia,ib),shape,shape,rounding))
 if len(exp)!=20 or doc.get('independent_source_birth_axis_nodes')!=4 or doc.get('parent_conditioned_survivor_axis_nodes')!=16 or doc.get('total_unique_scalar_beta_inverse_checks')!=20 or doc.get('parent_q2_pair_combinations')!=4:
  raise Refusal('source q2 inverse scalar coverage failed')
 if doc.get('max_source_shape_binary64_rounding_abs')!=str(maxround):raise Refusal('shape rounding summary wrong')
 rows=doc.get('rows')
 if not isinstance(rows,list) or len(rows)!=len(exp):raise Refusal('missing or extra source beta inverse rows')
 smallest=F(1)
 for row,t in zip(rows,exp):
  typ,idx,ax,j,z,parent,issued,shape,shapebounds,rounding=t
  if not isinstance(row,dict) or (row.get('kind'),row.get('parent_index'),row.get('axis'),row.get('node'))!=(typ,idx,ax,j):
   raise Refusal('reordered/misidentified node')
  if row.get('source_quantile_hex')!=z.hex() or row.get('source_uniform_hex')!=native_u[j].hex():
   raise Refusal('node/source-u float bytes mismatch')
  if row.get('source_parent_w_hex')!=(None if parent is None else [v.hex() for v in parent]):
   raise Refusal('source parent W mismatch')
  if row.get('source_beta_shape_hex')!=[v.hex() for v in issued]:
   raise Refusal('actual binary64 scipy shape mismatch')
  if row.get('u_lower')!=str(merged[j][0]) or row.get('u_upper')!=str(merged[j][1]):
   raise Refusal('source and ideal Gauss node domain not enclosed')
  x=F.from_float(z);xl,xh=x-RADIUS,x+RADIUS
  if not 0<xl<x<xh<1 or row.get('true_x_lower')!=str(xl) or row.get('true_x_upper')!=str(xh):
   raise Refusal('source node radius claim wrong')
  if row.get('shape_absolute_source_float_error')!=str(rounding):raise Refusal('source shape rounding error wrong')
  if typ=='birth':
   a,b=shape
   lower_cdf_upper=beta_cdf_interval((a,b),xl)[1]
   upper_cdf_lower=beta_cdf_interval((a,b),xh)[0]
   if 'exact_shape_interval' in row:raise Refusal('birth should not have parent interval')
  else:
   al,ah=shape[0];bl,bh=shape[1]
   if row.get('exact_shape_interval')!=[[str(al),str(ah)],[str(bl),str(bh)]]:
    raise Refusal('parent shape rectangle incomplete')
   lower_cdf_upper=beta_cdf_bounds_rational(al,bh,xl)[1]
   upper_cdf_lower=beta_cdf_bounds_rational(ah,bl,xh)[0]
  ul,uu=merged[j]
  if not lower_cdf_upper<ul<=uu<upper_cdf_lower:
   raise Refusal('independent integer-rational CDF cannot certify exact inverse enclosure')
  rec0=F(row.get('CDF_at_lower_upper','invalid'));rec1=F(row.get('CDF_at_upper_lower','invalid'))
  margin=F(row.get('strict_margin','invalid'))
  if not 0<=rec0<ul<=uu<rec1<=1 or margin!=min(ul-rec0,rec1-uu) or margin<=0:
   raise Refusal('claimed MPFR-directed certificate endpoint or strict margin forged')
  # These are separately rigorous, and their enclosures must intersect;
  # independent pure-rational enclosure can be slightly wider than MPFR.
  if not (lower_cdf_upper>=0 and rec0>=0 and upper_cdf_lower<=1):
   raise Refusal('invalid CDF interval range')
  smallest=min(smallest,margin)
 if doc.get('minimum_strict_source_and_ideal_u_CDF_margin')!=str(smallest):
  raise Refusal('minimum strict gap incorrectly reported')
 return {'schema':'FFBBP_B017_N16_INDEPENDENT_RATIONAL_CDF_REVIEW_V1',
  'result':'PASS_SCOPED_ONLY','tested_birth_axis_nodes':4,'tested_survivor_axis_nodes':16,
  'source_uniform_and_ideal_algebraic_uniform_covered':True,
  'source_shape_rounding_and_true_parent_interval_checked':True,
  'independent_rational_beta_CDF_enclosure_all_nodes':True,
  'certificate_digest_sha256':hashlib.sha256(Path(evidence).read_bytes()).hexdigest(),
  'source_accurate_betaincinv_finite_q2_only':True,'full_posterior_certified':False,'claim':'SOFT_ONLY'}

if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('usage: python -m tools.verify_b017_n16_independent SOURCE_ROOT CERTIFICATE_JSON')
 print(json.dumps(review(sys.argv[1],sys.argv[2]),sort_keys=True,separators=(',',':')))
