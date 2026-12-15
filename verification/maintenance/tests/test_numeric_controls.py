"""Finite resource, proposal and numerical comparison checks."""
from math import inf, nan

import pytest

from ffbbp.common import BudgetExceeded, NumericInconclusive, Refusal, normalized
from ffbbp.u08b_native_graph import _maximum_error
from ffbbp.work_control import BudgetLedger, WorkProposal, verify_journal


def request(cpu, gpu=0.):
    return WorkProposal('EPOCH_EXACT', 'a'*64, 'b'*64, 'c'*64, 0, 'd'*64, 'cpu',
                        'world_transitions', 10, cpu, gpu, 64, 1., ())


def test_no_grants_from_a_zero_balance():
    ledger = BudgetLedger(cpu_total_ms=1.)
    with pytest.raises(BudgetExceeded):
        ledger.admit(request(0., 1e-10))
    initial = ledger.admit(request(1.))
    with pytest.raises(BudgetExceeded):
        ledger.admit(request(1e-10))
    ledger.settle(initial, measured_cpu_ms=1.)
    with pytest.raises(BudgetExceeded):
        ledger.admit(request(1e-10))
    assert verify_journal(ledger.journal)['valid']


def test_small_overrun_is_recorded_and_replayed():
    ledger = BudgetLedger(cpu_total_ms=1.)
    grant = ledger.admit(request(1e-12))
    with pytest.raises(BudgetExceeded):
        ledger.settle(grant, measured_cpu_ms=1e-10)
    assert ledger.journal[-1]['disposition'] == 'OVER_BUDGET'
    assert verify_journal(ledger.journal)['valid']
    assert not verify_journal([])['valid']


def test_normalization_preserves_support_or_refuses():
    with pytest.raises(NumericInconclusive):
        normalized([1e-300, 1e300])
    assert list(normalized([0., 1e308, 1e308])) == [0., .5, .5]


@pytest.mark.parametrize('observed,tolerance', [([0., nan], 1.), ([0.], 0.), ([0., 1.], nan),
                                                 ([0., inf], inf), ([0., 1.], -.1)])
def test_graph_score_discrepancy_requires_comparable_vectors(observed, tolerance):
    with pytest.raises(Refusal):
        _maximum_error([0., 1.], observed, tolerance)
    assert _maximum_error([0., 1.], [0., .75], .25) == .25
