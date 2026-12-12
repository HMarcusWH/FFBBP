"""S7 Phase-A source, mathematical counterexample and typed-scope regressions."""
from dataclasses import replace
from fractions import Fraction as F
import pytest
from ffbbp.e7_s7_automaton import (
    RationalObservationHMM, ScopeRefusal,binary_symbols,from_conditional_emission,
    probability_forward,equivalence_exact,exact_one_epoch_tv,
    shared_latent_coupling_tv_upper,
)
from ffbbp.e7_s7_causal_counterexample import construct_worlds,physical_history_facts
from ffbbp.e7_s7_history_reference import complete_history_probability
from ffbbp.e7_s7_identifiability import finite_event_tv_lower,assert_bound_direction,no_detector_advantage_claim
from ffbbp.e7_s7_observable_law import check_source_identity,check_source_specific_alias_identity,frozen_contract

@pytest.fixture(scope='module')
def yz():return construct_worlds(include_independent_probes=True)
@pytest.fixture(scope='module')
def yy():return construct_worlds(include_independent_probes=False)

def test_source_lock_exact():
    result=check_source_identity()
    assert result['status']=='PINNED_SOURCE_IDENTITY_PASS'
    assert result['n_files']==5

def test_source_lock_refuses_wrong_bytes(tmp_path):
    with pytest.raises(Exception,match='source identity changed'):
        check_source_identity(tmp_path)

def test_s5_alias_symbolic_source_condition():
    r=check_source_specific_alias_identity()
    assert r['status']=='SOURCE_CONDITIONAL_ALL_HORIZON_ALIAS_IDENTITY'
    assert r['general_S5_nonalias_exact_equivalence'] is False

def test_s5_law_explicit_limits():
    r=frozen_contract()
    assert r.nominal_marks_per_epoch==13
    assert r.tested_horizons==(1,2,4,8,16)
    assert r.general_nonalias_exact_arithmetic is False

def test_physical_histories_differ():
    f=physical_history_facts()
    assert f['world_A_physical_X1_equals_X2']=='1'
    assert f['world_B_physical_X1_equals_X2']=='1/2'
    assert f['world_B_sensor_Y_depends_on_actual_X']=='YES_DELTA_1_OVER_8'

def test_complete_mask_normalization(yy,yz):
    for pair in (yy,yz):
        for model in pair:
            assert sum(model.initial)==1
            assert all(sum(r)==1 for r in model.transition)
            for state in model.emissions:
                for mask in {(tuple(x is not None for x in y)) for y in model.symbols}:
                    ys=binary_symbols(len(mask),(mask,))
                    assert sum(state[model.symbols.index(y)] for y in ys)==1

def test_no_probe_exact_all_horizon_equivalence(yy):
    result=equivalence_exact(*yy)
    assert result['status']=='EXACT_EQUALITY'
    assert result['all_finite_horizons'] is True
    assert result['explicit_observation_alphabet_size']==9

def test_no_probe_equal_fixed_words_up_to_16(yy):
    for t in (1,2,4,8,16):
        y=((1,0),)*t
        assert probability_forward(yy[0],y)==probability_forward(yy[1],y)

def test_with_probe_exactly_distinct(yz):
    r=equivalence_exact(*yz,max_symbol_products=1000)
    assert r['status']=='PROVED_DISTINCT_BY_OBSERVABLE_WITNESS'
    assert r['length']>=1
    assert F(r['probability_a'])-F(r['probability_b'])==F(r['signed_gap'])

def test_truth_probe_event_witness(yz):
    obs=((None,None,1,1),)
    assert probability_forward(yz[0],obs)==F(5,16)
    assert probability_forward(yz[1],obs)==F(1,4)
    r=finite_event_tv_lower(*yz,obs)
    assert r['TV_lower']=='1/16'
    assert r['direction']=='LOWER'
    assert r['is_a_full_law_TV_upper_bound'] is False

def test_tv_exact_at_one_epoch(yz):
    tv=exact_one_epoch_tv(*yz,(True,True,True,True))
    assert tv>=F(1,16)
    assert tv<=1

def test_no_probe_tv_zero_fixed_alphabet(yy):
    assert exact_one_epoch_tv(*yy,(True,True))==0
    r=shared_latent_coupling_tv_upper(*yy,((True,True),)*16)
    assert r['status']=='RIGOROUS_BOUND'
    assert r['direction']=='UPPER'
    assert r['total_variation_upper']=='0'

