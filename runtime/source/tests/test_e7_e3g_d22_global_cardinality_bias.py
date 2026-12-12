"""D22 proof/input binding/refusal/independent checks for global q2 COUNT only."""
from __future__ import annotations
import json
import shutil
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d22_global_cardinality_bias import certify, _signed_interval
from scripts.e7_e3g_d22_independent_fraction import check

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence/e7_e3g_d22_research'
FILES={
  11:('D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json','D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json','D11_FROZEN_CONTENT_HASHES.json'),
  12:('D12_NODE_AND_REPORTED_POSTERIOR_CERTIFICATE.json','D12_FROZEN_CONTENT_HASHES.json'),
  21:('D21_COMPLETE_PARTITION.json','D21_SOURCE_Q2_STRUCTURAL_SUM.json','D21_FROZEN_CONTENT_HASHES.json'),
}

@pytest.fixture(scope='module')
def result():return certify(ROOT)

@pytest.fixture
def mini(tmp_path):
    for i, names in FILES.items():
        old=ROOT/f'evidence/e7_e3g_d{i}_research'
        new=tmp_path/f'evidence/e7_e3g_d{i}_research';new.mkdir(parents=True)
        for name in names:shutil.copy2(old/name,new/name)
    return tmp_path

def _mutate(root,stage,file,change):
    p=root/f'evidence/e7_e3g_d{stage}_research'/file
    o=json.loads(p.read_text());change(o)
    p.write_text(json.dumps(o,sort_keys=True,indent=2)+'\n')


def test_exact_scope_and_status(result):
    assert result['schema'].startswith('FFBBP_D22_GLOBAL_EXACT_CONTINUOUS_BETA')
    assert result['quadrature_order']==2 and result['epochs']==2 and result['max_live']==2
    assert result['mandatory_abstention'] and result['claim']=='SOFT_ONLY'
    assert result['continuous_W_to_finite_ideal_q2_terminal_cardinality_error_certified']
    assert result['general_continuous_W_to_finite_q2_nonlinear_or_trajectory_posterior_certified'] is False
    assert result['external_sensor_calibration_actor_attribution_or_production_permission'] is False


def test_reported_ideal_q2_bounds_and_exact_partition(result):
    w=result['three_terminal_cardinality_events']
    vals=[F(w[f'N2_live_{i}']['source_q2_exact']) for i in range(3)]
    assert sum(vals)==1
    for i in range(3):
        x=w[f'N2_live_{i}']
        assert 0<F(x['exact_continuous_W_probability_lower_exact'])<F(x['exact_continuous_W_probability_upper_exact'])<1
        assert F(x['continuous_vs_ideal_q2_absolute_error_upper_exact'])<1


def test_alive_error_less_than_six_percent(result):
    x=F(result['at_least_one_alive']['continuous_minus_ideal_q2_error_upper_exact'])
    assert 0<x<F(3,50)
    assert x==F(result['three_terminal_cardinality_events']['N2_live_0']['continuous_vs_ideal_q2_absolute_error_upper_exact'])


def test_ternary_total_variation_nonvacuous(result):
    xs=[F(result['three_terminal_cardinality_events'][f'N2_live_{i}']['continuous_vs_ideal_q2_absolute_error_upper_exact']) for i in range(3)]
    tv=F(result['three_category_total_variation_error_upper_exact'])
    assert tv==max(xs) and 0<tv<F(2,5)


def test_signed_interval_algebra_and_source_budget():
    lo,hi,cap=_signed_interval(F(1,5),F(1,2),F(1,3),F(1,100000000))
    assert lo==F(-2,15)-F(1,100000000) and hi==F(1,6)+F(1,100000000) and cap==hi
    with pytest.raises(Refusal):_signed_interval(F(0),F(1),F(1,1000),F(1,5))
    with pytest.raises(Refusal):_signed_interval(F(1,2),F(1,3),F(1,2),F(1,100000000))


def test_actual_q2_source_float_rational(result):
    w=result['three_terminal_cardinality_events']
    r=F(w['N2_live_2']['source_q2_exact'])
    assert r==F.from_float(0.3599541492307783)
    assert F(result['D12_source_to_ideal_q2_reported_coordinate_error_exact'])<F(1,10**9)


