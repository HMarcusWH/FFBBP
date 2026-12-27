"""Reconcile command inventory, numerical comparisons and recovery checks."""
import csv
import json
import math
import os
import re
import subprocess
import sysconfig
from pathlib import Path
from hashlib import sha256
from importlib.metadata import distribution
from collections import Counter

if not __debug__:
    raise SystemExit('Use ordinary Python without -O')

root = Path.cwd()
repo = Path(os.environ['CHECKOUT'])
d = root / 'final'
records = root / 'records'


def data(path):

    def nonfinite(v):
        raise ValueError(f'non-finite number in {path}')
    return json.loads(path.read_bytes(), parse_constant=nonfinite)


def item(name):
    return data(d / (name + '.json'))


def receipt(name):
    return data(records / (name + '.json'))


def near(a, b, tol=1e-12):
    assert abs(a - b) < tol, (a, b, tol)


def norm(values):
    xs = list(values)
    assert xs and min(xs) >= 0 and (max(xs) <= 1 + 1e-12)
    near(math.fsum(xs), 1)


def filehash(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(a, b):
    if isinstance(a, list):
        assert len(a) == len(b)
        for x, y in zip(a, b):
            compare(x, y)
    elif isinstance(a, (int, float)):
        near(a, b)
    else:
        assert a == b


# Cross-check the installed wheel against both the staged sources and the release pins.
rev = (records / 'revision.txt').read_text().strip()
assert rev == subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip()
edition = data(repo / 'release/current/edition.json')['runtime']
for ext, key in (('whl', 'wheel_sha256'), ('tar.gz', 'sdist_sha256')):
    file, = (root / 'dist/dist').glob('*.' + ext)
    assert filehash(file) == edition[key]
lock = data(root / 'logs/lock.log')
assert set(lock) == {'version', 'source_files', 'source_sha256'}
assert all(edition[k] == v for k, v in lock.items())
assert len(receipt('packages')) == 43 and len(receipt('dependencies')) == 42
installed = distribution('ffbbp-runtime')
assert installed.version == edition['version']
base = Path(sysconfig.get_path('purelib'))
staged = {p.relative_to(root / 'stage') for name in (
    'ffbbp', 'ffbbp_research_reference'
) for p in (root / 'stage' / name).rglob('*.py')}
assert len(staged) == 388
for p in staged:
    assert (base / p).read_bytes() == (root / 'stage' / p).read_bytes(), p
assert receipt('doctor')['runtime'] == 'LOCAL_RESEARCH'

# Match the published suite counts as well as successful process exits.
suites = ('installed', 'maintenance', 'replay', 'examples', 'inputs', 'manual', 'reader', 'commands',
          'article', 'census_controls', 'comparison_controls')
for n in suites:
    assert receipt(n)['exit_code'] == 0, n
assert receipt('manual')['matches_reference']
assert len(receipt('specification/ALGORITHM_IMPLEMENTATION_PARITY_REVIEW')['checks']) == 6


def log(name):
    return (root / 'logs' / (name + '.log')).read_text()


counts = {'installed': 555, 'maintenance': 291, 'examples': 6, 'inputs': 4,
          'census_controls': 5, 'comparison_controls': 5}
for suite, count in counts.items():
    expected = f'{count} passed' if suite in ('installed', 'maintenance') else f'Ran {count} tests'
    assert re.search(r'^' + expected + r' in ', log(suite), re.M), suite
replay = json.loads(log('replay').splitlines()[-1])
assert replay['passed'] == 113 and replay['edition_source_sha256'] == lock['source_sha256']
assert log('article').count(' rows reproduced') == 6 and 'All four figures match' in log('article')
assert '49 commands' in log('commands')

# Exercise the real service, a restarted store and a separately verified revision export.
report = receipt('service')
assert report['restart_preserved_receipt'] and report['duplicate_kept_head']
assert report['snapshot_posterior_matches_clean_batch'] and report['audit'] == 'PASS'
assert [x['operation'] for x in report['steps']] == ['FULL_REPLAY', 'APPEND_RESUME', 'FULL_REPLAY']
assert all((x['matched_batch'] and x['verified_receipt'] and (x['decision'] == 'SOFT_ONLY') for x in report['steps']))
journal = receipt('journal')
assert len(journal['commands']) == len(set(journal['commands'])) == 7
assert journal['report']['verified_generations'] == 6
assert journal['report']['full_targets_recomputed'] and journal['report']['certificates_recomputed']
assert receipt('recovery')['states'] == 142
assert receipt('recovery')['correction_generation'] == 1
diff = max((rec['max_absolute_difference'] for rec in receipt('independent').values()))
assert len(receipt('independent')) == 8 and diff < 1e-12

# Each public command must have a successful invocation. Refusals count separately.
menu = re.findall(
    '^\\| `([^{}`]+)` \\|', (repo / 'USER_MANUAL.md').read_text().split('## Command reference')[-1],
    re.M
)
assert len(menu) == len(set(menu)) == 49
positive = Counter()
negative = {}
rows = []
for file in sorted(d.glob('result-*.json')):
    for rec in data(file):
        name = rec['args'][0]
        if rec['code']:
            assert name in ('e7-s3-calibration-compare', 'e7-s4-drifting-calibration-compare')
            assert rec['code'] == 2 and rec['refusal']['status'] == 'REFUSED'
            assert 'hold' in rec['refusal']['reason'].lower() or 'heldout' in rec['refusal']['reason'].lower()
            assert not (d / rec['args'][-1]).exists()
            negative[name] = rec['refusal']['reason']
        else:
            assert rec['output'] and (name == 'doctor' or rec['artifacts'])
            for path, h in rec.get('artifacts', {}).items():
                assert filehash(d / path) == h, path
                if path.endswith('.json'):
                    data(d / path)
            positive[name] += 1
        rows.append(rec)
assert len(negative) == 2 and sum(bool(r['code']) for r in rows) == 2
for cmd in report['commands']:
    positive[cmd] += 1
assert set(menu) == set(positive), (set(menu) - positive.keys(), positive.keys() - set(menu))
(records / 'cli.json').write_text(json.dumps(rows, indent=2) + '\n')
with (records / 'commands.csv').open('w', newline='') as stream:
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['entry_point', 'command', 'success', 'additional_default_refusal'])
    for cmd in menu:
        writer.writerow(['ffbbp', cmd, 'yes', negative.get(cmd, '')])
    for cmd in journal['commands']:
        writer.writerow(['ffbbp-journal', cmd, 'yes', ''])

