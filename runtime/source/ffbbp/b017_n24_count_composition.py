"""N24: source-scoped continuous-Beta TERMINAL COUNT composition.

No source probability law is altered. Source: immutable N21, N23, D24BQ,
Phase14 and N19 ZIPs. Precise limitations are in the N24 documentation.
"""
from __future__ import annotations
from decimal import Decimal, localcontext, ROUND_CEILING
from fractions import Fraction as Q
from pathlib import Path
from hashlib import sha256
import json, zipfile, stat

class Refusal(ValueError): pass

ARCHIVES={
    'N21':('FFBBP_B017_N21_ORIGINAL_D4_Q2_MARGINALS_ADD_ONLY_2026-10-27.zip','f0303b3f2cdfff1c75c116855d46677e81069daf761619fbc8ec76f8c3a09a8b'),
    'N23':('FFBBP_B017_N23_ISSUED_IDEAL_Q2_ADD_ONLY_2026-10-27.zip','d2b0490842413d8c8074185757e0c0de2ff2b5510c42a9b2f55a24b2172d85d8'),
    'BQ':('FFBBP_D24BQ_COMPLETE_SURVIVOR_SIXTEENTH_ADD_ONLY_2026-10-26.zip','90873aa71ca1fbcc6723e6c9f9469dd6e7e1072646f6a4ca1194f06bd60ec724'),
    'P14':('FFBBP_D24BT_PHASE14_PARENT_OCTANT_COUNT2_ADD_ONLY_2026-10-27.zip','60dfccf02bb55a0b4a5ed8fef6e42fddf56611e6c23f3437f3a527da043c6111'),
    'N19':('FFBBP_B017_N19_FULL_Q2_TRANSITION_ADD_ONLY_2026-10-27.zip','d5811d967a2d32131fc20c4e1be544bfbf5e6a6659bbbe50d92cf042c00792b6'),
}
PINNED={
 'N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json':'2fc1564d47dd279bfed4888c5a47cb4624092a1d53ee7260084ae6359ac16080',
 'N21_ORIGINAL_D4_NATIVE_REPLAY.json':'b280cd353f561faaf48cce26d6dec10883d622fa923450eb960c2263f43d37e8',
 'N23_SOURCE_ISSUED_TO_IDEAL_Q2_CERTIFICATE.json':'a18dc9e746500369598133f411ee87e3799fa501a0bffd01acb6d0ac59f2a151',
 'N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json':'480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec',
 'C06_B1_unavailable_unscheduled.D24BQ_CERT.json':'117e3b616eb78630d151dfc6ccd2114a1ed2e8519960fac634dc60806dc74175',
 'C08_B1_shift_minus025.D24BQ_CERT.json':'d5bd800d262ae39a806a4769d15a73ed03cac6c0dc8bd7ca35cfd1c61247bda0',
 'C06_B1_unavailable_unscheduled.D24BT_PHASE14_CERT.json':'2e52e2dafdb8df4794cafc6a36b78c36045cf3d2e48bc3a0ec663069bf885f50',
 'C08_B1_shift_minus025.D24BT_PHASE14_CERT.json':'3a3b177127283b993dd26ad299b766c589da60a975ff457dda4cd1fcd0dba6c1',
}
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
COUNT=(0,1,2,1,0,2,1,0,1,2)
COUNT2_UPPER=(False,False,True,False,False,True,False,False,False,True)
OBS={
 'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
 'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161',
}

