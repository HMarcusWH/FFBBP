"""Independently recompute N24, including 2 x 1024 ten-history corners.

Uses no N24 producer/module. Archive inputs and certificate bytes are pinned.
"""
from __future__ import annotations
from fractions import Fraction as F
from decimal import Decimal,ROUND_CEILING,localcontext
from hashlib import sha256
from itertools import product
from pathlib import Path
import zipfile,json,struct

ARCHIVE_SHA={
 'N21':('FFBBP_B017_N21_ORIGINAL_D4_Q2_MARGINALS_ADD_ONLY_2026-10-27.zip','f0303b3f2cdfff1c75c116855d46677e81069daf761619fbc8ec76f8c3a09a8b'),
 'N23':('FFBBP_B017_N23_ISSUED_IDEAL_Q2_ADD_ONLY_2026-10-27.zip','d2b0490842413d8c8074185757e0c0de2ff2b5510c42a9b2f55a24b2172d85d8'),
 'BQ':('FFBBP_D24BQ_COMPLETE_SURVIVOR_SIXTEENTH_ADD_ONLY_2026-10-26.zip','90873aa71ca1fbcc6723e6c9f9469dd6e7e1072646f6a4ca1194f06bd60ec724'),
 'P14':('FFBBP_D24BT_PHASE14_PARENT_OCTANT_COUNT2_ADD_ONLY_2026-10-27.zip','60dfccf02bb55a0b4a5ed8fef6e42fddf56611e6c23f3437f3a527da043c6111'),
 'N19':('FFBBP_B017_N19_FULL_Q2_TRANSITION_ADD_ONLY_2026-10-27.zip','d5811d967a2d32131fc20c4e1be544bfbf5e6a6659bbbe50d92cf042c00792b6')
}
FILE_SHA={
 'N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json':'2fc1564d47dd279bfed4888c5a47cb4624092a1d53ee7260084ae6359ac16080',
 'N21_ORIGINAL_D4_NATIVE_REPLAY.json':'b280cd353f561faaf48cce26d6dec10883d622fa923450eb960c2263f43d37e8',
 'N23_SOURCE_ISSUED_TO_IDEAL_Q2_CERTIFICATE.json':'a18dc9e746500369598133f411ee87e3799fa501a0bffd01acb6d0ac59f2a151',
 'N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json':'480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec',
 'C06_B1_unavailable_unscheduled.D24BQ_CERT.json':'117e3b616eb78630d151dfc6ccd2114a1ed2e8519960fac634dc60806dc74175',
 'C08_B1_shift_minus025.D24BQ_CERT.json':'d5bd800d262ae39a806a4769d15a73ed03cac6c0dc8bd7ca35cfd1c61247bda0',
 'C06_B1_unavailable_unscheduled.D24BT_PHASE14_CERT.json':'2e52e2dafdb8df4794cafc6a36b78c36045cf3d2e48bc3a0ec663069bf885f50',
 'C08_B1_shift_minus025.D24BT_PHASE14_CERT.json':'3a3b177127283b993dd26ad299b766c589da60a975ff457dda4cd1fcd0dba6c1',
}
HISTORY_COUNTS=(0,1,2,1,0,2,1,0,1,2)

class Refusal(ValueError): pass
def digest(b):return sha256(b).hexdigest()

def from_hex(s):
 """Independent IEEE754 bit decoding rather than Fraction(float)."""
 v=float.fromhex(s)
 bits=int.from_bytes(struct.pack('>d',v),'big'); exp=(bits>>52)&0x7ff; mant=bits&((1<<52)-1)
 if exp==2047:raise Refusal('nonfinite native D4')
 if exp:mant|=1<<52; power=exp-1023-52
 else:power=-1074
 if bits>>63:mant=-mant
 return F(mant,1)*(2**power if power>=0 else F(1,2**(-power)))

def frozen(input_dir):
 d={}
 for name,(file,want) in ARCHIVE_SHA.items():
  path=Path(input_dir)/file
  if not path.is_file() or path.is_symlink() or digest(path.read_bytes())!=want:raise Refusal('incorrect independently locked input '+name)
  with zipfile.ZipFile(path) as z:
   one={}
   for file_name,dg in FILE_SHA.items():
    matches=[x for x in z.namelist() if x.endswith('/'+file_name)]
    if len(matches)==1:
     b=z.read(matches[0])
     if digest(b)!=dg:raise Refusal('modified N24 input evidence: '+file_name)
     one[file_name]=json.loads(b)
   d[name]=one
 return d