# Compare replay, ledger and checkpoint paths to their fresh batch counterparts.
for name in ['model', 'epochs', 'posterior', 'run']:
    assert (d / 'epoch' / (name + '.json')).read_bytes() == (d / 'replayA' / (name + '.json')).read_bytes()
post = item('epoch/posterior')
assert post['posterior_states'] == 26 and (not any(post['assurance'].values()))
assert item('recorded/durable_result')['posterior'] == post
pair = post['pairwise_group'][0]
near(pair['p_exist_and_cogroup'] / pair['p_both_exist'], pair['p_cogroup_given_both_exist'])
near(
    pair['p_cogroup_given_both_exist'],
    item('replayB/posterior')['pairwise_group'][0]['p_cogroup_given_both_exist']
)
a, b = (item('recorded/durable_verification'), item('verified/durable_verification'))
assert a['head'] == b['head'] and b['status'] == 'PASS' and b['deep_replay'] and b['independent_reference']
assert item('cluster/durable_verification') == item('cluster_verified/durable_verification')
assert item('cluster_verified/durable_verification')['independent_A_B_PMBM']
assert item('cluster/durable_posterior') == item('cluster_verified/durable_posterior')
assert item('split_one')['result'] == item('split_second')['result']
assert (d / 'all.ckpt').read_bytes() == (d / 'partial.ckpt').read_bytes()
assert item('split_one')['generation'] == item('split_second')['generation'] == 4
for tag, n in [('durable_replay', 5), ('durable_history', 3)]:
    status = item(tag)['session_verify']
    assert status['status'] == 'PASS' and status['deep_reanalysis'] and (status['generation'] == n)
