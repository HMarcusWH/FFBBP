"""Private, synthetic benchmarks outside the deterministic replay receipts."""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import tracemalloc
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np

from ffbbp.advance_dynamic import demo_model, infer, synthetic_epoch
from ffbbp.common import NumericInconclusive, Refusal, digest
from ffbbp_research_reference.advance_dynamic_oracle import batch_reference, differences


def fixtures():
    """Additional cases outside the two fixtures used to develop the proposal."""
    return {
        'intermittent': (
            synthetic_epoch(0, marks=None, count=2, reading=.8),
            synthetic_epoch(1, marks=(0, 0), count=None, reading=None)),
        'concentrated': (
            synthetic_epoch(0, marks=(1, 0, 1), count=5, reading=1.2, variance=.08),
            synthetic_epoch(1, marks=(1, 1), count=6, reading=1.4, variance=.08)),
        'mixed': (
            synthetic_epoch(0, marks=(), count=1, reading=None),
            synthetic_epoch(1, marks=(0, 1), count=3, reading=-1., variance=.25)),
    }


def designs(time_particles):
    return {
        'graph': dict(method='TEMPORAL_GRAPH', particles=128, candidates=3, move=True),
        'bootstrap_equal_work': dict(method='UNIFORM', particles=512, candidates=1, move=False),
        'bootstrap_time_pilot': dict(method='UNIFORM', particles=time_particles,
                                     candidates=1, move=False),
    }


def timed(model, epochs, config, seed):
    start = perf_counter()
    result = infer(model, epochs, seed=seed, **config)
    return perf_counter()-start, result


def calibrate(model):
    """Estimate a time-matched size on the original ordinary case only."""
    epochs = (synthetic_epoch(0), synthetic_epoch(1, marks=(0,), count=0, reading=-.25))
    configs = list(designs(512).values())[:2]
    pilots = [[], []]
    for i in range(5):
        for j in (i % 2, 1-i % 2):
            seconds, _ = timed(model, epochs, configs[j], 7100+i)
            if i:
                pilots[j].append(seconds)
    n = round(512*median(pilots[0])/median(pilots[1]))
    return min(4096, max(8, n)), dict(graph_seconds=pilots[0], bootstrap_seconds=pilots[1])


def summarize(rows):
    def stats(x):
        return dict(mean=mean(x), median=median(x), p95=sorted(x)[math.ceil(.95*len(x))-1],
                    maximum=max(x))
    return dict(seconds=stats([r['seconds'] for r in rows]),
                errors={k:stats([r['errors'][k] for r in rows]) for k in rows[0]['errors']},
                mean_physical_calls=mean(r['work']['physical_target_evaluations'] for r in rows))


def run(*, seeds=12, time_particles=None):
    if type(seeds) is not int or not 1 <= seeds <= 100:
        raise Refusal('use 1 through 100 seeds')
    if time_particles is not None and (type(time_particles) is not int or
                                       not 8 <= time_particles <= 4096):
        raise Refusal('pilot particles must lie between 8 and 4096')
    if tracemalloc.is_tracing():
        raise Refusal('use a fresh process for allocation measurements')
    model = demo_model(continuous=False)
    pilot = None
    if time_particles is None:
        time_particles, pilot = calibrate(model)
    configs = designs(time_particles)
    cases = {}
    for case, epochs in fixtures().items():
        oracle = batch_reference(model, epochs)
        rows = {label: [] for label in configs}
        order = list(configs)
        for i in range(seeds+1):
            shift = i % len(order)
            for label in order[shift:]+order[:shift]:
                seconds, result = timed(model, epochs, configs[label], 7200+i)
                if i == 0:
                    continue
                work = result['work']
                if label != 'bootstrap_time_pilot' and work['target_evaluations'] != 1024:
                    raise NumericInconclusive('unmatched logical budget')
                rows[label].append(dict(seconds=seconds, errors=differences(result, oracle),
                                        work=work, posterior_sha256=result['posterior_sha256']))
        summary = {k:summarize(v) for k,v in rows.items()}
        for label, config in configs.items():
            # A separate run keeps allocation instrumentation out of the timings.
            tracemalloc.start()
            try:
                result = infer(model, epochs, seed=7201, **config)
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            if result['posterior_sha256'] != rows[label][0]['posterior_sha256']:
                raise NumericInconclusive('memory trial failed seeded replay')
            summary[label]['peak_traced_bytes_seed_7201'] = peak
        cases[case] = dict(observations_sha256=digest(epochs), oracle_sha256=digest(oracle),
                           summary=summary, trials=rows)
    return dict(schema='PRIVATE_DYNAMIC_BENCHMARK_V1', seeds=seeds, configurations=configs,
                pilot=pilot, cases=cases, python=platform.python_version(), numpy=np.__version__,
                machine=platform.machine(), threads={k:os.getenv(k) for k in
                    ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
                limits=dict(synthetic_only=True, independent_study=False, matched_time_guarantee=False,
                            memory='Python tracemalloc on separate warm run, excludes untraced native allocations',
                            release='DENY_FULL_RELEASE'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', type=int, default=12)
    parser.add_argument('--time-particles', type=int, help='Reuse the particle count from a previous pilot')
    parser.add_argument('--output', type=Path, required=True, help='A new path outside the checked tree')
    args = parser.parse_args()
    if args.output.exists() or args.output.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error('Choose an unused path outside the checked tree')
    report = run(seeds=args.seeds, time_particles=args.time_particles)
    with args.output.open('x') as out:
        json.dump(report, out, indent=2, allow_nan=False, sort_keys=True)
        out.write('\n')