def canon(data):return (json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()
def sha(b):return sha256(b).hexdigest()

def _archive(path,expected):
 p=Path(path)
 if not p.is_file() or p.is_symlink() or sha(p.read_bytes())!=expected:raise Refusal('N24 wrong immutable archive: '+str(p))
 with zipfile.ZipFile(p) as z:
  seen=set()
  for info in z.infolist():
   n=info.filename
   if n in seen or n.startswith('/') or '..' in n.split('/') or '\\' in n or ((info.external_attr>>16)&0o170000)==stat.S_IFLNK:
    raise Refusal('N24 duplicate/path traversal/symlink in immutable archive')
   seen.add(n)
 return p

def inputs(input_dir):
 roots={k:_archive(Path(input_dir)/v[0],v[1]) for k,v in ARCHIVES.items()}
 result={}
 for label,path in roots.items():
  with zipfile.ZipFile(path) as z:
   result[label]={}
   for name,dig in PINNED.items():
    matches=[n for n in z.namelist() if n.endswith('/'+name)]
    if len(matches)==1:
     payload=z.read(matches[0])
     if sha(payload)!=dig:raise Refusal('N24 source certificate identity mismatch: '+name)
     try: obj=json.loads(payload)
     except (ValueError,UnicodeError) as exc:raise Refusal('N24 malformed fixed JSON') from exc
     result[label][name]=obj
 return result

def outward17(fr):
 if fr<0:raise Refusal('negative N24 bound')
 with localcontext() as ctx:
  ctx.prec=100
  return format((Decimal(fr.numerator)/Decimal(fr.denominator)).quantize(Decimal('0.00000000000000001'),rounding=ROUND_CEILING),'f')

def certify(input_dir):
 data=inputs(input_dir)
 n21=data['N21']['N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json'];replay=data['N21']['N21_ORIGINAL_D4_NATIVE_REPLAY.json']
 n23=data['N23']['N23_SOURCE_ISSUED_TO_IDEAL_Q2_CERTIFICATE.json']
 n19=data['N19']['N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json']
 if n21['status']!='PASS_SCOPED_ONLY' or n23['status']!='PASS_SCOPED_ONLY' or n19['status']!='PASS_SCOPED_ONLY':raise Refusal('N24 inherited independent-scoped math not accepted')
 if n21['model_sha256']!=n23['model_sha256'] or n21['profile_sha256']!=n23['profile_sha256']:
  raise Refusal('N24 incompatible model or nuisance identity')
 if n21['protocol_sha256']!=n23['protocol_sha256']:raise Refusal('N24 incompatible observation protocol')
 # A nontrivial distinction: source issued rows need not be normalized.
 # N19's exact-real comparator normalizes FIELD, GROUP and EXTENT rows.
 if n19['exact_real_comparator_normalizes_source_dyadic_field_group_extent_and_gibbs_weights'] is not True:
  raise Refusal('N24 N23 normalization convention missing')
 if Q(n19['source_group_max_raw_row_mass_defect_exact'])!=Q(1,2**54):
  raise Refusal('N24 group-row mass defect changed')
 if not any(Q(r['row_sum_exact'])!=1 for r in n19['field_rows']+n19['extent_component_rows']):
  raise Refusal('N24 missing additional field/extent normalization distinction')
 output={}
 for case in CASES:
  bq=data['BQ'][case+'.D24BQ_CERT.json']
  phase=data['P14'][case+'.D24BT_PHASE14_CERT.json']
  c21=n21['cases'][case];c23=n23['cases'][case]
  if phase['case']!=case or bq['case']!=case or c23['original_observation_sha256']!=OBS[case] or c21['observation_sha256']!=OBS[case]:
   raise Refusal('N24 C06/C08 observation or source selection swapped')
  if phase['target_history']!='2_births_two_survive_no_late' or phase['active_count']!=2 or phase['active_endpoint']!='UPPER':raise Refusal('N24 changed active count or history')
  if bq['source_factor_interval_premises_inherited'] is not True or phase['source_factor_primitives_inherited_not_reproved'] is not True:raise Refusal('N24 lost inherited source-factor premises')
  if phase['full_native_fsum_lgamma_exp_log1p_gaussian_betaincinv_certificate'] is not False:raise Refusal('N24 cannot retrofit native source proof')
  q_bq=tuple(map(Q,bq['q2_count_comparator_exact']))
  if len(q_bq)!=3 or sum(q_bq)!=1 or min(q_bq)<=0:raise Refusal('N24 no normalized count comparator')
  m=c21['marginals']
  indexed_live=Q(m['posterior_live_binary64']['indexed_q2_exact_probability'])
  indexed_two=Q(m['posterior_two_binary64']['indexed_q2_exact_probability'])
  q_indexed=(1-indexed_live,indexed_live-indexed_two,indexed_two)
  if not q_indexed==q_bq:raise Refusal('N24 comparator identity is not exact')
  h=replay['cases'][case]['float_hex']
  native_live=Q(*float.fromhex(h['posterior_live_binary64']).as_integer_ratio())
  native_two=Q(*float.fromhex(h['posterior_two_binary64']).as_integer_ratio())
  if m['posterior_live_binary64']['original_native_hex']!=h['posterior_live_binary64'] or m['posterior_two_binary64']['original_native_hex']!=h['posterior_two_binary64']:
   raise Refusal('N24 native D4 replay hex differs')
  if not Q(0)<=native_two<=native_live<=Q(1):raise Refusal('N24 native derived count invalid')
  native=(1-native_live,native_live-native_two,native_two)
  differences=[abs(p-q) for p,q in zip(native,q_bq)]
  native_tv=max(differences)
  if native_tv != sum(differences)/2:raise Refusal('N24 three-category TV identity failed')
  history=tuple((Q(a),Q(b)) for a,b in phase['ten_history_mass_intervals_exact'])
  if len(history)!=10 or not all(0<a<=b for a,b in history):raise Refusal('N24 invalid ten-history source enclosure')
  lower=sum((a for a,b in history),Q(0));upper=sum((b for a,b in history),Q(0))
  if not 0<lower<=upper or lower!=Q(phase['common_evidence_lower_exact']) or upper!=Q(phase['common_evidence_upper_exact']):raise Refusal('N24 changed source denominator')
  upper2=sum((hi if count==2 else lo for (lo,hi),count in zip(history,COUNT)),Q(0))
  upper2den=sum((hi if count==2 else lo for (lo,hi),count in zip(history,COUNT)),Q(0))
  p2numer=sum((hi for (lo,hi),count in zip(history,COUNT) if count==2),Q(0))
  p2upper=p2numer/upper2den
  B=Q(phase['new_count_TV_upper_exact'])
  if p2upper-q_bq[2]!=B:raise Refusal('N24 inherited active upper TV not exact')
  if B<=0 or B>=1:raise Refusal('N24 invalid count-TV upper')
  composed=B+native_tv
  # Distinct bridge: indexed raw q2 -> exact-real normalized issued q2 -> N23 normalized ideal q2.
  # The first link is bounded using the N21 D4 event certificate, not asserted zero.
  source_norm_live=Q(m['posterior_live_binary64']['native_to_exact_real_issued_W_q2_upper'])
  source_norm_two=Q(m['posterior_two_binary64']['native_to_exact_real_issued_W_q2_upper'])
  indexed_native_live=abs(indexed_live-native_live)
  indexed_native_two=abs(indexed_two-native_two)
  raw_to_normal_issued=(source_norm_live+indexed_native_live)+(source_norm_two+indexed_native_two)
  normalized_issued_to_ideal=Q(c23['normalized_issued_to_ideal_q2_test_function_bound_exact'])
  raw_to_normal_ideal=raw_to_normal_issued+normalized_issued_to_ideal
  if not (0<raw_to_normal_issued<1 and 0<raw_to_normal_ideal<1):raise Refusal('N24 incompatible N23 normalization bridge')
  result={
   'case':case,'observation_sha256':OBS[case],
   'q2_from_D24BQ_exact':[str(t) for t in q_bq],
   'q2_from_N21_exact':[str(t) for t in q_indexed],
   'exact_q2_count_comparator_equality':True,
   'native_D4_hex':{'posterior_live_binary64':h['posterior_live_binary64'],'posterior_two_binary64':h['posterior_two_binary64']},
   'native_D4_derived_count_exact':[str(t) for t in native],
   'native_to_same_q2_count_tv_exact':str(native_tv),
   'phase14_continuous_to_indexed_q2_count_tv_upper_exact':str(B),
   'N24_native_D4_derived_count_to_phase14_continuous_count_tv_upper_exact':str(composed),
   'N24_strict_outward_17dp_upper':outward17(composed),
   'phase14_history_count2_upper_ratio_exact':str(p2upper),
   'phase14_ten_history_denominator_bounds':[str(lower),str(upper)],
   'separate_normalization_crosswalk':{
     'N19_native_group_max_row_sum_defect_exact':n19['source_group_max_raw_row_mass_defect_exact'],
     'N19_field_and_extent_raw_row_defects_present':True,
     'N23_exact_structural_comparator_normalizes_field_group_extent':True,
     'N23_ideal_normalized_q2_equal_to_phase14_raw_q2_without_error':False,
     'raw_indexed_q2_to_normalized_issued_q2_count_tv_upper_exact':str(raw_to_normal_issued),
     'normalized_issued_to_normalized_ideal_q2_tv_upper_exact':str(normalized_issued_to_ideal),
     'raw_indexed_q2_to_normalized_ideal_q2_count_tv_upper_exact':str(raw_to_normal_ideal),
     'phase14_continuous_to_normalized_ideal_q2_count_tv_upper_exact':str(B+raw_to_normal_ideal),
   },
   'phase14_inherited_nonzero_group_row_defect_preserved':True,
   'source_conditional_not_source_independent_physical_truth':True,
   'full_W_continuous_vs_atomic_q2_TV_not_certified':True,
   'continuous_first_live_W_means_not_certified':True,
  }
  output[case]=result
 return {
  'schema':'FFBBP_B017_N24_COUNT_ONLY_CONTINUOUS_COMPOSITION_V1',
  'classification':'PRIVATE','claim':'SOFT_ONLY','status':'PASS_SCOPED_ONLY',
  'scope':'DERIVED_ORIGINAL_D4_THREE_CATEGORY_TERMINAL_COUNT_VS_PHASE14_SOURCE_WEIGHTED_CONTINUOUS_BETA',
  'source_contract':'PHASE14_RAW_SOURCE_WEIGHTS_INCLUDING_ORIGINAL_FLOAT_ROW_MASS_DEFECTS',
  'source_factor_analytic_lemmas_inherited_not_reproved':True,
  'native_issued_to_raw_q2_count_compared_directly':True,
  'N23_exact_real_normalized_law_identically_phase14_raw_law':False,
  'normalization_difference_bounded_on_Q2_COUNT_ONLY':True,
  'continuous_normalized_generative_law_proved_equal_to_phase14_raw_law':False,
  'full_joint_posterior_TV_or_continuous_W_TV_certified':False,
  'scientific_sensor_calibration_or_real_world_actor_identification':False,
  'original_2423_dev50_full_regression_freshly_run':False,
  'original_backlog_B001_B068_full_exits_newly_qualified':0,
  'input_archives_sha256':{k:v[1] for k,v in ARCHIVES.items()},
  'cases':output,
 }
