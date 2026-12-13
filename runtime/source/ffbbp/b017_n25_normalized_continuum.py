"""FFBBP N25 -- frozen continuous-source normalization transport.

Only exact-real two-epoch B017 mathematical law; all conclusions conditional on
inherited Phase14 physical history and source-factor analytic assumptions.
The source-issued continuous joint posterior and properly normalized source
row posterior are distinct laws, with a uniform explicit bound. This is not
an executable continuous-Beta source numeric certificate, nor continuous W
versus atomic q2 TV.
"""
from __future__ import annotations
import json, hashlib, ast
from pathlib import Path
from fractions import Fraction as Q
from decimal import Decimal,localcontext,ROUND_CEILING
from itertools import combinations,product
from collections import Counter
from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .b017_build3_source_bounds import admitted_case,MODEL,PROFILE,PROTOCOL_SHA,CASE_SHAS

SCHEMA='FFBBP_B017_N25_NORMALIZED_CONTINUOUS_SOURCE_TRANSPORT_V1'
PARENT='0d4582b6e1ba8fe81c3e86d097a271160adb805850d246a805f86e396be920df'
SOURCE_LOCK={'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json': '480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec', 'evidence/b017_n24/N24_COUNT_ONLY_COMPOSITION_CERTIFICATE.json': '2e4968f312fc224a6aa4a3ac961835806029badad96d94ffde8e2b7557eb3bc7', 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json': 'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0', 'ffbbp/b017_build3_source_bounds.py': '3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e', 'ffbbp/b017_n24_count_composition.py': 'f37569a0c120a8ab596eb5cc18aa1fb7231c925b783a1eadd621ac5b63f63828', 'ffbbp/continuous_influence.py': 'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc', 'ffbbp/e7_e3g_population_quadrature.py': '39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e', 'ffbbp/e7_e3g_selected_gaussian.py': 'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601', 'ffbbp/gaussian_group_bridge.py': 'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed', 'ffbbp/interacting_group.py': '7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a', 'ffbbp/variable_group.py': 'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c'}
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
EPS=Q(1,2**54)

def canonical(j):
 return (json.dumps(j,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()
def H(b): return hashlib.sha256(b).hexdigest()
def fr(x):return Q.from_float(x) if isinstance(x,float) else Q(x)
def ceiling17(x):
 if x<0:raise Refusal('negative bound')
 with localcontext() as ctx:
  ctx.prec=80
  return format((Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal('0.00000000000000001'),rounding=ROUND_CEILING),'f')

def preflight(root):
 root=Path(root)
 for rel,d in SOURCE_LOCK.items():
  p=root/rel
  if not p.is_file() or p.is_symlink() or H(p.read_bytes())!=d:
   raise Refusal('N25 source/evidence mutation: '+rel)
 proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 selected=[admitted_case(proto,c) for c in CASES]
 for _,m,p,ep in selected:
  if m.model_digest!=MODEL or digest(p.to_dict())!=PROFILE or len(ep)!=2:
   raise Refusal('N25 source case identity mismatch')
 if selected[0][1].to_dict()!=selected[1][1].to_dict() or selected[0][2].to_dict()!=selected[1][2].to_dict():
  raise Refusal('N25 source model/profile must be identical across cases')
 m=selected[0][1];p=selected[0][2]
 if (m.group.base.max_live,m.group.base.max_ever_born,len(m.group.base.field_values),m.group.base.site_count,m.observation.E,m.observation.M)!=(2,2,2,2,2,1):
  raise Refusal('N25 continuous-state/cardinality/science profile unsupported')
 return m,p,selected

def all_structural_old_states(b):
 from .multisensor_group import all_partitions
 result=[None]
 for nxt in (0,1,2):
  for nn in range(nxt+1):
   for ids in combinations(tuple(range(nxt)),nn):
    for sites in product((0,1),repeat=nn):
     for part in all_partitions(ids):
      for f in range(2):
       old=(f,nxt,tuple((i,s,0) for i,s in zip(ids,sites)),part)
       b.validate_world(old)
       result.append(old)
 return result

def group_rows(b):
 # All legal old physical structures, survivor masks, birth counts, not just
 # those sampled at a q2 node: no W enters group_kernel(_base_stub(old),ids).
 totals=[];events=Counter();paths=0
 for old in all_structural_old_states(b):
  prior=() if old is None else tuple(i for i,_,_ in old[2])
  nxt=0 if old is None else old[1]
  for n_survive in range(len(prior)+1):
   for surv in combinations(prior,n_survive):
    for k in range(min(b.max_births_per_epoch,b.max_live-len(surv),b.max_ever_born-nxt)+1):
     ids=tuple(sorted(surv+tuple(range(nxt,nxt+k))))
     row=b.group_kernel(old,ids)
     if not row:raise Refusal('empty source group event kernel')
     mass=sum((fr(z) for _,_,z in row),Q(0))
     if mass not in (Q(1),Q(1)+EPS):raise Refusal('group raw source sum not one or 1+2^-54')
     totals.append(mass);paths+=1
     kind='SPLIT' if any(ev=='SPLIT' for ev,g,v in row) else ('MERGE' if any(ev=='MERGE' for ev,g,v in row) else 'STAY')
     events[kind]+=1
     if (kind=='SPLIT')!=(mass==1+EPS):raise Refusal('group normalization defect not confined to split row')
 return totals,dict(events),paths

def produce(root):
 root=Path(root);m,p,cases=preflight(root);b=m.group.base
 if tuple(b.group_event_weights)!=(0.55,0.2,0.25):raise Refusal('N25 source event coefficient mismatch')
 row_field=(('initial',b.field_initial),)+tuple(('field_old'+str(i),r) for i,r in enumerate(b.field_transition))
 field={n:sum((fr(x) for x in row),Q(0)) for n,row in row_field}
 F=Q(1)+EPS
 if len(field)!=3 or any(v!=F for v in field.values()):raise Refusal('nonconstant field source row defect')
 group_totals,event_hist,group_support=group_rows(b)
 if set(group_totals)!={Q(1),Q(1)+EPS}:raise Refusal('N25 group support does not include both row types')
 extent={}
 for site,row in enumerate(m.extent_initial_by_site):
  extent['birth_site_'+str(site)]=sum((fr(x) for x in row),Q(0))
 for site,t in enumerate(m.extent_transition_by_site):
  for prev,row in enumerate(t):
   extent[f'survive_site_{site}_old_{prev}']=sum((fr(x) for x in row),Q(0))
 if len(extent)!=6 or min(extent.values())!=1-EPS or max(extent.values())!=1+EPS:
  raise Refusal('N25 source extent row envelope differs')
 if not all(1-EPS<=z<=1+EPS for z in extent.values()):raise Refusal('N25 extent bound false')
 if any(min(row)<=0 for row in (b.birth_site,*b.motion_transition)) or min(b.beta_initial[0] if hasattr(b,'beta_initial') else m.group.beta_initial[0])<=0:
  raise Refusal('N25 spatial/Beta positivity premise broken')
 if any(v<=0 for ab in m.group.beta_initial for v in ab) or any(k<0 for k in m.group.persistence):
  raise Refusal('N25 Beta conditional shape positivity unavailable')
 rho=p.shared_state_probability
 nuisance=(fr(1-rho)+2*fr(rho/2))
 if nuisance!=1:raise Refusal('N25 shared-nuisance probability total is not one')
 sensor={};nonnormal=[]
 for sid,sp in p.sensors.items():
  sums={'empty':fr(sp.report_empty)+fr(1-sp.report_empty),
        'nonempty':fr(sp.report_nonempty)+fr(1-sp.report_nonempty)}
  sensor[sid]=sums
  if sid=='A' and any(v!=1 for v in sums.values()):raise Refusal('N25 A reporting row unexpectedly nonunit')
  if sid=='B' and (sums['empty']!=1 or sums['nonempty']!=1+EPS):raise Refusal('N25 B reporting row differs from source')
 # For any nonnegative Poisson intensity, Z_B=e^-Lambda +
 # (1-e^-Lambda)*(1+EPS) in [1,1+EPS]. A normalizer exactly 1.
 # B is scheduled exactly once in C06, twice in C08.
 per_case={}
 cert24=json.loads((root/'evidence/b017_n24/N24_COUNT_ONLY_COMPOSITION_CERTIFICATE.json').read_text())
 if cert24['status']!='PASS_SCOPED_ONLY':raise Refusal('N24 count mathematical input not PASS_SCOPED_ONLY')
 for case,(_,mm,pp,epochs) in zip(CASES,cases):
  b_scheduled=sum(ep.status('B')!='UNAVAILABLE' for ep in epochs)
  if b_scheduled!=(1 if case.startswith('C06') else 2):raise Refusal('N25 scheduled B law changed')
  # Each epoch has one field and one group row; <=2 live entities (extents).
  # All normalized Beta and spatial rows have integral/mass exactly 1 in
  # the exact-real mathematical law; population Gibbs is normalized per old.
  # Field row F constant across every history, cancels from posterior.
  a=(1-EPS)**(2*b.max_live)
  upper=(1+EPS)**(2+2*b.max_live+b_scheduled)
  delta=1-a/upper
  if not (0<delta<Q(1,10**12)):raise Refusal('N25 nonvacuous normalization transport failed')
  c24=cert24['cases'][case]
  if c24['observation_sha256']!=CASE_SHAS[case] or not c24['exact_q2_count_comparator_equality']:
   raise Refusal('N25 source observation/comparator mismatch')
  raw_count=Q(c24['N24_native_D4_derived_count_to_phase14_continuous_count_tv_upper_exact'])
  raw_prior_lower=Q(c24['phase14_ten_history_denominator_bounds'][0])
  if raw_prior_lower<=0:raise Refusal('N25 inherited raw positive evidence absent')
  # Complete latent source path + joint nuisance is normalized via positive row divisions.
  # Raw source = F**2 * R * normalized source; R in [a,upper].
  # Z_norm >= Z_raw/(F**2 * upper).
  evidence_floor=raw_prior_lower/(F**2*upper)
  total=raw_count+delta
  per_case[case]={
    'case':case,'observation_sha256':CASE_SHAS[case],
    'scheduled_B_opportunities':b_scheduled,
    'source_row_path_ratio_field_constant_exact':str(F**2),
    'source_row_path_ratio_min_after_field_cancellation_exact':str(a),
    'source_row_path_ratio_max_after_field_cancellation_exact':str(upper),
    'uniform_raw_to_normalized_full_continuous_path_posterior_TV_upper_exact':str(delta),
    'uniform_raw_to_normalized_full_continuous_path_posterior_TV_upper_display':float(delta),
    'source_normalized_exact_real_observed_evidence_positive_lower_exact':str(evidence_floor),
    'inherited_N24_D4_to_source_raw_continuous_COUNT_TV_upper_exact':str(raw_count),
    'N25_D4_to_normalized_continuous_COUNT_TV_upper_exact':str(total),
    'N25_D4_to_normalized_continuous_COUNT_TV_strict_outward_17dp':ceiling17(total),
    'does_not_bound_full_W_continuous_vs_atomic_TV':True,
    'does_not_bound_first_live_W_mean_to_continuum':True,
  }
 return {
  'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','status':'PASS_SCOPED_ONLY',
  'N24_immutable_parent_archive_sha256':PARENT,'source_SHA256':SOURCE_LOCK,
  'model_sha256':MODEL,'profile_sha256':PROFILE,'protocol_sha256':PROTOCOL_SHA,
  'physics_authenticity_or_outside_sensor_calibration':False,
  'full_original_D4_continuous_joint_posterior_TV_certified':False,
  'native_continuous_Beta_real_function_error_certified':False,
  'source_factor_analytic_integral_premises_inherited_not_reproved':True,
  'exact_real_source_model_law_only':True,
  'source_field_row_sums_exact':{k:str(v) for k,v in field.items()},
  'field_same_constant_cancels_in_two_epoch_posterior':True,
  'source_group_row_sums_counts_full_structural_support':{str(z):group_totals.count(z) for z in sorted(set(group_totals))},
  'full_structural_group_rows_checked':group_support,
  'source_group_event_case_counts':event_hist,
  'source_extent_row_sums_exact':{k:str(v) for k,v in extent.items()},
  'shared_nuisance_row_sum_exact':str(nuisance),
  'reporting_status_row_sums_exact':{sid:{k:str(v) for k,v in sm.items()} for sid,sm in sensor.items()},
  'uniform_row_sum_radius_exact':str(EPS),
  'all_Poisson_Gibbs_rows_normalized_by_exact_real_defining_ratio':True,
  'all_Beta_conditional_densities_integrate_to_one_under_positive_shapes':True,
  'all_finite_site_softmaxes_exact_real_normalized':True,
  'other_horizons_or_max_population_certified':False,
  'original_2423_regressions_freshly_executed':False,
  'original_backlog_B001_B068_full_exits_newly_qualified':0,
  'cases':per_case,
 }
