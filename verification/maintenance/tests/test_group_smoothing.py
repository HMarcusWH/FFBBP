"""Finite particle populations with actual zeros and very small positive tails."""
from collections import defaultdict
from dataclasses import replace
import math

import pytest

from ffbbp.interacting_group import demo_model
from ffbbp.interacting_group_smoothing import JointGHistorySmoother
from ffbbp.multisensor_group import ObservationOpportunity, PhysicalEpoch, SensorLaw


def example(birth):
    # Two observed ones require both targets to exist. The second field gives
    # these marks a very low probability, while all target marks remain possible.
    law = SensorLaw('A', (1.,), (.5,), 0., (1., 0.), 1.)
    model = replace(demo_model(), field_values=tuple((x, 0.) for x in (0., -40.)),
                    site_count=1, birth_site=(1.,), motion_transition=((1.,),),
                    birth_probability=(birth, birth), sensors=(law,),
                    influence_options=tuple((1., y) for y in (0., .5, 1.)))
    observed = ObservationOpportunity('A', 'id', 'ACTIVE', (1, 1), source_sha256='1'*64)
    run = JointGHistorySmoother(model, particles=64, seed=12, history_path_draws=32)
    run.update(PhysicalEpoch(0, 0., (observed,)))
    return run


def test_unreported_ancestral_histories_remain_positive():
    run = example(1.)
    paths = defaultdict(float)
    for p in run.particle_state:
        paths[p.state, p.event] += p.weight
    report = run.smooth('ANCESTRAL')
    cutoff = len(report['top_joint_histories'])
    assert cutoff == 20 < len(paths)
    tail = math.fsum(sorted(paths.values(), reverse=True)[cutoff:])
    assert 0 < tail < 2**-54
    assert report['unreported_joint_path_mass'] == pytest.approx(tail, abs=0, rel=1e-14)


@pytest.mark.parametrize('mode', ['ANCESTRAL', 'EXACT_OVERLAP_FFBS', 'EXTENDED_CLOUD_FFBS'])
def test_terminal_smoothing_compares_only_positive_support(mode):
    run = example(.5)
    assert any(p.weight == 0 for p in run.particle_state)
    expected = defaultdict(float)
    for p in run.particle_state:
        if p.weight > 0:
            expected[p.state] += p.weight
    report = run.smooth(mode)
    rows = report['epochs'][0]['state_posterior']
    actual = {(r['field'], r['site_states'], r['groups'], r['influence_modes']): r['probability'] for r in rows}
    assert actual == pytest.approx(dict(expected), abs=0, rel=1e-14)
