"""Small positive-tail controls for Poisson and association reporting."""
from itertools import product
import math

import pytest
from scipy.stats import poisson

from ffbbp.assignment import ranked_assignments
from ffbbp.common import Budget, BudgetExceeded, Refusal, WorkMeter, digest
from ffbbp.field import InferenceConfig, JointFilter
from ffbbp.finite_extent_pmbm import FiniteExtentClusterPMBM
from ffbbp.finite_extent_reference import FiniteExtentModel, count_pgf
from ffbbp.gaussian_model import GaussianModel, gaussian_example
from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM
from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile
from ffbbp.gaussian_multisensor_pmbm import GaussianMultiSensorPMBM
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from ffbbp.gaussian_pmbm import GaussianPMBM
from ffbbp.model import Model, example_model
from ffbbp.observations import Scan
from ffbbp.pmbm import PMBM


TINY = 2.**-60
POINTS = ('finite', 'gaussian', 'multisensor')
CLUSTERS = ('extent', 'cluster')


def point_model(kind, *, birth=.25, survival=TINY):
    if kind == 'finite':
        return Model(dict(example_model(D=1).to_dict(), birth=[[birth]],
                          birth_response=[[0.]], survival=[survival]))
    return GaussianModel(dict(gaussian_example(X=1, finite=True).to_dict(),
                              birth=[[birth]], birth_response=[[0.]], survival=survival))


def extent(rate, clutter=1.):
    return FiniteExtentModel(dict(
        model_kind=FiniteExtentModel.model_kind, id='positive-tail',
        site_centers=[[0.]], extent_covariances=[[[.5]]],
        birth_intensity=[2.], survival=[.5], transition=[[1.]],
        sensors={'A': dict(return_rates=[[rate]], mark_offsets=[[[0.]]],
                          measurement_covariance=[[.5]], clutter_rate=clutter,
                          clutter_mean=[0.], clutter_covariance=[[1.]])}))


def scan(t):
    return Scan(t, t+.5, 'A', str(t), ((0.,),))


def epoch(t):
    op = GaussianSensorOpportunity(t, 'A', str(t), digest(t), t+.5, ((0.,),))
    return GaussianPhysicalEpoch(t, float(t), t+1., (op,))


def conditional(kind, cap, rate=TINY, steps=2):
    budget = Budget(max_hypotheses=cap)
    if kind == 'extent':
        p = FiniteExtentClusterPMBM(extent(rate), budget)
        p.update_batch(epoch(0))
    elif kind == 'cluster':
        p = GaussianClusterPMBM(gaussian_example(), PoissonReturnProfile({'0': rate}), budget)
        p.update_batch(epoch(0), [0.])
    else:
        cls = dict(finite=PMBM, gaussian=GaussianPMBM, multisensor=GaussianMultiSensorPMBM)[kind]
        p = cls(point_model(kind, survival=rate), budget)
        for t in range(steps):
            if kind == 'multisensor':
                p.update_batch(epoch(t), [0.])
            else:
                p.update(scan(t), [0.])
    return p


def local_loss(p):
    item = p.ledger[-1]
    return item.get('discarded_mass_this_update', item.get('hypothesis_local_discarded_mass'))


@pytest.mark.parametrize('kind', POINTS + CLUSTERS)
@pytest.mark.parametrize('rate', [TINY, 2.**-51, .25])
def test_local_loss_includes_every_omitted_hypothesis(kind, rate):
    full, limited = (conditional(kind, cap, rate) for cap in (None, 1))
    assert len(full.hypotheses) == 2 and len(limited.hypotheses) == 1
    omitted = min(h.weight for h in full.hypotheses)
    assert omitted > 0 and local_loss(full) == 0
    assert math.isclose(local_loss(limited), omitted, rel_tol=1e-13)
    if kind == 'extent':
        # Equal variance target and clutter, both centered on the mark.
        odds = 2 * rate * math.exp(-rate)
        assert math.isclose(omitted, min(odds, 1.) / (1. + odds), rel_tol=1e-13)
    if kind in ('finite', 'extent'):
        assert limited.summary()['status'] == 'HYPOTHESIS_TRUNCATED_DIAGNOSTIC'
    if kind == 'finite':
        assert not limited.ledger[-1]['exact_conditional_history']
    if kind in ('cluster', 'gaussian', 'multisensor'):
        assert not limited.summary()['represented_hypotheses_untruncated']


@pytest.mark.parametrize('kind', POINTS)
def test_global_ranking_includes_local_frontiers(kind):
    full, limited = (conditional(kind, cap, rate=.5, steps=3) for cap in (None, 2))
    assert len(full.hypotheses) > 2
    assert local_loss(limited) == pytest.approx(math.fsum(
        sorted((h.weight for h in full.hypotheses), reverse=True)[2:]), rel=1e-12)


