"""N23 independent exact-rational pathwise-Lipschitz review.

Recreates source/sensor sensitivity from a different decomposition; never
imports the N23 producer nor its constants/helper functions.
"""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from fractions import Fraction
from ffbbp.common import Refusal,digest
from ffbbp.b017_build3_source_bounds import admitted_case,MODEL,PROFILE,PROTOCOL_SHA,CASE_SHAS
from tools.verify_b017_n16_independent import review as verify_n16

PINS={
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/b017_native_beta_n16.py':'13d79fa644915431d8c669be50a4343b04232d5ff36ff7aef20762dec33b2900',
 'tools/verify_b017_n16_independent.py':'3ef35f8a489fe7c56a0e9822c51b9c407bd2bd7db9c1968fa839c5c15d290787',
 'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json':'cf8b45948dc0211493506bc15a9a6466f858c13ad31f5ae6f7b2176b1f74c305',
 'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json':'2fc1564d47dd279bfed4888c5a47cb4624092a1d53ee7260084ae6359ac16080',
 'evidence/b017_n22/N22_NATIVE_D4_FIRST_LIVE_W_CERTIFICATE.json':'4ecdf5fc81a28efc9711867df062ed5af621b3b52cd9b10467b7258f5eeb816c',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0',
}
CASE_KEYS=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
def q(x):return Fraction.from_float(float(x)) if not isinstance(x,Fraction) else x