def test_truth_probe_tv_shared_path_upper(yz):
    r=shared_latent_coupling_tv_upper(*yz,((True,True,True,True),)*8)
    assert r['status']=='RIGOROUS_BOUND'
    assert r['direction']=='UPPER'
    assert 0<F(r['total_variation_upper'])<=1

def test_no_coupling_from_changed_transition(yz):
    a,b=yz
    changed=replace(b,transition=((F(9,10),F(1,10)),(F(1,10),F(9,10))))
    assert shared_latent_coupling_tv_upper(a,changed,((True,)*4,))['status']=='BOUND_UNAVAILABLE'

def test_event_lower_not_upper(yz):
    r=finite_event_tv_lower(*yz,((None,None,1,1),))
    with pytest.raises(ScopeRefusal,match='LOWER_BOUND_CANNOT_BE_UPPER'):
        assert_bound_direction(r,'UPPER')

def test_false_detector_advantage_from_lower_rejected(yz):
    lower=finite_event_tv_lower(*yz,((None,None,1,1),))
    r=no_detector_advantage_claim(lower,F(1,2),F(1,10))
    assert r['status']=='BOUND_UNAVAILABLE'

def test_full_upper_bound_informs_detector_advantage(yy):
    upper=shared_latent_coupling_tv_upper(*yy,((True,True),))
    r=no_detector_advantage_claim(upper,F(1,2),F(1,10))
    assert r['exceeds_bound'] is True

def test_missingness_is_not_observed_zero(yy):
    for m in yy:
        assert probability_forward(m,((None,None),))==1
        assert probability_forward(m,((0,0),)) != 1
        assert probability_forward(m,((0,None),))==sum(probability_forward(m,((0,k),)) for k in (0,1))

def test_source_history_oracle_independent_contraction(yy,yz):
    for pair in (yy,yz):
        full=(1,0,1,0) if pair is yz else (1,0)
        missing=(None,0,None,1) if pair is yz else (None,0)
        for model in pair:
            for obs in ((full,), (full,missing), (full,missing,full), (full,missing,full,missing)):
                assert probability_forward(model,obs)==complete_history_probability(model,obs)

def test_history_budget_refusal(yy):
    with pytest.raises(ValueError,match='HISTORY_WORK_BUDGET_REFUSAL'):
        complete_history_probability(yy[0],((1,0),)*8, max_paths=100)

def test_automaton_budget_refusal(yz):
    r=equivalence_exact(*yz,max_symbol_products=1)
    assert r['status']=='RESOURCE_EXHAUSTED'
    assert r['all_horizon_equality_not_established'] is True

def test_measure_mismatch_refused(yy,yz):
    with pytest.raises(ScopeRefusal,match='base-measure/alphabet'):
        equivalence_exact(yy[0],yz[0])

def test_float_coefficient_refused():
    with pytest.raises(ScopeRefusal,match='floats'):
        from_conditional_emission('f','measure',('s',),(1,),((1,),),((0,),(1,)),lambda s,y: .5)

def test_missing_outcome_partition_fails_if_incomplete(yy):
    original=yy[0]
    with pytest.raises(ScopeRefusal,match='incomplete binary'):
        replace(original,symbols=original.symbols[:-1],emissions=tuple(x[:-1] for x in original.emissions))

def test_transition_unnormalized_refused(yy):
    with pytest.raises(ScopeRefusal,match='transition'):
        replace(yy[0],transition=((F(2,3),F(1,3)),(F(1,2),F(2,3))))

def test_no_unqualified_mechanism_claim(yz):
    result=equivalence_exact(*yz)
    assert 'physical_causality' not in result
    assert result['precision']=='EXACT_FRACTION'

def test_s7_cli_source_artifact(tmp_path):
    import json
    from ffbbp.cli import main
    target=tmp_path/'e7_s7_report.json'
    assert main(['e7-s7-identifiability','--out',str(target)])==0
    actual=json.loads(target.read_text())
    assert actual['restricted_Y_all_horizon_observational_equality']['status']=='EXACT_EQUALITY'
    assert actual['new_scientific_confirmation']=='NOT_RUN'
