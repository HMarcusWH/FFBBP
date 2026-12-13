"""D8 all-first-parent spatial certification and bounded factor-lane guards."""
from __future__ import annotations
import copy,json,hashlib
from pathlib import Path
from fractions import Fraction as F
from unittest.mock import patch
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.continuous_influence import ContinuousInfluenceGroupModel
from ffbbp.e7_e3g_d4_two_epoch_reference import stream_joint_T2
from ffbbp.e7_e3g_d8_all_parent_spatial import audit_shard,merge_shards, WORLD_COUNT,TOTAL_ARCS

R=Path(__file__).resolve().parents[1]
E=R/'evidence/e7_e3g_d8_research'
SCENE=R/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json'

def load():
    s=json.loads(SCENE.read_text())
    return (GaussianGroupBridgeModel.from_dict(s['model']),
            SelectedGaussianProfile.from_dict(s['profile']),
            tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs']))

@pytest.fixture(scope='module')
def src():return load()


def test_small_d8_shard_covers_each_spatial_row_and_checks_real_likelihood(src):
    m,p,e=src;r=audit_shard(m,p,e,start=0,stop=3)
    assert r['parents_checked']==3
    assert r['selected_full_transition_probability_checks']==9
    assert r['selected_T2_Gaussian_Poisson_Janossy_checks']==9
    assert r['all_distinct_T2_spatial_rows_certified_for_these_parents']>=200
    assert F(r['max_spatial_row_L1_error_upper_exact'])<F(1,10**12)
    assert r['full_t2_evidence_or_posterior_error_bound'] is False


def test_all_parent_merge_is_complete_but_does_not_certify_all_arcs(src):
    m,p,e=src
    r=json.loads((E/'D8_FULL_SPATIAL_COVERAGE.json').read_text())
    assert r['all_reachable_first_parents_spatial_conditionals_enclosed_at_emitted_W']
    assert r['parents_checked']==WORLD_COUNT==1058
    assert r['T2_transition_arcs_enumerated']==TOTAL_ARCS==1153156
    assert r['selected_full_transition_probability_checks']==3*WORLD_COUNT
    assert r['selected_T2_Gaussian_Poisson_Janossy_checks']==3*WORLD_COUNT
    assert F(r['ideal_exact_product_spatial_replacement_T2_row_L1_error_upper_exact'])<F(1,10**12)
    assert r['all_1153156_source_transition_arcs_arithmetic_certified'] is False
    assert r['quantile_source_error_included'] is False
    assert r['evidence_numerators_denominator_ratio_certified'] is False
    assert r['continuous_W_quadrature_bias_certified'] is False
    assert r['decision'].startswith('ABSTAIN')


def test_merge_requires_every_shard_in_order(src):
    m,p,e=src
    parts=[json.loads(p.read_text()) for p in sorted(E.glob('D8_SHARD_*.json'))]
    result=merge_shards(parts,m,p,e)
    assert result['parents_checked']==WORLD_COUNT
    with pytest.raises(Refusal):merge_shards(parts[:-1],m,p,e)
    with pytest.raises(Refusal):merge_shards(parts+[parts[-1]],m,p,e)
    bad=copy.deepcopy(parts);bad[0]['selected_full_transition_probability_checks']-=1
    with pytest.raises(Refusal):merge_shards(bad,m,p,e)
    bad=copy.deepcopy(parts);bad[0]['observations_sha256']='0'*64
    with pytest.raises(Refusal):merge_shards(bad,m,p,e)
    bad=copy.deepcopy(parts);bad[0]['all_1153156_complete_transitions_numerically_certified']=True
    with pytest.raises(Refusal):merge_shards(bad,m,p,e)


def test_source_bad_spatial_probability_refused(src):
    m,p,e=src
    method=ContinuousInfluenceGroupModel.spatial_kernel
    def corrupt(self,old,ids,groups,field,weights,**kwargs):
        good=method(self,old,ids,groups,field,weights,**kwargs)
        if old is None or not good:return good
        return tuple((site,p+(0.0003 if i==0 else 0)) for i,(site,p) in enumerate(good))
    with patch.object(ContinuousInfluenceGroupModel,'spatial_kernel',corrupt):
        with pytest.raises(Refusal):audit_shard(m,p,e,start=0,stop=1)


def test_source_bad_gaussian_poisson_likelihood_refused(src):
    m,p,e=src
    from ffbbp import e7_e3g_d4_two_epoch_reference as d4
    original=d4.selected_epoch_likelihood
    def corrupt(*args,**kwargs):return original(*args,**kwargs)+0.0001
    with patch.object(d4,'selected_epoch_likelihood',corrupt):
        with pytest.raises(Refusal):audit_shard(m,p,e,start=0,stop=1)


def test_refuse_unfrozen_work_sizes_or_other_model(src):
    m,p,e=src
    for kwargs in ({'start':0,'stop':129}, {'start':5,'stop':5},
                   {'start':0,'stop':1058}, {'start':0,'stop':1,'max_parents_per_shard':500}):
        with pytest.raises(Refusal):audit_shard(m,p,e,**kwargs)
    with pytest.raises(Refusal):audit_shard(m,p,e,start=0,stop=1.0)


def test_source_free_high_precision_reference_scoped_only():
    independent=json.loads((E/'D8_INDEPENDENT_FROZEN.json').read_text())
    assert independent['independent_mathematical_routine_did_not_import_source']
    assert independent['all_transition_spatial_janossy_inside_exact_real_intervals']
    assert independent['witnesses_checked']==30
    assert independent['no_full_trajectory_integration_or_operational_truth']


def test_frozen_protocol_keeps_old_refusals():
    r=json.loads((E/'D8_FROZEN_PROTOCOL.json').read_text())
    assert r['all_1058_first_parent_spatial_conditionals_covered'] is True
    assert r['all_1153156_complete_transition_arithmetic_certified'] is False
    assert r['Gaussian_full_evidence_or_continuum_posterior_certified'] is False
    old=R/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'
    assert json.loads(old.read_text())['quadrature_order']==1


def test_frozen_hashes_match_new_artifacts():
    hashes=json.loads((E/'D8_FROZEN_CONTENT_HASHES.json').read_text())
    assert len(hashes)==13
    for name,h in hashes.items():
        assert hashlib.sha256((E/name).read_bytes()).hexdigest()==h
