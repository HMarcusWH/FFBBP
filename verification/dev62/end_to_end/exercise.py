"""Call installed console commands from a new work folder, with private synthetic inputs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import sys
import time
from hashlib import sha256

root = Path.cwd()
out = root / 'final'
out.mkdir()
os.chdir(out)
eg = root / 'stage/examples'
d = root / 'stage/evidence'
g = root / 'inputs'
ops = {}


def case(label, command, *args, write=None):
    """Cases with the same label share outputs and run in order."""
    invocation = [command, *map(str, args)]
    if write is not False:
        invocation.extend(['--out', write or label + '.json'])
    ops.setdefault(label, []).append(invocation)


def model(src):
    return ['--model', eg / src / 'model.json']


def group(src):
    return [*model(src), '--epochs-json', eg / src / 'epochs.json']


case('doctor', 'doctor', write=False)
case('demo', 'demo', '--steps', 5, '--particles', 12, '--seed', 17, write='demo')
case(
    'demo_finite', 'demo', '--family', 'finite-state', '--engine', 'finite', '--steps', 4,
    write='demo_finite'
)
case(
    'csv', 'adapt-csv', '--input', eg / 'measurement_input.csv', '--calibration',
    eg / 'measurement_calibration.json', write='scans.jsonl'
)
case(
    'csv', 'infer', '--model', eg / 'gaussian_field_model.json', '--observations', 'scans.jsonl',
    '--particles', 6, write='gaussian'
)
for m in ('A', 'B'):
    case(
        'ref' + m, 'reference', '--model', eg / 'finite_model.json', '--observations',
        eg / 'reference_scans.jsonl', '--algorithm', m
    )
case('epoch', 'epoch-demo', '--epochs', 2, write='epoch')
for method in ('A', 'B'):
    case(
        'epoch', 'epoch-infer', '--model', 'epoch/model.json', '--epochs-json', 'epoch/epochs.json',
        '--algorithm', method, write='replay' + method
    )
case(
    'epoch', 'epoch-ledger-infer', '--model', 'epoch/model.json', '--epochs-json',
    'epoch/epochs.json', '--database', 'ledger.sqlite', write='recorded'
)
case(
    'epoch', 'epoch-ledger-verify', '--model', 'epoch/model.json', '--database', 'ledger.sqlite',
    write='verified'
)
src = 'e1_e3_gaussian_durable'
p = eg / src
ledger = [
    *model(src), '--return-profile', p / 'return_profile.json', '--field-path', p / 'fields.json',
    '--windows-json', p / 'windows.json', '--database', 'cluster.sqlite'
]
case(
    'ledger', 'gaussian-cluster-ledger-infer', *ledger, '--operations-json', p / 'operations.json',
    write='cluster'
)
case('ledger', 'gaussian-cluster-ledger-verify', *ledger, write='cluster_verified')
j = group('e4_interacting_groups')
case('joint', 'e4-group-joint', *j, '--verify-alternate')
case('smc', 'b019-group-smc', *j, '--particles', 256, '--seed', 17, '--compare-exact')
for n, s in enumerate(['ANCESTRAL', 'EXACT_OVERLAP_FFBS', 'EXTENDED_CLOUD_FFBS']):
    case(
        'smooth' + str(n), 'b020-group-smooth', *j, '--particles', 48, '--path-draws', 16,
        '--smoothing', s
    )
case('rejuvenate', 'b020-group-rejuvenate', *j, '--particles', 48, '--move-sweeps', 1)
case(
    'variable', 'b016-variable-group', *group('b016_variable_cardinality'), '--particles', 128,
    '--compare-tiny-exact'
)
case(
    'bridge', 'e3-g-gaussian-bridge', *model('e3_g_gaussian_bridge'), '--epochs-json',
    eg / 'e3_g_gaussian_bridge/epochs_tiny.json', '--particles', 128, '--compare-tiny-quadrature'
)
case(
    'history', 'e3-g-joint-history', *group('e3_g_joint_history'), '--particles', 64, '--path-draws',
    12
)
for action, src, arr in [
    ('replay', 'e3_g_temporal_durable', 'arrivals_corrected'),
    ('history', 'e3_g_durable_history_three_entity', 'arrivals_corrections')
]:
    case(
        'durable_' + action, 'e3-g-durable-' + action, *model(src), '--windows-json',
        eg / src / 'windows.json', '--arrivals-json', eg / src / (arr + '.json'), '--sqlite',
        action + '.sqlite', '--particles', 48
    )
case(
    'influence', 'b017-continuous-influence', *group('b017_continuous_influence'), '--particles', 128,
    '--compare-tiny-quadrature'
)
case(
    'extent', 'finite-extent-reference', *group('e3_finite_extent'), '--verify-three-way',
    '--checkpoint-out', 'extent.ckpt'
)
for cmd, src, flag in [
    ('reference', 'e3_multireturn', '--verify-both'),
    ('pmbm', 'e3_cluster_pmbm', '--verify-three-way')
]:
    case(
        'multi_' + cmd, 'gaussian-multireturn-' + cmd, *group(src), '--field-path',
        eg / src / 'field_path.json', '--return-profile', eg / src / 'return_profile.json', flag
    )
src = 'e3_gaussian'
p = eg / src
field = ['--field-path', p / 'field_path.json']
case('gaussian_epoch', 'gaussian-epoch-reference', *group(src), *field, '--verify-three-way')
case(
    'clock', 'gaussian-epoch-clock-mixture', *model(src), *field, '--hypotheses-json',
    p / 'clock_joint_hypotheses.json'
)
for label, arr, checkpoint, resume in [
    ('one', p / 'out_of_sequence_arrivals.json', 'all.ckpt', []),
    ('first', g / 'part1.json', 'partial.ckpt', []),
    ('second', g / 'part2.json', 'partial.ckpt', ['--resume'])
]:
    case(
        'split', 'gaussian-epoch-replay', *model(src), *field, '--windows-json', p / 'windows.json',
        '--arrivals-json', arr, '--checkpoint', checkpoint, *resume, write='split_' + label + '.json'
    )
for c in ['mechanism', 's2-probe', 's5-reference-integrity']:
    filename = 'select_observation_only.json' if c == 'mechanism' else 'observations.json'
    source = eg / ('e7_' + c.replace('-', '_')) / filename
    case(c, 'e7-' + c + '-compare', '--observations-json', source)
for c in ['identifiability', 'nonalias-one-epoch', 'temporal-identifiability']:
    case(c, 'e7-s7-' + c)
for label, split in (('s3-calibration', 2), ('s4-drifting-calibration', 4)):
    command = 'e7-' + label + '-compare'
    source = eg / ('e7_' + label.replace('-', '_')) / 'observations.json'
    case(label, command, '--observations-json', source, '--holdout-start', split)
    case(label + '-default', command, '--observations-json', source, write=label + '-refused.json')
f = eg / 'e7_s8_independent_calibration'
case(
    'support', 'e7-s8-calibration-support', '--observations-json', f / 'sample_observations.json',
    '--independent-calibration-json', f / 'sample_calibration.json'
)
f = eg / 'e7_s8_b_source_admission'
case(
    'admission', 'e7-s8-source-admission', '--observations-json', f / 'observations.json',
    '--signed-calibration-json', f / 'signed_calibration.json', '--pinned-trust-json',
    f / 'pinned_trust.json'
)
case(
    'drift', 'e7-s8-dependency-drift', '--observations-json', g / 'records.json',
    '--signed-source-json', g / 'signed_source.json', '--trust-json', g / 'source_trust.json',
    '--witness-json', g / 'signed_witness.json', '--witness-trust-json', g / 'witness_trust.json'
)
case(
    'missingness', 'e7-s8-missingness-identifiability', '--observations-json',
    g / 'observations.json', '--signed-source-json', g / 'signed.json', '--trust-json',
    g / 'trust.json'
)
case(
    'selection', 'e7-s8-joint-selection', '--observations-json', g / 'observed.json',
    '--profiles-json', g / 'profiles.json'
)
for label, cmd, src in [
    ('temporal', 'e7-s8-source-temporal-envelope', 'e7_s8_h_temporal/SCENARIO_SHARED_T2'),
    ('global', 'e7-s8-source-global-envelope', 'e7_s8_g_source_envelopes/SCENARIO_NARROW'),
    ('parameter', 'e7-s8-parameter-envelope', 'e7_s8_f_uncertainty/SCENARIO_NARROW'),
    ('janossy', 'e7-e3g-janossy-quantization-bound', 'e7_e3g_c_count_bounds/SCENARIO_JANOSSY_TWO_Q2'),
    ('count', 'e7-e3g-count-quantization-bound', 'e7_e3g_c_count_bounds/SCENARIO_TWO_Q2'),
    ('population', 'e7-e3g-population-quadrature', 'e7_e3g_b_population/SCENARIO_SINGLE_T2')
]:
    case(label, cmd, '--scenario-json', d / (src + '.json'))
case('selected', 'e7-e3g-selected-multireturn', '--scenario-json', g / 'selected.json')


def run(label):
    rows = []
    for args in ops[label]:
        start = time.monotonic()
        try:
            p = subprocess.run(['ffbbp', *args], capture_output=True, timeout=300)
            rec = {
                'args': [v.replace(str(root), '$AUDIT') for v in args], 'code': p.returncode,
                'seconds': round(time.monotonic() - start, 3)
            }
            if label.endswith('-default'):
                rec['refusal'] = json.loads(p.stderr)
                if p.returncode != 2 or rec['refusal'].get('status') != 'REFUSED' or Path(args[-1]).exists():
                    raise ValueError('bad out-of-range holdout handling')
            elif p.returncode == 0:
                rec['output'] = json.loads(p.stdout)
                if '--out' in args:
                    path = Path(args[args.index('--out') + 1])
                    files = list(path.rglob('*')) if path.is_dir() else [path]
                    rec['artifacts'] = {
                        str(f): sha256(f.read_bytes()).hexdigest()
                        for f in files if f.is_file() and f.stat().st_size > 0
                    }
                    if not rec['artifacts']:
                        raise ValueError('no output')
            else:
                rec['error'] = p.stderr.decode()[-900:]
        except Exception as e:
            rec = {'args': args, 'code': -1, 'error': str(e)}
        rows.append(rec)
        print(label, args[0], rec['code'], rec.get('error', '')[:300], flush=True)
        Path('result-' + label + '.json').write_text(json.dumps(rows, indent=2) + '\n')
        if rec['code']:
            break
    return all((not r['code'] or ('refusal' in r and r['code'] == 2) for r in rows))


with ThreadPoolExecutor(4) as pool:
    status = list(pool.map(run, list(ops)))
sys.exit(int(not all(status)))
