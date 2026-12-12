"""N21 frozen-source numerical certificate tests. No original D4 alteration."""
from __future__ import annotations
import copy,hashlib,json,math,struct,zipfile
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_native_d4_n21 import make,preflight,canonical,SCHEMA,ZIP3_SHA,LOCK

ROOT=Path(__file__).resolve().parents[1]
IDX=Path(__file__).resolve().parents[2]/'FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_ADD_ONLY_2026-10-24.zip'
# External independent indexed archive path can be supplied through N21_INDEXED_ARCHIVE.
import os
IDX=Path(os.environ.get('N21_INDEXED_ARCHIVE',str(IDX)))
C=ROOT/'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json'
N=ROOT/'evidence/b017_n21/N21_ORIGINAL_D4_NATIVE_REPLAY.json'
I=ROOT/'evidence/b017_n21/N21_INDEPENDENT_DYADIC_REVIEW.json'

@pytest.fixture(scope='module')
def document():return json.loads(C.read_bytes())

def test_n21_certificate_source_bound(document):
 assert document['schema']==SCHEMA and document['status']=='PASS_SCOPED_ONLY'
 assert document['parent_N20_zip_sha256']=='2c73734e76152ab3dd8eb6dfd3032299c6532e68d7fb759cf433c73878f31509'
 assert len(document['cases'])==2

def test_n21_original_d4_bytes_locked():
 for p,h in LOCK.items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h

def test_n21_original_build3i3_verified():
 assert IDX.exists() and hashlib.sha256(IDX.read_bytes()).hexdigest()==ZIP3_SHA

def test_n21_math_inputs_positive(document):
 e=F(document['N19_raw_transition_l1_upper_exact']);d=F(document['N20_absolute_emission_upper_exact']);u=F(document['binary64_nearest_u_exact'])
 assert 0<e<F(1,10**11) and 0<d<F(1,10**13) and u==F(1,2**53)
 assert F(document['source_unormalized_path_mass_delta_upper_exact'])==(e+d)*(2+e+d)+(2*u+u*u)*(1+e)**2

@pytest.mark.parametrize('case',('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'))
def test_n21_original_evidence_strictly_positive(document,case):
 c=document['cases'][case]
 assert c['initial_worlds']==1058 and c['second_step_arcs']==1153156
 assert F(c['exact_indexed_positive_evidence'])>F(c['raw_source_to_ideal_mass_max_delta'])>0
 assert F(c['real_source_comparator_strict_positive_evidence_floor'])>0

@pytest.mark.parametrize('case',('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'))
def test_n21_four_individual_marginals(document,case):
 c=document['cases'][case]
 assert len(c['marginals'])==4
 for label,record in c['marginals'].items():
  error=F(record['exact_absolute_source_D4_vs_indexed_rounding_error'])
  bound=F(record['native_to_exact_real_issued_W_q2_upper'])
  assert 0<=error< F(1,10**14) and error<bound<F(1,10**6)

@pytest.mark.parametrize('field',('first_live_W_mean_certified','full_joint_trajectory_group_field_TV_certified','continuous_Beta_integration_certified','source_independent_scientific_calibration','native_fsum_guarantee_outside_exact_frozen_cases'))
def test_n21_all_unsupported_claims_false(document,field):assert document[field] is False

def test_n21_exact_original_native_d4_run_record(document):
 r=json.loads(N.read_bytes())
 assert r['source_sha256']==document['d4_source_sha256']
 assert set(r['cases'])==set(document['cases'])
 for case in r['cases']:
  s=r['cases'][case]
  assert s['native']['joint_T2_event_density_binary64'].hex()==document['cases'][case]['original_D4_binary64_evidence_hex']
  assert s['native']['full_transition_arcs']==1153156

def test_n21_full_2m_path_producer_replay(document):
 assert canonical(make(ROOT,IDX,N))==C.read_bytes()

def test_n21_independent_exact_fraction_review():
 from tools.verify_b017_n21_independent import independent_review,can
 assert can(independent_review(ROOT,IDX,C))==I.read_bytes()

def test_n21_wrong_original_native_evidence_refused(tmp_path):
 r=json.loads(N.read_text())
 r['cases']['C06_B1_unavailable_unscheduled']['native']['joint_T2_event_density_binary64']=0.5
 a=tmp_path/'wrong_source_float.json';a.write_text(json.dumps(r))
 with pytest.raises(Refusal,match='source float evidence'):make(ROOT,IDX,a)

def test_n21_wrong_native_case_refused(tmp_path):
 r=json.loads(N.read_text());r['cases'].pop('C08_B1_shift_minus025')
 a=tmp_path/'missing_case.json';a.write_text(json.dumps(r))
 with pytest.raises(Refusal,match='native audit missing'):make(ROOT,IDX,a)

def test_n21_forced_false_claim_reviewer_refused(tmp_path):
 from tools.verify_b017_n21_independent import independent_review
 c=json.loads(C.read_text());c['continuous_Beta_integration_certified']=True
 path=tmp_path/'forged_cert.json';path.write_text(json.dumps(c))
 with pytest.raises(ValueError,match='false unsupported claim promotion'):independent_review(ROOT,IDX,path)

def test_n21_wrong_bound_reviewer_refused(tmp_path):
 from tools.verify_b017_n21_independent import independent_review
 c=json.loads(C.read_text());c['source_unormalized_path_mass_delta_upper_exact']='0'
 path=tmp_path/'forged_delta.json';path.write_text(json.dumps(c))
 with pytest.raises(ValueError,match='error budget algebra invalid'):independent_review(ROOT,IDX,path)

def test_n21_source_hash_mismatch_refused(tmp_path):
 for p in LOCK:
  dest=tmp_path/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/p).read_bytes())
 file=tmp_path/'ffbbp/e7_e3g_d4_two_epoch_reference.py';file.write_bytes(file.read_bytes()+b'\n# injected\n')
 with pytest.raises(Refusal,match='source drift'):preflight(tmp_path,IDX)

def test_n21_wrong_external_index_archive_refused(tmp_path):
 wrong=tmp_path/'truncated.zip';wrong.write_bytes(b'not-index')
 with pytest.raises(Refusal,match='source-index archive SHA changed'):preflight(ROOT,wrong)

def test_n21_recorded_d4_distinct_C06_C08_masks():
 from ffbbp.b017_build3_source_bounds import admitted_case
 p=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 for case,status in [('C06_B1_unavailable_unscheduled','UNAVAILABLE'),('C08_B1_shift_minus025','ACTIVE')]:
  _,m,profile,epochs=admitted_case(p,case)
  assert epochs[1].status('B')==status
  if status=='ACTIVE':assert epochs[1].epoch.opportunities[1].marks==((-0.25,),)

def test_n21_no_claims_from_regression_count(document):
 assert document['full_joint_trajectory_group_field_TV_certified'] is False
 assert document['source_independent_scientific_calibration'] is False
