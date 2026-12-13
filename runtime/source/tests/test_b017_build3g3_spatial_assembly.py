"""Source-locked negative tests for FFBBP Build 3G-3."""
import copy,json,math
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_build3g3_spatial_assembly import (
    run,merge_shards,canonical,q,dyad,dprod,to_scaled,up,_frozen_source_identity,SCHEMA,
    N_PARENTS,N_ARCS,EXPECTED_SPATIAL_CONTEXTS
)
from tools.verify_b017_build3g3_independent import review

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'evidence'/'b017_build3g3_stage'
SHARD_DIR=STAGE/'shards'

@pytest.fixture(scope='module')
def shards():
    return [json.loads(x.read_text()) for x in sorted(SHARD_DIR.glob('SHARD_*.json'))]

@pytest.fixture(scope='module')
def report():
    return json.loads((STAGE/'BUILD3G3_FULL_SPATIAL_AND_ASSEMBLY.json').read_text())

@pytest.fixture(scope='module')
def independent():
    return review(ROOT,SHARD_DIR,STAGE/'BUILD3G3_FULL_SPATIAL_AND_ASSEMBLY.json')

def test_full_support(shards,report):
    assert len(shards)==8
    r=merge_shards(shards)
    assert r==report
    assert r['source_conditional_arcs_covered']==N_ARCS
    assert r['source_conditional_parent_rows_covered']==N_PARENTS
    assert r['distinct_spatial_contexts_all_support']==EXPECTED_SPATIAL_CONTEXTS
    assert r['two_epoch_hybrid_normalized_path_TV_upper_18dp']=='0.000000000000001759'

def test_no_unearned_science(report):
    for x in ('continuous_beta_quadrature_certified','upstream_population_group_beta_extent_factor_generation_certified',
              'emission_source_factor_error_included','real_world_calibration_or_action_authorized','github_or_lean_used'):
        assert report[x] is False

def test_independent_full_spatial_math(independent):
    assert independent['decision']=='PASS_SCOPED_ONLY'
    assert independent['independent_rational_spatial_contexts']==4818
    assert independent['sample_assembled_rows']==18
    assert independent['independent_old_math_TV_ceiling_supported'] is True

def test_partial_shard_from_actual_source():
    s=run(ROOT,start_parent=1,stop_parent=4)
    assert s['conditional_transition_arcs_checked']>0
    assert s['initial_and_conditional_rows_checked']==3
    assert s['full_support_checked'] is False

def test_initial_source_row():
    s=run(ROOT,start_parent=0,stop_parent=1)
    assert s['initial_and_conditional_rows_checked']==2
    assert s['includes_initial_row'] is True
    assert s['initial_states']==1058

def test_complete_rational_arithmetic():
    assert q(0.5)==F(1,2)
    assert dyad(0.25)==(1,2)
    assert dprod(0.5,0.25)==(1,3)
    assert to_scaled(1,3)==(1<<(2048-3))
    assert up(F(1,10**19))=='0.000000000000000001'

@pytest.mark.parametrize('bad',[-1,1058,1059,True,False,None])
def test_bad_partial_ranges_refused(bad):
    with pytest.raises(Refusal):run(ROOT,start_parent=bad,stop_parent=3)

@pytest.mark.parametrize('bad',[(0,0),(1,1),(50,20),(1058,1059)])
def test_invalid_shard_window_refused(bad):
    with pytest.raises(Refusal):run(ROOT,start_parent=bad[0],stop_parent=bad[1])

def test_missing_shard_refused(shards):
    with pytest.raises(Refusal):merge_shards(shards[:-1])

def test_duplicate_shard_refused(shards):
    with pytest.raises(Refusal):merge_shards(shards+[shards[-1]])

def test_gap_refused(shards):
    r=copy.deepcopy(shards)
    r[3]['shard_start_parent']+=1
    with pytest.raises(Refusal):merge_shards(r)

def test_forged_parent_refused(shards):
    r=copy.deepcopy(shards)
    r[0]['frozen_parent_dev48_archive_sha256']='0'*64
    with pytest.raises(Refusal):merge_shards(r)

@pytest.mark.parametrize('field', ['upstream_factor_generation_certified','continuous_beta_quadrature_certified',
    'real_world_calibration_or_action_authorized','github_or_lean_used'])
def test_status_promotion_refused(shards,field):
    r=copy.deepcopy(shards)
    r[0][field]=True
    with pytest.raises(Refusal):merge_shards(r)

def test_forged_context_count_refused(shards):
    r=copy.deepcopy(shards)
    r[0]['context_key_hashes']=r[0]['context_key_hashes'][:-1]
    with pytest.raises(Refusal):merge_shards(r)

def test_duplicate_context_refused(shards):
    r=copy.deepcopy(shards)
    r[0]['context_key_hashes'][0]=r[0]['context_key_hashes'][1]
    with pytest.raises(Refusal):merge_shards(r)

def test_fake_source_arc_count_refused(shards):
    r=copy.deepcopy(shards)
    r[0]['conditional_transition_arcs_checked']+=1
    with pytest.raises(Refusal):merge_shards(r)

def test_invalid_ratio_refused(shards):
    r=copy.deepcopy(shards)
    r[0]['exact_real_spatial_vs_issued_min_ratio']='-1'
    with pytest.raises(Refusal):merge_shards(r)

def test_source_digest_tamper_refused(tmp_path):
    target=tmp_path/'evidence'/'e7_e3g_d24r_research'
    target.mkdir(parents=True)
    target.joinpath('D24R_PREREGISTERED_PROTOCOL.json').write_bytes(b'{}')
    with pytest.raises(Refusal):_frozen_source_identity(tmp_path)

def test_rounded_up_is_conservative(report):
    a=F(report['exact_assembly_ratio_min'])*F(report['spatial_exact_real_ratio_min'])
    b=F(report['exact_assembly_ratio_max'])*F(report['spatial_exact_real_ratio_max'])
    assert (b*b-a*a)/(2*a*a)<=F(report['two_epoch_hybrid_normalized_path_TV_upper_18dp'])
