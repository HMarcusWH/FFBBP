"""DEV54 CPU backend regressions; native checks require their own locked profile.

No absence test is converted into native acceptance. Existing U08B source locks
and native environment assertions retain their historical scope.
"""
from __future__ import annotations

import copy
import builtins
import math
from types import SimpleNamespace

import numpy as np
import pytest

from ffbbp.common import Refusal
from ffbbp.u06_exact_gp_contract import exact_torch_gp
from ffbbp.u06b_native_adapters import native_gpytorch_exact_regression, native_pyg_logits
from ffbbp.u06b_u05_bridge import normalized_proposal_from_logits
from ffbbp.u05_joint import demo_model


def gp_inputs(**changes):
    inputs = dict(
        train_points=((0., 0., 0.), (1., 0., 0.), (2., 1., 0.)),
        train_values=(.1, .8, -.1), query_points=((.5, .1, 0.), (1.5, .1, 0.)),
        noise_variances=(.05, .08, .1), time_lengthscale_seconds=.8,
        spatial_lengthscale_meters=1.1, kernel_variance=1.3, prior_mean=.123456789012345,
    )
    inputs.update(changes)
    return inputs


@pytest.fixture(scope='module')
def torch_cpu():
    torch = pytest.importorskip('torch')
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    yield torch
    torch.set_num_threads(previous)


@pytest.fixture(scope='module')
def native(torch_cpu):
    pytest.importorskip('gpytorch')
    pytest.importorskip('torch_geometric')
    return torch_cpu


@pytest.mark.parametrize('bad', [
    {'time_lengthscale_seconds': 10**400},
    {'train_points': ((10**400, 0, 0), (1, 0, 0), (2, 1, 0))},
    {'train_values': (10**400, .8, -.1)},
    {'prior_mean': 10**400},
])
def test_unrepresentable_gp_values_are_structured_refusals(bad):
    with pytest.raises(Refusal):
        exact_torch_gp(**gp_inputs(**bad))


def test_native_binary_load_failure_is_a_structured_refusal(monkeypatch):
    original = builtins.__import__
    def broken(name, *args, **kwargs):
        if name == 'torch':
            raise OSError('injected missing native library')
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', broken)
    with pytest.raises(Refusal, match='GPyTorch reference environment missing'):
        native_gpytorch_exact_regression(**gp_inputs())


def test_subnormal_scale_retains_zero_distance_and_independent_limit(torch_cpu):
    inputs = gp_inputs(time_lengthscale_seconds=1e-320)
    result = exact_torch_gp(**inputs)
    assert result['posterior_mean'] == [inputs['prior_mean']]*2
    assert result['posterior_covariance'] == [[1.3, 0.], [0., 1.3]]
    variances = [1.3 + noise for noise in inputs['noise_variances']]
    expected = -.5*math.fsum((value-inputs['prior_mean'])**2 / variance
                            + math.log(2*math.pi*variance)
                            for value, variance in zip(inputs['train_values'], variances))
    assert result['log_marginal_likelihood_estimate'] == pytest.approx(expected, abs=1e-14)


def test_large_coordinates_keep_finite_scaled_separation(torch_cpu):
    inputs = gp_inputs(train_points=((0., -1e308, 0.), (0., 1e308, 0.)),
                       train_values=(1., -1.), query_points=((0., 0., 0.),),
                       noise_variances=(.1, .1), spatial_lengthscale_meters=1e308, prior_mean=0.)
    result = exact_torch_gp(**inputs)
    cross = 1.3*math.exp(-.5)
    expected_variance = 1.3-2*cross**2/(1.3+.1+1.3*math.exp(-2.))
    assert result['posterior_mean'][0] == pytest.approx(0., abs=1e-14)
    assert result['posterior_covariance'][0][0] == pytest.approx(expected_variance, abs=1e-14)


