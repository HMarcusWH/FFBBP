"""Build 3G-1 scoped exact-real population/group kernel tests.

All old science claims remain negative. No numerical source K or continuous
posterior certificate is inferred from the analytic primitive comparison.
"""
from __future__ import annotations
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import copy
import json
import subprocess
import sys
import pytest

from ffbbp.b017_build3g_popgroup import generate,run,canon,SCHEMA,CASES,up
from ffbbp.common import Refusal
from review_build3g_popgroup import audit,verify

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
EVIDENCE=ROOT/'evidence/b017_build3g_stage/BUILD3G_POP_GROUP_PRIMITIVES.json'
INDEX=ROOT/'evidence/b017_build3g_stage/BUILD3G_EVIDENCE_INDEX.json'

@pytest.fixture(scope='module')
def record():return json.loads(EVIDENCE.read_bytes())

@pytest.fixture(scope='module')
def checked(record):return audit(PROTOCOL,record)


def test_exact_frozen_protocol_and_case_ids(record):
    assert sha256(PROTOCOL.read_bytes()).hexdigest()==record['source_protocol_sha256']
    assert list(record['case_observation_sha256'])==list(CASES)


def test_all_parent_states_reviewed(record):
    assert record['first_epoch_states']==1058
    assert record['reviewed_population_parent_rows']==1059
    assert record['reviewed_population_events']==4233
    assert record['reviewed_group_event_rows']==4233
    assert record['reviewed_group_event_outcomes']==5292
    assert record['distinct_parent_structures']==12


def test_positive_certified_ratio_envelope(record):
    for prefix in ('population','group'):
        a=F(record[f'{prefix}_exact_real_to_issued_min_ratio'])
        b=F(record[f'{prefix}_exact_real_to_issued_max_ratio'])
        assert 0<a<=1<=b<2


def test_independent_nonbuilder_review(checked):
    assert checked['accepted'] is True
    assert checked['independent_population_terms']==4233


def test_release_index_hash():
    index=json.loads(INDEX.read_bytes())
    assert index['sha256']==sha256(EVIDENCE.read_bytes()).hexdigest()
    assert index['claim']=='SOFT_ONLY'


def test_untouched_scientific_boundaries(record):
    for key in ('hybrid_intermediate_is_actual_source_K_p0','source_transition_assembly_rounding_certified',
                'spatial_softmax_numeric_error_certified','source_gaussian_poisson_numeric_error_certified',
                'full_source_binary64_accuracy_established','continuous_beta_quadrature_accuracy_established',
                'github_or_lean_used','operational_authorization'):
        assert record[key] is False


def test_exact_ratio_arithmetic_report(record):
    p0=F(record['population_exact_real_to_issued_min_ratio']);p1=F(record['population_exact_real_to_issued_max_ratio'])
    g0=F(record['group_exact_real_to_issued_min_ratio']);g1=F(record['group_exact_real_to_issued_max_ratio'])
    assert up(max(abs(1-(p0*g0)**2),abs((p1*g1)**2-1)))==record['two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp']


def test_source_generator_reproduces_bytes(tmp_path):
    result=generate(PROTOCOL,tmp_path)
    assert (tmp_path/EVIDENCE.name).read_bytes()==EVIDENCE.read_bytes()
    assert (tmp_path/INDEX.name).read_bytes()==INDEX.read_bytes()
    assert result['claim']=='SOFT_ONLY'


def test_reviewer_accepts_archive_cold_readback(checked):
    assert checked['source_transition_row_assembly_certified'] is False
    assert checked['complete_source_binary64_accuracy_established'] is False


@pytest.mark.parametrize('key',[
    'full_source_binary64_accuracy_established','source_transition_assembly_rounding_certified',
    'spatial_softmax_numeric_error_certified','source_gaussian_poisson_numeric_error_certified',
    'continuous_beta_quadrature_accuracy_established','operational_authorization',
    'github_or_lean_used','hybrid_intermediate_is_actual_source_K_p0'
])
def test_rehashed_science_promotion_refused(record,key):
    forged={**record,key:True}
    with pytest.raises(Refusal):audit(PROTOCOL,forged)


@pytest.mark.parametrize('key,value',[
    ('schema','FORGED_CLAIM'),('classification','PUBLIC'),('claim','FORMALLY_CHECKED'),
    ('frozen_dev46_archive_sha256','0'*64),('reviewed_population_parent_rows',1058),
    ('reviewed_population_events',4232),('reviewed_group_event_outcomes',5291),
    ('distinct_parent_structures',11),('population_source_issued_row_digest','e'*64),
    ('group_source_issued_row_digest','f'*64),
    ('population_exact_real_to_issued_min_ratio','1'),
    ('group_exact_real_to_issued_max_ratio','1'),
    ('population_abs_error_upper_18dp','0.000000000000000000'),
    ('two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp','0.000000000000000000')
])
def test_rehashed_numeric_or_custody_forgery_refused(record,key,value):
    forged={**record,key:value}
    with pytest.raises((Refusal,KeyError,ValueError)):audit(PROTOCOL,forged)


def test_changed_frozen_protocol_refused(tmp_path):
    raw=PROTOCOL.read_bytes();path=tmp_path/'mutated.json'
    path.write_bytes(raw.replace(b'"C08_B1_shift_minus025"',b'"C09_B1_shift_minus025"'))
    with pytest.raises(Refusal):run(path)


def test_malformed_or_rehashed_index_refused(tmp_path):
    malformed=json.loads(INDEX.read_bytes());malformed['full_source_binary64_accuracy_established']=True
    wrong=tmp_path/'index.json';wrong.write_bytes(canon(malformed))
    with pytest.raises(Refusal):verify(PROTOCOL,EVIDENCE,wrong)


def test_bad_evidence_hash_refused(tmp_path):
    wrong=tmp_path/'evidence.json';wrong.write_bytes(EVIDENCE.read_bytes()+b'\n')
    with pytest.raises(Refusal):verify(PROTOCOL,wrong,INDEX)


def test_optimized_python_review_unchanged():
    p=subprocess.run([sys.executable,'-O',str(ROOT/'review_build3g_popgroup.py'),str(PROTOCOL),str(EVIDENCE),str(INDEX)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    assert p.returncode==0, p.stderr.decode()[-1500:]
