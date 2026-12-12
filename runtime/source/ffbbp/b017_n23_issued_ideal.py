"""N23: finite-q2 source-issued to ideal inverse-CDF nodes, pathwise bound.

PRIVATE / SOFT_ONLY; rigor is conditional on source-pinned generative
factorization, the N16 independent inverse-CDF proof and N21/N22 numerical
certificates. This is NOT continuous-vs-discrete W TV, source authenticity, or
end-to-end empirical/mechanism assurance.
"""
from __future__ import annotations
import hashlib, json
from fractions import Fraction as Q
from pathlib import Path
from .common import Refusal,digest
from .b017_build3_source_bounds import admitted_case,MODEL,PROFILE,PROTOCOL_SHA,CASE_SHAS

SCHEMA='FFBBP_B017_N23_ISSUED_TO_IDEAL_Q2_NODES_V1'
N22_PARENT_SHA='6031d6e664cb026c07bcd114bb576339b9dd77edd49966177a78fbca026ec7fd'
BUILD3I3_SHA='df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5'
ETA=Q(1,10**14)
SOURCE_LOCK={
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

def canonical(o):
 return (json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def r(x):
 if type(x) is float:return Q.from_float(x)
 return Q(float(x)) if hasattr(x,'dtype') else Q(x)
def read_locked(root,p):
 raw=(root/p).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=SOURCE_LOCK[p]:raise Refusal('N23 source SHA mismatch: '+p)
 return json.loads(raw)
def preflight(root):
 root=Path(root)
 for p,h in SOURCE_LOCK.items():
  q=root/p
  if not q.is_file() or hashlib.sha256(q.read_bytes()).hexdigest()!=h:
   raise Refusal('N23 source/model/evidence source SHA mismatch '+p)
 from tools.verify_b017_n16_independent import review as n16_review
 n16=n16_review(root,root/'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json')
 if n16['result']!='PASS_SCOPED_ONLY':raise Refusal('N16 source-issued/ideal node proof failed')
 cert16=read_locked(root,'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json')
 if cert16.get('parent_error_upper_exact')!=str(ETA) or cert16.get('survivor_error_upper_exact')!=str(ETA) or cert16.get('total_unique_scalar_beta_inverse_checks')!=20:
  raise Refusal('missing N16 proof of all inherited parent/child node radii')
 n21=read_locked(root,'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json')
 n22=read_locked(root,'evidence/b017_n22/N22_NATIVE_D4_FIRST_LIVE_W_CERTIFICATE.json')
 if (n21.get('status')!='PASS_SCOPED_ONLY' or n22.get('status')!='PASS_SCOPED_ONLY'
     or n22.get('source_issued_q2_W_nodes_only') is not True
     or n21.get('full_joint_trajectory_group_field_TV_certified') is not False
     or n22.get('continuous_Beta_integration_certified') is not False):
  raise Refusal('N21/N22 predecessor scope altered')
 return n21,n22

def validate_model(root):
 protocol=Path(root)/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 named=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
 args=[admitted_case(protocol,c) for c in named]
 for (_,m,p,epochs),name in zip(args,named):
  if (m.model_digest!=MODEL or digest(p.to_dict())!=PROFILE or len(epochs)!=2 or
      len(p.sensors)!=2 or m.group.base.max_live!=2 or m.group.base.max_ever_born!=2 or
      len(m.group.beta_initial)!=2 or m.group.persistence!=(9.,8.)):
   raise Refusal('N23 frozen source/model/support identity mismatch')
  masks=tuple(tuple((o.sensor_id,e.status(o.sensor_id),tuple(o.marks)) for o in e.epoch.opportunities)
              for e in epochs)
  s0=dict((sensor,(status,marks)) for sensor,status,marks in masks[0]); s1=dict((sensor,(status,marks)) for sensor,status,marks in masks[1])
  if s0!={'A':('SCHEDULED_MISSING',()),'B':('ACTIVE',())} or s1['A']!=('ACTIVE',()):
   raise Refusal('N23 source selection/status masks changed')
  if s1['B'] != (('UNAVAILABLE',()) if name.startswith('C06') else ('ACTIVE',((-0.25,),))):
   raise Refusal('N23 original C06/C08 sensor/status/mark mismatch')
 if args[0][1].to_dict()!=args[1][1].to_dict() or args[0][2].to_dict()!=args[1][2].to_dict():
  raise Refusal('N23 expects same frozen model and nuisance across the two observations')
 model=args[0][1];prof=args[0][2]; b=model.group.base
 if (b.site_count!=2 or tuple(b.birth_site)!=(.5,.5) or tuple(tuple(x) for x in b.motion_transition)!=((.8,.2),(.25,.75)) or
     tuple(tuple(x) for x in b.field_values)!=((-1.,.5),(.75,-.5)) or b.field_motion_gain!=.2 or
     model.field_return_gain!=.25):raise Refusal('N23 full source geometric factor contract changed')
 for sid in ('A','B'):
  cat=model.observation.sensors[sid]
  if min(r(v) for v in cat['rates'])<=0 or r(cat['clutter_rate'])<=0:
   raise Refusal('N23 positive Janossy support required')
  if len(cat['rates'])!=4 or any(len(cat[z])!=4 for z in ('means','covariances')):
   raise Refusal('N23 Gaussian source rate/mark support changed')
 return args,model,prof

def produce(root):
 root=Path(root);n21,n22=preflight(root);args,m,p=validate_model(root)
 b=m.group.base
 fsum=max(sum(abs(r(x)) for x in row) for row in b.field_values)
 response_delta=fsum*ETA
 motion_gain=abs(r(b.field_motion_gain));return_gain=abs(r(m.field_return_gain))
 if response_delta<=0 or return_gain*fsum>=1:raise Refusal('N23 exp uniform rational bound unavailable')
 rate_log_shift=return_gain*response_delta
 # exp(|g_return| * |response(W)|) <= 1/(1-|g_return|*max |response|)
 exp_uniform=1/(1-return_gain*fsum)
 nmax=Q(b.max_live)
 # spatial normalized-softmax log p changes by <=2 max |delta score| per epoch
 per_epoch_spatial_log=2*nmax*motion_gain*response_delta
 two_epoch_spatial=2*per_epoch_spatial_log
 rates={}
 for sid in ('A','B'):
  rate_max=max(map(r,m.observation.sensors[sid]['rates']))
  signed_gain=1+r(p.sensors[sid].relative_count_gain)
  max_target_rate=rate_max*signed_gain*exp_uniform
  rates[sid]={'max_target_rate_exact':str(max_target_rate),'max_count_intensity_log_difference_exact':str(nmax*max_target_rate*rate_log_shift)}
 report=p.sensors['A']
 missing_a=1-r(report.report_nonempty);missing_b=1-r(report.report_empty)
 if min(missing_a,missing_b)<=0:raise Refusal('N23 missing-report factor lacks uniform positive floor')
 missing_lip=abs(missing_b-missing_a)/min(missing_a,missing_b)
 empty_A=nmax*Q(rates['A']['max_target_rate_exact'])*rate_log_shift
 empty_B=nmax*Q(rates['B']['max_target_rate_exact'])*rate_log_shift
 # t0: A scheduled missing, B active empty; t1: A active empty and B either absent or marked one return.
 shared_t0=missing_lip*empty_A+empty_B
 case_rows={};delta=Q(n21['source_unormalized_path_mass_delta_upper_exact'])
 if not 0<delta<Q(1,100000):raise Refusal('N21 source-native error budget missing')
 for name in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'):
  b1=Q(0) if name.startswith('C06') else empty_B+rate_log_shift
  log_mass=two_epoch_spatial+shared_t0+empty_A+b1
  if not 0<2*log_mass<1:raise Refusal('N23 normalization log-ratio budget invalid')
  tv=2*log_mass/(1-2*log_mass)  # e^(2B)-1 <= 2B/(1-2B) for 2B<1
  c21=n21['cases'][name];c22=n22['cases'][name]
  zi=Q(c21['exact_indexed_positive_evidence']);ai=Q(c22['exact_positive_first_live_unnormalized_denominator'])
  if min(zi,ai)<=delta:raise Refusal('N23 cannot prove ideal-q2 positive evidence or live denominator')
  floorz=(1-log_mass)*(zi-delta)
  floora=(1-log_mass)*(ai-delta)
  ev={key:{'native_to_ideal_inverse_q2_upper_exact':str(Q(row['native_to_exact_real_issued_W_q2_upper'])+tv),
           'original_native_to_issued_q2_upper_exact':row['native_to_exact_real_issued_W_q2_upper']}
      for key,row in sorted(c21['marginals'].items())}
  means={str(row['axis']):{
     'native_to_ideal_inverse_q2_upper_exact':str(Q(row['native_D4_to_exact_real_issued_W_q2_bound'])+tv+ETA),
     'native_to_issued_q2_upper_exact':row['native_D4_to_exact_real_issued_W_q2_bound']}
      for row in c22['posterior_W_first_live_means_issued_q2']}
  case_rows[name]={
   'original_observation_sha256':CASE_SHAS[name],
   'spatial_log_ratio_upper_exact':str(two_epoch_spatial),
   'epoch0_nuisance_joint_log_ratio_upper_exact':str(shared_t0),
   'epoch1_A_empty_log_ratio_upper_exact':str(empty_A),
   'epoch1_B_log_ratio_upper_exact':str(b1),
   'path_log_mass_ratio_upper_exact':str(log_mass),
   'normalized_issued_to_ideal_q2_test_function_bound_exact':str(tv),
   'normalized_issued_to_ideal_q2_test_function_bound_display':float(tv),
   'source_issued_q2_exact_indexed_evidence':str(zi),
   'ideal_q2_evidence_strict_positive_floor_exact':str(floorz),
   'ideal_q2_first_live_denominator_strict_positive_floor_exact':str(floora),
   'four_original_D4_event_marginal_bounds':ev,
   'two_original_D4_first_live_W_mean_bounds':means,
   'worst_native_event_bound_display':max(float(Q(r['native_to_ideal_inverse_q2_upper_exact'])) for r in ev.values()),
   'worst_native_first_live_W_bound_display':max(float(Q(r['native_to_ideal_inverse_q2_upper_exact'])) for r in means.values())}
 return {
  'schema':SCHEMA,'status':'PASS_SCOPED_ONLY','classification':'PRIVATE','claim':'SOFT_ONLY',
  'N22_immutable_parent_sha256':N22_PARENT_SHA,'BUILD3I3_immutable_sibling_sha256':BUILD3I3_SHA,
  'model_sha256':MODEL,'profile_sha256':PROFILE,'protocol_sha256':PROTOCOL_SHA,'source_sha256':SOURCE_LOCK,
  'N16_birth_scalar_inverse_CDF_checks':4,'N16_survivor_scalar_inverse_CDF_checks':16,
  'N16_uniform_parent_and_survivor_node_radius_exact':str(ETA),
  'finite_q2_bijection':'IDENTICAL_SOURCE_PHYSICAL_HISTORY_AND_QUADRATURE_NODE_INDEX_SUPPORT',
  'site_and_group_structures':'EXACT_REAL_NORMALIZED_SOURCE_COMPARATOR; RAW_NATIVE_GROUP_DEFECT_PRESERVED_IN_N19',
  'field_response_max_l1_exact':str(fsum),
  'response_delta_upper_exact':str(response_delta),
  'return_log_rate_delta_upper_exact':str(rate_log_shift),
  'exp_rate_uniform_upper_exact':str(exp_uniform),
  'per_epoch_spatial_log_ratio_upper_exact':str(per_epoch_spatial_log),
  'two_epoch_spatial_log_ratio_upper_exact':str(two_epoch_spatial),
  'rate_bounds_by_sensor':rates,
  'scheduled_missing_A_log_intensity_sensitivity_exact':str(missing_lip),
  'N21_inherited_source_native_path_delta_exact':str(delta),
  'cases':case_rows,
  'continuous_Beta_vs_finite_q2_certified':False,
  'full_joint_continuous_W_TV_certified':False,
  'arbitrary_observation_or_population_size_certified':False,
  'physical_mechanism_identification_or_operational_authority':False,
  'native_summation_error_added_again':False,
 }
