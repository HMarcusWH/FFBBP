"""Scoped proof, original-source finite-q2 population support and refusal tests."""
import copy,hashlib,math
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_native_population_n18 import (produce,canonical,source_preflight,first_structural_support,
    keys_and_weights,ROW_L1_CEILING,N17_ZIP)
from ffbbp.b017_native_beta_gamma_n17 import MPFR
from ffbbp.b017_native_beta_n16 import get_model
from tools.verify_b017_n18_independent import (review,read,canon,exp_rational,structural_parents,
    reconstruct_weights,old_of_row)

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_n18/N18_GIBBS_POPULATION_FINITE_ROW_CERTIFICATE.json'

@pytest.fixture(scope='module')
def record():return produce(ROOT)
@pytest.fixture(scope='module')
def checked():return review(ROOT,CERT)

def test_source_certificate_byte_replay(record):assert canonical(record)==CERT.read_bytes()
def test_independent_review(checked):
 assert checked['status']=='PASS_SCOPED_ONLY' and checked['source_population_outcomes_checked']==89
 assert checked['initial_plus_structural_parent_rows']==23

def test_math_scope_gates(record):
 assert record['classification']=='PRIVATE' and record['claim']=='SOFT_ONLY' and record['parent_N17_zip_sha256']==N17_ZIP
 for k in ('full_native_transition_row_tv_certified','full_native_fsum_gaussian_janossy_certified',
   'native_entire_indexed_posterior_numeric_error_certified','continuous_beta_quadrature_error_certified',
   'real_world_or_operational_qualification'):
  assert record[k] is False

def test_expected_complete_source_support(record):
 assert record['first_epoch_q2_worlds']==1058
 assert record['rows_including_initial_none']==23 and record['total_population_branches']==89
 assert sum(r['branch_count'] for r in record['rows'])==89
 assert len({r['source_parent_repr'] for r in record['rows']})==23
 assert all(F(r['source_row_l1_to_ideal_upper_exact'])<ROW_L1_CEILING for r in record['rows'])

def test_all_original_pop_rows_positive_and_defects_visible(record):
 assert F(record['max_abs_raw_row_mass_defect_exact'])==F(1,2**53)
 assert any(F(r['source_raw_mass_defect_exact'])!=0 for r in record['rows'])
 assert all(F(r['exact_weight_denominator_lower'])>0 for r in record['rows'])
 assert max(F(r['source_row_l1_to_ideal_upper_exact']) for r in record['rows'])==F(record['max_source_raw_l1_error_upper_exact'])

def test_rational_series_exp_zero():assert exp_rational(F(0))==(F(1),F(1))

def test_rational_exp_dyadic_monotone_against_mpfr():
 with MPFR() as mp:
  for v in (F(0),F.from_float(.45),2*F.from_float(.45)):
   a,b=exp_rational(v);c,d=mp.bounds('mpfr_exp',v)
   assert a<=b and c<=d and max(a,c)<=min(b,d)

def test_source_parent_universe_matches_independent():
 m=source_preflight(ROOT)
 parents,n=first_structural_support(m)
 assert n==1058 and parents==structural_parents()

def test_no_survival_birth_support_mislabeled():
 m=get_model(ROOT).group.base
 with MPFR() as mp:
  entries=keys_and_weights(m,None,mp)
  assert [(s,k) for s,k,*_ in entries]==[((),0),((),1),((),2)]

def test_not_represented_as_group_kernel_or_observation(record):
 assert record['population_kernel_only_no_group_spatial_emission_or_native_posterior']
 assert record['source_nonzero_normalization_defects_preserved']
 assert record['N17_poisson_and_native_log_exp_fsum_source_effects_included_in_final_row_comparison']

@pytest.mark.parametrize('key,value',[
 ('claim','OPERATIONAL'),('classification','PUBLIC'),('status','PASS_UNIVERSAL'),
 ('parent_N17_zip_sha256','f'*64),('model_sha256','f'*64),('MPFR_precision_bits',53),
 ('uniform_source_raw_l1_error_strict_upper','0'),
 ('native_entire_indexed_posterior_numeric_error_certified',True),
 ('full_native_transition_row_tv_certified',True),
 ('real_world_or_operational_qualification',True),
])
def test_header_mutations_refused(key,value,tmp_path):
 d=copy.deepcopy(read(CERT));d[key]=value;p=tmp_path/'mutated.json';p.write_bytes(canon(d))
 with pytest.raises(Refusal):review(ROOT,p)

@pytest.mark.parametrize('mutation',[
 'delete_parent','delete_branch','wrong_primitive','fake_zero_mass_defect','false_error',
 'false_gibbs_denominator','source_hex','false_total','extra_parent',
])
def test_mathematical_forgery_refused(mutation,tmp_path):
 c=copy.deepcopy(read(CERT))
 if mutation=='delete_parent':c['rows'].pop()
 if mutation=='delete_branch':c['rows'][0]['branches'].pop()
 if mutation=='wrong_primitive':c['rows'][0]['branches'][1]['births']=0
 if mutation=='fake_zero_mass_defect':
  j=next(i for i,r in enumerate(c['rows']) if F(r['source_raw_mass_defect_exact']))
  c['rows'][j]['source_raw_mass_defect_exact']='0'
 if mutation=='false_error':c['rows'][0]['branches'][0]['absolute_source_error_upper']='0'
 if mutation=='false_gibbs_denominator':c['rows'][0]['exact_weight_denominator_lower']='100'
 if mutation=='source_hex':c['rows'][0]['branches'][0]['source_probability_hex']='0x1.0000000000000p-1'
 if mutation=='false_total':c['total_population_branches']=88
 if mutation=='extra_parent':c['rows'].append(copy.deepcopy(c['rows'][-1]))
 p=tmp_path/'false.json';p.write_bytes(canon(c))
 with pytest.raises(Refusal):review(ROOT,p)

def test_noncanonical_json_and_duplicate_refused(tmp_path):
 p=tmp_path/'whitespace.json';p.write_bytes(CERT.read_bytes()+b' ')
 with pytest.raises(Refusal):read(p)
 p.write_bytes(CERT.read_bytes().replace(b'"claim":"SOFT_ONLY",',b'"claim":"SOFT_ONLY","claim":"OPERATIONAL",',1))
 with pytest.raises(Refusal):read(p)

def test_unavailable_source_refused(tmp_path):
 with pytest.raises(Refusal):source_preflight(tmp_path)
 with pytest.raises(Refusal):review(tmp_path,CERT)

def test_unsupported_rational_exp_domain():
 for bad in (F(-1,5),F(3,2)):
  with pytest.raises(Refusal):exp_rational(bad)
