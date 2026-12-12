"""Independent finite source-law test witnesses for D2; not operational science."""
from __future__ import annotations
import copy,json,math
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_d_quantile_temporal import ideal_two_epoch_coarsened_TV_bound
from ffbbp.e7_e3g_d2_population_moments import (
    _worlds_after_one_epoch, _survival_birth_weights, _moment_enclosure,
    _initial_cardinality_enclosure, certified_first_two_epoch_moments,
    moment_weighted_two_epoch_TV, denominator_guard_posterior_envelope,
)
ROOT=Path(__file__).resolve().parents[1]
SCEN=json.loads((ROOT/'evidence/e7_e3g_c_count_bounds/SCENARIO_TWO_Q3.json').read_text())

def pair():
    return GaussianGroupBridgeModel.from_dict(SCEN['model']),SelectedGaussianProfile.from_dict(SCEN['profile'])

def schedule():return ({'A':'SCHEDULED','B':'SCHEDULED'},)*2


def test_exact_initial_normalized_population_moments():
    m,_=pair();b=m.group.base
    rows=_survival_birth_weights(b,None)
    low,hi=_moment_enclosure(rows)
    ref=sum((len(ids)+k)*p for ids,k,p in b.population_kernel(None))
    assert abs(F.from_float(ref)-(low+hi)/2)<F(1,10**13)
    assert F(88,100)<low<=hi<F(90,100)
    bounds=[_initial_cardinality_enclosure(rows,n) for n in range(3)]
    assert sum(a for a,b in bounds)<=1<=sum(b for a,b in bounds)
    for k,(a,c) in enumerate(bounds):
        source=sum(p for ids,b,p in b.population_kernel(None) if len(ids)+b==k)
        assert abs(F.from_float(source)-(a+c)/2)<F(1,10**13)


def test_exhaustive_next_epoch_source_population_rows_in_brackets():
    m,_=pair(); b=m.group.base
    count=0
    for n in (0,1,2):
        for old in _worlds_after_one_epoch(b,n):
            low,hi=_moment_enclosure(_survival_birth_weights(b,old))
            source=sum((len(ids)+k)*p for ids,k,p in b.population_kernel(old))
            assert abs(F.from_float(source)-(low+hi)/2)<F(1,10**13)
            count+=1
    assert count==1+2+8


def test_source_moment_upper_and_strict_outward_bounds():
    m,p=pair();r=certified_first_two_epoch_moments(m,p)
    assert r['schema'].endswith('_V1')
    assert F(89,100)<F(r['E_N1_upper_exact'])<F(90,100)
    assert F(14,10)<F(r['E_N2_upper_exact'])<F(141,100)
    assert [x['legal_first_epoch_structural_state_count'] for x in r['conditional_cardinality_envelopes']]==[1,2,8]
    assert not r['full_source_binary64_population_evaluation_certified']
    assert r['decision'].startswith('ABSTAIN')


@pytest.mark.parametrize('q', (1,2,3))
def test_two_epoch_bound_tighter_than_prior_D(q):
    m,p=pair()
    old=ideal_two_epoch_coarsened_TV_bound(m,p,q,schedule())
    r=moment_weighted_two_epoch_TV(m,p,q,schedule())
    v=F(r['two_epoch_TV_upper_exact'])
    assert v<F(old['joint_T2_total_variation_upper_exact'])
    assert r['decision'].startswith('ABSTAIN')
    assert not r['source_binary64_numerical_error_included']
    assert not r['actual_q>1_two_entity_T2_inference_executed']
    if q==1:assert F(975,1000)<v<F(98,100)
    if q==2:assert F(563,1000)<v<F(564,1000)
    if q==3:assert F(433,1000)<v<F(434,1000)
    terms=sum(F(r[key]) for key in (
        'first_epoch_TV_contribution_exact',
        'second_epoch_fresh_quantization_contribution_exact',
        'second_epoch_survivor_parent_coupling_contribution_exact'))
    assert terms==F(r['raw_bound_exact'])


