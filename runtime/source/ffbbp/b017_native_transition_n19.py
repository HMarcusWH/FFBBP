"""N19 private finite-q2 transition-row numerical certificate.

A-posteriori exhaustive spatial/group/extent source-output audit plus an
explicit nonnegative IEEE binary64 product/accumulation error bound.
Compares ORIGINAL native rows with a separately *normalized* exact-real
finite-q2 source-parameter law; original raw mass defects remain intact.
Does not certify native Gaussian/Janossy or D4 posterior, and does not turn
finite q2 quadrature into continuous-W numerical accuracy.
"""
from __future__ import annotations
import hashlib,json,math,sys,platform
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from collections import Counter
from .common import Refusal
from .b017_build3_source_bounds import MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS
from .b017_native_population_n18 import source_preflight,first_structural_support
from .b017_native_beta_gamma_n17 import MPFR
from .e7_e3g_population_quadrature import transition_row,beta_quantiles,unit_gauss
from .continuous_influence import _base_stub

SCHEMA='FFBBP_B017_N19_FINITE_Q2_FULL_TRANSITION_ROW_A_POSTERIORI_V1'
PARENT_SHA='f8d1ccb6fdbb0baeb1a118ee84a51384c0e8a51d85750942d4d3cfd9c5badda1'
N18_CERT_SHA='a5714e9face8e2e5bc7ca6ad60d2cbe52f21cb6a6156b2694b0b4f6dc2f19efb'
PRECISION_GRID=10**24
MAX_KEYS=6000
MAX_EXPS=2500
MAX_BRANCHES=2000000
CEILING=Q(1,10**11)
LOCK={
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/interacting_group.py':'7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/b017_native_population_n18.py':'be20b8d801486a5776040227cff5ea13206266fb240def208c2971ee84b6f9b4',
 'evidence/b017_n18/N18_GIBBS_POPULATION_FINITE_ROW_CERTIFICATE.json':N18_CERT_SHA,
}
def canonical(d):return (json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def R(x):return Q.from_float(x) if type(x) is float else Q(x)
def lo_grid(x):return x.numerator*PRECISION_GRID//x.denominator
def hi_grid(x):return -lo_grid(-x)
def normalize(row):
 z=sum(row,Q())
 if z<=0:raise Refusal('N19 nonpositive normalization')
 return tuple(x/z for x in row)

def preflight(root):
 root=Path(root)
 for name,h in LOCK.items():
  p=root/name
  if not p.is_file() or (h and hashlib.sha256(p.read_bytes()).hexdigest()!=h):
   raise Refusal('N19 changed frozen input '+name)
 from tools.verify_b017_n18_independent import review as inherited_review
 n18=root/'evidence/b017_n18/N18_GIBBS_POPULATION_FINITE_ROW_CERTIFICATE.json'
 if inherited_review(root,n18)['status']!='PASS_SCOPED_ONLY':
  raise Refusal('N19 N18 source parent independent review failed')
 return source_preflight(root)

def support(model):
 first=transition_row(model,None,2)
 if len(first)!=1058:raise Refusal('N19 first q2 population support changed')
 base=model.group.base
 group_calls={};spatial={};arcs=0;invocations=0
 for old in (None,*(w for w,p in first)):
  core=None if old is None else old[0];stub=_base_stub(model.group,core)
  next_id=0 if core is None else core[1]
  frow=base.field_initial if core is None else base.field_transition[core[0]]
  old_arcs=0
  for field,fp in enumerate(frow):
   if fp==0:continue
   for survivors,births,pp in base.population_kernel(stub):
    ids=tuple(sorted(survivors+tuple(range(next_id,next_id+births))))
    gkey=(repr(stub),ids)
    group_calls[gkey]=(stub,ids)
    choices=[beta_quantiles(model,old,i,2) for i in ids]
    for ev,group,gp in base.group_kernel(stub,ids):
     for drawn in product(*choices):
      if any(weight != Q(1,4) for _,weight in drawn):raise Refusal('N19 changed issued two-axis quadrature weights')
      ws=tuple(z[0] for z in drawn)
      prior=() if core is None else tuple((i,s) for i,s,w in core[2])
      key=(prior,ids,group,field,ws)
      spatial[key]=(core,ids,group,field,ws)
      invocations+=1
      old_arcs+=4**len(ids)
  if old_arcs>_MAX_ROW_TERMS:raise Refusal('N19 native single-row cap exceeded')
  arcs+=old_arcs
 if not(len(group_calls)==89 and len(spatial)==5030 and invocations==86814 and arcs==1154214):
  # Original first row: 1058 and second 1,153,156
  raise Refusal(f'N19 source reachable enumeration changed {(len(group_calls),len(spatial),invocations,arcs)}')
 if len(spatial)>MAX_KEYS or arcs>MAX_BRANCHES:raise Refusal('N19 proof work cap exceeded')
 return first,group_calls,spatial,arcs,invocations

_MAX_ROW_TERMS=1090

def group_ideal(model,old,ids,native):
 # Reference assembly on original event/partition labels. Group choices are
 # exactly weighted by a,b,c: unsuccessful SPLIT/MERGE reallocates to STAY.
 a,b,c=map(R,model.group.base.group_event_weights)
 den=a+b+c
 if not den>0:raise Refusal('N19 group kernel has no positive denominator')
 mapkeys={(ev,part):prob for ev,part,prob in native}
 if len(mapkeys)!=len(native):raise Refusal('N19 duplicated group event')
 if len(ids)>2 or len(native)>2:raise Refusal('N19 group structure cap')
 if len(native)==1:
  if native[0][0]!='STAY':raise Refusal('N19 missing STAY')
  numerator={next(iter(mapkeys)):den}
 else:
  if {ev for ev,part,pr in native}=={'STAY','SPLIT'}:num={'STAY':a+c,'SPLIT':b}
  elif {ev for ev,part,pr in native}=={'STAY','MERGE'}:num={'STAY':a+b,'MERGE':c}
  else:raise Refusal('N19 unsupported group event allocation')
  numerator={(ev,part):num[ev] for ev,part,p in native}
 if len(numerator)!=len(mapkeys):raise Refusal('N19 invalid group exact support')
 return [numerator[(ev,part)]/den for ev,part,p in native],den

def audited_group(model,calls):
 result=[]; maxerr=Q();maxdef=Q();minimum=Q(1)
 for _,(stub,ids) in sorted(calls.items(),key=lambda x:repr(x[0])):
  native=model.group.base.group_kernel(stub,ids)
  ideal,den=group_ideal(model,stub,ids,native)
  probs=[R(p) for ev,part,p in native]
  err=sum((abs(a-b) for a,b in zip(probs,ideal)),Q())
  defect=sum(probs,Q())-1
  if any(v<=0 for v in probs):raise Refusal('N19 group positive support failure')
  maxerr=max(maxerr,err);maxdef=max(maxdef,abs(defect));minimum=min(minimum,*probs)
  result.append({'old_stub_repr':repr(stub),'ids':list(ids),
    'branches':[{'event':ev,'partition':[list(part) for part in groups],'native_hex':p.hex(),
       'ideal_exact':str(q)} for (ev,groups,p),q in zip(native,ideal)],
    'raw_sum_exact':str(sum(probs,Q())),'raw_l1_error_exact':str(err)})
 return result,maxerr,maxdef,minimum

def extent_audit(model):
 b=model
 rows=[('newborn_site_'+str(s),b.extent_initial_by_site[s]) for s in range(2)]
 rows.extend(('survivor_site_'+str(s)+'_old_'+str(z),b.extent_transition_by_site[s][z])
             for s in range(2) for z in range(2))
 entries=[];maximum=Q();minp=Q(1)
 for name,vals in rows:
  vals=tuple(R(x) for x in vals);ideal=normalize(vals)
  maximum=max(maximum,sum((abs(x-y) for x,y in zip(vals,ideal)),Q()))
  minp=min(minp,*vals)
  entries.append({'name':name,'native_hex':[x.hex() for x in dict(rows)[name]],
         'row_sum_exact':str(sum(vals,Q())),'normalized_exact':[str(x) for x in ideal]})
 combo_max=Q()
 for a in rows:
  for b in rows:
   r=[R(a[1][j])*R(b[1][k]) for j,k in product(range(2),repeat=2)]
   s=[normalize(tuple(map(R,a[1])))[j]*normalize(tuple(map(R,b[1])))[k]
     for j,k in product(range(2),repeat=2)]
   combo_max=max(combo_max,sum((abs(x-y) for x,y in zip(r,s)),Q()))
 return entries,max(maximum,combo_max),minp

def field_audit(model):
 b=model.group.base;rows=[('initial',b.field_initial)]+[('transition'+str(i),v) for i,v in enumerate(b.field_transition)]
 records=[];maximum=Q();minp=Q(1)
 for name,vals in rows:
  vals=tuple(R(x) for x in vals);ideal=normalize(vals)
  maximum=max(maximum,sum((abs(x-y) for x,y in zip(vals,ideal)),Q()))
  minp=min(minp,*vals)
  records.append({'name':name,'native_hex':[x.hex() for x in dict(rows)[name]],'row_sum_exact':str(sum(vals,Q())),'normalized_exact':[str(v) for v in ideal]})
 return records,maximum,minp

def key_record(key):
 prior,ids,groups,field,ws=key
 return {'prior_sites':[list(x) for x in prior], 'ids':list(ids),
  'partition':[list(x) for x in groups], 'field':field,
  'weights_hex':[[w.hex() for w in x] for x in ws]}

def source_ideal_weights(model,key):
 prior,ids,groups,field,ws=key;b=model.group.base
 prev=dict(prior)
 weights=[]
 for sites in product(range(b.site_count),repeat=len(ids)):
  base=Q(1);exponent=Q(0)
  for i,s,w in zip(ids,sites,ws):
   base*=R(b.motion_transition[prev[i]][s] if i in prev else b.birth_site[s])
   response=sum((R(v)*R(z) for v,z in zip(b.field_values[field],w)),Q())
   exponent+=R(b.field_motion_gain)*response*(2*s-1)
  if len(ids)==2 and sites[0]==sites[1]:
   grouped=any(all(i in g for i in ids) for g in groups)
   exponent+=R(b.group_motion_coupling if grouped else b.nongroup_motion_coupling)
  weights.append((sites,base,exponent))
 return weights

def spatial_audit(model,calls,mpfr):
 result=[];max_l1=Q();minp=Q(1);exp_cache={}
 for key,(old,ids,group,field,ws) in sorted(calls.items(),key=lambda v:repr(v[0])):
  native=model.group.spatial_kernel(old,ids,group,field,ws)
  original=source_ideal_weights(model,key)
  if len(native)!=len(original):raise Refusal('N19 original spatial support changed')
  raw=[]
  for sites,bas,exp in original:
   if exp not in exp_cache:
    if len(exp_cache)>=MAX_EXPS:raise Refusal('N19 spatial exponential work budget')
    if not Q(-1)<exp<Q(1):raise Refusal('N19 frozen spatial exponent outside [-1,1]')
    exp_cache[exp]=mpfr.bounds('mpfr_exp',exp)
   el,eh=exp_cache[exp]
   if not 0<el<=eh:raise Refusal('N19 spatial exponential positivity')
   raw.append((sites,bas*el,bas*eh))
  zl=sum((x[1] for x in raw),Q());zh=sum((x[2] for x in raw),Q())
  if zl<=0:raise Refusal('N19 spatial denominator has no positive floor')
  branches=[];rowerr=Q()
  for (sites,p),(s,rl,ru) in zip(native,raw):
   if sites!=s or not math.isfinite(p) or not p>0:raise Refusal('N19 native spatial probabilities not aligned')
   low=rl/zh;high=ru/zl
   gli=lo_grid(low);ghi=hi_grid(high)
   pv=R(p);lo=Q(gli,PRECISION_GRID);hi=Q(ghi,PRECISION_GRID)
   rowerr+=max(abs(pv-lo),abs(pv-hi));minp=min(minp,pv)
   branches.append({'site':list(sites),'native_hex':p.hex(),'lower_grid':gli,'upper_grid':ghi})
  max_l1=max(max_l1,rowerr)
  result.append({'configuration':key_record(key),'branches':branches,
                'row_l1_error_bound_grid':hi_grid(rowerr)})
 return result,max_l1,minp,len(exp_cache)

def produce(root):
 root=Path(root);model=preflight(root);base=model.group.base
 first,gcalls,spatial,arcs,invokes=support(model)
 grecord,Eg,gdef,gmin=audited_group(model,gcalls)
 erecord,Ee,emin=extent_audit(model)
 frecord,Ef,fmin=field_audit(model)
 with MPFR() as m:
  srecord,Es,smin,num_exp=spatial_audit(model,spatial,m)
  mpfr_version=m.version
 parent=json.loads((root/'evidence/b017_n18/N18_GIBBS_POPULATION_FINITE_ROW_CERTIFICATE.json').read_text())
 Ep=Q(parent['max_source_raw_l1_error_upper_exact'])
 pmin=min(R(float.fromhex(x['source_probability_hex'])) for row in parent['rows'] for x in row['branches'])
 if (len(grecord),len(srecord),num_exp,arcs)!=(89,5030,2059,1154214):
  raise Refusal('N19 source-support cardinality mismatch')
 if not fmin*pmin*gmin*Q(1,16)*smin*emin**2 > Q(1,2**1022):
  raise Refusal('N19 potential subnormal branch arithmetic')
 # W q2 node weights are exactly 1/4 per entity, source-emitted floats.
 unit,weights=unit_gauss(2)
 if weights!=(.5,.5) or len(unit)!=2:raise Refusal('N19 exact quadrature weights changed')
 u=Q(1,2**53);k=6;maxterms=_MAX_ROW_TERMS
 gamma_m=Q(k)*u/(1-k*u)
 gamma_a=Q(maxterms)*u/(1-maxterms*u)
 product_comp=math.prod((1+x for x in (Ef,Ep,Eg,Es,Ee)),start=Q(1))
 kernel_diff=product_comp-1
 fp_round=((1+gamma_m)*(1+gamma_a)-1)*product_comp
 total=kernel_diff+fp_round
 if not 0<total<CEILING:raise Refusal('N19 complete native transition row L1 ceiling unavailable')
 payload={'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
  'status':'PASS_SCOPED_ONLY','parent_N18_zip_sha256':PARENT_SHA,'parent_N18_certificate_sha256':N18_CERT_SHA,
  'source_sha256':{k:hashlib.sha256((root/k).read_bytes()).hexdigest() for k in LOCK},
  'model_sha256':model.model_digest,'profile_sha256':PROFILE,'protocol_sha256':PROTOCOL_SHA,
  'original_case_observation_sha256':CASE_SHAS,
  'source_cases':['C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'],
  'mpfr_precision_bits':256,'mpfr_version':mpfr_version,'python_version':sys.version.split()[0],
  'first_world_count':len(first),'source_spatial_invocations':invokes,'source_unique_spatial_configs':len(spatial),
  'unique_exact_spatial_exponents':num_exp,'group_row_calls':len(grecord),
  'second_epoch_native_arcs':arcs-len(first),'first_and_second_epoch_transition_arc_total':arcs,
  'maximum_native_branch_terms_per_transition_row':maxterms,
  'source_group_max_raw_row_mass_defect_exact':str(gdef),
  'max_source_field_raw_vs_normalized_l1_exact':str(Ef),
  'max_source_population_raw_vs_real_l1_exact':str(Ep),
  'max_source_group_raw_vs_normalized_l1_exact':str(Eg),
  'max_source_spatial_raw_vs_real_l1_upper_exact':str(Es),
  'max_source_extent_raw_vs_normalized_l1_exact':str(Ee),
  'max_conservative_factorwise_kernel_l1_upper_exact':str(kernel_diff),
  'worst_native_float_multiplication_gamma6':str(gamma_m),
  'worst_native_float_accumulation_gamma1090':str(gamma_a),
  'conservative_complete_native_transition_l1_upper_exact':str(total),
  'complete_native_transition_l1_strict_uniform_upper':str(CEILING),
  'joint_native_probability_preserves_original_unormalized_row_mass_defects':True,
  'exact_real_comparator_normalizes_source_dyadic_field_group_extent_and_gibbs_weights':True,
  'exact_real_comparator_conditions_on_source_issued_q2_W_not_ideal_algebraic_nodes':True,
  'scope':'two-epoch_frozen_B017_native_transition_row_finite_q2_only',
  'N16_quantile_error_and_continuous_W_quadrature_bias_separate':True,
  'native_gaussian_janossy_fsum_and_posteriors_certified':False,
  'native_global_posterior_TV_certified':False,'real_world_field_or_operational_qualification':False,
  'field_rows':frecord,'extent_component_rows':erecord,'group_rows':grecord,'spatial_rows':srecord}
 return payload
