"""Portable command line for complete local FFBBP runs and references."""
from __future__ import annotations
import argparse,json,os,sys,hashlib,subprocess,platform
from pathlib import Path
from dataclasses import asdict
from tempfile import TemporaryDirectory


def load_model(path, factory=None):
    """Validate the JSON envelope before dispatching to a model constructor."""
    from .common import Refusal
    from .gaussian_model import GaussianModel
    from .model import Model
    spec = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(spec, dict):
        raise Refusal('model must be a JSON object')
    if factory is None:
        factory = GaussianModel if spec.get('model_family') == 'continuous_gaussian' else Model
    try:
        return factory(spec)
    except (AttributeError, TypeError, LookupError, OverflowError) as exc:
        # Nested JSON fields can have the wrong structure or numeric range.
        # Keep this conversion confined to parsing the model, outside inference.
        raise Refusal(f'invalid model fields: {exc}') from exc


def config(args):
    from .field import InferenceConfig
    return InferenceConfig(engine=args.engine,particles=args.particles,seed=args.seed,rejuvenation_steps=args.rejuvenation)


def budget(args):
    from .common import Budget
    return Budget(max_hypotheses=None if args.hypotheses==0 else args.hypotheses,history_lag=None if args.lag==0 else args.lag,timeout_seconds=args.timeout)


def _require_empty_output(out):
    from .common import Refusal
    if out.is_symlink() or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        raise Refusal('--out must be a new or empty directory')


def _publish_in_cwd(stage, out):
    """Keep the caller's working directory attached and publish run.json last."""
    _require_empty_output(out)
    # Every run claims the same first file. Hard links expose complete files
    # without overwriting a destination another process has already claimed.
    names = sorted(p.name for p in stage.iterdir()
                   if p.name not in ('posterior.json', 'run.json'))
    published = []
    try:
        for name in ('posterior.json', *names, 'run.json'):
            os.link(stage / name, out / name)
            published.append(name)
    except BaseException:
        for name in reversed(published):
            target = out / name
            try:
                if target.samefile(stage / name):
                    target.unlink()
            except FileNotFoundError:
                pass
        raise


def _publish_directory(stage, out):
    """Publish a complete run without replacing another nonempty run."""
    _require_empty_output(out)
    if out.exists() and out.samefile('.'):
        _publish_in_cwd(stage, out)
    elif os.name == 'nt' and out.is_dir():
        out.rmdir()
        try:
            stage.rename(out)
        except OSError:
            out.mkdir(exist_ok=True)
            raise
    else:
        stage.replace(out)


def save_epoch_run(out, model, epochs, result, algorithm):
    """Stage epoch inputs and posterior together after successful inference."""
    from .common import digest, write_json
    out = Path(out)
    _require_empty_output(out)
    display = str(out)
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    model_spec, epoch_specs = asdict(model), [asdict(e) for e in epochs]
    with TemporaryDirectory(dir=out.parent, prefix='.ffbbp-epoch-') as temp:
        stage = Path(temp)
        write_json(stage / 'model.json', model_spec)
        write_json(stage / 'epochs.json', epoch_specs)
        write_json(stage / 'posterior.json', result)
        write_json(stage / 'run.json', {
            'schema': 'FFBBP_EPOCH_RUN_V1', 'algorithm': algorithm,
            'model_digest': digest(model_spec), 'epochs_digest': digest(epoch_specs),
            'posterior_digest': digest(result), 'claim': 'SOFT_ONLY',
        })
        _publish_directory(stage, out)
    print(json.dumps({'status': result['status'], 'claim': 'SOFT_ONLY',
                      'out': display, 'log_evidence': result['log_evidence']}))


def save_run(out, run, *, demo=None):
    """Publish all inputs and results together, after successful analysis."""
    from .common import write_json
    from .observations import write_jsonl
    out = Path(out)
    _require_empty_output(out)
    summary = json.dumps({'output': str(out), 'status': run['result']['status'],
                          'decision': run['decision']['status'], 'log_evidence': run['result']['log_evidence']})
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix='.ffbbp-run-') as temp:
        stage = Path(temp)
        if demo is not None:
            model, scans, truth = demo
            write_json(stage / 'model.json', model.to_dict())
            write_jsonl(stage / 'observations.jsonl', scans)
            write_json(stage / 'oracle_only_truth.json', truth)
        write_json(stage / 'posterior.json', run['result'])
        write_json(stage / 'decision.json', run['decision'])
        for name in ('comparison', 'checkpoint'):
            if run.get(name):
                write_json(stage / f'{name}.json', run[name])
        metadata = {k: v for k, v in run.items() if k not in ('result', 'decision', 'comparison', 'checkpoint')}
        write_json(stage / 'run.json', metadata)
        _publish_directory(stage, out)
    print(summary)