def read_canonical(p):
 raw=Path(p).read_bytes()
 def unique(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise Refusal('N23 duplicate JSON key')
   d[k]=v
  return d
 try: o=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda t: (_ for _ in ()).throw(Refusal('N23 non-finite number')))
 except (UnicodeDecodeError,ValueError,json.JSONDecodeError) as e: raise Refusal('N23 malformed certificate') from e
 if (json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')!=raw:
  raise Refusal('N23 noncanonical certificate')
 return o

def review(root,certificate):
 root=Path(root);c=read_canonical(certificate)
 if c.get('schema')!='FFBBP_B017_N23_ISSUED_TO_IDEAL_Q2_NODES_V1' or c.get('status')!='PASS_SCOPED_ONLY' or c.get('claim')!='SOFT_ONLY' or c.get('classification')!='PRIVATE':
  raise Refusal('N23 certificate scope/schema mismatch')
 for k in ('continuous_Beta_vs_finite_q2_certified','full_joint_continuous_W_TV_certified',
           'arbitrary_observation_or_population_size_certified','physical_mechanism_identification_or_operational_authority',
           'native_summation_error_added_again'):
  if c.get(k) is not False:raise Refusal('N23 forbidden claim promotion '+k)
 if c.get('N22_immutable_parent_sha256')!='6031d6e664cb026c07bcd114bb576339b9dd77edd49966177a78fbca026ec7fd' or c.get('BUILD3I3_immutable_sibling_sha256')!='df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5':
  raise Refusal('N23 parent identity mismatch')
 if c.get('source_sha256')!=PINS or c.get('model_sha256')!=MODEL or c.get('profile_sha256')!=PROFILE or c.get('protocol_sha256')!=PROTOCOL_SHA:
  raise Refusal('N23 source/model/protocol identity mismatch')
 for name,expected in PINS.items():
  f=root/name
  if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=expected:
   raise Refusal('N23 independent source SHA refusal '+name)
 n16=read_canonical(root/'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json')
 if (verify_n16(root,root/'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json')['result']!='PASS_SCOPED_ONLY' or
     n16.get('total_unique_scalar_beta_inverse_checks')!=20 or n16.get('parent_error_upper_exact')!='1/100000000000000' or
     n16.get('survivor_error_upper_exact')!='1/100000000000000'):
  raise Refusal('N23 upstream source/ideal parent-child Beta inverse proof incomplete')
 node_step=Fraction(n16['parent_error_upper_exact'])
 if c.get('N16_uniform_parent_and_survivor_node_radius_exact')!=str(node_step) or c.get('N16_birth_scalar_inverse_CDF_checks')!=4 or c.get('N16_survivor_scalar_inverse_CDF_checks')!=16:
  raise Refusal('N23 node coverage/radius forged')
 src=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 orig21=read_canonical(root/'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json')
 orig22=read_canonical(root/'evidence/b017_n22/N22_NATIVE_D4_FIRST_LIVE_W_CERTIFICATE.json')
 if orig21['status']!='PASS_SCOPED_ONLY' or orig22['status']!='PASS_SCOPED_ONLY' or orig22['continuous_Beta_integration_certified'] is not False:
  raise Refusal('N23 original native-source budget/referent mismatch')
 delta=Fraction(orig21['source_unormalized_path_mass_delta_upper_exact'])
 if c.get('N21_inherited_source_native_path_delta_exact')!=str(delta):raise Refusal('N23 inherited path delta changed')
 if c.get('finite_q2_bijection')!='IDENTICAL_SOURCE_PHYSICAL_HISTORY_AND_QUADRATURE_NODE_INDEX_SUPPORT':raise Refusal('N23 path index mismatch')
 if c.get('site_and_group_structures')!='EXACT_REAL_NORMALIZED_SOURCE_COMPARATOR; RAW_NATIVE_GROUP_DEFECT_PRESERVED_IN_N19':raise Refusal('N23 group source normalization claim mismatch')
 case_values={};registered_models=[];registered_profiles=[]
 for label in CASE_KEYS:
  _,model,profile,epoch=admitted_case(src,label)
  registered_models.append(model);registered_profiles.append(profile)
  b=model.group.base
  if model.model_digest!=MODEL or digest(profile.to_dict())!=PROFILE or b.site_count!=2 or b.max_live!=2 or b.max_ever_born!=2 or len(epoch)!=2:
   raise Refusal('N23 invalid source configuration')
  if b.field_values!=((-1.,.5),(.75,-.5)) or b.field_motion_gain!=.2 or model.field_return_gain!=.25:
   raise Refusal('N23 invalid geometry/return factor domain')
  expected=[('A','SCHEDULED_MISSING'),('B','ACTIVE')]
  if [(o.sensor_id,epoch[0].status(o.sensor_id)) for o in epoch[0].epoch.opportunities]!=expected:
   raise Refusal('N23 epoch0 co-timed status changed')
  s1={o.sensor_id:(epoch[1].status(o.sensor_id),tuple(o.marks)) for o in epoch[1].epoch.opportunities}
  if s1['A']!=('ACTIVE',()) or s1['B']!=(('UNAVAILABLE',()) if label.startswith('C06') else ('ACTIVE',((-0.25,),))):
   raise Refusal('N23 epoch1 availability/mark changed')
  for sid in ('A','B'):
   sc=model.observation.sensors[sid]
   if len(sc['rates'])!=4 or q(sc['clutter_rate'])<=0 or min(map(q,sc['rates']))<=0:raise Refusal('N23 positive original observation rates required')
  # Independent proof route: sum absolute coordinate sensitivities separately.
  max_per_agent=max(sum(abs(q(f)) for f in field) for field in b.field_values)
  wdisp=sum([node_step*abs(q(v)) for v in max(b.field_values,key=lambda field:sum(abs(q(x)) for x in field))],Fraction())
  e_motion=q(b.field_motion_gain)*wdisp
  spatial_path=sum(2*b.max_live*e_motion for _ in epoch)  # two normalized softmaxes
  shift=q(model.field_return_gain)*wdisp
  cap_arg=q(model.field_return_gain)*max_per_agent
  if not 0<cap_arg<1:raise Refusal('N23 unsupported exponential envelope')
  # Every rate exponential is <= sum_{n>=0} x^n <= 1/(1-x).
  ex_cap=1/(1-cap_arg)
  count_lip={}
  for sid in ('A','B'):
   sc=model.observation.sensors[sid]
   max_lambda=max(q(x) for x in sc['rates'])*ex_cap*(1+q(profile.sensors[sid].relative_count_gain))
   count_lip[sid]=b.max_live*max_lambda*shift
  miss=profile.sensors['A']
  no_report_if_nonempty=1-q(miss.report_nonempty)
  no_report_if_empty=1-q(miss.report_empty)
  if no_report_if_nonempty<=0 or no_report_if_empty<=0:raise Refusal('N23 invalid reporting support')
  missing_log_factor=abs(no_report_if_nonempty-no_report_if_empty)/min(no_report_if_nonempty,no_report_if_empty)
  first_epoch=missing_log_factor*count_lip['A']+count_lip['B']
  last_A=count_lip['A']
  last_B=Fraction() if label.startswith('C06') else count_lip['B']+shift
  sumlog=spatial_path+first_epoch+last_A+last_B
  if not 0<2*sumlog<1:raise Refusal('N23 cannot use rational exponential majorant')
  total_bound=2*sumlog/(1-2*sumlog)
  p=orig21['cases'][label];t=orig22['cases'][label]
  z_index=Fraction(p['exact_indexed_positive_evidence']);a_index=Fraction(t['exact_positive_first_live_unnormalized_denominator'])
  if min(z_index,a_index)<=delta:raise Refusal('N23 no positive evidence floor')
  normal_floor=(1-sumlog)*(z_index-delta)
  alive_floor=(1-sumlog)*(a_index-delta)
  ref=c['cases'].get(label)
  if not isinstance(ref,dict) or ref.get('original_observation_sha256')!=CASE_SHAS[label]:raise Refusal('N23 result case identity wrong')
  exact_values={'spatial_log_ratio_upper_exact':spatial_path,
        'epoch0_nuisance_joint_log_ratio_upper_exact':first_epoch,
        'epoch1_A_empty_log_ratio_upper_exact':last_A,
        'epoch1_B_log_ratio_upper_exact':last_B,
        'path_log_mass_ratio_upper_exact':sumlog,
        'normalized_issued_to_ideal_q2_test_function_bound_exact':total_bound,
        'source_issued_q2_exact_indexed_evidence':z_index,
        'ideal_q2_evidence_strict_positive_floor_exact':normal_floor,
        'ideal_q2_first_live_denominator_strict_positive_floor_exact':alive_floor}
  for field,value in exact_values.items():
   if ref.get(field)!=str(value):raise Refusal('N23 independent bound/denominator mismatch: '+field)
  if ref.get('normalized_issued_to_ideal_q2_test_function_bound_display')!=float(total_bound):raise Refusal('N23 display mismatch')
  if set(ref['four_original_D4_event_marginal_bounds'])!=set(p['marginals']) or set(ref['two_original_D4_first_live_W_mean_bounds'])!={'0','1'}:
   raise Refusal('N23 derived event/first-live mean target missing')
  for event,source in p['marginals'].items():
   trow=ref['four_original_D4_event_marginal_bounds'][event]
   if trow.get('original_native_to_issued_q2_upper_exact')!=source['native_to_exact_real_issued_W_q2_upper'] or Fraction(trow['native_to_ideal_inverse_q2_upper_exact'])!=Fraction(source['native_to_exact_real_issued_W_q2_upper'])+total_bound:
    raise Refusal('N23 mathematical event transport incorrect')
  for wt in t['posterior_W_first_live_means_issued_q2']:
   drow=ref['two_original_D4_first_live_W_mean_bounds'][str(wt['axis'])]
   if drow.get('native_to_issued_q2_upper_exact')!=wt['native_D4_to_exact_real_issued_W_q2_bound'] or Fraction(drow['native_to_ideal_inverse_q2_upper_exact'])!=Fraction(wt['native_D4_to_exact_real_issued_W_q2_bound'])+total_bound+node_step:
    raise Refusal('N23 mathematical W transport incorrect')
  if ref['worst_native_event_bound_display']!=max(float(Fraction(t['native_to_ideal_inverse_q2_upper_exact'])) for t in ref['four_original_D4_event_marginal_bounds'].values()) or ref['worst_native_first_live_W_bound_display']!=max(float(Fraction(t['native_to_ideal_inverse_q2_upper_exact'])) for t in ref['two_original_D4_first_live_W_mean_bounds'].values()):
   raise Refusal('N23 worst bound summaries wrong')
  case_values[label]=str(total_bound)
 if registered_models[0].to_dict()!=registered_models[1].to_dict() or registered_profiles[0].to_dict()!=registered_profiles[1].to_dict():raise Refusal('N23 co-timed model mismatch')
 if c.get('field_response_max_l1_exact')!=str(max_per_agent) or c.get('response_delta_upper_exact')!=str(wdisp) or c.get('return_log_rate_delta_upper_exact')!=str(shift) or c.get('exp_rate_uniform_upper_exact')!=str(ex_cap) or c.get('two_epoch_spatial_log_ratio_upper_exact')!=str(spatial_path):
  raise Refusal('N23 global coefficient mismatch')
 if c.get('scheduled_missing_A_log_intensity_sensitivity_exact')!=str(missing_log_factor):raise Refusal('N23 reporting derivative mismatch')
 for sid in ('A','B'):
  data=c['rate_bounds_by_sensor'][sid]
  expected_max=max(q(x) for x in registered_models[0].observation.sensors[sid]['rates'])*ex_cap*(1+q(registered_profiles[0].sensors[sid].relative_count_gain))
  if data.get('max_target_rate_exact')!=str(expected_max) or data.get('max_count_intensity_log_difference_exact')!=str(2*expected_max*shift):
   raise Refusal('N23 sensor-specific intensity bound mismatch')
 return {'schema':'FFBBP_B017_N23_INDEPENDENT_PATH_LIPSCHITZ_REVIEW_V1',
         'status':'PASS_SCOPED_ONLY','classification':'PRIVATE','claim':'SOFT_ONLY',
         'N16_independent_birth_and_survivor_proof':'20/20',
         'frozen_cases':case_values,
         'case_count':2,'event_marginal_count':8,'first_live_W_mean_count':4,
         'exact_rational_bound_comparison':True,'strict_positive_evidence_and_conditional_denominator':True,
         'no_full_continuous_W_TV_or_external_claims':True,
         'certificate_sha256':hashlib.sha256(Path(certificate).read_bytes()).hexdigest()}
