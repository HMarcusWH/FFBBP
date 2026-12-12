"""Independent exact-dyadic N25 source-row and posterior-transport auditor.

Does not import b017_n25_normalized_continuum or its prior computations.
It enumerates all bounded structural parent/child group signatures by a
different (set partition) construction and validates every factor sum.
"""
import hashlib,json,itertools
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
from decimal import Decimal,localcontext,ROUND_CEILING

PINNED={'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json': '480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec', 'evidence/b017_n24/N24_COUNT_ONLY_COMPOSITION_CERTIFICATE.json': '2e4968f312fc224a6aa4a3ac961835806029badad96d94ffde8e2b7557eb3bc7', 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json': 'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0', 'ffbbp/b017_build3_source_bounds.py': '3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e', 'ffbbp/b017_n24_count_composition.py': 'f37569a0c120a8ab596eb5cc18aa1fb7231c925b783a1eadd621ac5b63f63828', 'ffbbp/continuous_influence.py': 'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc', 'ffbbp/e7_e3g_population_quadrature.py': '39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e', 'ffbbp/e7_e3g_selected_gaussian.py': 'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601', 'ffbbp/gaussian_group_bridge.py': 'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed', 'ffbbp/interacting_group.py': '7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a', 'ffbbp/variable_group.py': 'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c'}
MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
CASE_SHAS={'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
            'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'}
EPS=F(1,2**54)
class Refusal(ValueError):pass

def H(b):return hashlib.sha256(b).hexdigest()
def q(x):return F.from_float(x) if type(x) is float else F(x)
def ceiling(x):
 with localcontext() as ctx:
  ctx.prec=85
  return str((Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal('1e-17'),rounding=ROUND_CEILING))

def portions(universe):
 universe=tuple(universe)
 if len(universe)==0:yield ();return
 if len(universe)==1:yield ((universe[0],),);return
 if len(universe)==2:
  yield ((universe[0],universe[1]),)
  yield ((universe[0],),(universe[1],))
  return
 raise Refusal('too many participant IDs')

def structural_group_audit():
 # Analytic source law for <=2 entities: no split & merge together.
 # a=0.55,b=0.2,c=0.25. Source float accumulation order is retained.
 a,b,c=.55,.2,.25
 weights={'NO_MOVE':q(float(float(a+b)+c)),
          'MERGE':q(float(a+b))+q(c),
          'SPLIT':q(float(a+c))+q(b)}
 if weights['NO_MOVE']!=1 or weights['MERGE']!=1 or weights['SPLIT']!=1+EPS:
  raise Refusal('source group event arithmetic changed')
 freq=Counter();group_total=[]
 # Completely independent structural enumeration: any birth counter 0/1/2,
 # any subset of prior entity identities/sites/group partitions/fields,
 # followed by every legal survivor+newborn set.
 for nextid in (-1,0,1,2):
  if nextid==-1:prior=[(None,(),())]
  else:
   prior=[]
   for n in range(nextid+1):
    for ids in itertools.combinations(range(nextid),n):
     for site in itertools.product((0,1),repeat=n):
      for part in portions(ids):
       for field in range(2):prior.append((nextid,ids,part))
  for prior_next,ident,part in prior:
   new_next=0 if prior_next is None else prior_next
   for ns in range(len(ident)+1):
    for surv in itertools.combinations(ident,ns):
     for born in range(min(2,2-ns,2-new_next)+1):
      current=set(surv)|set(range(new_next,new_next+born))
      blocks=[]
      for block in part:
       sub=tuple(x for x in block if x in current)
       if sub:blocks.append(sub)
      occupied={x for v in blocks for x in v}
      blocks.extend((x,) for x in sorted(current-occupied))
      kind='SPLIT' if any(len(b)==2 for b in blocks) else ('MERGE' if len(blocks)==2 else 'NO_MOVE')
      freq['STAY' if kind=='NO_MOVE' else kind]+=1;group_total.append(weights[kind])
 return weights,dict(freq),dict(Counter(str(x) for x in group_total)),len(group_total)

def review(root,certificate_file):
 root=Path(root);cert_file=Path(certificate_file)
 for rel,d in PINNED.items():
  src=root/rel
  if not src.is_file() or src.is_symlink() or H(src.read_bytes())!=d:
   raise Refusal('independent source SHA mismatch: '+rel)
 cert=json.loads(cert_file.read_bytes())
 if (cert.get('schema')!='FFBBP_B017_N25_NORMALIZED_CONTINUOUS_SOURCE_TRANSPORT_V1' or cert.get('status')!='PASS_SCOPED_ONLY'
     or cert.get('source_SHA256')!=PINNED or cert.get('classification')!='PRIVATE' or cert.get('claim')!='SOFT_ONLY'):
  raise Refusal('invalid N25 source-law/identity claim')
 protocol=json.loads((root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_text())
 matches={name:[x for x in protocol['cases'] if x.get('id')==name] for name in CASE_SHAS}
 if any(len(v)!=1 for v in matches.values()):raise Refusal('invalid model/observation cases')
 source=matches['C06_B1_unavailable_unscheduled'][0]
 if any(x[0]['model']!=source['model'] or x[0]['profile']!=source['profile'] for x in matches.values()):raise Refusal('C06/C08 incompatible source')
 base=source['model']['group']['base'];bridge=source['model'];profile=source['profile']
 if (base['max_live'],base['max_ever_born'],len(base['field_initial']),base['site_count'])!=(2,2,2,2):raise Refusal('wrong B017 caps')
 if any(v<=0 for v in (base['birth_site']+sum(base['motion_transition'],[]))):raise Refusal('invalid positive spatial premise')
 if any(v<=0 for p in source['model']['group']['beta_initial'] for v in p) or any(v<0 for v in source['model']['group']['persistence']):raise Refusal('invalid beta shape premise')
 rowfield=[base['field_initial']]+base['field_transition']
 fmass={str(i):sum(map(q,row),F(0)) for i,row in enumerate(rowfield)}
 if set(fmass.values())!={1+EPS}:raise Refusal('field rows not common normalization')
 if set(cert['source_field_row_sums_exact'].values())!={str(1+EPS)}:raise Refusal('certificate field mass changed')
 groupweights,hist,hists,n=structural_group_audit()
 if n!=cert['full_structural_group_rows_checked'] or hists!=cert['source_group_row_sums_counts_full_structural_support'] or hist!=cert['source_group_event_case_counts']:
  raise Refusal('group row analysis incorrect')
 # Independently verify 89 q2 reachable source row fingerprints from inherited N19;
 # the analytic 111-case matrix above is more general and W-independent.
 n19=json.loads((root/'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json').read_text())
 if len(n19['group_rows'])!=89:raise Refusal('N19 source group set incomplete')
 for row in n19['group_rows']:
  z=sum((q(float.fromhex(b['native_hex'])) for b in row['branches']),F(0))
  if z!=F(row['raw_sum_exact']) or z not in groupweights.values():raise Refusal('original source group-row evidence inconsistent')
 extrows=[]
 for r in bridge['extent_initial_by_site']:extrows.append(sum(map(q,r),F(0)))
 for stage in bridge['extent_transition_by_site']:
  for r in stage:extrows.append(sum(map(q,r),F(0)))
 if len(extrows)!=6 or min(extrows)!=1-EPS or max(extrows)!=1+EPS:raise Refusal('extent spectrum false')
 if set(map(F,cert['source_extent_row_sums_exact'].values()))!=set(extrows) or len(cert['source_extent_row_sums_exact'])!=6:
  raise Refusal('extent input not faithfully recorded')
 rp=profile['shared_state_probability']
 if q(float(1-rp))+2*q(float(rp/2))!=1:raise Refusal('nuisance source unnormalized')
 sensor_norm={}
 for sn,pr in profile['sensors'].items():
  sensor_norm[sn]=(q(pr['report_empty'])+q(float(1-pr['report_empty'])),q(pr['report_nonempty'])+q(float(1-pr['report_nonempty'])))
 if sensor_norm!={'A':(F(1),F(1)),'B':(F(1),F(1)+EPS)}:
  raise Refusal('source observation reporting normalizers changed')
 if cert.get('shared_nuisance_row_sum_exact')!='1' or cert.get('uniform_row_sum_radius_exact')!=str(EPS):
  raise Refusal('stored source nuisance/row radius changed')
 for sid,sums in sensor_norm.items():
  if cert['reporting_status_row_sums_exact'].get(sid)!={'empty':str(sums[0]),'nonempty':str(sums[1])}:
   raise Refusal('stored reporting source rows changed')
 n24=json.loads((root/'evidence/b017_n24/N24_COUNT_ONLY_COMPOSITION_CERTIFICATE.json').read_text())
 checks={}
 for name,found in matches.items():
  c=found[0]
  # The original complete opportunity model has two physical epochs.
  # Each B status in C06/C08 requires a source-defined exposure distinction.
  all_epochs=c['epochs']
  if len(all_epochs)!=2:raise Refusal('unexpected physical time horizon')
  # No dependence on the untrusted producer's counted source opportunity.
  count=0
  for x in all_epochs:
   # selected Gaussian opportunity is represented by base op status and a sidecar.
   marked=x['epoch']['opportunities']
   b_op=[y for y in marked if y['sensor_id']=='B']
   if len(b_op)!=1:raise Refusal('missing B observation')
   status='SCHEDULED_MISSING' if 'B' in x['scheduled_missing_sensors'] else b_op[0]['status']
   if status!='UNAVAILABLE':count+=1
  expected=1 if name.startswith('C06') else 2
  if count!=expected:raise Refusal('wrong C06/C08 opportunity status')
  lo=(F(1)-EPS)**4
  hi=(F(1)+EPS)**(6+count)
  tv=(hi-lo)/hi
  before=F(n24['cases'][name]['N24_native_D4_derived_count_to_phase14_continuous_count_tv_upper_exact'])
  raw_floor=F(n24['cases'][name]['phase14_ten_history_denominator_bounds'][0]);Fconst=(1+EPS)**2
  row=cert['cases'][name]
  if (row['scheduled_B_opportunities']!=count or F(row['source_row_path_ratio_min_after_field_cancellation_exact'])!=lo
      or F(row['source_row_path_ratio_max_after_field_cancellation_exact'])!=hi
      or F(row['uniform_raw_to_normalized_full_continuous_path_posterior_TV_upper_exact'])!=tv
      or F(row['N25_D4_to_normalized_continuous_COUNT_TV_upper_exact'])!=before+tv
      or row['N25_D4_to_normalized_continuous_COUNT_TV_strict_outward_17dp']!=ceiling(before+tv)
      or F(row['source_normalized_exact_real_observed_evidence_positive_lower_exact'])!=raw_floor/(Fconst*hi)):
   raise Refusal('independent normalized continuum bound/denominator mismatch')
  checks[name]={ 'reporting_B_count':count,'raw_normalized_posterior_TV_upper_exact':str(tv),'full_continuum_positive_evidence':True,'normalized_count_upper_outward_17dp':ceiling(before+tv)}
 if (cert.get('full_original_D4_continuous_joint_posterior_TV_certified') is not False
      or cert.get('source_factor_analytic_integral_premises_inherited_not_reproved') is not True
      or cert.get('native_continuous_Beta_real_function_error_certified') is not False
      or cert.get('original_2423_regressions_freshly_executed') is not False):
  raise Refusal('N25 false full-joint claim')
 return {'schema':'FFBBP_B017_N25_INDEPENDENT_NORMALIZATION_REVIEW_V1','claim':'SOFT_ONLY',
         'status':'PASS_SCOPED_ONLY','method':'FROZEN_DYADIC_RATIONAL_SOURCE_ROWS_AND_INDEPENDENT_BOUNDED_GROUP_COMBINATORICS',
         'certificate_sha256':H(cert_file.read_bytes()),'all_111_structural_group_cases_verified':n,
         'original_N19_group_rows_readback_verified':89,'case_results':checks,
         'no_full_joint_native_to_continuous_TV':True,
         'no_independent_source_analytic_integral_reproof':True}
