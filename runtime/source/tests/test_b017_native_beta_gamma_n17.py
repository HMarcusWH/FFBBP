"""Scoped N17 source and mathematical evidence tests; deliberately no global TV claims."""
import copy,hashlib,json,math
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_native_beta_gamma_n17 import produce,canonical,audit_beta,audit_poisson,MPFR,MAX_BETA,MAX_POISSON
from tools.verify_b017_n17_independent import (run,beta_logpdf_bounds,poisson_bounds,log_interval,load)

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_n17/N17_NATIVE_LOGPDF_POISSON_CERTIFICATE.json'

@pytest.fixture(scope='module')
def proof():return produce(ROOT)

@pytest.fixture(scope='module')
def reviewed():return run(ROOT,CERT)

def test_producer_output_byte_replay(proof):assert canonical(proof)==CERT.read_bytes()
def test_independent_review_passed(reviewed):
 assert reviewed['status']=='PASS_SCOPED_ONLY' and reviewed['source_beta_logpdf_point_checks']==20 and reviewed['source_poisson_count_checks']==3

def test_verified_certificates_have_typed_scope(proof):
 assert proof['claim']=='SOFT_ONLY'
 assert proof['beta_logpdf_on_continuous_density_probe_not_executed_in_finite_q2_transition_row']
 assert proof['poisson_birth_count_primitive_executed_in_finite_q2_transition_row']
 assert proof['N16_parent_quantile_and_shape_errors_not_composed']
 for k in ('full_native_fsum_gibbs_gaussian_janossy_error_certified','native_entire_indexed_posterior_numeric_error_certified', 'continuous_beta_quadrature_error_certified','real_world_or_operational_qualification'):
  assert proof[k] is False

def test_20_expected_scalar_cases_proved(proof):
 assert len(proof['rows_beta'])==20
 assert [sum(r['kind']==k for r in proof['rows_beta']) for k in ('birth','survivor')]==[4,16]
 assert all(F(r['absolute_error_upper_exact'])<MAX_BETA for r in proof['rows_beta'])

def test_source_poisson_bounded_three_values(proof):
 assert [x['count'] for x in proof['rows_poisson']]==[0,1,2]
 assert all(F(r['absolute_error_upper_exact'])<MAX_POISSON for r in proof['rows_poisson'])

def test_direct_MPFR_and_rational_beta_overlap():
 x,a,b=F(1,2),F(2),F(2)
 l,u=beta_logpdf_bounds(x,a,b)
 with MPFR() as mp:ll,uu=audit_beta(mp,float(x),float(a),float(b))
 assert ll<=uu and max(l,ll)<=min(u,uu)

def test_direct_MPFR_and_rational_poisson_overlap():
 with MPFR() as mp:ll,uu=audit_poisson(mp,.95,2)
 l,u=poisson_bounds(F.from_float(.95),2)
 assert max(l,ll)<=min(u,uu)

def test_rational_log_exact_one():assert log_interval(F(1))==(F(0),F(0))
def test_rational_log2_strict_enclosure():
 lo,hi=log_interval(F(2));assert F(69,100)<lo<=hi<F(70,100)

def test_rational_beta_shape_22_special_case():
 lo,hi=beta_logpdf_bounds(F(1,2),F(2),F(2))
 target=log_interval(F(3,2))
 assert lo<=target[0]<=target[1]<=hi

@pytest.mark.parametrize('bad',[
 ('claim','OPERATIONAL'),('status','PASS_UNIVERSAL'),('MPFR_precision_bits',53),
 ('N16_parent_certificate_sha256','0'*64),('source_beta_logpdf_error_abs_strict_upper','1/100'),
 ('native_entire_indexed_posterior_numeric_error_certified',True),
 ('beta_logpdf_on_continuous_density_probe_not_executed_in_finite_q2_transition_row',False),
 ('poisson_birth_count_primitive_executed_in_finite_q2_transition_row',False),
])
def test_mutation_fails_closed(bad,tmp_path):
 d=copy.deepcopy(load(CERT));d[bad[0]]=bad[1]
 p=tmp_path/'bad.json';p.write_bytes(canonical(d))
 with pytest.raises(Refusal):run(ROOT,p)

@pytest.mark.parametrize('mutation',[
 'missing_beta','corrupt_source_beta','corrupt_poisson_rate','source_lock'
])
def test_tampered_math_or_source_refused(mutation,tmp_path):
 d=copy.deepcopy(load(CERT))
 if mutation=='missing_beta':d['rows_beta'].pop()
 if mutation=='corrupt_source_beta':d['rows_beta'][0]['source_logpdf_hex']='0x1.0000000000000p+0'
 if mutation=='corrupt_poisson_rate':d['rows_poisson'][1]['rate_hex']='0x1.0000000000000p-1'
 if mutation=='forged_MPFR_enclosure':d['rows_beta'][0]['reference_logpdf_lower']='1000'
 if mutation=='drop_pmf':d['rows_poisson'].pop()
 if mutation=='source_lock':d['source_lock_sha256']['ffbbp/continuous_influence.py']='0'*64
 p=tmp_path/'mutated.json';p.write_bytes(canonical(d))
 with pytest.raises(Refusal):run(ROOT,p)

def test_reject_duplicate_or_noncanonical_json(tmp_path):
 p=tmp_path/'double.json';p.write_bytes(CERT.read_bytes().replace(b'"claim":"SOFT_ONLY",',b'"claim":"SOFT_ONLY","claim":"OPERATIONAL",',1))
 with pytest.raises(Refusal):load(p)
 p=tmp_path/'white.json';p.write_bytes(CERT.read_bytes()+b' ')
 with pytest.raises(Refusal):load(p)

def test_refuse_unproved_domain():
 with MPFR() as mp:
  with pytest.raises(Refusal):audit_beta(mp,0.,2.,2.)
  with pytest.raises(Refusal):audit_poisson(mp,.95,3)
 with pytest.raises(Refusal):log_interval(F(0))
 with pytest.raises(Refusal):beta_logpdf_bounds(F(0),F(2),F(2))
 with pytest.raises(Refusal):poisson_bounds(F(0),0)
