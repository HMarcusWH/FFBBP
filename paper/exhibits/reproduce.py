"""Recompute the paper's tables and plot data from public observations, offline."""

import argparse
import csv
import hashlib
import io
import json
import subprocess
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PROGRAMME = 'verification/register/DEV59_PROGRAMME_ASSESSMENT.json'
DEV59 = 'bae2c013f303cb0b878d866eca26b671da7340c4'
AXES = {'evaluations': 'Evaluations', 'wall_time': 'Deadline', 'memory': 'Memory'}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources(reference, historical=False):
    data = {}
    for rel, expected in reference['inputs'].items():
        raw = (REPO / rel).read_bytes()
        require(digest(raw) == expected, f'Input changed: {rel}')
        data[Path(rel).stem] = json.loads(raw)
    if historical:
        # T10 predates the merged programme file. Compare the fields we use.
        original = subprocess.check_output(['git', 'show', DEV59 + ':' + PROGRAMME], cwd=REPO)
        require(digest(original) == reference['original_programme_sha256'], 'DEV59 programme bytes')
        require(json.loads(original)['summary'] == data['DEV59_PROGRAMME_ASSESSMENT']['summary'],
                'Programme summary changed')
    return data


def csv_bytes(headers, rows):
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(headers)
    for row in rows:
        require(len(row) == len(headers), f'Column count for {headers}')
        writer.writerow(row)
    return out.getvalue().encode('utf-8')


def fixed(units, places):
    sign = '-' if units < 0 else ''
    whole, part = divmod(abs(units), 10 ** places)
    return f'{sign}{whole}.{part:0{places}d}'


