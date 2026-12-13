"""Reproducible, synthetic development comparisons at fixed likelihood budgets."""
from __future__ import annotations

from importlib.util import find_spec
from statistics import mean

from ffbbp.advance_dynamic import (METHODS, demo_model, enumerate_paths, infer, synthetic_epoch)
from ffbbp.common import NumericInconclusive, write_json
from ffbbp_research_reference.advance_dynamic_oracle import (
    batch_reference, differences, predictive_calibration)


def run():
    model = demo_model(continuous=False)
    reference, comparisons = {}, []
    fixtures = {
        'ordinary': [synthetic_epoch(0), synthetic_epoch(1, marks=(0,), count=0, reading=-.25)],
        'discordant': [synthetic_epoch(0, marks=(1,1), count=4, reading=-.6, variance=.18),
                       synthetic_epoch(1, marks=(), count=0, reading=1.5, variance=.18)]
    }
    for case, epochs in fixtures.items():
        oracle = batch_reference(model, epochs)
        full = enumerate_paths(model, epochs)
        parity = differences(full, oracle)
        if max(parity.values()) >= 1e-10 or full['work']['paths'] != oracle['paths']:
            raise NumericInconclusive('exact sequential vs batch discrepancy')
        reference[case] = dict(sequential=full, batch=oracle, max_abs=parity)
        designs = [(m, m, 128, 3, True) for m in METHODS]
        designs.extend([('BOOTSTRAP_MOVE','UNIFORM',256,1,True),
                        ('BOOTSTRAP','UNIFORM',512,1,False)])
        for label, method, particles, candidates, move in designs:
            samples = []
            for seed in range(161,167):
                x = infer(model, epochs, particles=particles, candidates=candidates, move=move,
                          method=method, seed=seed)
                if x['work']['target_evaluations'] != 1024:
                    raise NumericInconclusive('unmatched target budget')
                samples.append(dict(errors=differences(x, oracle), trace=x['trace'], work=x['work'],
                                    revision_snapshot=x['revision_snapshot'],
                                    snapshot_sha256=x['snapshot_sha256'],
                                    posterior_sha256=x['posterior_sha256']))
            comparisons.append(dict(
                case=case, method=label, proposal=method, seeds=samples,
                mean_max_abs={k:mean(r['errors'][k] for r in samples) for k in parity},
                mean_final_ess=mean(r['trace'][-1]['ess'] for r in samples),
                worst_final_ess=min(r['trace'][-1]['ess'] for r in samples)))
    expanded = demo_model(continuous=True, max_live=3, max_ever_born=4)
    eps = fixtures['ordinary'] + [synthetic_epoch(2, marks=(0,1), count=2, reading=1.3),
                                  synthetic_epoch(3, marks=(1,), count=None, reading=None)]
    result = infer(expanded, eps, seed=167, particles=384, candidates=3)
    return dict(schema='PRIVATE_DYNAMIC_DEVELOPMENT_V2', finite_reference=reference,
                matched_target_work=comparisons, continuous_four_epochs=result,
                calibration=predictive_calibration(),
                dependency_discovery={key:find_spec(key) is not None
                                      for key in ('torch', 'gpytorch', 'linear_operator','torch_geometric')},
                limits=dict(native_executed=False, equal_logical_target_calls=True, equal_physical_target_calls=False,
                            equal_wall_time=False,
                            empirical_development_only=True, release='DENY_FULL_RELEASE'))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    write_json(parser.parse_args().output, run())
