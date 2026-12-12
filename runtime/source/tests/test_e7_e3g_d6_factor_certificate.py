"""D6 structural numerical-factor and no-birth a-posteriori certificates."""
from __future__ import annotations
from fractions import Fraction as F
import json
from pathlib import Path
from unittest.mock import patch
import pytest

from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_d6_structural_factor_certificate import (
    enumerate_reachable_structural_audit,certified_no_birth_T2_source_float,
    initial_spatial_grid_audit,_population_reference,_group_reference,
    _spatial_reference,_max_probability_error,exact_empty_selected_interval,
    CERTIFIED_A_POSTERIORI_TOLERANCE)
from ffbbp.variable_group import VariableCardinalityGroupModel
from ffbbp.continuous_influence import ContinuousInfluenceGroupModel

HERE=Path(__file__).resolve().parents[1]
ZERO=HERE/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'
MARK=HERE/'evidence/e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json'


def load(p):
    src=json.loads(p.read_text())
    return (GaussianGroupBridgeModel.from_dict(src['model']),
            SelectedGaussianProfile.from_dict(src['profile']),
            tuple(SelectedGaussianEpoch.from_dict(e) for e in src['epochs']))

@pytest.fixture(scope='module')
def frozen():return load(ZERO)


def test_every_reachable_structural_source_factor_has_proved_small_error(frozen):
    m,p,e=frozen
    r=enumerate_reachable_structural_audit(m,p,e)
    assert (r['first_epoch_world_count'],r['distinct_structural_parents_including_initial'])==(1058,12)
    assert (r['source_population_rows_certified'],r['source_group_event_rows_certified'],r['source_group_event_branches_checked'])==(12,46,58)
    assert F(r['max_population_row_L1_upper_exact'])<F(3,10**16)
    assert F(r['max_group_row_L1_upper_exact'])<F(7,10**17)
    spatial=r['first_epoch_source_spatial_grid_certificate']
    assert (spatial['conditional_rows'],spatial['site_probabilities'])==(74,274)
    assert F(spatial['maximum_row_L1_error_exact'])<F(2,10**16)
    assert r['all_q2_two_epoch_transition_arcs_reexecuted'] is False
    assert r['full_source_spatial_kernel_and_mark_density_arcs_enclosed'] is False

@pytest.mark.parametrize('input_path',[ZERO,MARK])
def test_no_birth_t2_source_error_vs_rational_interval(input_path):
    m,p,e=load(input_path)
    r=certified_no_birth_T2_source_float(m,p,e)
    assert r['source_zero_birth_complete_field_paths']==4
    assert 0<F(r['source_to_ideal_absolute_error_upper_exact'])<F(1,10**15)
    assert r['fully_conditional_posterior_error_bound'] is False
    assert r['source_float_is_within_ideal_exact_real_interval'] is False
    assert F(r['ideal_normalized_two_epoch_no_birth_joint_lower_exact'])>0
    assert F(r['ideal_normalized_two_epoch_no_birth_joint_upper_exact'])>F(r['ideal_normalized_two_epoch_no_birth_joint_lower_exact'])


def test_no_birth_context_is_independent_of_field_and_W(frozen):
    m,p,e=frozen
    r0=exact_empty_selected_interval(m,e[0],p)
    r1=exact_empty_selected_interval(m,e[1],p)
    assert r0[0]>0 and r1[0]>0
    row=_population_reference(m.group.base,None)
    assert ((),0) in row and row[((),0)][0]>0


def test_source_q1_refused_in_d6(frozen):
    m,p,e=frozen
    with pytest.raises(Refusal):enumerate_reachable_structural_audit(m,p,e,q=1)
    with pytest.raises(Refusal):certified_no_birth_T2_source_float(m,p,e,q=3)


def test_bad_group_population_input_refused(frozen):
    m,p,e=frozen
    with pytest.raises(Refusal):_group_reference(m.group.base,None,(1,0))
    with pytest.raises(Refusal):_group_reference(m.group.base,None,(0,0))
    with pytest.raises(Refusal):_spatial_reference(m.group.base,None,(0,1,2),(),0,((0.2,0.3),)*3)


def test_auditor_refuses_falsified_probabilities():
    with pytest.raises(Refusal):_max_probability_error(0.9,(F(1,2),F(1,2)))
    with pytest.raises(Refusal):_max_probability_error(-0.1,(F(1,2),F(1,2)))


def test_altered_group_math_is_not_certified(frozen):
    m,p,e=frozen
    real_method=VariableCardinalityGroupModel.group_kernel
    def bad_method(self,old,live):
        row=real_method(self,old,live)
        if len(row)==1:
            return tuple((event,groups,prob+0.001) for event,groups,prob in row)
        return row
    # A single altered group factor must be denied regardless of first-world sampling.
    with patch.object(VariableCardinalityGroupModel,'group_kernel',bad_method):
        with pytest.raises(Refusal):enumerate_reachable_structural_audit(m,p,e)


def test_altered_first_spatial_math_is_not_certified(frozen):
    m,p,e=frozen
    first=transition_row(m,None,2)
    real=ContinuousInfluenceGroupModel.spatial_kernel
    def corrupt(self,old,ids,groups,field,weights,**kwargs):
        row=real(self,old,ids,groups,field,weights,**kwargs)
        if not row:return row
        return tuple((site,prob+(0.001 if j==0 else 0)) for j,(site,prob) in enumerate(row))
    with patch.object(ContinuousInfluenceGroupModel,'spatial_kernel',corrupt):
        with pytest.raises(Refusal):initial_spatial_grid_audit(m,first)


def test_q2_source_parent_was_not_rewritten():
    raw=json.loads(ZERO.read_text())
    assert raw['schema']=='FFBBP_E7_E3G_B_INPUT_V1' and raw['research_claim']=='SOFT_ONLY'
    assert CERTIFIED_A_POSTERIORI_TOLERANCE==F(1,10**12)