def ceiling(fr):
 with localcontext() as ctx:
  ctx.prec=100
  return str((Decimal(fr.numerator)/Decimal(fr.denominator)).quantize(Decimal('1e-17'),rounding=ROUND_CEILING))

def review(input_dir,certificate):
 raw=Path(certificate).read_bytes(); cert=json.loads(raw)
 if cert.get('schema')!='FFBBP_B017_N24_COUNT_ONLY_CONTINUOUS_COMPOSITION_V1' or cert.get('status')!='PASS_SCOPED_ONLY' or cert.get('classification')!='PRIVATE':raise Refusal('not the scoped N24 certificate')
 must_false=('N23_exact_real_normalized_law_identically_phase14_raw_law','continuous_normalized_generative_law_proved_equal_to_phase14_raw_law','full_joint_posterior_TV_or_continuous_W_TV_certified','scientific_sensor_calibration_or_real_world_actor_identification','original_2423_dev50_full_regression_freshly_run')
 if any(cert.get(k) is not False for k in must_false) or cert.get('original_backlog_B001_B068_full_exits_newly_qualified')!=0:raise Refusal('forged N24 scope promotion')
 if cert.get('input_archives_sha256')!={k:d for k,(_,d) in ARCHIVE_SHA.items()}:raise Refusal('input archive identity changed')
 src=frozen(input_dir)
 old=src['N21']['N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json'];rep=src['N21']['N21_ORIGINAL_D4_NATIVE_REPLAY.json'];n23=src['N23']['N23_SOURCE_ISSUED_TO_IDEAL_Q2_CERTIFICATE.json'];n19=src['N19']['N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json']
 if F(n19['source_group_max_raw_row_mass_defect_exact'])!=F(1,2**54):raise Refusal('group normalization fact changed')
 if set(cert['cases'])!={'C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'}:raise Refusal('case mismatch')
 answer={}
 for case,evidence in sorted(cert['cases'].items()):
  q=tuple(map(F,src['BQ'][case+'.D24BQ_CERT.json']['q2_count_comparator_exact']))
  ph=src['P14'][case+'.D24BT_PHASE14_CERT.json']
  mass=tuple(tuple(map(F,r)) for r in ph['ten_history_mass_intervals_exact'])
  if len(mass)!=10 or not all(0<a<=b for a,b in mass):raise Refusal('invalid full ten histories')
  # A separate 1024-corner enumeration rather than producer's active-class formula.
  maximum=F(0);argmax=None;maxcoord=None
  for bits in product((0,1),repeat=10):
   point=tuple(mass[j][bit] for j,bit in enumerate(bits))
   denom=sum(point)
   counts=tuple(sum((point[i] for i,n in enumerate(HISTORY_COUNTS) if n==k),F(0))/denom for k in range(3))
   errors=tuple(abs(counts[i]-q[i]) for i in range(3))
   tv=sum(errors)/2
   if tv!=max(errors):raise Refusal('not 3-category TV')
   if tv>maximum:maximum=tv;argmax=bits;maxcoord=errors.index(max(errors))
  if maximum!=F(ph['new_count_TV_upper_exact']) or maxcoord!=2 or argmax!=(0,0,1,0,0,1,0,0,0,1):raise Refusal('phase14 exact 1024-corner result mismatch')
  ratio=old['cases'][case]['marginals']
  live_i=F(ratio['posterior_live_binary64']['indexed_q2_exact_probability']);two_i=F(ratio['posterior_two_binary64']['indexed_q2_exact_probability'])
  if (1-live_i,live_i-two_i,two_i)!=q:raise Refusal('source indexed and D24BQ reference differ')
  native_hex=rep['cases'][case]['float_hex']
  na=from_hex(native_hex['posterior_live_binary64']);nb=from_hex(native_hex['posterior_two_binary64'])
  if not 0<=nb<=na<=1:raise Refusal('native derived count not valid')
  p=(1-na,na-nb,nb)
  measured=tuple(abs(p[i]-q[i]) for i in range(3))
  t=sum(measured)/2
  if t!=max(measured):raise Refusal('native-vs-indexed TV mismatch')
  # Distinct independent recomposition of the N21 -> N23 structural-normalization bridge.
  err_a=F(ratio['posterior_live_binary64']['native_to_exact_real_issued_W_q2_upper'])+abs(na-live_i)
  err_b=F(ratio['posterior_two_binary64']['native_to_exact_real_issued_W_q2_upper'])+abs(nb-two_i)
  norm=err_a+err_b
  ideal=F(n23['cases'][case]['normalized_issued_to_ideal_q2_test_function_bound_exact'])
  bridge=norm+ideal
  checks=[
   (evidence['exact_q2_count_comparator_equality'] is True),
   tuple(map(F,evidence['q2_from_D24BQ_exact']))==q,
   tuple(map(F,evidence['q2_from_N21_exact']))==q,
   tuple(map(F,evidence['native_D4_derived_count_exact']))==p,
   evidence['native_D4_hex']=={'posterior_live_binary64':native_hex['posterior_live_binary64'],'posterior_two_binary64':native_hex['posterior_two_binary64']},
   F(evidence['native_to_same_q2_count_tv_exact'])==t,
   F(evidence['phase14_continuous_to_indexed_q2_count_tv_upper_exact'])==maximum,
   F(evidence['N24_native_D4_derived_count_to_phase14_continuous_count_tv_upper_exact'])==t+maximum,
   evidence['N24_strict_outward_17dp_upper']==ceiling(t+maximum),
   evidence['phase14_ten_history_denominator_bounds']==[str(sum(a for a,b in mass)),str(sum(b for a,b in mass))],
   F(evidence['phase14_history_count2_upper_ratio_exact'])-q[2]==maximum,
   F(evidence['separate_normalization_crosswalk']['raw_indexed_q2_to_normalized_issued_q2_count_tv_upper_exact'])==norm,
   F(evidence['separate_normalization_crosswalk']['normalized_issued_to_normalized_ideal_q2_tv_upper_exact'])==ideal,
   F(evidence['separate_normalization_crosswalk']['raw_indexed_q2_to_normalized_ideal_q2_count_tv_upper_exact'])==bridge,
   F(evidence['separate_normalization_crosswalk']['phase14_continuous_to_normalized_ideal_q2_count_tv_upper_exact'])==maximum+bridge,
   evidence['separate_normalization_crosswalk']['N23_ideal_normalized_q2_equal_to_phase14_raw_q2_without_error'] is False,
   evidence['continuous_first_live_W_means_not_certified'] is True,
   evidence['full_W_continuous_vs_atomic_q2_TV_not_certified'] is True,
  ]
  if not all(checks):raise Refusal('N24 certificate value or normalization premise tampered')
  answer[case]={'corners_checked':1024,'max_corner':list(argmax),'max_count':maxcoord,
    'q2_count_indexed_equals_D24BQ_exact':True,
    'native_D4_count_TV_from_issued_q2_exact':str(t),
    'phase14_count_TV_upper_exact':str(maximum),
    'N24_native_D4_to_continuous_count_TV_upper_exact':str(maximum+t),
    'source_weighted_vs_normalized_q2_explicit_nonzero_budget':str(bridge),
  }
 return {'schema':'FFBBP_B017_N24_INDEPENDENT_COUNT_COMPOSITION_V1','status':'PASS_SCOPED_ONLY',
  'classification':'PRIVATE','claim':'SOFT_ONLY','certificate_sha256':digest(raw),
  'corner_checks_total':2048,'structural_normalization_not_identified_with_raw_source_law':True,
  'source_factor_enclosures_inherited_not_reproved':True,'full_W_or_joint_TV_certified':False,
  'cases':answer}

if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--inputs',required=True);a.add_argument('--certificate',required=True);a.add_argument('--output',required=True);x=a.parse_args()
 v=review(x.inputs,x.certificate)
 Path(x.output).write_bytes((json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode())
 print('PASS_SCOPED_ONLY: 2048 independent ten-history corners, distinct normalization bridge')
