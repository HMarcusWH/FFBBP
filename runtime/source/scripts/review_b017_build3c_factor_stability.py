#!/usr/bin/env python3
"""Independent stdlib-only reviewer for FFBBP Build3C exact-real q2 stability.

Does not import the Build3C generator, scipy, or ffbbp package. Recomputes
rational response/softmax/Janossy sensitivity bounds directly from source JSON
and checks the full evidence record, including all negative-claim flags.
This review is conditional on the frozen Build3B quantile-CDF certificates,
which MUST be independently replayed as a separate release check.
"""
from __future__ import annotations
import hashlib,json,sys
from fractions import Fraction as F
from pathlib import Path

SOURCE='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
CASES={
 'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
 'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161',
}
EXPECTED_MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
EXPECTED_PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
SOURCE_PARENT='58eb5bdebeff6d71bd5efa601f9bb6e34446f7642df5bec0ed3ba5c14af0cf12'
SCHEMA='FFBBP_B017_BUILD3C_Q2_EXACT_REAL_FACTOR_STABILITY_V1'
PARENT_SHAS={
 'C06_B1_unavailable_unscheduled': '3e0b9188eca16dccd20f1a8feeb81a15e2d4ec5ba2ff7c2cf81469bb91e31bf0',
 'C08_B1_shift_minus025': '11e14d173e58469ee943a113e9ff4bbce0cb1a012141d519a9a7151682f1bcc4',
}
BOOL_FALSE=('original_source_binary64_exp_softmax_gaussian_poisson_error_bounded',
            'complete_original_real_source_integrands_certified',
            'continuous_beta_quadrature_error_certified',
            'full_continuous_vs_atomized_W_TV_small',
            'global_joint_accuracy_established',
            'real_source_calibration_or_sensor_authentication_established',
            'github_or_lean_used','operational_claim_authorized')


def die(msg):raise ValueError('BUILD3C_INDEPENDENT_REFUSAL: '+msg)

def strict_load(data):
 def obj(pairs):
  d={}
  for key,val in pairs:
   if key in d:die('duplicate JSON keys')
   d[key]=val
  return d
 def bad(x):die('nonfinite numeric '+str(x))
 return json.loads(data,object_pairs_hook=obj,parse_constant=bad)

def binary(x):
 if type(x) not in (float,int):die('nonfinite or nonnumeric coefficient')
 return F.from_float(float(x))

def equal(actual, expected, label):
 if actual!=expected:die('incorrect/rehashed '+label)