def test_evidence_density_pointwise_is_distinct_from_record_distribution_TV(result):
    assert F(result['continuous_vs_ideal_q2_evidence_density_absolute_error_upper_exact'])<F(1,500)
    assert F(result['source_to_ideal_q2_evidence_error_budget_exact'])<F(1,10**11)
    assert result['general_continuous_W_to_finite_q2_nonlinear_or_trajectory_posterior_certified'] is False


def test_independent_fraction_32_exact_vertices(result):
    got=check(ROOT,E/'D22_GLOBAL_CARDINALITY_Q2_CERTIFICATE.json')
    assert got['total_checked_vertices']==32 and got['source_free_from_D22_implementation']
    assert F(got['exact_cardinality_tv_upper'])==F(result['three_category_total_variation_error_upper_exact'])


def test_frozen_byte_replay(result):
    from hashlib import sha256
    d=E/'D22_GLOBAL_CARDINALITY_Q2_CERTIFICATE.json'
    assert json.loads(d.read_text())==result
    assert len(sha256(d.read_bytes()).hexdigest())==64


def test_modified_d21_history_refused(mini):
    def tamper(o):o['ten_exhaustive_disjoint_structural_classes']['2_births_two_survive_no_late']['lower_exact']='1/1'
    _mutate(mini,21,'D21_COMPLETE_PARTITION.json',tamper)
    with pytest.raises(Refusal,match='frozen'):certify(mini)


def test_modified_d12_error_refused(mini):
    def tamper(o):o['FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_exact']='0'
    _mutate(mini,12,'D12_NODE_AND_REPORTED_POSTERIOR_CERTIFICATE.json',tamper)
    with pytest.raises(Refusal,match='frozen'):certify(mini)


def test_modified_d11_source_refused(mini):
    def tamper(o):o['posterior_two_binary64']=.4
    _mutate(mini,11,'D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json',tamper)
    with pytest.raises(Refusal,match='(frozen|size)'):certify(mini)


def test_altered_source_q2_parity_refused(mini):
    def tamper(o):o['absolute_binary64_sum_difference']=0.1
    _mutate(mini,21,'D21_SOURCE_Q2_STRUCTURAL_SUM.json',tamper)
    with pytest.raises(Refusal,match='frozen'):certify(mini)


def test_error_budget_must_cover_d11(mini):
    # Reforge lock locally as a negative stress test: the semantic check must
    # still refuse even when the edited content is hash-consistent.
    from hashlib import sha256
    name='D12_NODE_AND_REPORTED_POSTERIOR_CERTIFICATE.json'
    p=mini/'evidence/e7_e3g_d12_research'/name
    d=json.loads(p.read_text());d['FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_exact']='1/1000000000000'
    p.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')
    lock=mini/'evidence/e7_e3g_d12_research/D12_FROZEN_CONTENT_HASHES.json'
    l=json.loads(lock.read_text());l['sha256_by_name'][name]=sha256(p.read_bytes()).hexdigest()
    lock.write_text(json.dumps(l,indent=2,sort_keys=True)+'\n')
    # This is an artificial D12 total not equal to the sum of its certified components.
    # Failure MUST occur due to inherited numerical error budget consistency.
    with pytest.raises(Refusal):certify(mini)


def test_forged_global_full_posterior_claim_rejected(mini):
    name='D21_COMPLETE_PARTITION.json'
    from hashlib import sha256
    p=mini/'evidence/e7_e3g_d21_research'/name
    d=json.loads(p.read_text());d['full_posterior_distribution_or_q2_bias_certified']=True
    p.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')
    lock=mini/'evidence/e7_e3g_d21_research/D21_FROZEN_CONTENT_HASHES.json'
    l=json.loads(lock.read_text());l['sha256_by_name'][name]=sha256(p.read_bytes()).hexdigest()
    lock.write_text(json.dumps(l,indent=2,sort_keys=True)+'\n')
    with pytest.raises(Refusal):certify(mini)


def test_independent_checker_rejects_changed_certificate(mini):
    saved=E/'D22_GLOBAL_CARDINALITY_Q2_CERTIFICATE.json'
    p=mini/'forged.json'
    o=json.loads(saved.read_text());o['three_category_total_variation_error_upper_exact']='0'
    p.write_text(json.dumps(o,sort_keys=True,indent=2)+'\n')
    with pytest.raises(AssertionError):check(mini,p)