assert item('durable_history')['session_verify']['history_cloud_and_path_verified']
for key in item('refA'):
    compare(item('refA')[key], item('refB')[key])


def line(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


# Reconcile the adapter, adaptive search and the independent likelihood references.
assert line(d / 'scans.jsonl') == line(root / 'stage/examples/measurement_expected.jsonl')
near(item('gaussian/posterior')['log_evidence'], -9.015648, 5e-07)
for label in ['demo', 'demo_finite', 'gaussian', 'adaptive']:
    dec = item(label + '/decision')
    assert dec['status'] == 'SOFT_ONLY' and (not dec['irreversible_action_authorized'])
    assert dec['model_digest'] == item(label + '/posterior')['model_digest']
scores = item('adaptive/comparison')['ranking']
assert len(scores) == 7
norm((s['posterior_bank_probability'] for s in scores))
f = item('adaptive/run')['fidelity']
assert not f['global_error_certificate'] and (not f['model_changed']) and (f['status'] == 'LOCAL_COMPUTE_CRITERIA_MET')
assert [s['budget']['max_hypotheses'] for s in f['attempts']] == [2, 8, 32]
triple = {}
for n, k in [
    ('multi_pmbm', 'independent_likelihood_references'),
    ('extent', 'independent_likelihood_references'), ('gaussian_epoch', 'independent_references')
]:
    vals = item(n)[k]
    assert set(vals) == {'A', 'B', 'PMBM'}
    triple[n] = max(vals.values()) - min(vals.values())
    assert triple[n] < 1e-12
near(item('multi_pmbm')['log_evidence'], item('multi_reference')['log_evidence'])
near(
    math.fsum(item('multi_pmbm')['cardinality_pmf']) + item('multi_pmbm')['cardinality_unrepresented_tail'],
    1
)
near(item('gaussian_epoch')['log_evidence'], item('split_second')['result']['log_evidence'])
near(item('clock')['log_evidence'], item('clock')['independent_other_reference_log_evidence'])
norm(item('clock')['posterior_clock_weights'])
for n in ['joint', 'smc', 'smooth0', 'smooth1', 'smooth2', 'rejuvenate']:
    norm((x['probability'] for x in item(n)['posterior_rows']))
    for epoch in item(n)['group_event_posterior']:
        norm(epoch.values())
for i, method in enumerate(['ANCESTRAL', 'EXACT_OVERLAP_FFBS', 'EXTENDED_CLOUD_FFBS']):
    assert item('smooth' + str(i))['smoothing']['method'] == method
assert item('rejuvenate')['trajectory_move_sweeps'] == 1
reference = item('joint')['independent_reference']
assert reference['worlds'] == 170 and reference['status'] == 'PASS'


def law(n):
    rows = item(n)['posterior_rows']
    result = {json.dumps(
        {k: v for k, v in row.items() if k != 'probability'}, sort_keys=True
    ): row['probability'] for row in rows}
    assert len(result) == len(rows)
    return result


# Equal model inputs do not guarantee that a particle approximation is accurate.
x, y = law('joint'), law('smc')
tv = math.fsum((abs(x.get(k, 0) - y.get(k, 0)) for k in x.keys() | y.keys())) / 2
near(tv, item('smc')['exact_overlap_diagnostic']['posterior_total_variation_empirical'])
near(tv, 0.365321, 5e-07)
for name in ('variable', 'influence', 'bridge'):
    norm(item(name)['cardinality_posterior'].values())
assert item('variable')['exact_reference_diagnostics']['reference_histories'] > 0
assert item('influence')['independent_tiny_quadrature_diagnostics']['continuous_integration_not_certified']
assert item('bridge')['tiny_quadrature_diagnostic']['absolute_log_evidence_error'] >= 0
assert item('history')['smoothing']['sampled_paths']

# Pin the documented example scores separately from checking the two CLI paths agree.
for n, start, k in [
    ('mechanism', 5, 'model_probabilities'), ('s2-probe', 12, 'posterior_model_probability'),
    ('s3-calibration', 2, 'model_posterior'), ('s4-drifting-calibration', 4, 'model_posterior'),
    ('s5-reference-integrity', 10, 'model_posterior')
]:
    val = item(n)
    assert val['holdout_start'] == start
    norm((v['posterior_model_probability'] if n == 'mechanism' else v for v in val[k].values()))
calibration = {}
for number, expected in [(3, -4.058349414656901), (4, -7.678054745245712)]:
    name = 's3-calibration' if number == 3 else 's4-drifting-calibration'
    assert item(name) == data(root / 'calibration' / f's{number}.json')
    score = item(name)['heldout_mixture_log_score']
    near(score, expected)
    calibration[name] = dict(holdout_start=item(name)['holdout_start'], heldout_mixture_log_score=score)

# Check exact witnesses, conditional decisions and the frozen model envelopes.
assert item('identifiability')['enriched_full_one_epoch_tv_exact'] == '3/16'
assert [h['epochs'] for h in item('temporal-identifiability')['horizons']] == [1, 2, 4, 8, 16]
assert item('nonalias-one-epoch')['nonalias_exact_sign_witness']
assert item('drift')['s8c_diagnostic']['status'] == 'NOT_REJECTED_CONDITIONAL'
assert item('admission')['s8_conditional_decision'].startswith('ABSTAIN')
assert item('support')['claim'] == 'SOFT_ONLY'
for n in [
    'selection', 'missingness', 'population', 'selected', 'parameter', 'global', 'temporal',
    'janossy', 'count'
]:
    assert item(n)['decision'].startswith('ABSTAIN') and item(n)['claim'] == 'SOFT_ONLY'
assert item('population')['evidence_density'] > 0
for k, v in data(root / 'inputs/independent.json').items():
    near(item('selected')['conditional_world_likelihoods'][k], v)
for name, source in [
    ('parameter', 'e7_s8_f_uncertainty/CERTIFICATE_NARROW'),
    ('global', 'e7_s8_g_source_envelopes/CERTIFICATE_NARROW'),
    ('temporal', 'e7_s8_h_temporal/CERTIFICATE_SHARED_T2'),
    ('janossy', 'e7_e3g_c_count_bounds/REPORT_JANOSSY_TWO_Q2'),
    ('count', 'e7_e3g_c_count_bounds/REPORT_TWO_Q2')
]:
    assert item(name) == data(root / 'stage/evidence' / (source + '.json')), name

summary = dict(
    suite_counts=counts, replay_cases=replay['passed'], specification_checks=6,
    reproduced_tables=6, reproduced_figures=4, manual_matches_reference=True,
    installed_reader_examples='PASS',
    calibration=calibration, sdist_sha256=edition['sdist_sha256'], source_files=lock['source_files'],
    revision=rev, version=edition['version'], source_sha256=lock['source_sha256'],
    wheel_sha256=edition['wheel_sha256'], package_python_files=len(staged),
    main_commands=len(positive), journal_commands=len(journal['commands']),
    short_fixture_refusals=negative, group=pair, max_difference_from_decimal=diff,
    likelihood_log_spreads=triple, particle_total_variation=tv, adaptive_models=len(scores),
    snapshot_equals_batch=report['snapshot_posterior_matches_clean_batch'], status='PASS'
)
(records / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print('Validated', len(positive), 'CLI commands and', len(journal['commands']), 'journal commands')