def test_frontier_mass_against_independent_enumeration():
    options = [[(-1, .5, None), (0, 1., None), (1, .75, None)],
               [(-1, .125, None), (0, .5, None), (1, TINY, None)],
               [(-1, 1., None), (1, .5, None)]]
    new = [.25, .125]
    weights = []
    for row in product(*options):
        used = [j for j, _, _ in row if j >= 0]
        if len(set(used)) == len(used):
            weights.append(math.prod(w for _, w, _ in row) *
                           math.prod(w for j, w in enumerate(new) if j not in used))
    weights.sort(reverse=True)
    for k in range(1, len(weights)+1):
        z, ranked, remainder = ranked_assignments(options, new, k, WorkMeter(1000, 10.),
                                                   with_remainder=True)
        assert math.isclose(math.exp(z), math.fsum(weights), rel_tol=1e-13)
        assert len(ranked) == k
        assert math.isclose(math.exp(remainder), math.fsum(weights[k:]), rel_tol=1e-13)
    assert ranked_assignments([[]], [], 1, WorkMeter(100, 10.)) == (-math.inf, [])


@pytest.mark.parametrize('kind', ('finite', 'gaussian'))
def test_joint_field_does_not_promote_small_pruning_to_enumeration(kind):
    result = JointFilter(point_model(kind), InferenceConfig(engine='finite'),
                         Budget(max_hypotheses=1)).run([scan(0), scan(1)])
    assert 0 < result['assurance']['max_local_discarded_mass'] < 1e-14
    assert result['status'] == 'APPROXIMATE_DIAGNOSTIC'


@pytest.mark.parametrize('kind', ('finite', 'gaussian'))
def test_tiny_poisson_tail_propagates_through_field_mixture(kind):
    model = point_model(kind, birth=TINY)
    joint = JointFilter(model, InferenceConfig(engine='finite'))
    result = joint.run([Scan(0, .5, 'A', 'inactive', (), active=False)])
    expected = -math.expm1(-TINY)
    assert result['tracking']['cardinality_pmf'] == [1.]
    assert math.isclose(result['tracking']['cardinality_tail'], expected, rel_tol=1e-13)
    for particle in joint.particles:
        tail = particle.filter.summary()['cardinality_unrepresented_tail']
        assert math.isclose(tail, expected, rel_tol=1e-13)


@pytest.mark.parametrize('kind', ('finite', 'gaussian'))
def test_sub_ulp_requested_cardinality_tolerance(kind):
    cls = PMBM if kind == 'finite' else GaussianPMBM
    p = cls(point_model(kind, birth=1.))
    p.update(Scan(0, .5, 'A', 'inactive', (), active=False), [0.])
    result = p.summary(cardinality_tail=TINY)
    n = len(result['cardinality_pmf']) - 1
    assert poisson.sf(n, 1.) <= TINY < poisson.sf(n-1, 1.)
    assert math.isclose(result['cardinality_unrepresented_tail'], poisson.sf(n, 1.), rel_tol=1e-13)
    for tolerance in (0., 1., math.nan):
        with pytest.raises(Refusal):
            p.summary(cardinality_tail=tolerance)


@pytest.mark.parametrize('rate,clutter,n', [
    (0., 0., 0), (TINY, 0., 0), (0., TINY, 1), (TINY, TINY, 2),
    (.1, .02, 20), (1.5, 1.75, 120), (12., 40., 200)])
def test_compound_count_tail_against_direct_target_count_mixture(rate, clutter, n):
    # Condition on physical target count, not the number of positive clusters.
    # Omitted target-count terms k >= 140 have total probability below 1e-199.
    result = count_pgf(extent(rate, clutter), sensor_ids=('A',), max_count=n)
    expected = math.fsum(poisson.pmf(k, 2.) * poisson.sf(n, k*rate + clutter)
                         for k in range(140))
    assert math.isclose(result['unrepresented_tail'], expected, rel_tol=2e-12)
    assert math.isclose(math.fsum(result['count_pmf']) + result['unrepresented_tail'],
                        1., rel_tol=2e-13)


@pytest.mark.parametrize('kind', ('finite', 'gaussian'))
def test_large_poisson_prefix_refused_before_allocation(kind):
    cls = PMBM if kind == 'finite' else GaussianPMBM
    p = cls(point_model(kind, birth=1e18), Budget(max_reference_terms=10))
    p.update(Scan(0, .5, 'A', 'inactive', (), active=False), [0.])
    with pytest.raises(BudgetExceeded, match='cardinality'):
        p.summary()


def test_poisson_prefix_exact_budget_and_subnormal_tail():
    from ffbbp.common import poisson_prefix, poisson_survival
    assert poisson_survival(1, 1.e-160) == 5.e-321
    assert len(poisson_prefix(1., .1, 3)[0]) == 3
    with pytest.raises(BudgetExceeded):
        poisson_prefix(1., .1, 2)
    with pytest.raises(Refusal):
        poisson_prefix(1., .1, 0)
