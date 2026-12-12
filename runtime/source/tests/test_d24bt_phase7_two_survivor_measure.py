"""Original C06/C08 dependent-Beta history: scoped regression and refusal tests."""
from __future__ import annotations
from copy import deepcopy
from functools import lru_cache
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json, shutil
import pytest
from ffbbp.d24bt_phase7_two_survivor_measure import (
    CASES, SC, D, SOURCE_HASHES, PHASE6_CERTS, Refusal, root_check,
    certify, canon, full_history, SELECTED_PARENT_CODES,
)
from tools.verify_d24bt_phase7_independent import independent_audit
from ffbbp.d24bt_phase5_allw_factors import frozen
from ffbbp.d24bt_phase4_controlled_factors import q

ROOT=Path(__file__).resolve().parents[1]
EDIR=ROOT/'evidence/d24bt_phase7'

@lru_cache(4)
def producer(case):return certify(ROOT,case)

@lru_cache(4)
def peer(case):return independent_audit(ROOT,case,producer(case))

@pytest.mark.parametrize('case',CASES)
def test_cold_producer_matches_frozen_evidence(case):
    p=EDIR/(case+'.D24BT_PHASE7_CERT.json')
    assert canon(producer(case))==p.read_bytes()

@pytest.mark.parametrize('case',CASES)
def test_independent_reviewer_matches_evidence(case):
    p=EDIR/(case+'.D24BT_PHASE7_INDEPENDENT_REVIEW.json')
    assert canon(peer(case))==p.read_bytes()
    assert peer(case)['independent_source_paths']==4096

@pytest.mark.parametrize('case',CASES)
def test_original_two_survivors_all_paths_positive(case):
    c=producer(case)
    lo,hi=map(F,(c['all_W_integrated_history_mass'][x] for x in ('lower_exact','upper_exact')))
    assert 0<lo<=hi
    assert c['history_k2_s2_discrete_paths']==4096
    assert c['original_source_two_epoch_discrete_paths']==6052
    assert c['source_original_Beta_persistence_exact']==['9','8']
    assert sum(F(z['lower_exact']) for z in c['by_field_pairs'].values())==lo
    assert sum(F(z['upper_exact']) for z in c['by_field_pairs'].values())==hi

@pytest.mark.parametrize('case',CASES)
def test_parent_conditional_positive_subevent_bounded(case):
    c=producer(case)
    s=c['source_dependent_selected_Beta_sub_event']
    p=tuple(F(s['conditional_child_cell_prob_interval'][k]) for k in ('lower_exact','upper_exact'))
    lo,hi=map(F,(s['joint_positive_subevent_mass'][k] for k in ('lower_exact','upper_exact')))
    assert 0<p[0]<=p[1]<=1
    assert 0<lo<=hi<=F(c['all_W_integrated_history_mass']['upper_exact'])
    assert tuple(tuple(x) for x in s['parent_birth_W_cell_codes'])==SELECTED_PARENT_CODES
    assert s['conditional_child_prob_depends_on_parent_box']

@pytest.mark.parametrize('case',CASES)
def test_raw_group_row_and_missingness_not_reinterpreted(case):
    c=producer(case)
    assert F(c['history_raw_group_coefficient_sum_exact'])==1+F(1,2**54)
    assert not c['original_raw_group_row_normalized_in_this_proof']
    m,pr,epochs=frozen(ROOT,case)
    assert epochs[1].status('B')==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')
    assert epochs[0].status('A')=='SCHEDULED_MISSING'

@pytest.mark.parametrize('case',CASES)
def test_no_fake_full_history_or_native_promotion(case):
    c=producer(case)
    assert c['original_full_native_gate']=='NUMERIC_INCONCLUSIVE'
    assert not c['full_ten_history_integration_proved']
    assert not c['full_native_execution_rounding_certified']
    assert not c['full_posterior_TV_improved']
    assert not c['Beta_CDF_stratification_used_for_full_history']
    assert c['new_original_B001_B068_full_acceptances']==0
    assert peer(case)['native_arithmetic_not_certified']

@pytest.mark.parametrize('case',CASES)
def test_inherited_history_intervals_overlap_not_claimed_as_improved(case):
    c=producer(case)
    old=c['prior_D24BT_PHASE1_history_interval']
    new=c['all_W_integrated_history_mass']
    assert F(new['lower_exact'])<=F(old['upper_exact'])
    assert F(new['upper_exact'])>=F(old['lower_exact'])
    assert c['intersection_with_inherited_history']==old

def test_wrong_case_refused():
    with pytest.raises(Refusal):certify(ROOT,'C05_B1_shift')

def test_nonpositive_dyadic_interval_refused():
    with pytest.raises(Refusal):D(-1,SC)
    with pytest.raises(Refusal):D(4,2)

def test_nonuniform_source_refused(tmp_path):
    for rel in SOURCE_HASHES:
        dest=tmp_path/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes((ROOT/rel).read_bytes())
    f=tmp_path/'evidence/d24bt_phase6'/f'{CASES[0]}.D24BT_PHASE6_CERT.json'
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes((ROOT/f.relative_to(tmp_path)).read_bytes())
    assert root_check(tmp_path,CASES[0])
    source=tmp_path/'ffbbp/continuous_influence.py'
    source.write_bytes(source.read_bytes()+b'\n# altered frozen source\n')
    with pytest.raises(Refusal,match='frozen source'):root_check(tmp_path,CASES[0])

def test_forged_phase6_evidence_refused(tmp_path):
    for rel in SOURCE_HASHES:
        dest=tmp_path/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes((ROOT/rel).read_bytes())
    f=tmp_path/'evidence/d24bt_phase6'/f'{CASES[1]}.D24BT_PHASE6_CERT.json'
    f.parent.mkdir(parents=True,exist_ok=True)
    b=(ROOT/f.relative_to(tmp_path)).read_bytes()
    f.write_bytes(b.replace(b'"SOFT_ONLY"',b'"HARD_READY"',1))
    with pytest.raises(Refusal,match='factor catalog'):root_check(tmp_path,CASES[1])

def test_false_native_claim_refused_by_independent_review():
    forged=deepcopy(producer(CASES[0]))
    forged['full_native_execution_rounding_certified']=True
    with pytest.raises(Refusal,match='promoted'):
        independent_audit(ROOT,CASES[0],forged)

def test_forged_zero_width_refused_by_independent_review():
    forged=deepcopy(producer(CASES[0]))
    forged['all_W_integrated_history_mass']['upper_exact']='1/100000000'
    with pytest.raises(Refusal,match='enclose'):
        independent_audit(ROOT,CASES[0],forged)

def test_explicit_work_cap_refuses(monkeypatch):
    from ffbbp import d24bt_phase7_two_survivor_measure as m
    monkeypatch.setattr(m,'MAX_PATHS',1024)
    with pytest.raises(Refusal,match='resource cap'):
        m.full_history(ROOT,CASES[0])