def test_reference_nonfinite_mean_refused_before_return(torch_cpu, monkeypatch):
    solve = torch_cpu.cholesky_solve
    def broken(rhs, lower):
        answer = solve(rhs, lower)
        if rhs.shape[1] == 1:
            answer[:] = float('nan')
        return answer
    monkeypatch.setattr(torch_cpu, 'cholesky_solve', broken)
    with pytest.raises(Refusal, match='posterior mean'):
        exact_torch_gp(**gp_inputs())


def test_reference_unresolved_covariance_spectrum_is_refused(torch_cpu, monkeypatch):
    monkeypatch.setattr(torch_cpu.linalg, 'eigvalsh',
                        lambda matrix: torch_cpu.full((matrix.shape[0],), float('nan')))
    with pytest.raises(Refusal, match='covariance projection'):
        exact_torch_gp(**gp_inputs())


def test_training_covariance_overflow_is_refused(torch_cpu):
    with pytest.raises(Refusal, match='training covariance'):
        exact_torch_gp(**gp_inputs(kernel_variance=1.5e308, noise_variances=(1.5e308,)*3))


@pytest.mark.parametrize('noise', [(.05, .08, .1), (1e-10, 2e-10, 1e-9)])
def test_native_gp_keeps_binary64_parameters_and_supplied_noise(native, noise):
    inputs = gp_inputs(noise_variances=noise)
    before = copy.deepcopy(inputs)
    result = native_gpytorch_exact_regression(**inputs)
    assert result['max_reference_mean_abs_error'] <= 2e-14
    assert result['max_reference_cov_abs_error'] <= 2e-14
    assert inputs == before
    assert result['independent_model_science_qualified'] is False
    assert result['numerical_enclosure_certified'] is False


@pytest.mark.parametrize('mean,cov', [
    ([float('nan'), 0.], [[1., 0.], [0., 1.]]),
    ([float('inf'), 0.], [[1., 0.], [0., 1.]]),
    ([0.], [[1., 0.], [0., 1.]]),
    ([[0.], [0.]], [[1., 0.], [0., 1.]]),
    ([0., 0.], [[float('nan'), 0.], [0., 1.]]),
    ([0., 0.], [[1.]]),
    ([0., 0.], [[1., 1.], [0., 1.]]),
    ([0., 0.], [[-1., 0.], [0., 1.]]),
])
def test_native_gp_malformed_outputs_are_refused(native, monkeypatch, mean, cov):
    import gpytorch
    result = SimpleNamespace(mean=native.tensor(mean, dtype=native.float64),
                             covariance_matrix=native.tensor(cov, dtype=native.float64))
    monkeypatch.setattr(gpytorch.models.ExactGP, '__call__', lambda *args, **kwargs: result)
    with pytest.raises(Refusal, match='invalid native GP'):
        native_gpytorch_exact_regression(**gp_inputs())


@pytest.mark.parametrize('flag', [1, 'yes', 'false', [], None])
def test_graph_research_admission_requires_boolean_true(flag):
    with pytest.raises(Refusal, match='research only'):
        native_pyg_logits(None, [], allow_untrained_research=flag)


def worlds():
    model = demo_model(continuous=False, max_live=2, max_ever_born=2)
    return model, [row[0] for row in model.group.transition_events(None)]


def test_native_graph_preserves_caller_rng_replay_and_inputs(native, monkeypatch):
    model, states = worlds()
    before = copy.deepcopy(states)
    state = native.get_rng_state().clone()
    # The global convenience call also seeds GPUs. CPU-only work must not call it.
    def seed_all(*args, **kwargs):
        raise AssertionError('must not seed unrelated devices')
    monkeypatch.setattr(native, 'manual_seed', seed_all)
    first = native_pyg_logits(model, states, seed=17, allow_untrained_research=True)
    assert native.equal(native.get_rng_state(), state)
    second = native_pyg_logits(model, states, seed=17, allow_untrained_research=True)
    assert native.equal(native.get_rng_state(), state)
    assert first == second
    assert states == before
    assert all(value > 0 for value in first['proposal_q'])
    assert math.fsum(first['proposal_q']) == pytest.approx(1., abs=1e-14)


