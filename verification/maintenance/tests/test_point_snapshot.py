"""Returned checkpoints must keep the approximation record at that epoch."""
from ffbbp.common import Budget, digest
from ffbbp.model import example_model
from ffbbp.observations import Scan
from ffbbp.pmbm import PMBM


def test_point_snapshot_retains_the_original_loss_history():
    model = example_model(D=1)
    budget = Budget(max_hypotheses=1)
    tracker = PMBM(model, budget)
    def advance(t):
        tracker.update(Scan(t, t+.5, 'A', str(t), ((0.,),)), [0.])
    advance(0)
    snapshot = tracker.state_dict()
    before = digest(snapshot)
    advance(1)
    assert tracker.ledger[1]['discarded_mass_this_update'] > 0.
    assert digest(snapshot) == before
    restored = PMBM.from_state(model, snapshot, budget)
    assert restored.epoch == 0
    assert len(restored.ledger) == 1
    assert restored.summary()['status'] == 'CONDITIONAL_ENUMERATED_BINARY64'
    snapshot['ledger'][0]['epoch'] = 7
    assert tracker.ledger[0]['epoch'] == 0