def test_schedule_semantics_propagate_and_may_not_convert_missing_to_unavailable():
    m,p=pair()
    full=moment_weighted_two_epoch_TV(m,p,3,schedule())
    partial=moment_weighted_two_epoch_TV(m,p,3,({'A':'UNAVAILABLE','B':'SCHEDULED'},)*2)
    none=moment_weighted_two_epoch_TV(m,p,3,({'A':'UNAVAILABLE','B':'UNAVAILABLE'},)*2)
    assert F(full['two_epoch_TV_upper_exact'])>F(partial['two_epoch_TV_upper_exact'])>F(none['two_epoch_TV_upper_exact'])>0
    with pytest.raises(Refusal):moment_weighted_two_epoch_TV(m,p,3,({'A':'SCHEDULED','B':'SCHEDULED'}, {'A':'M','B':'SCHEDULED'}))


def test_zero_W_response_gains_prove_exactness_of_coarsened_G_and_status():
    src=copy.deepcopy(SCEN)
    src['model']['group']['base']['field_motion_gain']=0.0
    src['model']['field_return_gain']=0.0
    m=GaussianGroupBridgeModel.from_dict(src['model']);p=pair()[1]
    for q in (1,2,3):
        r=moment_weighted_two_epoch_TV(m,p,q,schedule())
        assert F(r['two_epoch_TV_upper_exact'])==0
    # W itself is still continuous, hence TV cannot be zero INCLUDING W.


def test_posterior_denominator_refusal_for_real_D2_without_Q_reference():
    m,p=pair();bound=moment_weighted_two_epoch_TV(m,p,3,schedule())
    result=denominator_guard_posterior_envelope(
        tv_upper=F(bound['two_epoch_TV_upper_exact']),
        base_event_interval=(F(1,5),F(1,5)),
        base_event_and_claim_interval=(F(1,10),F(1,10)),
        observation_type='DISCRETE_G_AND_EP_MU_CATEGORIES_T2',
        evidence_assumption='ASSUMED_NOT_AUDITED_SOURCE_MASS')
    assert result['status']=='REFUSED_UNCONTROLLED_POSTERIOR_DENOMINATOR'
    assert result['decision']=='ABSTAIN'


def test_generic_conditional_algebraic_posterior_enclosure_toy_only():
    r=denominator_guard_posterior_envelope(
        tv_upper=F(1,20),base_event_interval=(F(9,10),F(9,10)),
        base_event_and_claim_interval=(F(1,2),F(1,2)),
        observation_type='DISCRETE_G_AND_EP_MU_CATEGORIES_T2',
        evidence_assumption='ASSUMED_NOT_AUDITED_SOURCE_MASS')
    assert r['status']=='ALGEBRAIC_ONLY_ASSUMED_REFERENCE_Q_MASSES'
    assert F(r['posterior_lower_exact'])==F(9,19)
    assert F(r['posterior_upper_exact'])==F(11,17)
    assert not r['source_Q_masses_verified']
    assert r['decision']=='ABSTAIN'


@pytest.mark.parametrize('wrong',(
    {'tv_upper':'1/10'},
    {'tv_upper':F(-1,10)},
    {'base_event_interval':(F(1,2),'1/2')},
    {'base_event_and_claim_interval':(F(9,10),F(19,20))},
    {'observation_type':'GAUSSIAN_FULL_RECORD'},
    {'evidence_assumption':'SOURCE_VERIFIED'},
))
def test_posterior_assumption_and_bad_interval_refusals(wrong):
    args=dict(tv_upper=F(1,10),base_event_interval=(F(1,2),F(3,5)),
        base_event_and_claim_interval=(F(1,5),F(2,5)),
        observation_type='DISCRETE_G_AND_EP_MU_CATEGORIES_T2',
        evidence_assumption='ASSUMED_NOT_AUDITED_SOURCE_MASS')
    args.update(wrong)
    with pytest.raises(Refusal):denominator_guard_posterior_envelope(**args)


def test_no_new_G_T2_backend_or_Phase_C_mutation():
    from ffbbp.e7_e3g_population_quadrature import _bounded_model
    import inspect
    assert 'b.max_live==2 and order!=1' in inspect.getsource(_bounded_model)
    # Mathematical D2 report doesn't claim it ran an executable source filter.
    m,p=pair();assert not moment_weighted_two_epoch_TV(m,p,2,schedule())['actual_q>1_two_entity_T2_inference_executed']
