"""One-step particle predictions preserve representable subnormal probabilities."""
from dataclasses import replace
import math

import pytest

from ffbbp import continuous_influence, gaussian_group_bridge, interacting_group, variable_group
from ffbbp.continuous_influence_smc import ContinuousInfluenceParticleFilter
from ffbbp.gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from ffbbp.interacting_group_rejuvenated import JointGResampleMoveFilter
from ffbbp.interacting_group_smc import JointGParticleFilter
from ffbbp.multisensor_group import ObservationOpportunity, PhysicalEpoch, SensorLaw
from ffbbp.u05_joint import CountOpportunity, OperatorOpportunity, JointEpoch, demo_model
from ffbbp.u05_joint_smc import CoupledGroupFilter
from ffbbp.variable_group_smc import VariableGParticleFilter


@pytest.mark.parametrize('rate', [739., 741.])
@pytest.mark.parametrize('engine', [
    JointGParticleFilter, JointGResampleMoveFilter, VariableGParticleFilter,
    ContinuousInfluenceParticleFilter, CoupledGroupFilter,
])
def test_no_detections(engine, rate):
    # All targets are invisible. An active, empty report has Poisson mass exp(-rate).
    law = SensorLaw('A', (0., 0.), (.5, .5), rate, (1., 0.), 0.)
    epoch = PhysicalEpoch(0, 0., (
        ObservationOpportunity('A', 'id', 'ACTIVE', (), source_sha256='1'*64),))
    if engine is CoupledGroupFilter:
        m = demo_model(continuous=False)
        model = replace(m, group=replace(m.group, sensors=(law,)))
        epoch = JointEpoch(epoch,
                           CountOpportunity('C', 'count', 'UNAVAILABLE', None, 0., '2'*64),
                           OperatorOpportunity('O', 'operator', 'UNAVAILABLE', None, None, '3'*64))
    elif engine is ContinuousInfluenceParticleFilter:
        m = continuous_influence.demo_model()
        model = replace(m, base=replace(m.base, sensors=(law,)))
    elif engine is VariableGParticleFilter:
        model = replace(variable_group.demo_model(), sensors=(law,))
    else:
        model = replace(interacting_group.demo_model(), sensors=(law,))
    solver = engine(model, particles=32)
    predicted = solver.update(epoch)
    # The Poisson mass is rounded to binary64 before taking the logarithm.
    assert solver.log_evidence == pytest.approx(math.log(math.exp(-rate)), rel=0., abs=1e-10)
    assert predicted == math.exp(-rate) > 0.


def test_gaussian_clutter_prediction():
    m = gaussian_group_bridge.demo_model()
    model = replace(m, group=replace(m.group, base=replace(m.group.base, birth_rate=0.)))
    # Solve -.2 + log(.12) + log N(x | .3, 2.5) = -741 for one A mark, B empty.
    x = .3 + math.sqrt(5*(741. - .2 + math.log(.12) - .5*math.log(5*math.pi)))
    rows = tuple(GaussianSensorOpportunity(0, sensor, f'evt-{sensor}', origin, .5, marks,
                                          'ACTIVE', raw_origin_sha256=origin)
                 for sensor, marks, origin in [('A', ((x,),), '4'*64), ('B', (), '5'*64)])
    solver = GaussianGroupBridgeSMC(model, particles=32)
    predicted = solver.update(GaussianPhysicalEpoch(0, 0., 1., rows))
    assert solver.log_evidence == pytest.approx(-741., rel=0., abs=.02)
    assert predicted == math.exp(-741.) > 0.