def test_native_graph_failure_restores_caller_rng(native, monkeypatch):
    from torch_geometric.nn import GCNConv
    model, states = worlds()
    state = native.get_rng_state().clone()
    def fail(*args, **kwargs):
        raise RuntimeError('injected backend execution failure')
    monkeypatch.setattr(GCNConv, 'forward', fail)
    with pytest.raises(Refusal, match='native graph evaluation failed'):
        native_pyg_logits(model, states, allow_untrained_research=True)
    assert native.equal(native.get_rng_state(), state)


@pytest.mark.parametrize('seed', [0, 17, 99])
def test_native_graph_dense_arithmetic_and_batch_order(native, seed):
    from ffbbp.u08b_native_graph import dense_parity
    model, states = worlds()
    reference = dense_parity(model, states, seed=seed)
    assert reference['worlds'] == 74
    assert reference['max_abs_logit_error'] <= 2e-6
    reversed_scores = native_pyg_logits(model, list(reversed(states)), seed=seed,
                                       allow_untrained_research=True)['graph_logits']
    assert np.allclose(reference['native_logits'], list(reversed(reversed_scores)),
                       atol=2e-6, rtol=0.)
    singleton = native_pyg_logits(model, states[:1], seed=seed,
                                 allow_untrained_research=True)['graph_logits'][0]
    assert abs(singleton-reference['native_logits'][0]) <= 2e-6


@pytest.mark.parametrize('size', [1, 10, 2000])
def test_proposal_normalization_preserves_exact_outputs_with_two_reductions(monkeypatch, size):
    logits = [float((i % 7)-3)*100 for i in range(size)]
    unscaled = [math.exp(value-max(logits)) for value in logits]
    initial = [.95*value/math.fsum(unscaled)+.05/size for value in unscaled]
    expected = [value/math.fsum(initial) for value in initial]
    original = math.fsum
    lengths = []
    def measured(values):
        lengths.append(len(values))
        return original(values)
    monkeypatch.setattr(math, 'fsum', measured)
    assert normalized_proposal_from_logits(logits) == expected
    assert lengths == [size, size]


@pytest.mark.parametrize('continuous', [False, True])
def test_native_temporal_gp_and_graph_preserve_synthetic_filter_target(native, continuous):
    from ffbbp.advance_dynamic import infer, synthetic_epoch, revise
    model = demo_model(continuous=continuous, max_live=1, max_ever_born=2)
    epochs = [synthetic_epoch(0), synthetic_epoch(1, count=2)]
    settings = dict(particles=8, candidates=2, move=True, seed=911)
    reference = infer(model, epochs, native=False, **settings)
    actual = infer(model, epochs, native=True, **settings)
    assert actual['log_evidence'] == pytest.approx(reference['log_evidence'], abs=1e-12)
    assert np.allclose(actual['gp_at_latent_centroids']['mean'],
                       reference['gp_at_latent_centroids']['mean'], atol=1e-12, rtol=0.)
    assert np.allclose(actual['gp_at_latent_centroids']['covariance'],
                       reference['gp_at_latent_centroids']['covariance'], atol=1e-12, rtol=0.)
    assert actual['work']['target_evaluations'] == reference['work']['target_evaluations'] == 48
    assert actual['work']['graph_evaluations'] == reference['work']['graph_evaluations'] == 32
    assert actual['native_qualified'] is False
    assert actual['certified_error'] is False
    assert actual['physical_validation'] is False
    replacement = synthetic_epoch(1, count=3, revision=1)
    repaired = revise(model, epochs, position=1, replacement=replacement,
                      snapshot=actual['revision_snapshot'], expected_digest=actual['snapshot_sha256'])
    cold = infer(model, [epochs[0], replacement], native=True, **settings)
    assert repaired['posterior_sha256'] == cold['posterior_sha256']
