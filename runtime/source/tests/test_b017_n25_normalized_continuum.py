"""N25 finite source-row audit, exact arithmetic, scope and refusal checks."""
from pathlib import Path
from fractions import Fraction as Q
import hashlib,json,copy,pytest
from ffbbp.b017_n25_normalized_continuum import produce,canonical,preflight,group_rows,EPS,Refusal
from tools.verify_b017_n25_independent import review,Refusal as ReviewRefusal

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_n25/N25_NORMALIZED_CONTINUUM_CERTIFICATE.json'
REV=ROOT/'evidence/b017_n25/N25_INDEPENDENT_NORMALIZATION_REVIEW.json'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

def test_source_mathematics_replay():assert canonical(produce(ROOT))==CERT.read_bytes()
def test_independent_review_replay():assert canonical(review(ROOT,CERT))==REV.read_bytes()
def test_original_frozen_models():
 m,p,src=preflight(ROOT)
 assert m.model_digest=='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
 assert len(src)==2 and src[0][2].to_dict()==src[1][2].to_dict()
def test_all_source_group_configs():
 m,_,_=preflight(ROOT)
 sums,types,n=group_rows(m.group.base)
 assert n==111 and types=={'STAY':88,'MERGE':15,'SPLIT':8}
 assert sum(x==1+EPS for x in sums)==8

def test_nonunit_reporting_component_is_not_ignored():
 c=json.loads(CERT.read_bytes())
 assert c['reporting_status_row_sums_exact']['B']=={'empty':'1','nonempty':str(1+EPS)}
 assert c['shared_nuisance_row_sum_exact']=='1'

def test_source_field_factor_cancels():
 c=json.loads(CERT.read_bytes())
 assert set(c['source_field_row_sums_exact'].values())=={str(1+EPS)}
 assert c['field_same_constant_cancels_in_two_epoch_posterior'] is True

def test_original_case_observations_distinct():
 c=json.loads(CERT.read_bytes())['cases']
 assert c[CASES[0]]['scheduled_B_opportunities']==1
 assert c[CASES[1]]['scheduled_B_opportunities']==2
 assert c[CASES[0]]['observation_sha256']!=c[CASES[1]]['observation_sha256']

def test_continuous_bounds_are_nonvacuous():
 c=json.loads(CERT.read_bytes())['cases']
 for name in CASES:
  row=c[name];tv=Q(row['uniform_raw_to_normalized_full_continuous_path_posterior_TV_upper_exact'])
  assert Q(0)<tv<Q(1,10**12)
  assert Q(row['source_normalized_exact_real_observed_evidence_positive_lower_exact'])>0
  assert (Q(row['N25_D4_to_normalized_continuous_COUNT_TV_upper_exact']) >
          Q(row['inherited_N24_D4_to_source_raw_continuous_COUNT_TV_upper_exact']))

def test_scientific_claim_firewalls():
 c=json.loads(CERT.read_bytes())
 assert c['classification']=='PRIVATE' and c['claim']=='SOFT_ONLY'
 for key in ['physics_authenticity_or_outside_sensor_calibration',
             'full_original_D4_continuous_joint_posterior_TV_certified',
             'native_continuous_Beta_real_function_error_certified',
             'other_horizons_or_max_population_certified',
             'original_2423_regressions_freshly_executed']:
  assert c[key] is False

@pytest.mark.parametrize('case,value',[
 ('C06_B1_unavailable_unscheduled','0'),
 ('C08_B1_shift_minus025','0'),
 ('C06_B1_unavailable_unscheduled','1/10000000000000000000'),
])
def test_forged_normalization_bound_refused(case,value,tmp_path):
 raw=json.loads(CERT.read_bytes())
 raw['cases'][case]['uniform_raw_to_normalized_full_continuous_path_posterior_TV_upper_exact']=value
 bad=tmp_path/'forged.json';bad.write_bytes(canonical(raw))
 with pytest.raises(ReviewRefusal):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_forged_count_bound_refused(case,tmp_path):
 raw=json.loads(CERT.read_bytes())
 raw['cases'][case]['N25_D4_to_normalized_continuous_COUNT_TV_strict_outward_17dp']='0.00000000000000000'
 bad=tmp_path/'forged.json';bad.write_bytes(canonical(raw))
 with pytest.raises(ReviewRefusal):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_forged_evidence_floor_refused(case,tmp_path):
 raw=json.loads(CERT.read_bytes())
 raw['cases'][case]['source_normalized_exact_real_observed_evidence_positive_lower_exact']='1'
 bad=tmp_path/'forged.json';bad.write_bytes(canonical(raw))
 with pytest.raises(ReviewRefusal):review(ROOT,bad)

@pytest.mark.parametrize('field,value',[
 ('status','PASS_GLOBAL'),('claim','OPERATIONAL'),('classification','PUBLIC'),
 ('native_continuous_Beta_real_function_error_certified',True),
 ('full_original_D4_continuous_joint_posterior_TV_certified',True),
 ('source_factor_analytic_integral_premises_inherited_not_reproved',False),
 ('original_2423_regressions_freshly_executed',True),
 ('shared_nuisance_row_sum_exact','0'),('uniform_row_sum_radius_exact','0'),
])
def test_false_certification_refused(field,value,tmp_path):
 raw=json.loads(CERT.read_bytes());raw[field]=value
 bad=tmp_path/'forged.json';bad.write_bytes(canonical(raw))
 with pytest.raises(ReviewRefusal):review(ROOT,bad)

def test_report_probability_mutation_refused(tmp_path):
 raw=json.loads(CERT.read_bytes());raw['reporting_status_row_sums_exact']['B']['nonempty']='1'
 bad=tmp_path/'forged.json';bad.write_bytes(canonical(raw))
 with pytest.raises(ReviewRefusal):review(ROOT,bad)

def test_forged_group_row_defect_refused(tmp_path):
 raw=json.loads(CERT.read_bytes());raw['source_group_row_sums_counts_full_structural_support']={'1':111}
 bad=tmp_path/'forged.json';bad.write_bytes(canonical(raw))
 with pytest.raises(ReviewRefusal):review(ROOT,bad)

def test_changed_original_source_hash_refused(tmp_path):
 # Import only pinned source/evidence blobs into a separate throwaway tree.
 from ffbbp.b017_n25_normalized_continuum import SOURCE_LOCK
 for rel in SOURCE_LOCK:
  f=tmp_path/rel;f.parent.mkdir(parents=True,exist_ok=True)
  f.write_bytes((ROOT/rel).read_bytes())
 tgt=tmp_path/'ffbbp/variable_group.py';tgt.write_bytes(tgt.read_bytes()+b'\n# malicious drift')
 with pytest.raises(Refusal):preflight(tmp_path)

def test_wrong_N24_model_identity_refused(tmp_path):
 raw=json.loads(CERT.read_bytes());raw['source_SHA256']['ffbbp/b017_n24_count_composition.py']='0'*64
 bad=tmp_path/'forged.json';bad.write_bytes(canonical(raw))
 with pytest.raises(ReviewRefusal):review(ROOT,bad)