def endpoint(value, *, upper):
    """Round toward minus or plus infinity, even for signed endpoints."""
    direction = -1 if upper else 1
    units = direction * Fraction(value) * 10**6
    return fixed(direction * (units.numerator // units.denominator), 6)


def nearest(value, places=6):
    """Use ties-to-even for descriptive widths and summary statistics."""
    return fixed(round(Fraction(value) * 10**places), places)


def interval(bounds, truth):
    lo, hi = map(Fraction, bounds)
    require(lo <= Fraction(truth) <= hi, 'Reference outside the reported enclosure')
    return lo, hi


def proofs(data):
    math = data['DEV59_MATHEMATICS']
    counts = math['new_declaration_counts'].values()
    require(not math['admitted'] and not math['python_implementation_proved'], 'DEV59 proof scope')
    yield 't01_formal', csv_bytes(['Quantity', 'Value'], [
        ['Review modules', math['candidate_modules']],
        ['Native constants', math['native_constants']],
        ['Strict constants preserved', math['strict_native_constants']],
        ['Inherited candidate constants preserved', math['inherited_native_constants']],
        ['New native constants', math['new_native_constants']],
        ['New named declarations', sum(sum(row.values()) for row in counts)],
        ['New theorems', sum(row['theorem'] for row in counts)],
        ['Independent acceptance', 'Yes' if math['independent_acceptance'] else 'No'],
    ])
    witnesses = data['DEV59_CORRESPONDENCE']['counts']
    yield 't02_correspondence', csv_bytes(['Finite witness family', 'Count'],
                                        [[k.replace('_', ' '), v] for k, v in witnesses.items()])


def numerical(data):
    tables, widths, precisions = [], [], []
    policies = {'uniform': 'U', 'uncertainty': 'A'}
    for case in data['polynomial_cases']:
        report = case['report']
        require(report['certificate_valid'], 'Invalid enclosure')
        result, = report['results']
        truth = case['check']['exact_reference']['posterior'][result['name']]
        lo, hi = interval(result['posterior'], truth)
        width = hi - lo
        met = width <= Fraction(case['input']['budget']['tolerance'])
        status = 'CERTIFIED_TOLERANCE_MET' if met else 'CERTIFIED_BUDGET_EXHAUSTED'
        require(report['status'] == status, 'Width and recorded status differ')
        evaluations = report['accounting']['physical_cell_evaluations']
        last = report['trace'][-1]
        require(last['physical_evaluations'] == evaluations and Fraction(last['maximum_width']) == width,
                'Final trace and T3 differ')
        bounds = f'[{endpoint(lo, upper=False)}, {endpoint(hi, upper=True)}]'
        tables.append([case['case'].replace('_', ' '), policies[case['strategy']], evaluations,
                       bounds, nearest(width), 'Met' if met else 'Exhausted'])
        for point in report['trace']:
            prefix = [case['case'], case['strategy'], point['physical_evaluations']]
            if point['maximum_width'] is not None:
                widths.append(prefix + [point['maximum_width']])
            precisions.append(prefix + [point['precision_bits']])
    require(Counter(row[-1] for row in tables) == {'Met': 7, 'Exhausted': 5}, 'T3 outcomes')
    yield 't03_polynomial', csv_bytes(['Case', 'Policy', 'Evals', 'Posterior interval', 'Width', 'Status'],
                                      tables)
    keys = ['case', 'strategy', 'physical_evaluations']
    yield 'f01_polynomial_width', csv_bytes(keys + ['maximum_width'], widths)
    yield 'f01_polynomial_precision', csv_bytes(keys + ['precision_bits'], precisions)

    history, = data['finite_histories']
    rows = [[e['name'], len(e['states']), endpoint(e['tv_upper'], upper=True), len(e['events'])]
            for e in history['report']['epochs']]
    yield 't04_finite_history', csv_bytes(['Epoch', 'States', 'TV upper', 'Events'], rows)
    reset, = data['continuous_cell_histories']
    points = []
    for i, epoch in enumerate(reset['reference']['epochs'], start=1):
        actual, bound = epoch['actual_cell_tv'], epoch['certified_cell_tv_upper']
        require(0 <= Fraction(actual) <= Fraction(bound) <= 1, 'Cell variation bound')
        points.append([i, epoch['name'], actual, bound])
    yield 'f02_continuous_cell_tv', csv_bytes(
        ['epoch', 'name', 'actual_cell_tv', 'certified_cell_tv_upper'], points)


def cache(section):
    rows = []
    for item in section['rows']:
        direct, cached = item['direct_seconds'], item['cached_seconds']
        require(len(direct) == len(cached) == 8 and item['exact_output_identical'], 'Cache batch')
        rows.append([item['cells'], len(direct), item['cache']['physical_solver_calls'],
                     nearest(median(direct) * 1000, 3), nearest(cached[0] * 1000, 3),
                     nearest(median(cached[1:]) * 1000, 3), nearest(sum(direct) / sum(cached), 2)])
    yield 't05_cache', csv_bytes(['Cells', 'Direct calls', 'Cached calls', 'Direct ms', 'Cold ms',
                                  'Warm ms', 'Batch ratio'], rows)


def resource(trials):
    points, totals, slice_rows = [], [], []
    grouped = defaultdict(list)
    for i, trial in enumerate(trials):
        status = trial['status']
        seconds = trial['solver_seconds']
        error = trial.get('errors', {}).get('cardinality')
        if status == 'OK':
            require(seconds is not None and error is not None, 'Missing F3 point')
        else:
            require(status == 'TIME_LIMIT' and seconds is None and error is None, 'Unscored timeout')
        points.append([i, trial['case'], trial['axis'], trial['algorithm'], trial['seed'],
                       trial['ceiling'], status, seconds, error])
        if trial['axis'] == 'evaluations' and trial['ceiling'] == 1024:
            grouped[trial['case'], trial['algorithm']].append(trial)

    require(Counter(t['status'] for t in trials) == {'OK': 178, 'TIME_LIMIT': 2}, 'T6 outcomes')
    require({t['axis'] for t in trials} == set(AXES), 'Resource axes')
    for axis in sorted(AXES):
        subset = [t for t in trials if t['axis'] == axis]
        ok = sum(t['status'] == 'OK' for t in subset)
        totals.append([axis, len(subset), ok, len(subset) - ok])
    yield 't06_resource', csv_bytes(['Resource axis', 'Planned', 'Completed', 'Nonpasses'], totals)

    # The nearest-rank 95th percentile of six observations is the maximum.
    for case in dict.fromkeys(t['case'] for t in trials):
        for solver in ('graph', 'bootstrap'):
            group = grouped[case, solver]
            require(len(group) == len({t['seed'] for t in group}) == 6 and
                    all(t['status'] == 'OK' for t in group), 'Incomplete 1024-evaluation slice')
            times = [t['solver_seconds'] for t in group]
            rss = max(t['peak_observed_rss_bytes'] for t in group)
            errors = [nearest(median(t['errors'][key] for t in group))
                      for key in ('cardinality', 'gp_mean')]
            slice_rows.append([case, solver, nearest(median(times)*1000, 2), nearest(max(times)*1000, 2),
                               nearest(rss/2**20, 2), *errors])
    yield 't06_slice', csv_bytes(['Case', 'Solver', 'Median ms', 'p95/max ms', 'RSS MiB',
                                  'Card. error', 'GP error'], slice_rows)
    yield 'f03_resource_tradeoffs', csv_bytes(
        ['trial', 'case', 'axis', 'algorithm', 'seed', 'ceiling', 'status', 'solver_seconds',
         'cardinality_error'], points)


def allocation(portfolio, polynomial):
    # The four portfolio queries have unit weights. Rebuild the objective
    # directly from the posterior enclosures, before any display rounding.
    widths = defaultdict(dict)
    for trial in portfolio['trials']:
        cells = trial['certificate']['final']
        bounds = [interval(cell['posterior'], truth) for cell, truth in
                  zip(cells, trial['exact_posteriors'], strict=True)]
        value = sum(hi - lo for lo, hi in bounds)
        require(len(bounds) == 4 and value == Fraction(trial['weighted_width']), 'Portfolio width')
        key = trial['budget'], trial['seed']
        policy = trial['strategy']
        require(policy not in widths[key], 'Duplicate portfolio policy')
        widths[key][policy] = value
    table, points = [], []
    for budget in sorted({b for b, _ in widths}):
        outcomes = []
        for b, seed in sorted(widths):
            if b == budget:
                pair = widths[b, seed]
                fixed_width, adaptive = pair['round_robin'], pair['width_per_cost']
                outcomes.append((fixed_width, adaptive))
                points.append([b, seed, fixed_width, adaptive])
        require(len(outcomes) == 6, 'Portfolio seed count')
        medians = [median(column) for column in zip(*outcomes)]
        points.append([budget, 'median', *medians])
        table.append([budget, *map(nearest, medians), sum(a < f for f, a in outcomes),
                      sum(a == f for f, a in outcomes)])
    yield 't07_allocation', csv_bytes(
        ['Budget', 'Fixed median', 'Adaptive median', 'Narrower / 6', 'Equal / 6'], table)
    yield 'f04_allocation', csv_bytes(['budget', 'seed', 'fixed_width', 'adaptive_width'], points)

    widths = defaultdict(dict)
    for trial in polynomial['trials']:
        result, = trial['certificate']['results']
        lo, hi = interval(result['posterior'], trial['exact_posterior'])
        require(hi - lo == Fraction(trial['width']), 'Polynomial width')
        key, policy = (trial['case'], trial['budget']), trial['strategy']
        require(policy not in widths[key], 'Duplicate polynomial policy')
        widths[key][policy] = hi - lo
    table = []
    for (case, budget), pair in widths.items():
        uniform, adaptive = pair['uniform'], pair['uncertainty']
        outcome = 'equal' if uniform == adaptive else 'narrower' if adaptive < uniform else 'wider'
        table.append([case.replace('_', ' '), budget, nearest(uniform), nearest(adaptive), outcome])
    yield 't07_polynomial', csv_bytes(
        ['Case', 'Evals', 'Uniform width', 'Adaptive width', 'Relation'], table)


def historical(data):
    profiles = []
    for key in ('DEV59_PORTABILITY', 'DEV59_PORTABILITY_PY313'):
        record = data[key]
        first = record['probes'][0]['result']
        env = first['environment']
        profiles.append([env['python'], env['platform'] + ' ' + env['machine'], env['packages']['numpy'],
                         record['fresh_process_comparison']['exact_core_equal'],
                         first['native']['status'].replace('_', ' '),
                         record['cold_install']['status'].replace('_', ' ')])
    yield 't08_environments', csv_bytes(
        ['Python', 'Platform', 'NumPy', 'Fresh exact', 'Native profile', 'Cold wheel'], profiles)

    union = data['DEV59_REGRESSION']['counts']
    run = data['DEV59_CAMPAIGNS']['reconciliation']
    require(union['frozen_identities'] == run['frozen_identities'] == 8028, 'DEV59 census changed')
    yield 't09_regression', csv_bytes(['Quantity', 'Count', 'Denominator/unit'], [
        ['Historical distinct pass union', union['cumulative_distinct_passes'], union['frozen_identities']],
        ['DEV59 distinct original passes', run['current_distinct_original_passes'], run['frozen_identities']],
        ['DEV59 public modules attempted', run['public_modules_attempted'], 'modules'],
        ['DEV59 restored modules', run['restored_modules'], 'modules'],
        ['Historical common-owner residual', union['remaining_common_owner'], 'identities'],
        ['Historical other-owner residual', union['remaining_other_owner'], 'identities'],
    ])
    dist = data['DEV59_DISTRIBUTION']
    summary = data['DEV59_PROGRAMME_ASSESSMENT']['summary']
    yield 't10_distribution', csv_bytes(['Quantity', 'Value'], [
        ['Source distribution files', dist['source_files']],
        ['Wheel members', dist['wheel_members']],
        ['Source metadata perturbation reproduced', dist['byte_reproducible_after_mtime_and_mode_changes']],
        ['Direct/sdist wheels identical', dist['direct_and_sdist_wheels_identical']],
        ['Programme packages', summary['work_packages']],
        ['Original requirements', summary['requirements']],
        ['Independent acceptances', summary['independent_acceptances']],
    ])


def repetitions(data, trials):
    rows = []
    for key in ('DEV60_PERFORMANCE', 'DEV62_REPETITION'):
        times = defaultdict(list)
        for i, (trial, pair) in enumerate(zip(trials, data[key]['trials'], strict=True)):
            direct, cached = pair['direct'], pair['cached']
            require(i == pair['index'] and direct['request'] == trial['request'], f'{key} request {i}')
            require(direct['status'] == cached['status'] == 'OK', f'{key} completion {i}')
            for field in ('request', 'result_sha256', 'work', 'posterior_sha256', 'errors'):
                require(direct[field] == cached[field], f'{key} {field} mismatch at {i}')
            times[trial['axis']].append((1000*direct['solver_seconds'], 1000*cached['solver_seconds']))
        for axis, name in AXES.items():
            first, second = zip(*times[axis])
            stats = [median(first), median(second), max(first), max(second)]
            rows.append([key.split('_')[0], name, len(first), *(nearest(v, 2) for v in stats),
                         sum(c < d for d, c in times[axis])])
    yield 't11_joint', csv_bytes(
        ['Run', 'Ceiling', 'Pairs', 'Med. D', 'Med. C', 'Max D', 'Max C', 'C faster'], rows)


def census(data):
    assigned, flagged = Counter(), Counter()
    for group in data['groups']:
        assigned[group['evidence']] += group['count']
        if 'prior_422' in group['subsets']:
            flagged[group['evidence']] += group['count']
    labels = {'DEV61 direct or original inputs': 'Direct or restored evidence',
              'DEV61 separate replay': 'Separate DEV61 verification',
              'Historical owner only': 'Historical source only'}
    require(assigned.keys() == labels.keys() and assigned.total() == 8028 and flagged.total() == 422,
            'Census coverage')
    rows = [[desc, assigned[key], flagged[key]] for key, desc in labels.items()]
    rows.append(['Distinct identities', assigned.total(), flagged.total()])
    yield 't12_review', csv_bytes(['Selected context', 'All identities', 'Previously flagged subset'], rows)


def exhibits(data):
    benchmark = data['DEV59_BENCHMARK']['sections']
    trials = benchmark['dynamic']['trials']
    yield from proofs(data)
    yield from numerical(data['DEV59_NUMERICAL'])
    yield from cache(benchmark['cache'])
    yield from resource(trials)
    yield from allocation(benchmark['portfolio'], benchmark['polynomial'])
    yield from historical(data)
    yield from repetitions(data, trials)
    yield from census(data['DEV61_CENSUS'])


def reproduce(historical=False):
    reference = json.loads((HERE / 'checksums.json').read_bytes())
    files = {name + '.csv': raw for name, raw in exhibits(sources(reference, historical))}
    require(set(files) == set(reference['outputs']), 'Exhibit list changed')
    for name, raw in files.items():
        require(digest(raw) == reference['outputs'][name], f'Exhibit changed: {name}')
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='recompute and check without writing files')
    mode.add_argument('--out', type=Path, help='create a new directory for the verified CSV files')
    parser.add_argument('--historical', action='store_true',
                        help='also read the DEV59 programme summary from local Git history')
    args = parser.parse_args()
    outputs = reproduce(args.historical)
    if args.out:
        args.out.mkdir(exist_ok=False)
        for name, raw in outputs.items():
            (args.out / name).write_bytes(raw)
    print('Verified 14 tables and 5 figure datasets from public records.')
    if args.historical:
        print('The original DEV59 programme summary matches the checkout.')


if __name__ == '__main__':
    main()
