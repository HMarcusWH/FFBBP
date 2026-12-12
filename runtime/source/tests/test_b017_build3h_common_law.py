"""Build 3H scoped common-law numerical bridge and adversarial reviewer tests."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import importlib.util, json, pytest
from fractions import Fraction as F

from ffbbp.common import Refusal
from ffbbp.b017_build3h_common_law import (
    produce,canonical,rat,normalized_ratio_tv,upward,OBS,PARENT_SHA,
)

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'tools/verify_b017_build3h_independent.py'
spec=importlib.util.spec_from_file_location('b017_build3h_external_reviewer',REVIEW)
reviewer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reviewer)
CERT=ROOT/'evidence/b017_build3h_stage/BUILD3H_COMMON_INDEX_LAW.json'

@pytest.fixture(scope='module')
def cert(): return json.loads(CERT.read_text())

def tampered(cert,tmp_path,patch):
    c=deepcopy(cert)
    patch(c)
    p=tmp_path/'altered.json'
    p.write_bytes(canonical(c))
    return p

def refused(cert,tmp_path,patch):
    p=tampered(cert,tmp_path,patch)
    with pytest.raises((reviewer.ReviewRefusal, ValueError, KeyError, StopIteration)):
        reviewer.audit(ROOT,p)


def test_source_pinned_deterministic():
    assert canonical(produce(ROOT))==CERT.read_bytes()


def test_independent_reviewer_accepts():
    result=reviewer.audit(ROOT)
    assert result['decision']=='PASS_SCOPED_ONLY'
    assert result['source_evidence_digests_pinned']==11


def test_exact_tv_ceiling_not_rounded_down(cert):
    results={x['case_id']:x for x in cert['case_results']}
    assert results['C06_B1_unavailable_unscheduled']['L0_to_L5_indexed_path_TV_upper_outward_18dp']=='0.000000000000147568'
    assert results['C08_B1_shift_minus025']['L0_to_L5_indexed_path_TV_upper_outward_18dp']=='0.000000000000219236'
    for x in results.values():
        assert F(x['L0_to_L5_indexed_path_TV_upper_exact'])<=F(x['L0_to_L5_indexed_path_TV_upper_outward_18dp'])
        assert x['normalizer_positive_for_all_intermediate_laws'] is True


def test_all_paths_and_positive_finite_source(cert):
    assert cert['paths']==1153156 and cert['physical_epochs']==2
    assert cert['frozen_parent_dev49_sha256']==PARENT_SHA
    for result in cert['case_results']:
        assert len(result['five_adjacent_edges'])==5
        assert all(F(edge['TV_upper_exact'])>0 for edge in result['five_adjacent_edges'])
        assert result['indexed_paths']==1153156


def test_case_mask_separation(cert):
    assert cert['observations_sha256']==OBS
    cases={x['case_id']:x for x in cert['case_results']}
    b0=cases['C06_B1_unavailable_unscheduled']['five_adjacent_edges'][3]['epochs']
    b1=cases['C08_B1_shift_minus025']['five_adjacent_edges'][3]['epochs']
    assert b0[0]==b1[0]
    assert b0[1]['case_signature_id']!=b1[1]['case_signature_id']


def test_noncomposable_exclusions_preserved(cert):
    for k in ('final_comparison_is_actual_sequential_binary64_filter','source_Gibbs_field_extent_generation_fully_certified',
              'continuous_beta_quadrature_accuracy_certified','continuous_W_total_variation_accuracy_certified',
              'operational_or_source_attribution_authorized','github_or_lean_used'):
        assert cert[k] is False
    assert 'DEV46_ROW_AND_NUISANCE_CORRECTION_OVERLAPS_SPATIAL_OR_SENSOR_REPLACEMENTS' in cert['not_added_as_independent_TV_terms']


def test_ratio_elementary_exact():
    assert normalized_ratio_tv(F(99,100),F(101,100))==F(1,99)
    assert upward(F(1,3),18)=='0.333333333333333334'
    with pytest.raises(Refusal):normalized_ratio_tv(F(0),F(1))
    with pytest.raises(Refusal):normalized_ratio_tv(F(2),F(1))


def test_unbounded_or_invalid_rational():
    with pytest.raises(Refusal):rat('not_a_fraction')
    with pytest.raises(Refusal):rat('1/0')
    with pytest.raises(Refusal):rat('1'*6000)
    with pytest.raises(Refusal):upward(F(-1))


@pytest.mark.parametrize('patch',[
    lambda c:c.update(claim='FULLY_PROVEN'),
    lambda c:c.update(classification='PUBLIC'),
    lambda c:c.update(final_comparison_is_actual_sequential_binary64_filter=True),
    lambda c:c.update(continuous_beta_quadrature_accuracy_certified=True),
    lambda c:c.update(continuous_W_total_variation_accuracy_certified=True),
    lambda c:c.update(source_Gibbs_field_extent_generation_fully_certified=True),
    lambda c:c.update(github_or_lean_used=True),
    lambda c:c.update(operational_or_source_attribution_authorized=True),
    lambda c:c.update(frozen_parent_dev49_sha256='0'*64),
    lambda c:c.update(paths=1153155),
    lambda c:c.update(indexed_path_support='CONTINUOUS_W_TV'),
    lambda c:c.update(base_measure='LEBESGUE_W'),
    lambda c:c.update(physical_epochs=3),
    lambda c:c.update(positive_branch_support_both_cases=False),
    lambda c:c.update(source_dependency_sha256={}),
    lambda c:c['law_labels'].reverse(),
    lambda c:c['case_results'].pop(),
    lambda c:c['case_results'][1].update(case_id='C06_B1_unavailable_unscheduled'),
    lambda c:c['case_results'][0].update(observation_sha256=OBS['C08_B1_shift_minus025']),
    lambda c:c['case_results'][0]['five_adjacent_edges'][0].update(TV_upper_exact='0'),
    lambda c:c['case_results'][1]['five_adjacent_edges'][3].update(unnormalized_ratio_lower_exact='0'),
    lambda c:c['case_results'][1]['five_adjacent_edges'][3]['epochs'][1].update(case_signature_id='C06_B1_unavailable_unscheduled'),
    lambda c:c['case_results'][0]['five_adjacent_edges'][4].update(method='SOURCE_RUNTIME_CERTIFIED'),
    lambda c:c['case_results'][0].update(L0_to_L5_indexed_path_TV_upper_outward_18dp='0.000000000000000001'),
    lambda c:c['case_results'][0].update(L0_to_L5_indexed_path_TV_upper_exact='1/1000000000000000000000'),
    lambda c:c['remaining_gates'].remove('CONTINUOUS_BETA_Q2_TRUNCATION_ERROR'),
    lambda c:c['not_added_as_independent_TV_terms'].remove('DEV46_ROW_AND_NUISANCE_CORRECTION_OVERLAPS_SPATIAL_OR_SENSOR_REPLACEMENTS'),
])
def test_rehashed_scientific_and_math_forgery_refused(cert,tmp_path,patch):
    refused(cert,tmp_path,patch)


def test_noncanonical_evidence_refused(cert,tmp_path):
    p=tmp_path/'altered.json';p.write_bytes(canonical(cert)+b'\n')
    with pytest.raises(reviewer.ReviewRefusal):reviewer.audit(ROOT,p)


def test_duplicate_json_keys_refused(cert,tmp_path):
    raw=canonical(cert)
    p=tmp_path/'altered.json';p.write_bytes(raw.replace(b'"claim":"SOFT_ONLY"',b'"claim":"SOFT_ONLY","claim":"SOFT_ONLY"',1))
    with pytest.raises(reviewer.ReviewRefusal):reviewer.audit(ROOT,p)


def test_self_contained_binary64_review_not_promoted(cert):
    assert cert['metric'].startswith('TOTAL_VARIATION')
    assert cert['positive_branch_support_both_cases'] is True
    assert cert['case_results'][0]['actual_sequential_float_filter_output_TV_bound'] is False