def main(argv=None):
    parser=argparse.ArgumentParser(prog='ffbbp',description='FFBBP 2.0 private integrated research runtime')
    sub=parser.add_subparsers(dest='command',required=True)
    def inferopts(p):
        p.add_argument('--engine',choices=['rbpf','finite'],default='rbpf');p.add_argument('--particles',type=int,default=32);p.add_argument('--seed',type=int,default=17)
        p.add_argument('--hypotheses',type=int,default=32,help='0 = no global hypothesis truncation');p.add_argument('--lag',type=int,default=4,help='0 = full trajectory history');p.add_argument('--timeout',type=float,default=120.)
        p.add_argument('--adaptive',action='store_true');p.add_argument('--rejuvenation',type=int,default=0)
        p.add_argument('--out',required=True,help='new or empty directory for this run')
        p.add_argument('--compare',action='store_true')
    p=sub.add_parser('demo');p.add_argument('--family',choices=['finite-state','continuous'],default='continuous');p.add_argument('--steps',type=int,default=8);inferopts(p)
    p=sub.add_parser('infer');p.add_argument('--model',required=True);p.add_argument('--observations',required=True);inferopts(p)
    p=sub.add_parser('reference');p.add_argument('--model',required=True);p.add_argument('--observations',required=True);p.add_argument('--algorithm',choices=['A','B'],default='A');p.add_argument('--field-path');p.add_argument('--out',required=True)
    p=sub.add_parser('adapt-csv');p.add_argument('--input',required=True);p.add_argument('--calibration',required=True);p.add_argument('--out',required=True)
    p=sub.add_parser('keys');p.add_argument('--out',required=True)
    p=sub.add_parser('serve');p.add_argument('--model',required=True);p.add_argument('--database',required=True);p.add_argument('--keys',required=True);p.add_argument('--auth-config',required=True);p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=8765);p.add_argument('--tls-cert');p.add_argument('--tls-key');p.add_argument('--particles',type=int,default=32)
    p=sub.add_parser('epoch-demo');p.add_argument('--out',required=True,help='new or empty directory for this run');p.add_argument('--entities',type=int,choices=[1,2,3],default=2);p.add_argument('--epochs',type=int,default=2)
    p=sub.add_parser('epoch-infer');p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True);p.add_argument('--algorithm',choices=['A','B'],default='A');p.add_argument('--out',required=True,help='new or empty directory for this run')
    p=sub.add_parser('epoch-ledger-infer')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--database',required=True);p.add_argument('--out',required=True)
    p.add_argument('--nuisance-profile');p.add_argument('--algorithm',choices=['A','B'],default='A')
    p=sub.add_parser('epoch-ledger-verify')
    p.add_argument('--model',required=True);p.add_argument('--database',required=True)
    p.add_argument('--nuisance-profile');p.add_argument('--algorithm',choices=['A','B'],default='A')
    p.add_argument('--out',required=True)
    # E1/E3 durable source->factor->conditional multi-return PMBM transactions.
    for command in ('gaussian-cluster-ledger-infer','gaussian-cluster-ledger-verify'):
        p=sub.add_parser(command)
        p.add_argument('--model',required=True);p.add_argument('--return-profile',required=True)
        p.add_argument('--field-path',required=True);p.add_argument('--windows-json',required=True)
        p.add_argument('--database',required=True);p.add_argument('--out',required=True)
        p.add_argument('--sensor-nuisance')
        p.add_argument('--partition',choices=['EXPERIMENT','TRAIN','SELECT','CONFIRM'],default='EXPERIMENT')
        p.add_argument('--max-total-marks',type=int,default=4)
        if command.endswith('-infer'):p.add_argument('--operations-json',required=True)
    # E4 bounded genuine G-family: coupled population, partition and influences.
    p=sub.add_parser('e4-group-joint')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--algorithm',choices=['A','B'],default='A')
    p.add_argument('--verify-alternate',action='store_true')
    p.add_argument('--max-worlds',type=int,default=800)
    p.add_argument('--max-work',type=int,default=300000)
    p.add_argument('--max-marks',type=int,default=8)
    p.add_argument('--out',required=True)
    # B019 true interacting G-family sequential importance resampling (no E4 state-grid enumeration).
    p=sub.add_parser('b019-group-smc')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--particles',type=int,default=2048);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--max-marks',type=int,default=128);p.add_argument('--max-epochs',type=int,default=20)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--compare-exact',action='store_true',help='optional independent E4 small-world numerical diagnostics, not a PASS threshold')
    p.add_argument('--out',required=True)
    # B020 complete joint entity/group/field/influence history smoothing.
    p=sub.add_parser('b020-group-smooth')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--particles',type=int,default=2048);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--smoothing',choices=['ANCESTRAL','EXACT_OVERLAP_FFBS','EXTENDED_CLOUD_FFBS'],default='ANCESTRAL')
    p.add_argument('--path-draws',type=int,default=256)
    p.add_argument('--max-backward-terms',type=int,default=400000)
    p.add_argument('--max-backward-site-assignments',type=int,default=4000000)
    p.add_argument('--max-backward-population-masks',type=int,default=4000000)
    p.add_argument('--max-marks',type=int,default=128);p.add_argument('--max-epochs',type=int,default=20)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--out',required=True)
    # B020R observation-guided joint candidate pool and complete-history resample-move.
    p=sub.add_parser('b020-group-rejuvenate')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--particles',type=int,default=512);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--candidate-pool',type=int,default=3)
    p.add_argument('--move-sweeps',type=int,default=1)
    p.add_argument('--max-suffix-depth',type=int,default=2)
    p.add_argument('--max-candidate-evaluations',type=int,default=300000)
    p.add_argument('--max-marks',type=int,default=128);p.add_argument('--max-epochs',type=int,default=20)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--out',required=True)
    # B016 first genuinely variable-cardinality capped G-family population.
    p=sub.add_parser('b016-variable-group')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--particles',type=int,default=1000);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--max-marks',type=int,default=64);p.add_argument('--max-epochs',type=int,default=6)
    p.add_argument('--compare-tiny-exact',action='store_true')
    p.add_argument('--out',required=True)
    # E3/G: B017 interacting populations + latent extent + E3 Poisson Gaussian return sets.
    p=sub.add_parser('e3-g-gaussian-bridge')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--particles',type=int,default=2500);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--max-marks',type=int,default=64);p.add_argument('--max-epochs',type=int,default=4)
    p.add_argument('--compare-tiny-quadrature',action='store_true')
    p.add_argument('--compare-two-entity-quadrature',action='store_true')
    p.add_argument('--compare-two-epoch-quadrature',action='store_true')
    p.add_argument('--quadrature-order',type=int,default=12)
    p.add_argument('--out',required=True)
    # E3/G B016/B017 multi-entity, multi-epoch complete histories and joint FFBSi.
    p=sub.add_parser('e3-g-joint-history')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--particles',type=int,default=800);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--path-draws',type=int,default=120)
    p.add_argument('--max-backward-terms',type=int,default=200000)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--max-marks',type=int,default=64);p.add_argument('--max-epochs',type=int,default=4)
    p.add_argument('--compare-two-entity-two-epoch',action='store_true')
    p.add_argument('--compare-three-entity-two-epoch',action='store_true')
    p.add_argument('--compare-three-entity-multiaxis',action='store_true')
    p.add_argument('--three-multiaxis-order',type=int,choices=[1,2],default=1)
    p.add_argument('--quadrature-order',type=int,default=2)
    p.add_argument('--max-quadrature-terms',type=int,default=2500000)
    p.add_argument('--ffbsm-marginals',action='store_true',help='exact-transition deterministic marginal smoothing over represented filtering clouds; quadratic budget')
    p.add_argument('--max-ffbsm-terms',type=int,default=12000)
    p.add_argument('--out',required=True)
    # E3/G continuous Gaussian bridge with E1 single-host durable source journal.
    p=sub.add_parser('e3-g-durable-replay')
    p.add_argument('--model',required=True);p.add_argument('--windows-json',required=True)
    p.add_argument('--arrivals-json',required=True);p.add_argument('--sqlite',required=True)
    p.add_argument('--particles',type=int,default=200);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--max-marks',type=int,default=24)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--partition',choices=['EXPERIMENT','TRAIN','SELECT','CONFIRM'],default='EXPERIMENT')
    p.add_argument('--out',required=True)
    # E1/G durable versioned joint-history smoothing transaction (new schema).
    p=sub.add_parser('e3-g-durable-history')
    p.add_argument('--model',required=True);p.add_argument('--windows-json',required=True)
    p.add_argument('--arrivals-json',required=True);p.add_argument('--sqlite',required=True)
    p.add_argument('--particles',type=int,default=60);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--max-marks',type=int,default=24)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--path-draws',type=int,default=10)
    p.add_argument('--backward-seed',type=int,default=170117)
    p.add_argument('--max-backward-terms',type=int,default=18000)
    p.add_argument('--max-spatial-assignments',type=int,default=20000)
    p.add_argument('--partition',choices=['EXPERIMENT','TRAIN','SELECT','CONFIRM'],default='EXPERIMENT')
    p.add_argument('--out',required=True)
    # B017 continuous two-field dynamic overlapping amplitudes, on B016 capped G law.
    p=sub.add_parser('b017-continuous-influence')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--particles',type=int,default=2500);p.add_argument('--seed',type=int,default=1701)
    p.add_argument('--event-boost',type=float,default=1.)
    p.add_argument('--max-stage-draws',type=int,default=10000)
    p.add_argument('--max-total-draws',type=int,default=1000000)
    p.add_argument('--max-marks',type=int,default=64);p.add_argument('--max-epochs',type=int,default=6)
    p.add_argument('--overlap-threshold',type=float,default=.5)
    p.add_argument('--compare-tiny-quadrature',action='store_true')
    p.add_argument('--quadrature-order',type=int,default=10)
    p.add_argument('--out',required=True)
    # E3 finite joint-site/extent state-dependent normalized return-set profile.
    p=sub.add_parser('finite-extent-reference')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--algorithm',choices=['A','B','PMBM'],default='PMBM')
    p.add_argument('--verify-three-way',action='store_true')
    p.add_argument('--hypotheses',type=int,default=0,help='0 = untruncated represented PMBM')
    p.add_argument('--history-lag',type=int,default=0,help='0 = full represented trajectory')
    p.add_argument('--checkpoint-out');p.add_argument('--out',required=True)
    p=sub.add_parser('gaussian-multireturn-reference')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--field-path',required=True);p.add_argument('--return-profile',required=True)
    p.add_argument('--sensor-nuisance');p.add_argument('--algorithm',choices=['A','B'],default='A')
    p.add_argument('--verify-both',action='store_true');p.add_argument('--out',required=True)
    p=sub.add_parser('gaussian-multireturn-pmbm')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--field-path',required=True);p.add_argument('--return-profile',required=True)
    p.add_argument('--sensor-nuisance');p.add_argument('--verify-three-way',action='store_true')
    p.add_argument('--hypotheses',type=int,default=0,help='0 = exhaustive represented hypotheses')
    p.add_argument('--history-lag',type=int,default=0,help='0 = full represented trajectory history')
    p.add_argument('--checkpoint-out');p.add_argument('--out',required=True)
    p=sub.add_parser('gaussian-epoch-reference')
    p.add_argument('--model',required=True);p.add_argument('--epochs-json',required=True)
    p.add_argument('--field-path');p.add_argument('--integrate-finite-field',action='store_true')
    p.add_argument('--algorithm',choices=['A','B','PMBM'],default='A')
    p.add_argument('--verify-three-way',action='store_true');p.add_argument('--out',required=True)
    p=sub.add_parser('gaussian-epoch-replay')
    p.add_argument('--model',required=True);p.add_argument('--field-path',required=True)
    p.add_argument('--windows-json',required=True);p.add_argument('--arrivals-json',required=True)
    p.add_argument('--checkpoint',required=True);p.add_argument('--out',required=True)
    p.add_argument('--resume',action='store_true')
    p=sub.add_parser('gaussian-epoch-clock-mixture')
    p.add_argument('--model',required=True);p.add_argument('--field-path',required=True)
    p.add_argument('--hypotheses-json',required=True)
    p.add_argument('--algorithm',choices=['A','B'],default='A');p.add_argument('--out',required=True)
    # E7-S1: frozen finite-law mechanism comparison; no generator oracle in this CLI.
    p=sub.add_parser('e7-mechanism-compare')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--holdout-start',type=int,default=5)
    p.add_argument('--out',required=True)
    # E7-S2: noisy response/environment probe model; source observations only.
    p=sub.add_parser('e7-s2-probe-compare')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--holdout-start',type=int,default=12)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s5-reference-integrity-compare')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--holdout-start',type=int,default=10)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s4-drifting-calibration-compare')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--holdout-start',type=int,default=8)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s3-calibration-compare')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--holdout-start',type=int,default=12)
    p.add_argument('--out',required=True)
    # E7-S7: exact rational source-independent mathematical scope witness; no real data.
    p=sub.add_parser('e7-s7-identifiability')
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s7-nonalias-one-epoch')
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s7-temporal-identifiability')
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-source-temporal-envelope')
    p.add_argument('--scenario-json',required=True)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-source-global-envelope')
    p.add_argument('--scenario-json',required=True)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-parameter-envelope')
    p.add_argument('--scenario-json',required=True)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-joint-selection')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--profiles-json',required=True)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-missingness-identifiability')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--signed-source-json',required=True)
    p.add_argument('--trust-json',required=True)
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-dependency-drift')
    for name in ('observations','signed-source','trust','witness','witness-trust'):
        p.add_argument('--'+name+'-json',required=True)
    p.add_argument('--candidate-id',default='BASE_80')
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-source-admission')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--signed-calibration-json',required=True)
    p.add_argument('--pinned-trust-json',required=True)
    p.add_argument('--candidate-id',default='BASE_80')
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-s8-calibration-support')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--independent-calibration-json',required=True)
    p.add_argument('--candidate-id',default='BASE_80')
    p.add_argument('--out',required=True)
    p=sub.add_parser('e7-e3g-janossy-quantization-bound')
    p.add_argument('--scenario-json',required=True);p.add_argument('--out',required=True)
    p=sub.add_parser('e7-e3g-count-quantization-bound')
    p.add_argument('--scenario-json',required=True);p.add_argument('--out',required=True)
    p=sub.add_parser('e7-e3g-population-quadrature')
    p.add_argument('--scenario-json',required=True);p.add_argument('--out',required=True)
    p=sub.add_parser('e7-e3g-selected-multireturn')
    p.add_argument('--scenario-json',required=True);p.add_argument('--out',required=True)
    p=sub.add_parser('doctor')
    args=parser.parse_args(argv)
    from .common import Budget,Refusal,write_json,digest
    from .model import Model,example_model
    from .gaussian_model import GaussianModel,gaussian_example
    from .observations import load_jsonl,write_jsonl,calibrated_csv
    from .field import InferenceConfig
    from .runtime import analyze,LocalRuntime
    from .reference import integrate_finite
    from .simulate import simulate
    from .security import CustodyKeys,unb64
    from .store import EventStore
    try:
        if args.command=='e7-e3g-janossy-quantization-bound':
            from .e7_e3g_c_count_error import from_janossy_scenario
            result=from_janossy_scenario(json.loads(Path(args.scenario_json).read_text()))
            write_json(args.out,result)
            print(json.dumps({'claim':'SOFT_ONLY','decision':result['decision'],
                'scope':'T1_IDEAL_REAL_POINTWISE_GAUSSIAN_JANOSSY_ERROR_ONLY',
                'source_IEEE754_or_beta_inverse_error_certified':False,'out':args.out}))
            return 0
        if args.command=='e7-e3g-count-quantization-bound':
            from .e7_e3g_c_count_error import from_scenario
            scenario=json.loads(Path(args.scenario_json).read_text())
            result=from_scenario(scenario)
            write_json(args.out,result)
            print(json.dumps({'claim':'SOFT_ONLY','decision':result['decision'],
                'scope':'ONE_EPOCH_IDEAL_REAL_COARSENED_COUNTS_ONLY',
                'no_continuous_mark_or_T2_error_certificate':True,'out':args.out}))
            return 0
        if args.command=='e7-e3g-population-quadrature':
            from .e7_e3g_population_quadrature import from_scenario
            scenario=json.loads(Path(args.scenario_json).read_text())
            result=from_scenario(scenario)
            write_json(args.out,result)
            print(json.dumps({'decision':result['decision'],'claim':'SOFT_ONLY',
                              'integration':'FINITE_BETA_QUANTILE_QUADRATURE_UNCERTIFIED',
                              'out':args.out}))
            return 0
        if args.command=='e7-e3g-selected-multireturn':
            from .e7_e3g_selected_gaussian import (SelectedGaussianProfile, SelectedGaussianEpoch,compare_fixed_world_paths)
            from .gaussian_group_bridge import GaussianGroupBridgeModel
            scenario=json.loads(Path(args.scenario_json).read_text())
            if not isinstance(scenario,dict) or set(scenario)!={'schema','research_claim','model','profile','world_paths','epochs'} or scenario['schema']!='FFBBP_E7_E3G_A_CONDITIONAL_INPUT_V1' or scenario['research_claim']!='SOFT_ONLY':
                raise Refusal('exact E7/E3G conditional input contract required')
            model=GaussianGroupBridgeModel.from_dict(scenario['model'])
            profile=SelectedGaussianProfile.from_dict(scenario['profile'])
            epochs=[SelectedGaussianEpoch.from_dict(x) for x in scenario['epochs']]
            def _tuple_tree(x):return tuple(_tuple_tree(z) for z in x) if isinstance(x,list) else x
            paths={k:[_tuple_tree(w) for w in v] for k,v in scenario['world_paths'].items()}
            answer=compare_fixed_world_paths(model,paths,epochs,profile)
            answer['scenario_sha256']=digest(scenario)
            write_json(args.out,answer)
            print(json.dumps({'decision':answer['decision'],'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='e7-s8-source-temporal-envelope':
            from .e7_s8_h_temporal_envelope import certificate
            scenario=json.loads(Path(args.scenario_json).read_text())
            result=certificate(scenario)
            write_json(args.out,result)
            print(json.dumps({'decision':result['decision'],'claim':'SOFT_ONLY',
                'scope':'ACTUAL_SOURCE_IDEAL_REAL_S5_T_UP_TO_4_ASSUMED_BOXES',
                'physical_source_authenticated':False,'out':args.out}))
            return 0
        if args.command=='e7-s8-source-global-envelope':
            from .e7_s8_g_source_envelope import certificate
            scenario=json.loads(Path(args.scenario_json).read_text())
            result=certificate(scenario)
            write_json(args.out,result)
            print(json.dumps({'decision':result['decision'],'claim':'SOFT_ONLY',
                'scope':'ACTUAL_IDEAL_REAL_S5_SEVEN_FAMILY_ASSUMED_BOX_TWO_EPOCH',
                'physical_source_authenticated':False,'out':args.out}))
            return 0
        if args.command=='e7-s8-parameter-envelope':
            from .e7_s8_f_parameter_envelope import emit_report
            scenario=json.loads(Path(args.scenario_json).read_text())
            result=emit_report(scenario)
            write_json(args.out,result)
            print(json.dumps({'decision':result['decision'],'claim':'SOFT_ONLY',
                'full_S5_global_certificate':False,'physical_source_authenticated':False,'out':args.out}))
            return 0
        if args.command=='e7-s8-joint-selection':
            from .e7_s8_e_joint_observation import compare_s8e
            source=json.loads(Path(args.observations_json).read_text())
            profiles=json.loads(Path(args.profiles_json).read_text())
            result=compare_s8e(source,profiles)
            write_json(args.out,result)
            print(json.dumps({'decision':result['decision'],'claim':'SOFT_ONLY',
                'real_sensor_authenticated':False,'out':args.out}))
            return 0
        if args.command=='e7-s8-missingness-identifiability':
            from .e7_s8_d_selection_identifiability import audit_s8d,indistinguishable_selection_pair
            observations=json.loads(Path(args.observations_json).read_text())
            dossier=json.loads(Path(args.signed_source_json).read_text())
            trust=json.loads(Path(args.trust_json).read_text())
            result=audit_s8d(observations,dossier,trust)
            result['exact_nonidentifiability_reference']=indistinguishable_selection_pair()
            write_json(args.out,result)
            print(json.dumps({'status':result['mathematical_status'],
                'decision':result['decision'],'claim':'SOFT_ONLY',
                'real_sensor_authenticated':False,'out':args.out}))
            return 0
        if args.command=='e7-s8-dependency-drift':
            from .e7_s8_c_dependency_drift import compare_s8c
            source=json.loads(Path(args.observations_json).read_text())
            signed=json.loads(Path(args.signed_source_json).read_text())
            trust=json.loads(Path(args.trust_json).read_text())
            witness=json.loads(Path(args.witness_json).read_text())
            witness_trust=json.loads(Path(args.witness_trust_json).read_text())
            result=compare_s8c(source,signed,trust,witness,witness_trust,candidate_id=args.candidate_id)
            write_json(args.out,result)
            print(json.dumps({'status':result['s8c_diagnostic']['status'],'claim':'SOFT_ONLY',
                'real_sensor_authenticated':False,'out':args.out}))
            return 0
        if args.command=='e7-s8-source-admission':
            from .e7_s8_b_source_admission import compare_s8b
            source=json.loads(Path(args.observations_json).read_text())
            signed=json.loads(Path(args.signed_calibration_json).read_text())
            pinned=json.loads(Path(args.pinned_trust_json).read_text())
            result=compare_s8b(source,signed,pinned,candidate_id=args.candidate_id)
            write_json(args.out,result)
            print(json.dumps({'status':result['admission']['status'],'claim':'SOFT_ONLY',
                'decision':result['s8_conditional_decision'],
                'real_sensor_authenticated':False,'out':args.out}))
            return 0
        if args.command=='e7-s8-calibration-support':
            from .e7_s8_independent_calibration import compare_s8
            source=json.loads(Path(args.observations_json).read_text())
            evidence=json.loads(Path(args.independent_calibration_json).read_text())
            result=compare_s8(source,evidence,candidate_id=args.candidate_id)
            write_json(args.out,result)
            print(json.dumps({'status':result['calibration']['status'],'claim':'SOFT_ONLY',
                'conditional_decision':result['s8_conditional_decision'],
                'external_authenticity_certified':False,'out':args.out}))
            return 0
        if args.command=='e7-s7-temporal-identifiability':
            from .e7_s7_d_report import run_s7_d
            result=run_s7_d();write_json(args.out,result)
            print(json.dumps({'status':'RIGOROUS_IDEAL_REAL_TEMPORAL_SUBPROFILE_PASS',
                'claim':'SOFT_ONLY','out':args.out,'horizons':[1,2,4,8,16],
                'new_CONFIRM':'NOT_RUN','general_E3_G':'NOT_QUALIFIED'}))
            return 0
        if args.command=='e7-s7-nonalias-one-epoch':
            from .e7_s7_bc_report import run_s7_bc
            result=run_s7_bc();write_json(args.out,result)
            print(json.dumps({'status':'RIGOROUS_IDEAL_REAL_SUBPROFILE_PASS',
                'claim':'SOFT_ONLY','out':args.out,
                'binary64_arithmetic_certified':False,'scientific_CONFIRM':'NOT_RUN'}))
            return 0
        if args.command=='e7-s7-identifiability':
            from .e7_s7_report import run_phase_a
            result=run_phase_a();write_json(args.out,result)
            print(json.dumps({'status':'EXACT_RATIONAL_REFERENCE_PASS','claim':'SOFT_ONLY',
                  'out':args.out,'general_S5_nonalias_equivalence':'NOT_PROVED',
                  'new_scientific_CONFIRM':'NOT_RUN'}))
            return 0
        if args.command=='e7-s5-reference-integrity-compare':
            from .e7_s5_reference_integrity import compare_s5
            source=json.loads(Path(args.observations_json).read_text())
            result=compare_s5(source,holdout_start=args.holdout_start)
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY','out':args.out,
                'p_physical_field':result['physical_field_class_probability'],
                'decision':result['selective_decision']}))
            return 0
        if args.command=='e7-s4-drifting-calibration-compare':
            from .e7_s4_drifting_calibration import compare_s4
            data=json.loads(Path(args.observations_json).read_text())
            result=compare_s4(data,holdout_start=args.holdout_start)
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY','out':args.out,
                'p_physical_field':result['physical_field_class_probability'],
                'decision':result['selective_decision']}))
            return 0
        if args.command=='e7-s3-calibration-compare':
            from .e7_s3_calibration import compare_s3
            data=json.loads(Path(args.observations_json).read_text())
            result=compare_s3(data,holdout_start=args.holdout_start)
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY',
                'out':args.out,'p_physical_field':result['physical_field_class_probability'],
                'decision':result['selective_decision']}))
            return 0
        if args.command=='e7-s2-probe-compare':
            from .e7_s2_probe import compare_s2
            records=json.loads(Path(args.observations_json).read_text())
            result=compare_s2(records,holdout_start=args.holdout_start)
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY',
                'out':args.out,'p_physical_field':result['physical_field_class_probability']}))
            return 0
        if args.command=='e7-mechanism-compare':
            from .e7_mechanism_reference import compare_bank
            records=json.loads(Path(args.observations_json).read_text())
            result=compare_bank(records,holdout_start=args.holdout_start)
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY',
                'out':args.out,'p_physical_field':result['structural_claims']['physical_field_response_class']}))
            return 0
        if args.command in ('gaussian-cluster-ledger-infer','gaussian-cluster-ledger-verify'):
            from .gaussian_cluster_durable import DurableGaussianClusterSession
            from .gaussian_multireturn_reference import PoissonReturnProfile
            from .gaussian_multisensor_reference import GaussianSensorOpportunity
            from .temporal_sensor_nuisance import FiniteMarkovSensorBias
            model=load_model(args.model)
            if not isinstance(model,GaussianModel):
                raise Refusal('durable Gaussian-cluster journal requires GaussianModel')
            returns=PoissonReturnProfile.from_dict(json.loads(Path(args.return_profile).read_text()))
            fields=json.loads(Path(args.field_path).read_text())
            windows=json.loads(Path(args.windows_json).read_text())
            nuisance=(FiniteMarkovSensorBias.from_dict(json.loads(Path(args.sensor_nuisance).read_text()))
                      if args.sensor_nuisance else None)
            with DurableGaussianClusterSession(args.database,model,returns,fields,windows,
                    nuisance=nuisance,partition=args.partition,
                    max_total_marks=args.max_total_marks) as session:
                receipts=[]
                if args.command.endswith('-infer'):
                    ops=json.loads(Path(args.operations_json).read_text())
                    if not isinstance(ops,list) or not ops:
                        raise Refusal('operations input must be a nonempty array')
                    for record in ops:
                        if not isinstance(record,dict) or set(record)!={'opportunity','expected_generation','expected_revision'}:
                            raise Refusal('durable operation record has unknown or missing fields')
                        op=GaussianSensorOpportunity.from_dict(record['opportunity'])
                        receipts.append(session.upsert(op,
                            expected_generation=record['expected_generation'],
                            expected_revision=record['expected_revision']))
                checked=session.verify(deep=True)
                final=session.result(deep=True) if checked['status']=='PASS' else None
            out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
            write_json(out/'durable_verification.json',checked)
            if final is not None:write_json(out/'durable_posterior.json',final)
            if receipts:write_json(out/'durable_operation_receipts.json',receipts)
            print(json.dumps({'status':checked['status'],'generation':checked['generation'],
                              'operations':checked['operations'],'head':checked['head'],
                              'out':str(out),'scientific_claim':'SOFT_ONLY'}))
            return 0
        if args.command=='e4-group-joint':
            from .interacting_group import InteractingGroupModel,ExactInteractingGroupFilter
            from .interacting_group_reference import independent_forward
            from .multisensor_group import PhysicalEpoch
            model = load_model(args.model, InteractingGroupModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:raise Refusal('E4 needs nonempty epoch list')
            epochs=[PhysicalEpoch.from_dict(x) for x in raw]
            engine=ExactInteractingGroupFilter(model,max_worlds=args.max_worlds,max_work=args.max_work,max_marks=args.max_marks)
            output=engine.run(epochs,algorithm=args.algorithm)
            if args.verify_alternate:
                alt=independent_forward(model,epochs,max_terms=args.max_work,max_worlds=args.max_worlds)
                if abs(alt['log_evidence']-output['log_evidence'])>1e-9 or \
                   engine.posterior.keys()!=alt['posterior'].keys() or \
                   max(abs(engine.posterior[x]-alt['posterior'][x]) for x in engine.posterior)>1e-9:
                    raise Refusal('E4 independent joint reference disagreement')
                output['independent_reference']={'status':'PASS','log_evidence':alt['log_evidence'],
                                                 'worlds':alt['worlds'],
                                                 'transition_terms':alt['transition_terms']}
            write_json(args.out,output)
            print(json.dumps({'status':output['status'],'log_evidence':output['log_evidence'],
                              'scientific_claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='b019-group-smc':
            from .interacting_group_smc import ScalableInteractingGroupModel,JointGParticleFilter
            from .interacting_group_reference import independent_forward
            from .multisensor_group import PhysicalEpoch
            model = load_model(args.model, ScalableInteractingGroupModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:raise Refusal('B019 requires nonempty physical epochs')
            epochs=[PhysicalEpoch.from_dict(x) for x in raw]
            engine=JointGParticleFilter(model,particles=args.particles,seed=args.seed,
                event_boost=args.event_boost,max_marks=args.max_marks,max_epochs=args.max_epochs,
                max_stage_draws=args.max_stage_draws,max_total_draws=args.max_total_draws)
            output=engine.run(epochs)
            if args.compare_exact:
                if model.n>3 or len(epochs)>3:
                    raise Refusal('independent E4 comparison is only supported in finite E4 overlap n<=3,T<=3')
                ref=independent_forward(model,epochs,max_terms=300000,max_worlds=800)
                exact=ref['posterior'];approx={}
                for p in engine.particle_state:approx[p.state]=approx.get(p.state,0.)+p.weight
                tv=.5*sum(abs(approx.get(key,0.)-exact.get(key,0.)) for key in set(approx)|set(exact))
                output['exact_overlap_diagnostic']={'independent_reference_log_evidence':ref['log_evidence'],
                     'absolute_log_evidence_error':abs(ref['log_evidence']-engine.log_evidence),
                     'posterior_total_variation_empirical':tv,
                     'note':'Monte Carlo errors, NOT a finite-sample global bound or qualification'}
            write_json(args.out,output)
            print(json.dumps({'status':output['status'],'log_evidence_estimate':output['log_evidence_estimate'],
                 'scientific_claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='b020-group-smooth':
            from .interacting_group_smc import ScalableInteractingGroupModel
            from .interacting_group_smoothing import JointGHistorySmoother
            from .multisensor_group import PhysicalEpoch
            model = load_model(args.model, ScalableInteractingGroupModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:
                raise Refusal('B020 requires at least one physical epoch')
            epochs=[PhysicalEpoch.from_dict(x) for x in raw]
            engine=JointGHistorySmoother(model,particles=args.particles,seed=args.seed,
                  event_boost=args.event_boost,max_marks=args.max_marks,max_epochs=args.max_epochs,
                  max_stage_draws=args.max_stage_draws,max_total_draws=args.max_total_draws,
                  smoothing_mode=args.smoothing,history_path_draws=args.path_draws,
                  max_backward_transition_terms=args.max_backward_terms,
                  max_backward_site_assignments=args.max_backward_site_assignments,
                  max_backward_population_masks=args.max_backward_population_masks)
            result=engine.run(epochs)
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'smoothing':args.smoothing,
                  'epochs':len(epochs),'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='b020-group-rejuvenate':
            from .interacting_group_smc import ScalableInteractingGroupModel
            from .interacting_group_rejuvenated import JointGResampleMoveFilter
            from .multisensor_group import PhysicalEpoch
            model = load_model(args.model, ScalableInteractingGroupModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:
                raise Refusal('B020R requires nonempty physical epoch list')
            epochs=[PhysicalEpoch.from_dict(x) for x in raw]
            engine=JointGResampleMoveFilter(model,particles=args.particles,seed=args.seed,
                event_boost=args.event_boost,candidate_pool=args.candidate_pool,
                move_sweeps=args.move_sweeps,max_suffix_depth=args.max_suffix_depth,
                max_candidate_evaluations=args.max_candidate_evaluations,
                max_marks=args.max_marks,max_epochs=args.max_epochs,
                max_stage_draws=args.max_stage_draws,max_total_draws=args.max_total_draws)
            output=engine.run(epochs)
            write_json(args.out,output)
            print(json.dumps({'status':output['status'],'epochs':len(epochs),
                'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='b016-variable-group':
            from .variable_group import VariableCardinalityGroupModel
            from .variable_group_smc import VariableGParticleFilter
            from .variable_group_reference import full_history_oracle,tv_distance
            from .multisensor_group import PhysicalEpoch
            model = load_model(args.model, VariableCardinalityGroupModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:raise Refusal('B016 nonempty physical epochs required')
            epochs=tuple(PhysicalEpoch.from_dict(x) for x in raw)
            solver=VariableGParticleFilter(model,particles=args.particles,seed=args.seed,
                event_boost=args.event_boost,max_epochs=args.max_epochs,max_marks=args.max_marks,
                max_stage_draws=args.max_stage_draws,max_total_draws=args.max_total_draws)
            output=solver.run(epochs)
            if args.compare_tiny_exact:
                reference=full_history_oracle(model,epochs)
                approx={ (row['field'],row['next_birth_id'],
                         tuple(tuple(x) for x in row['entities']),
                         tuple(tuple(x) for x in row['groups'])):row['probability']
                         for row in output['posterior_rows'] }
                output['exact_reference_diagnostics']={
                    'exact_log_evidence':reference['log_evidence'],
                    'absolute_log_evidence_error':abs(reference['log_evidence']-output['log_evidence_estimate']),
                    'posterior_total_variation':tv_distance(approx,reference['posterior']),
                    'reference_histories':reference['histories']}
                output['assurance']['independently_verified_small_reference']=True
            write_json(args.out,output)
            print(json.dumps({'status':output['status'],'epochs':len(epochs),
                'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='e3-g-gaussian-bridge':
            from .gaussian_group_bridge import GaussianGroupBridgeModel
            from .gaussian_group_bridge_smc import GaussianGroupBridgeSMC
            from .gaussian_group_bridge_reference import one_epoch_quadrature,two_entity_one_epoch_quadrature
            from .gaussian_group_bridge_temporal_reference import two_epoch_one_ordinal_reference
            from .gaussian_multisensor_reference import GaussianPhysicalEpoch
            model = load_model(args.model, GaussianGroupBridgeModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:raise Refusal('bridge requires nonempty physical epochs')
            epochs=[GaussianPhysicalEpoch.from_dict(ep) for ep in raw]
            filter=GaussianGroupBridgeSMC(model,particles=args.particles,seed=args.seed,
                 event_boost=args.event_boost,max_stage_draws=args.max_stage_draws,
                 max_total_draws=args.max_total_draws,max_marks=args.max_marks,max_epochs=args.max_epochs)
            result=filter.run(epochs)
            if sum([args.compare_tiny_quadrature,args.compare_two_entity_quadrature,
                    args.compare_two_epoch_quadrature])>1:
                raise Refusal('choose one bounded independent quadrature reference')
            if args.compare_two_epoch_quadrature:
                ref=two_epoch_one_ordinal_reference(model,epochs,order=args.quadrature_order)
                approx=result['continuous_influence_posteriors'].get('0')
                result['two_epoch_independent_quadrature_diagnostic']={
                    'reference':ref,'absolute_log_evidence_error':abs(result['log_evidence_estimate']-ref['log_evidence']),
                    'absolute_last_epoch_presence_error':abs(result['cardinality_posterior']['1']-ref['p_present_epoch1']),
                    'absolute_weight0_mean_errors':([abs(a-b) for a,b in zip(
                        approx['mean_given_present'],ref['w_epoch1_mean_given_present'])] if approx and ref['w_epoch1_mean_given_present'] else None),
                    'note':'two epochs, one ordinal, complete history numeric quadrature; not interval-certified'}
            if args.compare_two_entity_quadrature:
                ref=two_entity_one_epoch_quadrature(model,epochs,order=args.quadrature_order)
                pair=next((p for p in result['group_pairs'] if p['birth_ordinals']==[0,1]),None)
                result['two_entity_quadrature_diagnostic']={'reference':ref,
                    'absolute_log_evidence_error':abs(result['log_evidence_estimate']-ref['log_evidence']),
                    'absolute_cardinality_errors':{str(k):abs(result['cardinality_posterior'][str(k)]-v) for k,v in ref['cardinality_posterior'].items()},
                    'absolute_joint_cogroup_error':abs((pair['p_both_exist_and_cogroup'] if pair else 0.)-ref['p_both_exist_and_cogroup']),
                    'scope':'one-epoch, max two birth ordinals; quadrature not interval-certified'}
            if args.compare_tiny_quadrature:
                ref=one_epoch_quadrature(model,epochs,order=args.quadrature_order)
                approx=result['continuous_influence_posteriors'].get('0')
                result['tiny_quadrature_diagnostic']={'reference':ref,
                    'absolute_log_evidence_error':abs(result['log_evidence_estimate']-ref['log_evidence']),
                    'absolute_live_probability_error':abs(result['cardinality_posterior']['1']-ref['cardinality_posterior']['1']),
                    'absolute_weight_mean_errors':[abs(a-b) for a,b in zip(
                        approx['mean_given_present'],ref['weight_means_given_present'])] if approx else None,
                    'note':'not a certified interval or a general interacting-population oracle'}
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='e3-g-joint-history':
            from .gaussian_group_bridge import GaussianGroupBridgeModel
            from .gaussian_multisensor_reference import GaussianPhysicalEpoch
            from .gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
            from .gaussian_group_bridge_two_entity_temporal_reference import two_entity_two_epoch_reference
            model = load_model(args.model, GaussianGroupBridgeModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:
                raise Refusal('E3/G smoothing requires nonempty physical epochs')
            epochs=[GaussianPhysicalEpoch.from_dict(ep) for ep in raw]
            if args.ffbsm_marginals:
                from .gaussian_group_bridge_marginal_smoothing import GaussianGroupBridgeMarginalSmoother
                smoother_class=GaussianGroupBridgeMarginalSmoother
            else:
                smoother_class=GaussianGroupBridgeHistorySmoother
            smoother=smoother_class(model,particles=args.particles,seed=args.seed,
                      event_boost=args.event_boost,max_epochs=args.max_epochs,max_marks=args.max_marks,
                      max_stage_draws=args.max_stage_draws,max_total_draws=args.max_total_draws)
            filtering=smoother.run(epochs)
            smoothed=smoother.smooth(paths=args.path_draws,max_backward_terms=args.max_backward_terms)
            result={'status':'E3_G_GAUSSIAN_JOINT_HISTORY_BOUNDED','claim':'SOFT_ONLY',
                    'filtering':filtering,'smoothing':smoothed}
            if args.ffbsm_marginals:
                marg=smoother.smooth_marginal(max_backward_terms=args.max_ffbsm_terms)
                result['marginal_smoothing']=marg
                if len(marg['smoothed_epochs'])==len(smoothed['smoothed_epochs']):
                    result['marginal_vs_path_sampling']={
                        'max_cardinality_probability_difference':max(
                            abs(marg['smoothed_epochs'][t]['cardinality_posterior'][key]
                                -smoothed['smoothed_epochs'][t]['cardinality_posterior'][key])
                            for t in range(len(marg['smoothed_epochs']))
                            for key in marg['smoothed_epochs'][t]['cardinality_posterior']),
                        'note':'conditional cloud FFBSi sampling variation, NOT global continuous posterior error'}
            if args.compare_two_entity_two_epoch:
                reference=two_entity_two_epoch_reference(model,epochs,
                          order=args.quadrature_order,max_terms=args.max_quadrature_terms)
                result['two_entity_two_epoch_numerical_reference']=reference
                result['diagnostics']={
                  'log_evidence_abs_error':abs(filtering['log_evidence_estimate']-reference['log_evidence']),
                  'first_epoch_cogroup_abs_error':abs(smoothed['smoothed_epochs'][0]['p_both_present_and_cogroup']-reference['p_cogroup_epoch0']),
                  'second_epoch_cogroup_abs_error':abs(smoothed['smoothed_epochs'][1]['p_both_present_and_cogroup']-reference['p_cogroup_epoch1']),
                  'reference_certified_interval':False}
            if args.compare_three_entity_two_epoch:
                from .gaussian_group_bridge_three_entity_temporal_reference import three_entity_two_epoch_reference
                three=three_entity_two_epoch_reference(model,epochs,order=args.quadrature_order,max_terms=args.max_quadrature_terms)
                result['three_entity_two_epoch_numerical_reference']=three
                result['three_entity_reference_diagnostic']={
                    'absolute_log_evidence_error':abs(filtering['log_evidence_estimate']-three['log_evidence']),
                    'absolute_final_three_live_error':abs(filtering['cardinality_posterior']['3']-three['cardinality_epoch1']['3']),
                    'absolute_smoothed_epoch0_co01_error':abs(next((x['p_both_exist_and_cogroup'] for x in smoothed['smoothed_epochs'][0]['ordinal_pair_posteriors'] if x['birth_ordinals']==[0,1]),0.)-three['p_cogroup_0_1_epoch0']),
                    'scope':'ONE_SITE_ONE_EXTENT_ONE_FIELD_3_ORDINALS_NUMERICAL_QUADRATURE_NOT_INTERVAL'
                }
            if args.compare_three_entity_multiaxis:
                from .gaussian_group_bridge_three_entity_multiaxis_reference import three_entity_multiaxis_two_epoch_reference
                tri=three_entity_multiaxis_two_epoch_reference(model,epochs,order=args.three_multiaxis_order,
                                  max_terms=args.max_quadrature_terms)
                result['three_entity_multiaxis_reference']=tri
                pair01=next((x['p_both_exist_and_cogroup'] for x in smoothed['smoothed_epochs'][0]['ordinal_pair_posteriors']
                                if x['birth_ordinals']==[0,1]),0.)
                result['three_entity_multiaxis_diagnostics']={
                    'absolute_log_evidence_error':abs(filtering['log_evidence_estimate']-tri['log_evidence']),
                    'absolute_final_cardinality_three_error':abs(filtering['cardinality_posterior']['3']-tri['cardinality_epoch1']['3']),
                    'absolute_final_field0_error':abs(filtering['field_posterior']['0']-tri['field_epoch1']['0']),
                    'absolute_smoothed_first_epoch_cogroup_01_error':abs(pair01-tri['p_cogroup_0_1_epoch0']),
                    'numerical_interval_certified':False,
                    'scope':'3_ORDINALS_2_EPOCHS_2_SITES_2_EXTENTS_2_EVOLVING_FIELDS_1D_GAUSSIAN',
                    'claim':'SOFT_ONLY'}
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='e3-g-durable-history':
            from .gaussian_group_bridge import GaussianGroupBridgeModel
            from .gaussian_multisensor_reference import GaussianSensorOpportunity
            from .gaussian_group_bridge_durable_smoothing import DurableGaussianGroupSmoothedSession
            model = load_model(args.model, GaussianGroupBridgeModel.from_dict)
            windows=json.loads(Path(args.windows_json).read_text())
            operations=json.loads(Path(args.arrivals_json).read_text())
            if not isinstance(operations,list) or not operations:
                raise Refusal('durable smoothing CLI needs one or more source operations')
            commits=[]
            with DurableGaussianGroupSmoothedSession(args.sqlite,model,windows,
                     particles=args.particles,seed=args.seed,event_boost=args.event_boost,
                     max_marks=args.max_marks,max_stage_draws=args.max_stage_draws,
                     max_total_draws=args.max_total_draws,smoothing_paths=args.path_draws,
                     smoothing_seed=args.backward_seed,max_backward_terms=args.max_backward_terms,
                     max_spatial_assignments=args.max_spatial_assignments,partition=args.partition) as session:
                for item in operations:
                    if not isinstance(item,dict) or set(item)!={'opportunity','expected_generation','expected_revision'}:
                        raise Refusal('durable smoothing requires explicit source/generation CAS')
                    op=GaussianSensorOpportunity.from_dict(item['opportunity'])
                    r=session.apply(op,expected_generation=item['expected_generation'],
                                    expected_revision=item['expected_revision'])
                    commits.append({'generation':r['generation'],'kind':r['kind'],
                       'journal_head':r['journal_head'],'snapshot_digest':r['snapshot_digest'],
                       'smoothed_joint_history_digest':r['smoothed_joint_history_digest']})
                output={'session_verify':session.verify(deep=True),
                        'operation_receipts':commits,'latest':session.latest(),
                        'claim':'SOFT_ONLY'}
            write_json(args.out,output)
            print(json.dumps({'status':'COMMITTED','generation':len(commits),
                              'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='e3-g-durable-replay':
            from .gaussian_group_bridge import GaussianGroupBridgeModel
            from .gaussian_multisensor_reference import GaussianSensorOpportunity
            from .gaussian_group_bridge_durable import DurableGaussianGroupSession
            model = load_model(args.model, GaussianGroupBridgeModel.from_dict)
            windows=json.loads(Path(args.windows_json).read_text())
            operations=json.loads(Path(args.arrivals_json).read_text())
            if not isinstance(operations,list) or not operations:
                raise Refusal('durable bridge requires nonempty source operations')
            commits=[]
            with DurableGaussianGroupSession(args.sqlite,model,windows,particles=args.particles,
                     seed=args.seed,event_boost=args.event_boost,max_marks=args.max_marks,
                     max_stage_draws=args.max_stage_draws,max_total_draws=args.max_total_draws,
                     partition=args.partition) as session:
                for item in operations:
                    if not isinstance(item,dict) or set(item)!={'opportunity','expected_generation','expected_revision'}:
                        raise Refusal('durable CLI explicit source/generation CAS required')
                    op=GaussianSensorOpportunity.from_dict(item['opportunity'])
                    receipt=session.apply(op,expected_generation=item['expected_generation'],
                                          expected_revision=item['expected_revision'])
                    commits.append({'generation':receipt['generation'],'kind':receipt['kind'],
                                    'journal_head':receipt['journal_head'],'snapshot_digest':receipt['snapshot_digest']})
                output={'session_verify':session.verify(deep=True),'operation_receipts':commits,
                        'latest':session.latest(),'claim':'SOFT_ONLY'}
            write_json(args.out,output)
            print(json.dumps({'status':'COMMITTED','generation':len(commits),'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='b017-continuous-influence':
            from .continuous_influence import ContinuousInfluenceGroupModel
            from .continuous_influence_smc import ContinuousInfluenceParticleFilter
            from .continuous_influence_reference import quadrature_reference
            from .multisensor_group import PhysicalEpoch
            model = load_model(args.model, ContinuousInfluenceGroupModel.from_dict)
            raw=json.loads(Path(args.epochs_json).read_text())
            if not isinstance(raw,list) or not raw:raise Refusal('B017 nonempty epochs required')
            epochs=[PhysicalEpoch.from_dict(x) for x in raw]
            engine=ContinuousInfluenceParticleFilter(model,particles=args.particles,seed=args.seed,
                event_boost=args.event_boost,max_stage_draws=args.max_stage_draws,
                max_total_draws=args.max_total_draws,max_marks=args.max_marks,max_epochs=args.max_epochs,
                overlap_threshold=args.overlap_threshold)
            result=engine.run(epochs)
            if args.compare_tiny_quadrature:
                reference=quadrature_reference(model,epochs,order=args.quadrature_order,
                        overlap_threshold=args.overlap_threshold)
                approx=result['continuous_influence_posteriors'].get('0')
                result['independent_tiny_quadrature_diagnostics']={
                   'reference':reference,
                   'absolute_log_evidence_error':abs(reference['log_evidence']-result['log_evidence_estimate']),
                   'absolute_p_present_error':abs(reference['p_present']-
                         result['cardinality_posterior']['1']),
                   'absolute_W_mean_errors':[abs(x-y) for x,y in zip(
                         reference['influence_posterior_given_present']['mean_given_present'],
                         approx['mean_given_present'])] if approx else None,
                   'continuous_integration_not_certified':True}
            write_json(args.out,result)
            print(json.dumps({'status':result['status'],'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command=='finite-extent-reference':
            from .finite_extent_reference import FiniteExtentModel, likelihood_a, likelihood_b
            from .finite_extent_pmbm import FiniteExtentClusterPMBM
            from .gaussian_multisensor_reference import GaussianPhysicalEpoch
            if args.hypotheses<0 or args.history_lag<0:
                raise Refusal('negative finite extent hypothesis or history budget')
            model = load_model(args.model, FiniteExtentModel.from_dict)
            epochs=tuple(GaussianPhysicalEpoch.from_dict(x) for x in json.loads(Path(args.epochs_json).read_text()))
            b=Budget(max_hypotheses=None if args.hypotheses==0 else args.hypotheses,
                     history_lag=None if args.history_lag==0 else args.history_lag,
                     max_reference_terms=1000000,max_associations=400000,timeout_seconds=90.)
            solver=None
            if args.algorithm=='A':output=likelihood_a(model,epochs,b)
            elif args.algorithm=='B':output=likelihood_b(model,epochs,b)
            else:
                solver=FiniteExtentClusterPMBM(model,b)
                output=solver.run_epochs(epochs)
            if args.verify_three_way:
                if args.hypotheses or args.history_lag:
                    raise Refusal('exact three-way verification needs no hypothesis or history truncation')
                refs={'A':likelihood_a(model,epochs,b)['log_evidence'],
                      'B':likelihood_b(model,epochs,b)['log_evidence']}
                if solver is None:
                    solver=FiniteExtentClusterPMBM(model,b);solver.run_epochs(epochs)
                refs['PMBM']=solver.log_evidence
                if max(refs.values())-min(refs.values())>1e-9:
                    raise Refusal('finite extent A/B/PMBM normalized likelihood disagreement')
                output['independent_likelihood_references']=refs
            if args.checkpoint_out:
                if solver is None or args.algorithm!='PMBM':
                    raise Refusal('checkpoint requires actual PMBM output')
                write_json(args.checkpoint_out,solver.checkpoint())
            write_json(args.out,output)
            print(json.dumps({'status':output['status'],'log_evidence':output['log_evidence'],
                              'scientific_claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command == 'gaussian-multireturn-pmbm':
            import numpy as np
            from .gaussian_multisensor_reference import GaussianPhysicalEpoch
            from .gaussian_multireturn_reference import (PoissonReturnProfile,
                likelihood_a as return_a, likelihood_b as return_b)
            from .gaussian_multireturn_pmbm import GaussianClusterPMBM, marginalize_markov_nuisance_pmbm
            from .temporal_sensor_nuisance import FiniteMarkovSensorBias,nuisance_marginal
            model=load_model(args.model)
            if not isinstance(model,GaussianModel):
                raise Refusal('Poisson-cluster PMBM requires continuous Gaussian physical model')
            if args.hypotheses<0 or args.history_lag<0:
                raise Refusal('negative hypothesis or trajectory-history budget')
            epochs=tuple(GaussianPhysicalEpoch.from_dict(x) for x in json.loads(Path(args.epochs_json).read_text()))
            fields=np.asarray(json.loads(Path(args.field_path).read_text()),float)
            profile=PoissonReturnProfile.from_dict(json.loads(Path(args.return_profile).read_text()))
            nuisance=(FiniteMarkovSensorBias.from_dict(json.loads(Path(args.sensor_nuisance).read_text()))
                      if args.sensor_nuisance else None)
            b=Budget(max_hypotheses=None if args.hypotheses==0 else args.hypotheses,
                     history_lag=None if args.history_lag==0 else args.history_lag,
                     max_associations=500000,max_reference_terms=500000,timeout_seconds=120.)
            if nuisance is None:
                solver=GaussianClusterPMBM(model,profile,b)
                output=solver.run_epochs(epochs,fields)
                output['status']='BOUNDED_CONDITIONAL_GAUSSIAN_CLUSTER_PMBM'
                if args.checkpoint_out:
                    write_json(args.checkpoint_out,solver.checkpoint())
            else:
                if args.checkpoint_out:
                    raise Refusal('a nuisance mixture is not one checkpointable collapsed PMBM')
                output=marginalize_markov_nuisance_pmbm(model,epochs,fields,profile,nuisance,budget=b)
            if args.verify_three_way:
                if nuisance:
                    refs={k:nuisance_marginal(model,epochs,fields,profile,nuisance,
                                             algorithm=k,budget=b)['log_evidence'] for k in ('A','B')}
                else:
                    refs={'A':return_a(model,epochs,fields,profile,b)['log_evidence'],
                          'B':return_b(model,epochs,fields,profile,b)['log_evidence']}
                refs['PMBM']=output['log_evidence']
                if max(refs.values())-min(refs.values())>1e-9:
                    raise Refusal('Poisson-cluster A/B/PMBM mismatch')
                output['independent_likelihood_references']=refs
            write_json(args.out,output)
            print(json.dumps({'status':output['status'],'log_evidence':output['log_evidence'],
                              'scientific_claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command == 'gaussian-multireturn-reference':
            import numpy as np
            from .gaussian_multisensor_reference import GaussianPhysicalEpoch
            from .gaussian_multireturn_reference import (
                PoissonReturnProfile, likelihood_a as return_a, likelihood_b as return_b,
                detected_target_count_posterior)
            from .temporal_sensor_nuisance import FiniteMarkovSensorBias,nuisance_marginal
            model=load_model(args.model)
            if not isinstance(model,GaussianModel):raise Refusal('multi-return reference requires continuous Gaussian model')
            epochs=tuple(GaussianPhysicalEpoch.from_dict(v) for v in json.loads(Path(args.epochs_json).read_text()))
            fields=np.asarray(json.loads(Path(args.field_path).read_text()),float)
            profile=PoissonReturnProfile.from_dict(json.loads(Path(args.return_profile).read_text()))
            nuisance=(FiniteMarkovSensorBias.from_dict(json.loads(Path(args.sensor_nuisance).read_text()))
                      if args.sensor_nuisance else None)
            b=Budget(max_hypotheses=None,history_lag=None,max_reference_terms=500000,timeout_seconds=120.)
            run=lambda key: (nuisance_marginal(model,epochs,fields,profile,nuisance,algorithm=key,budget=b)
                              if nuisance else
                              (return_a if key=='A' else return_b)(model,epochs,fields,profile,b))
            output=run(args.algorithm)
            if not nuisance:
                output['detected_target_count']=detected_target_count_posterior(output)
            if args.verify_both:
                other=run('B' if args.algorithm=='A' else 'A')
                if abs(output['log_evidence']-other['log_evidence'])>1e-9:
                    raise Refusal('multi-return A/B independent reference mismatch')
                output['independent_other_reference_log_evidence']=other['log_evidence']
            write_json(args.out,output)
            print(json.dumps({'status':output['status'],'log_evidence':output['log_evidence'],
                              'claim':'SOFT_ONLY','out':args.out}));return 0
        if args.command in ('gaussian-epoch-reference','gaussian-epoch-replay','gaussian-epoch-clock-mixture'):
            import numpy as np
            from .gaussian_multisensor_reference import (
                GaussianPhysicalEpoch, GaussianSensorOpportunity, likelihood_a, likelihood_b,
                finite_field_marginal, clock_mixture_evidence)
            from .gaussian_multisensor_pmbm import GaussianMultiSensorPMBM
            from .gaussian_event_replay import GaussianEpochReanalysis
            model=load_model(args.model)
            if not isinstance(model,GaussianModel):raise Refusal('Gaussian multi-sensor CLI needs continuous_gaussian model')
            b=Budget(max_hypotheses=None, history_lag=None, max_reference_terms=500000,timeout_seconds=120.)
            if args.command=='gaussian-epoch-reference':
                epochs=tuple(GaussianPhysicalEpoch.from_dict(x) for x in json.loads(Path(args.epochs_json).read_text()))
                if args.integrate_finite_field:
                    if args.field_path:raise Refusal('finite field integration and fixed field path conflict')
                    output=finite_field_marginal(model,epochs,algorithm=args.algorithm,budget=b)
                    if args.verify_three_way:
                        refs={k:finite_field_marginal(model,epochs,algorithm=k,budget=b)['log_evidence'] for k in ('A','B','PMBM')}
                        if max(refs.values())-min(refs.values())>1e-9:raise Refusal('A/B/PMBM finite-field parity refusal')
                        output['independent_references']=refs
                else:
                    if not args.field_path:raise Refusal('--field-path or --integrate-finite-field required')
                    fields=np.asarray(json.loads(Path(args.field_path).read_text()),float)
                    fn={'A':likelihood_a,'B':likelihood_b}.get(args.algorithm)
                    if fn:output=fn(model,epochs,fields,b)
                    else:
                        solver=GaussianMultiSensorPMBM(model,b)
                        output=solver.run_epochs(epochs,fields)
                        output['status']='BOUNDED_CONDITIONAL_GAUSSIAN_MULTISENSOR_PMBM'
                    if args.verify_three_way:
                        refs={'A':likelihood_a(model,epochs,fields,b)['log_evidence'],
                              'B':likelihood_b(model,epochs,fields,b)['log_evidence']}
                        solver=GaussianMultiSensorPMBM(model,b)
                        solver.run_epochs(epochs,fields)
                        refs['PMBM']=solver.log_evidence
                        if max(refs.values())-min(refs.values())>1e-9:raise Refusal('A/B/PMBM conditional parity refusal')
                        output['independent_references']=refs
            elif args.command=='gaussian-epoch-clock-mixture':
                fields=json.loads(Path(args.field_path).read_text())
                raw=json.loads(Path(args.hypotheses_json).read_text())
                hyp=[(x['prior'],tuple(GaussianPhysicalEpoch.from_dict(v) for v in x['epochs'])) for x in raw]
                output=clock_mixture_evidence(model,hyp,fields,budget=b,algorithm=args.algorithm)
                opposite='B' if args.algorithm=='A' else 'A'
                other=clock_mixture_evidence(model,hyp,fields,budget=b,algorithm=opposite)
                if abs(other['log_evidence']-output['log_evidence'])>1e-9:raise Refusal('clock model independent reference mismatch')
                output['independent_other_reference_log_evidence']=other['log_evidence']
            else:
                fields=json.loads(Path(args.field_path).read_text())
                windows=json.loads(Path(args.windows_json).read_text())
                checkpoint=Path(args.checkpoint)
                if args.resume:
                    if not checkpoint.exists():raise Refusal('resume requested without checkpoint')
                    session=GaussianEpochReanalysis.load(checkpoint,model)
                    if session.fields.tolist()!=fields or [list(x) for x in session.windows]!=windows:
                        raise Refusal('checkpoint fields/windows differ from provided inputs')
                else:
                    if checkpoint.exists():raise Refusal('checkpoint already exists; explicit --resume required')
                    session=GaussianEpochReanalysis(model,fields,windows,budget=b)
                arrivals=json.loads(Path(args.arrivals_json).read_text())
                receipts=[]
                for row in arrivals:
                    op=GaussianSensorOpportunity.from_dict(row)
                    before=session.events.get(op.event_id)
                    receipts.append(session.commit(op,expected_generation=session.generation,
                        expected_revision=None if before is None else before.revision))
                session.save(checkpoint)
                output={'status':'BOUNDED_CHRONOLOGICAL_REANALYSIS','generation':session.generation,
                        'receipts':receipts,'result':session.result(),'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()}
            write_json(args.out,output)
            print(json.dumps({'status':output.get('status','EXHAUSTIVE_FINITE_BINARY64'),
                              'log_evidence':output.get('log_evidence',output.get('result',{}).get('log_evidence')),
                              'claim':'SOFT_ONLY','out':args.out}))
            return 0
        if args.command in ('epoch-ledger-infer','epoch-ledger-verify'):
            from .multisensor_group import FiniteGroupFieldModel,FiniteSharedSensorNuisance,PhysicalEpoch
            from .durable_epoch import DurableEpochSession
            model = load_model(args.model, FiniteGroupFieldModel.from_dict)
            nuisance=(FiniteSharedSensorNuisance.from_dict(json.loads(Path(args.nuisance_profile).read_text()))
                      if args.nuisance_profile else None)
            with DurableEpochSession(args.database,model,algorithm=args.algorithm,nuisance_profile=nuisance) as session:
                if args.command=='epoch-ledger-infer':
                    raw=json.loads(Path(args.epochs_json).read_text())
                    if not isinstance(raw,list) or not raw:raise Refusal('nonempty physical epoch sequence required')
                    receipts=[session.append(PhysicalEpoch.from_dict(e)) for e in raw]
                    output=session.result()
                    verification=session.verify(deep=True,independent_reference=True)
                    output['receipts']=receipts
                else:
                    verification=session.verify(deep=True,independent_reference=True)
                    output={'verification':verification}
            dest=Path(args.out);dest.mkdir(parents=True,exist_ok=True)
            write_json(dest/'durable_result.json',output)
            write_json(dest/'durable_verification.json',verification)
            print(json.dumps({'status':verification['status'],'generation':verification['generation'],
                              'head':verification['head'],'out':str(dest),'claim':'SOFT_ONLY'}))
            return 0
        if args.command in ('epoch-demo','epoch-infer'):
            output = Path(args.out)
            _require_empty_output(output)
            from .multisensor_group import (
                demo_model, PhysicalEpoch, ObservationOpportunity, FiniteGroupFieldModel,
                ExactGroupFieldFilter,
            )
            if args.command=='epoch-demo':
                if not 1 <= args.epochs <= 4:raise Refusal('bounded epoch demo supports 1-4 physical epochs')
                model=demo_model(entity_count=args.entities)
                epochs=[]
                for i in range(args.epochs):
                    ops=(ObservationOpportunity('camera_a',f'A{i}','ACTIVE',(i%2,),source_sha256=digest(['A',i])),
                         ObservationOpportunity('camera_b',f'B{i}','ACTIVE',(1-i%2,),source_sha256=digest(['B',i])))
                    epochs.append(PhysicalEpoch(i,float(i),ops))
            else:
                model = load_model(args.model, FiniteGroupFieldModel.from_dict)
                raw=json.loads(Path(args.epochs_json).read_text())
                if not isinstance(raw,list) or not raw:raise Refusal('physical epochs JSON must be a nonempty list')
                epochs=[PhysicalEpoch.from_dict(x) for x in raw]
            algorithm = args.algorithm if args.command == 'epoch-infer' else 'A'
            result = ExactGroupFieldFilter(model).run(epochs, algorithm=algorithm)
            save_epoch_run(output, model, epochs, result, algorithm)
            return 0
        if args.command=='doctor':
            import importlib.metadata as md
            deps={}
            for n in ['numpy','scipy','cryptography','fastapi','uvicorn','pytest','sympy','mpmath']:
                try:deps[n]=md.version(n)
                except md.PackageNotFoundError:deps[n]=None
            print(json.dumps({'python':sys.version,'platform':platform.platform(),'dependencies':deps,'runtime':'LOCAL_RESEARCH','CI_required':False,'Lean_required':False},indent=2));return 0
        if args.command=='keys':
            k=CustodyKeys.generate();k.save(args.out);print(json.dumps({'keys':args.out,'public_key_hex':k.public_bytes().hex()}));return 0
        if args.command=='adapt-csv':
            cal=json.loads(Path(args.calibration).read_text());ss=calibrated_csv(args.input,cal);write_jsonl(args.out,ss);print(json.dumps({'scans':len(ss),'out':args.out}));return 0
        if args.command=='serve':
            if args.host not in ('127.0.0.1','localhost','::1') and not (args.tls_cert and args.tls_key):raise Refusal('non-loopback binding requires TLS certificate and key')
            from .api import create_app
            import uvicorn
            model=load_model(args.model)
            auth=json.loads(Path(args.auth_config).read_text());keys=CustodyKeys.load(args.keys);store=EventStore(args.database,keys)
            runtime=LocalRuntime(model,store,InferenceConfig(particles=args.particles));app=create_app(runtime,auth['credentials'],{k:unb64(v) for k,v in auth['source_public_keys'].items()})
            uvicorn.run(app,host=args.host,port=args.port,ssl_certfile=args.tls_cert,ssl_keyfile=args.tls_key);return 0
        if args.command in ('demo', 'infer'):
            out = Path(args.out)
            _require_empty_output(out)
            demo = None
            if args.command == 'demo':
                example = gaussian_example if args.family == 'continuous' else example_model
                model = example(finite=args.engine == 'finite')
                scans, truth = simulate(model, args.steps, args.seed, partition='EXPERIMENT')
                demo = (model, scans, truth)
            else:
                model = load_model(args.model)
                scans = load_jsonl(args.observations)
            run = analyze(model, scans, config(args), budget(args), args.compare, adaptive=args.adaptive)
            save_run(out, run, demo=demo)
            return 0
        if args.command=='reference':
            model=load_model(args.model);scans=load_jsonl(args.observations);b=Budget(max_hypotheses=None,history_lag=None)
            if args.field_path:
                fields=json.loads(Path(args.field_path).read_text())
                if getattr(model,'object_space','finite')=='continuous_gaussian':from . import gaussian_reference as r
                else:from . import reference as r
                fn=r.likelihood_a if args.algorithm=='A' else r.likelihood_b;result=fn(model,scans,fields,b)
            else:result=integrate_finite(model,scans,args.algorithm,b)
            write_json(args.out,result);print(json.dumps({'status':result['status'],'out':args.out}));return 0
    except (Refusal,OSError,ValueError) as e:
        print(json.dumps({'status':'REFUSED','reason':str(e)}),file=sys.stderr);return 2
    return 0
