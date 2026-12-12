"""N22: actual D4 first-live W means, positive normalization and refusal gates."""
from __future__ import annotations
import hashlib,json,math,os
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_native_d4_n22 import make,preflight,canonical,SCHEMA,CASES,N21_PARENT_SHA,INDEX_SHA,LOCK
from tools.verify_b017_n22_independent import validate_claim,verify,can
ROOT=Path(__file__).resolve().parents[1]
INDEX=Path(os.environ.get('N22_INDEXED_ARCHIVE','/mnt/data/FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_ADD_ONLY_2026-10-24.zip'))
CERT=ROOT/'evidence/b017_n22/N22_NATIVE_D4_FIRST_LIVE_W_CERTIFICATE.json'
REVIEW=ROOT/'evidence/b017_n22/N22_INDEPENDENT_FRACTION_REVIEW.json'
N21=ROOT/'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json'
ORIGINAL=ROOT/'evidence/b017_n21/N21_ORIGINAL_D4_NATIVE_REPLAY.json'

@pytest.fixture(scope='module')
def cert():return json.loads(CERT.read_bytes())

@pytest.mark.parametrize('claim',('status','classification','claim'))
def test_n22_scoped_classification(cert,claim):
 assert cert[claim]=={'status':'PASS_SCOPED_ONLY','classification':'PRIVATE','claim':'SOFT_ONLY'}[claim]

def test_n22_exhaustive_case_set(cert):
 assert cert['schema']==SCHEMA and set(cert['cases'])==set(CASES)
 assert cert['N21_parent_release_sha256']==N21_PARENT_SHA
 assert cert['original_separate_index_zip_sha256']==INDEX_SHA
 assert cert['original_D4_estimand'].startswith('posterior_W_first_live_means_binary64')
 assert cert['source_issued_q2_W_nodes_only'] is True

@pytest.mark.parametrize('case',CASES)
def test_n22_positive_first_live_protected_denominator(cert,case):
 o=cert['cases'][case]
 assert o['complete_second_step_arcs']==1153156 and o['first_worlds']==1058
 assert F(o['strict_positive_first_live_denominator_lower'])>0
 assert F(o['exact_positive_first_live_unnormalized_denominator'])>F(cert['source_issued_q2_nonnegative_unnormalized_path_l1_error_upper_exact'])
 assert len(o['posterior_W_first_live_means_issued_q2'])==2
 assert F(o['exact_alive_category_mass_integer'])>0

@pytest.mark.parametrize('case',CASES)
def test_n22_original_frozen_hex_and_bound(cert,case):
 native=json.loads(ORIGINAL.read_bytes())['cases'][case]
 assert len(native['W_hex'])==2
 for j,item in enumerate(cert['cases'][case]['posterior_W_first_live_means_issued_q2']):
  assert item['axis']==j and item['source_native_D4_first_live_W_hex']==native['W_hex'][j]
  assert F(0)<F(item['exact_indexed_q2_first_live_W_mean'])<1
  assert F(0)<=F(item['exact_original_D4_vs_indexed_reduction_error'])<F(1,10**12)
  assert 0<F(item['native_D4_to_exact_real_issued_W_q2_bound'])<F(1,10**8)
  assert F(item['native_D4_to_exact_real_issued_W_q2_bound'])==(F(item['issued_W_q2_exact_real_ratio_perturbation_upper'])+F(item['exact_original_D4_vs_indexed_reduction_error']))

@pytest.mark.parametrize('unsupported',('general_native_runtime_error_guarantee','full_joint_posterior_TV_certified','continuous_Beta_integration_certified','q2_ideal_vs_issued_Beta_node_error_composed','actor_identification_or_operational_permission'))
def test_n22_no_claim_promotion(cert,unsupported):assert cert[unsupported] is False

def test_n22_all_inherited_contract_sha_pinned():
 for path,expected in LOCK.items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected
 assert hashlib.sha256(INDEX.read_bytes()).hexdigest()==INDEX_SHA

def test_n22_source_delta_reuses_n21_only(cert):
 parent=json.loads(N21.read_bytes())
 assert F(cert['source_issued_q2_nonnegative_unnormalized_path_l1_error_upper_exact'])==F(parent['source_unormalized_path_mass_delta_upper_exact'])

@pytest.mark.parametrize('false_name,value',(
 ('continuous_Beta_integration_certified',True),('full_joint_posterior_TV_certified',True),('q2_ideal_vs_issued_Beta_node_error_composed',True),('classification','PUBLIC'),('first_live_W_mean_certified_under_frozen_model_and_issued_nodes',False),
))
def test_n22_false_claims_refused_without_expensive_replay(cert,false_name,value):
 copied={**cert,false_name:value}
 with pytest.raises(ValueError):validate_claim(copied)

def test_n22_source_hash_drift_refused(tmp_path):
 for k in LOCK:
  dest=tmp_path/k;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/k).read_bytes())
 f=tmp_path/'ffbbp/e7_e3g_population_quadrature.py';f.write_bytes(f.read_bytes()+b'\n# hostile modification\n')
 with pytest.raises(Refusal,match='source drift'):preflight(tmp_path,INDEX)

def test_n22_wrong_index_refused(tmp_path):
 q=tmp_path/'wrong-index.zip';q.write_bytes(b'not an indexed tape')
 with pytest.raises(Refusal,match='ZIP SHA mismatch'):preflight(ROOT,q)

def test_n22_cert_byte_identical_producer_replay():
 assert canonical(make(ROOT,INDEX))==CERT.read_bytes()

def test_n22_independent_full_fraction_reviewer_byte_identical():
 assert can(verify(ROOT,INDEX,CERT))==REVIEW.read_bytes()

def test_n22_not_n21_marginal_alias(cert):
 r=json.loads(N21.read_bytes())
 for case in CASES:
  m=F(r['cases'][case]['marginals']['posterior_live_binary64']['indexed_q2_exact_probability'])
  z=F(cert['cases'][case]['exact_source_indexed_q2_evidence'])
  a=F(cert['cases'][case]['exact_positive_first_live_unnormalized_denominator'])
  assert a/z==m
  assert all(F(v['exact_indexed_q2_first_live_W_mean'])!=m for v in cert['cases'][case]['posterior_W_first_live_means_issued_q2'])
