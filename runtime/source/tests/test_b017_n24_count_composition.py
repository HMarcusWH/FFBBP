"""N24 exact count-only composition, identity, anti-promotion and tamper tests."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json,os,pytest

from ffbbp.b017_n24_count_composition import certify,canon,Refusal,ARCHIVES
from tools.verify_b017_n24_independent import review,Refusal as IndependentRefusal

ROOT=Path(__file__).resolve().parents[1]
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

@pytest.fixture(scope='session')
def inp():
 p=Path(os.environ.get('FFBBP_N24_INPUT_DIR','/mnt/data'))
 for name,sha in ARCHIVES.values():
  f=p/name
  if not f.is_file():pytest.fail('required independently sealed N24 source ZIP missing: '+name)
  assert sha256(f.read_bytes()).hexdigest()==sha
 return p

@pytest.fixture(scope='session')
def certificate(inp):return certify(inp)

def test_source_producer_byte_equal(inp,certificate):
 assert canon(certificate)==(ROOT/'evidence/b017_n24/N24_COUNT_ONLY_COMPOSITION_CERTIFICATE.json').read_bytes()

def test_separate_independent_2048_corner_review_byte_equal(inp,tmp_path):
 p=ROOT/'evidence/b017_n24/N24_COUNT_ONLY_COMPOSITION_CERTIFICATE.json'
 obj=review(inp,p)
 assert obj['corner_checks_total']==2048
 assert canon(obj)==(ROOT/'evidence/b017_n24/N24_INDEPENDENT_COUNT_COMPOSITION_REVIEW.json').read_bytes()

@pytest.mark.parametrize('case',CASES)
def test_exact_count_comparator_identical_and_nonzero_norm_edge(certificate,case):
 x=certificate['cases'][case]
 assert tuple(map(F,x['q2_from_D24BQ_exact']))==tuple(map(F,x['q2_from_N21_exact']))
 assert sum(map(F,x['q2_from_D24BQ_exact']))==1
 assert 0<F(x['separate_normalization_crosswalk']['raw_indexed_q2_to_normalized_ideal_q2_count_tv_upper_exact'])<F(1,10**8)

@pytest.mark.parametrize('case',CASES)
def test_native_mass_and_triangle(certificate,case):
 x=certificate['cases'][case]
 p=list(map(F,x['native_D4_derived_count_exact']));q=list(map(F,x['q2_from_D24BQ_exact']))
 assert all(y>=0 for y in p) and sum(p)==1
 assert F(x['native_to_same_q2_count_tv_exact'])==sum(abs(a-b) for a,b in zip(p,q))/2
 assert F(x['N24_native_D4_derived_count_to_phase14_continuous_count_tv_upper_exact'])==F(x['native_to_same_q2_count_tv_exact'])+F(x['phase14_continuous_to_indexed_q2_count_tv_upper_exact'])

@pytest.mark.parametrize('case',CASES)
def test_observation_and_posterior_scope(certificate,case):
 x=certificate['cases'][case]
 assert x['continuous_first_live_W_means_not_certified'] is True
 assert x['full_W_continuous_vs_atomic_q2_TV_not_certified'] is True
 assert x['separate_normalization_crosswalk']['N23_ideal_normalized_q2_equal_to_phase14_raw_q2_without_error'] is False

@pytest.mark.parametrize('field,value',[
 ('status','PASS_FULL_JOINT'),
 ('N23_exact_real_normalized_law_identically_phase14_raw_law',True),
 ('continuous_normalized_generative_law_proved_equal_to_phase14_raw_law',True),
 ('full_joint_posterior_TV_or_continuous_W_TV_certified',True),
 ('scientific_sensor_calibration_or_real_world_actor_identification',True),
 ('original_2423_dev50_full_regression_freshly_run',True),
 ('original_backlog_B001_B068_full_exits_newly_qualified',68),
])
def test_forbid_false_promotion(inp,tmp_path,certificate,field,value):
 x=deepcopy(certificate);x[field]=value
 p=tmp_path/'forged.json';p.write_bytes(canon(x))
 with pytest.raises(IndependentRefusal):review(inp,p)

@pytest.mark.parametrize('mutation',[
 'narrow_count_bound','swapped_q2','negative_native','forged_equal_structural_law',
 'incorrect_normalization_budget','native_hex_rewritten','positive_count_changed',
 'false_W_mean','drop_case',
])
def test_forgery_refused_by_separate_reviewer(inp,tmp_path,certificate,mutation):
 x=deepcopy(certificate);a=x['cases'][CASES[0]];v=a['separate_normalization_crosswalk']
 if mutation=='narrow_count_bound':a['N24_native_D4_derived_count_to_phase14_continuous_count_tv_upper_exact']='1/10000000000'
 elif mutation=='swapped_q2':a['q2_from_N21_exact']=x['cases'][CASES[1]]['q2_from_N21_exact']
 elif mutation=='negative_native':a['native_D4_derived_count_exact']=['-1','1','1']
 elif mutation=='forged_equal_structural_law':v['N23_ideal_normalized_q2_equal_to_phase14_raw_q2_without_error']=True
 elif mutation=='incorrect_normalization_budget':v['raw_indexed_q2_to_normalized_ideal_q2_count_tv_upper_exact']='0'
 elif mutation=='native_hex_rewritten':a['native_D4_hex']['posterior_two_binary64']='0x1.0p-1'
 elif mutation=='positive_count_changed':a['phase14_history_count2_upper_ratio_exact']='0'
 elif mutation=='false_W_mean':a['continuous_first_live_W_means_not_certified']=False
 elif mutation=='drop_case':x['cases'].pop(CASES[1])
 p=tmp_path/'forged.json';p.write_bytes(canon(x))
 with pytest.raises(IndependentRefusal):review(inp,p)

def test_wrong_archive_sha_refusal(inp,tmp_path):
 import shutil
 for key,(file,hashval) in ARCHIVES.items():
  if key=='N19':
   for k,(name,_) in ARCHIVES.items():
    dest=tmp_path/name
    if k==key:dest.write_bytes(b'bad original N19')
    else:os.symlink(inp/name,dest)
   with pytest.raises((Refusal,OSError,ValueError)):
    certify(tmp_path)
   break

def test_exact_no_numeric_promotion_flags(certificate):
 for k in ('N23_exact_real_normalized_law_identically_phase14_raw_law',
           'continuous_normalized_generative_law_proved_equal_to_phase14_raw_law',
           'full_joint_posterior_TV_or_continuous_W_TV_certified',
           'scientific_sensor_calibration_or_real_world_actor_identification'):
  assert certificate[k] is False