def review(root:Path, output:Path):
 raw=(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()
 equal(hashlib.sha256(raw).hexdigest(),SOURCE,'original protocol SHA')
 protocol=strict_load(raw)
 docs=[];d=F(1,10**14)
 for case_id,sha in CASES.items():
  records=[x for x in protocol['cases'] if x['id']==case_id]
  if len(records)!=1:die('missing or duplicated D24R case')
  case=records[0];model=case['model'];group=model['group']['base'];profile=case['profile']
  if len(case['epochs'])!=2 or [x['epoch']['epoch'] for x in case['epochs']]!=[0,1]:die('two epochs required')
  if group['max_live']!=2 or group['max_ever_born']!=2 or group['site_count']!=2:die('bounded G shape changed')
  if len(group['field_values'])!=2 or len(group['field_values'][0])!=2 or len(group['field_values'][1])!=2:
   die('two-dimensional field required')
  if len(model['observation']['extent_covariances'])!=2 or len(model['observation']['site_centers'][0])!=1:die('bridge law shape changed')
  if case['epochs'][0]['scheduled_missing_sensors']!=['A'] or case['epochs'][1]['scheduled_missing_sensors']!=[]:die('scheduled mask changed')
  if [o['sensor_id'] for o in case['epochs'][0]['epoch']['opportunities']]!=['A','B'] or [o['sensor_id'] for o in case['epochs'][1]['epoch']['opportunities']]!=['A','B']:
   die('sensor order/source history changed')
  if case_id.startswith('C06'):
   if case['epochs'][1]['epoch']['opportunities'][1]['status']!='UNAVAILABLE':die('C06 unavailable changed')
  else:
   z=case['epochs'][1]['epoch']['opportunities'][1]
   if z['status']!='ACTIVE' or z['marks']!=[[-0.25]]:die('C08 marked source changed')
  parname=case_id+'_build3b_survivor_beta_certificate.json'
  parentraw=(root/'evidence/b017_build3b_stage'/parname).read_bytes()
  parent=strict_load(parentraw)
  equal(hashlib.sha256(parentraw).hexdigest(),PARENT_SHAS[case_id],'dev42 parent certificate hash')
  if (parent.get('case_id')!=case_id or parent.get('q2_survivor_coordinate_checks')!=16 or
      len(parent.get('survivor_node_certificates',[]))!=16 or len(parent.get('initial_node_certificates',[]))!=4 or
      F(parent['initial_beta_node_abs_error_upper'])>d or
      F(parent['parent_propagated_survivor_beta_abs_error_upper'])>d):die('ancestor quantile certificate invalid')
  obs=[tuple(binary(v) for v in row) for row in group['field_values']]
  L=max(sum(abs(x) for x in row) for row in obs)
  R=max(max(sum(max(x,F(0)) for x in row),-sum(min(x,F(0)) for x in row)) for row in obs)
  h=abs(binary(group['field_motion_gain']));k=abs(binary(model['field_return_gain']))
  if k*R>=1:die('geometric exp bound not applicable')
  qrate=k*L*d
  sp=2*2*h*L*d
  upper={}
  for sensor in ['A','B']:
   sensor_rate=[r for row in model['observation']['sensors'][sensor]['return_rates'] for r in row]
   if len(sensor_rate)!=4:die('non-four-state sensor')
   gamma=abs(binary(profile['sensors'][sensor]['relative_count_gain']))
   if gamma>=1:die('nonpositive common gain')
   upper[sensor]=2*max(binary(x) for x in sensor_rate)*(1+gamma)*qrate/(1-k*R)
  raw_evidence=output/(case_id+'_build3c_quantile_to_factor_stability.json')
  cert=strict_load(raw_evidence.read_bytes())
  for key,value in [('schema',SCHEMA),('classification','PRIVATE'),('claim','SOFT_ONLY'),('protocol_sha256',SOURCE),
                    ('model_sha256',EXPECTED_MODEL),('profile_sha256',EXPECTED_PROFILE),('observation_sha256',sha),
                    ('case_id',case_id),('comparison_space','SAME_Q2_INDEX_HISTORY_WITH_EXACT_REAL_DOWNSTREAM_FACTORS'),
                    ('input_quantile_abs_error_upper_exact',str(d)),('parent_source_quantile_certificate_sha256',hashlib.sha256(parentraw).hexdigest()),
                    ('max_living_entities',2),('physical_epochs',2),
                    ('response_l1_coefficient_bound_exact',str(L)),('response_absolute_magnitude_bound_exact',str(R)),
                    ('field_motion_gain_abs_exact',str(h)),('return_rate_gain_abs_exact',str(k)),
                    ('uniform_log_target_rate_delta_exact',str(qrate)),
                    ('exp_magnitude_geometric_majorant_exact',str(1/(1-k*R))),
                    ('sensor_max_intensity_delta_exact',{x:str(upper[x]) for x in ('A','B')}),
                    ('within_same_index_path_W_coordinate_error_upper_exact',str(d)),
                    ('all_frozen_q2_branch_shapes_covered_by_uniform_bound',True),
                    ('both_epochs_and_C06_C08_source_mask_semantics_preserved',True)]:equal(cert.get(key),value,key)
  for key in BOOL_FALSE:equal(cert.get(key),False,key)
  epoch_expected=[];E=F(0)
  for t,row in enumerate(case['epochs']):
   e=sp;terms=[]
   for op in row['epoch']['opportunities']:
    s=op['sensor_id'];n=len(op['marks']);status='SCHEDULED_MISSING' if s in row['scheduled_missing_sensors'] else op['status']
    if status=='UNAVAILABLE':
     if n:die('unavailable sensor had marks')
     multiplier=F(0);value=F(0)
    elif status=='SCHEDULED_MISSING':
     if n:die('missing sensor had marks')
     p=profile['sensors'][s];a=binary(p['report_empty']);b=binary(p['report_nonempty'])
     floor=min(1-a,1-b)
     if floor<=0:die('nonpositive report mixture')
     multiplier=abs(a-b)/floor;value=multiplier*upper[s]
    elif status=='ACTIVE':
     if n>1:die('beyond marked frozen case')
     multiplier=F(1);value=upper[s]+n*qrate
     report=profile['sensors'][s]['report_nonempty' if n else 'report_empty']
     if binary(report)<=0:die('zero observed report probability')
    else:die('unexpected sensor status')
    e+=value
    terms.append({'sensor_id':s,'status':status,'observed_marks':n,
                  'max_intensity_delta':str(upper[s]),'missing_or_active_log_multiplier':str(multiplier),
                  'marked_rate_log_term':str(n*qrate),'conditional_log_emission_error_bound':str(value)})
   E+=e
   epoch_expected.append({'physical_epoch':t,'spatial_log_row_error_bound':str(sp),
                          'sensors':terms,'combined_epoch_log_error_bound':str(e)})
  if 2*E>=1 or E<=0:die('normalization control vacuous')
  equal(cert.get('epoch_factor_budgets'),epoch_expected,'per-source factor budget')
  equal(cert.get('full_indexed_path_log_mass_ratio_abs_bound_exact'),str(E),'global path budget')
  equal(cert.get('indexed_finite_q2_posterior_TV_quantile_only_upper_exact'),str(E/(1-2*E)),'normalized TV bound')
  equal(cert.get('indexed_finite_q2_evidence_relative_error_quantile_only_upper_exact'),str(E/(1-E)),'evidence factor bound')
  equal(cert.get('full_indexed_path_bounded_metric_W1_quantile_only_upper_exact'),str(min(F(1),d+E/(1-2*E))),'W1 stability')
  docs.append({'case_id':case_id,'envelope_exact':str(E), 'posterior_indexed_TV_bound':str(E/(1-2*E))})
 idxraw=(output/'BUILD3C_EVIDENCE_INDEX.json').read_bytes(); idx=strict_load(idxraw)
 if idx.get('schema')!='FFBBP_B017_BUILD3C_EVIDENCE_INDEX_V1' or idx.get('handling')!='PRIVATE' or idx.get('claim')!='SOFT_ONLY' or idx.get('source_dev42_archive_sha256')!=SOURCE_PARENT:die('invalid evidence index')
 if len(idx.get('cases',[]))!=2:die('missing indexed cases')
 for item in idx['cases']:
  case=item['case_id'];name=case+'_build3c_quantile_to_factor_stability.json'
  if case not in CASES or item.get('file')!=name:die('unknown indexed case')
  if item.get('sha256')!=hashlib.sha256((output/name).read_bytes()).hexdigest():die('rehashed evidence file mismatch')
  if item.get('indexed_path_TV_quantile_only_upper_exact')!=str(next(F(x['posterior_indexed_TV_bound']) for x in docs if x['case_id']==case)):die('indexed TV changed')
 for key in ('binary64_exp_softmax_and_gaussian_numeric_error_certified','continuous_Beta_quadrature_error_certified',
             'global_joint_posterior_accuracy_established','operational_authorization'):
  if idx.get(key) is not False:die('unearned promotion '+key)
 if idx.get('proof_scope')!='ONLY_Q2_QUANTILE_TO_EXACT_REAL_FACTOR_STABILITY':die('wrong scope')
 return docs

if __name__=='__main__':
 if len(sys.argv) not in (2,3):die('usage: python reviewer.py SOURCE_ROOT [EVIDENCE_DIR]')
 root=Path(sys.argv[1]);out=Path(sys.argv[2]) if len(sys.argv)==3 else root/'evidence/b017_build3c_stage'
 print(json.dumps({'result':'PASS','cases':review(root,out)},sort_keys=True))
