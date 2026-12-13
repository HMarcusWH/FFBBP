#!/usr/bin/env python3
"""Reproduce DEV54 native CPU synthetic parity and logical-work measurements.

Run with runtime/requirements-native-dev54.txt in a separate environment. This
receipt is not U08B lock admission or independent scientific qualification.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import itertools
import json
import math
import platform
import re
import statistics
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/source'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_profile():
    lock = ROOT / 'runtime/requirements-native-dev54.txt'
    wheels_file = ROOT / 'verification/evidence/DEV54_NATIVE_WHEELS.json'
    wheels = json.loads(wheels_file.read_text())['distributions']
    if sys.version_info[:2] != (3, 12) or sys.platform != 'linux' or platform.machine() != 'x86_64':
        raise RuntimeError('DEV54 native lock requires CPython 3.12 Linux x86_64')
    if platform.python_implementation() != 'CPython':
        raise RuntimeError('DEV54 native lock requires CPython')
    installed = {}
    for row in wheels:
        name, version = row['name'], row['version']
        actual = importlib.metadata.version(name)
        if actual != version:
            raise RuntimeError(f'native dependency version mismatch: {name}')
        installed[name] = actual
    lines = [line for line in lock.read_text().splitlines() if line and not line.startswith('#')]
    if len(lines) != len(wheels) or len({row['name'] for row in wheels}) != len(wheels):
        raise RuntimeError('native dependency membership mismatch')
    expected = {row['name']: row for row in wheels}
    for line in lines:
        match = re.fullmatch(r'([a-z0-9-]+)(==[^ ]+| @ [^ ]+) --hash=sha256:([a-f0-9]{64})', line)
        if match is None or match[1] not in expected:
            raise RuntimeError('malformed native hash lock')
        row = expected.pop(match[1])
        spec = ' @ '+row['url'] if row['name'] == 'torch' else '=='+row['version']
        if match[2] != spec or match[3] != row['sha256']:
            raise RuntimeError('native requirement does not match wheel evidence')
    if expected:
        raise RuntimeError('missing native distribution')
    return dict(python=platform.python_version(), machine=platform.machine(),
                operating_system=sys.platform, distributions=installed,
                requirements_sha256=sha(lock), wheels_sha256=sha(wheels_file),
                wheel_hashes_must_be_checked_at_install=True,
                independently_administered=False)


def numpy_gp(inputs):
    import numpy as np
    x = np.asarray(inputs['train_points'])
    query = np.asarray(inputs['query_points'])
    scales = np.asarray([inputs['time_lengthscale_seconds'],
                         inputs['spatial_lengthscale_meters'], inputs['spatial_lengthscale_meters']])
    def kernel(a, b):
        distance = (a[:, None, :] - b[None, :, :]) / scales
        return inputs['kernel_variance'] * np.exp(-.5 * np.sum(distance**2, axis=2))
    gram = kernel(x, x) + np.diag(inputs['noise_variances'])
    cross = kernel(x, query)
    residual = np.asarray(inputs['train_values']) - inputs['prior_mean']
    return (inputs['prior_mean']+cross.T @ np.linalg.solve(gram, residual),
            kernel(query, query)-cross.T @ np.linalg.solve(gram, cross))


def gp_campaign():
    import numpy as np
    from ffbbp.u06b_native_adapters import native_gpytorch_exact_regression
    cases = []
    for variance, seconds, tiny, prior in itertools.product((.32, 1.3), (.2, .8, 3.2),
                                                           (False, True), (0., .123456789012345)):
        cases.append(dict(train_points=((0., 0., 0.), (1., 0., 0.), (2., 1., 0.)),
                          train_values=(.1, .8, -.1), query_points=((.5, .1, 0.), (1.5, .1, 0.)),
                          noise_variances=(1e-10, 2e-10, 1e-9) if tiny else (.05, .08, .1),
                          time_lengthscale_seconds=seconds, spatial_lengthscale_meters=1.1,
                          kernel_variance=variance, prior_mean=prior))
    cases.append(dict(train_points=tuple((float(i), (i % 3)/2., (i % 5)/4.) for i in range(24)),
                      train_values=tuple(math.sin(i/3.) for i in range(24)),
                      query_points=tuple((i+.25, .2, .3) for i in range(24)),
                      noise_variances=(.05,)*24, time_lengthscale_seconds=1.8,
                      spatial_lengthscale_meters=.65, kernel_variance=.32, prior_mean=.1))
    rows = []
    for number, inputs in enumerate(cases):
        result = native_gpytorch_exact_regression(**inputs)
        mean, covariance = numpy_gp(inputs)
        error_mean = float(np.max(np.abs(mean-np.asarray(result['latent_mean']))))
        error_cov = float(np.max(np.abs(covariance-np.asarray(result['latent_covariance']))))
        if error_mean > 1e-10 or error_cov > 1e-10:
            raise RuntimeError(f'independent native GP parity failure: case {number}')
        rows.append(dict(case=number, input=inputs, mean_abs_error=error_mean,
                         covariance_abs_error=error_cov,
                         torch_mean_abs_error=result['max_reference_mean_abs_error'],
                         torch_covariance_abs_error=result['max_reference_cov_abs_error']))
    return dict(cases=rows, max_mean_abs_error=max(r['mean_abs_error'] for r in rows),
                max_covariance_abs_error=max(r['covariance_abs_error'] for r in rows),
                fixed_tolerance=1e-10, reference='independent NumPy dense solves',
                numerical_enclosure_certified=False)


def graph_campaign():
    import torch
    from ffbbp.u05_joint import demo_model
    from ffbbp.u06b_native_adapters import native_pyg_logits
    from ffbbp.u08b_native_graph import dense_parity
    model = demo_model(continuous=False, max_live=2, max_ever_born=2)
    states = [row[0] for row in model.group.transition_events(None)]
    before = torch.get_rng_state().clone()
    parities = [dense_parity(model, states, seed=seed) for seed in (0, 17, 99)]
    first = native_pyg_logits(model, states, allow_untrained_research=True)
    replay = native_pyg_logits(model, states, allow_untrained_research=True)
    preserved = bool(torch.equal(before, torch.get_rng_state()))
    if not preserved or first != replay:
        raise RuntimeError('native graph replay/RNG mismatch')
    return dict(parities=parities, caller_cpu_rng_preserved=preserved,
                replay_identical=first == replay, proposal_sum=math.fsum(first['proposal_q']),
                minimum_proposal_probability=min(first['proposal_q']),
                trained_checkpoint=False, independent_worker_qualified=False)


def temporal_campaign():
    import numpy as np
    from ffbbp.u05_joint import demo_model
    from ffbbp.advance_dynamic import infer, synthetic_epoch, revise
    rows = []
    for continuous in (False, True):
        model = demo_model(continuous=continuous, max_live=1, max_ever_born=2)
        epochs = [synthetic_epoch(0), synthetic_epoch(1, count=2)]
        settings = dict(particles=8, candidates=2, move=True, seed=911)
        ref = infer(model, epochs, native=False, **settings)
        actual = infer(model, epochs, native=True, **settings)
        mean_error = float(np.max(np.abs(np.asarray(ref['gp_at_latent_centroids']['mean'])
                                        - np.asarray(actual['gp_at_latent_centroids']['mean']))))
        covariance_error = float(np.max(np.abs(np.asarray(ref['gp_at_latent_centroids']['covariance'])
                                               - np.asarray(actual['gp_at_latent_centroids']['covariance']))))
        evidence_error = abs(ref['log_evidence']-actual['log_evidence'])
        replacement = synthetic_epoch(1, count=3, revision=1)
        revised = revise(model, epochs, position=1, replacement=replacement,
                         snapshot=actual['revision_snapshot'], expected_digest=actual['snapshot_sha256'])
        replay = infer(model, [epochs[0], replacement], native=True, **settings)
        if (max(mean_error, covariance_error, evidence_error) > 1e-12
                or revised['posterior_sha256'] != replay['posterior_sha256']
                or ref['work']['target_evaluations'] != actual['work']['target_evaluations']
                or ref['work']['graph_evaluations'] != actual['work']['graph_evaluations']):
            raise RuntimeError('native temporal target/revision parity failure')
        rows.append(dict(continuous_population=continuous, log_evidence_abs_error=evidence_error,
                         mean_abs_error=mean_error, covariance_abs_error=covariance_error,
                         logical_target_evaluations=actual['work']['target_evaluations'],
                         graph_evaluations=actual['work']['graph_evaluations'],
                         native_posterior_sha256=actual['posterior_sha256'],
                         revised_posterior_sha256=revised['posterior_sha256'],
                         revision_cold_replay_identical=True))
    return rows


def normalization_campaign():
    from ffbbp.u06b_u05_bridge import normalized_proposal_from_logits
    logits = [float((i % 7)-3)*100 for i in range(2000)]
    def previous():
        peak = max(logits)
        unscaled = [math.exp(min(0., value-peak)) for value in logits]
        total = math.fsum(unscaled)
        q = [.95*value/total+.05/len(logits) for value in unscaled]
        return [value/math.fsum(q) for value in q]
    reference = previous()
    current = normalized_proposal_from_logits(logits)
    if current != reference:
        raise RuntimeError('proposal normalization changed outputs')
    times = {}
    for name, run in (('previous', previous), ('current', lambda: normalized_proposal_from_logits(logits))):
        measurements = []
        for _ in range(7):
            start = time.perf_counter_ns()
            run()
            measurements.append(time.perf_counter_ns()-start)
        times[name] = statistics.median(measurements)
    return dict(candidates=len(logits), output_identical=True,
                output_sha256=hashlib.sha256(json.dumps(current, separators=(',', ':')).encode()).hexdigest(),
                previous_fsum_calls=2001, current_fsum_calls=2, median_nanoseconds=times,
                measured_speed_ratio=times['previous']/times['current'],
                timing_is_observational=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('receipt destination already exists')
    profile = verify_profile()
    import torch
    torch.set_num_threads(1)
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        gp = gp_campaign()
        graph = graph_campaign()
        temporal = temporal_campaign()
        normalization = normalization_campaign()
    source_paths = [
        'runtime/source/ffbbp/u06_exact_gp_contract.py',
        'runtime/source/ffbbp/u06b_native_adapters.py',
        'runtime/source/ffbbp/u06b_u05_bridge.py',
        'runtime/source/ffbbp/u08b_native_graph.py',
        'runtime/source/ffbbp/advance_dynamic.py',
        'runtime/source/tests/test_dev54_native_backends.py',
        'verification/diagnostics/dev54_backends.py',
    ]
    receipt = dict(schema='DEV54_NATIVE_SYNTHETIC_BACKEND_REPLAY_V1', profile=profile,
                   source_sha256={p: sha(ROOT / p) for p in source_paths}, gp=gp, graph=graph,
                   temporal=temporal, normalization=normalization,
                   warnings=sorted({w.category.__name__+': '+str(w.message) for w in captured}),
                   historical_u08b_lock_admitted=False, scientific_qualification=False,
                   independent_host_acceptance=False, release='DENY_FULL_RELEASE')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x') as handle:
        json.dump(receipt, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write('\n')
    print(json.dumps(dict(gp_cases=len(gp['cases']), native_graph_worlds=graph['parities'][0]['worlds'],
                          temporal_populations=len(temporal), output=str(args.out)), sort_keys=True))


if __name__ == '__main__':
    main()
