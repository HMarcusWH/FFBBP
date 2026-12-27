"""Issue-independent controls for exact observable laws and mark typing."""
from fractions import Fraction as F

import pytest

from ffbbp.e7_s7_automaton import (
    RationalObservationHMM, ScopeRefusal, equivalence_exact, exact_one_epoch_tv,
    from_conditional_emission, probability_forward, shared_latent_coupling_tv_upper,
)
from ffbbp.e7_s7_history_reference import complete_history_probability
from ffbbp.e7_s7_identifiability import finite_event_tv_lower


def coin(p):
    return RationalObservationHMM(
        'coin', 'binary', ('s',), (1,), ((1,),), ((0,), (1,)), ((1-p, p),)
    )


@pytest.mark.parametrize('bits', [55, 60, 200, 1024])
def test_sub_ulp_witness_keeps_integer_priors_exact(bits):
    gap = F(1, 2**bits)
    a, b = coin(F(1, 2)), coin(F(1, 2) + gap)
    assert exact_one_epoch_tv(a, b, (True,)) == gap
    result = equivalence_exact(a, b)
    assert result['status'] == 'PROVED_DISTINCT_BY_OBSERVABLE_WITNESS'
    assert result['word'] == [[0]]
    assert result['signed_gap'] == result['checked_word_probability'] == str(gap)
    assert complete_history_probability(a, result['word']) - complete_history_probability(b, result['word']) == gap
    assert equivalence_exact(a, a)['status'] == 'EXACT_EQUALITY'


def test_integer_rows_are_exact_and_detached():
    pi, t, e = [1], [[1]], [[0, 1]]
    model = RationalObservationHMM('coin', 'binary', ['s'], pi, t, [(0,), (1,)], e)
    pi[0] = t[0][0] = e[0][1] = 0
    assert probability_forward(model, [(1,), (1,)]) == 1
    assert all(type(x) is F for row in (model.initial, *model.transition, *model.emissions) for x in row)
    assert type(exact_one_epoch_tv(model, coin(0), (True,))) is F
    assert shared_latent_coupling_tv_upper(model, coin(0), [(True,)])['total_variation_upper'] == '1'


@pytest.mark.parametrize('mark', [False, True, 0.0, 1.0, F(1), [1]])
def test_both_evaluators_require_integer_binary_marks(mark):
    m = coin(1)
    with pytest.raises(ScopeRefusal, match='outside declared alphabet'):
        probability_forward(m, [(mark,)])
    with pytest.raises(ValueError, match='not in the declared finite law'):
        complete_history_probability(m, [(mark,)])


def test_one_shot_event_is_identical_in_both_laws_and_report():
    report = finite_event_tv_lower(coin(F(1, 2)), coin(F(3, 4)), (iter([1]) for _ in range(2)))
    assert report['horizon'] == 2 and report['witness'] == [[1], [1]]
    assert (report['probability_a'], report['probability_b'], report['TV_lower']) == ('1/4', '9/16', '5/16')
    with pytest.raises(ScopeRefusal, match='empty history'):
        probability_forward(coin(0), iter(()))
    with pytest.raises(ValueError, match='nonempty history'):
        complete_history_probability(coin(0), iter(()))


def test_one_shot_alphabet_is_available_to_every_state():
    m = from_conditional_emission(
        'fixed', 'binary', iter(('a', 'b')), (1, 0), ((1, 0), (0, 1)),
        iter(((0,), (1,))), lambda s, y: int(y == (0,))
    )
    assert m.emissions == ((1, 0), (1, 0))
    assert equivalence_exact(m, coin(0))['status'] == 'EXACT_EQUALITY'


def test_missing_shared_support_is_a_scope_refusal():
    m = coin(1)
    with pytest.raises(ScopeRefusal, match='missing support'):
        shared_latent_coupling_tv_upper(m, m, [(False,)])
    with pytest.raises(ScopeRefusal, match='missing support'):
        exact_one_epoch_tv(m, m, (False,))
