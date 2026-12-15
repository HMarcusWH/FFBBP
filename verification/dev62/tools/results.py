"""Recompute the bounded research comparisons from the recorded synthetic trials."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / 'results'
ROOT = HERE.parents[1]
OLD = ROOT / 'verification/evidence/DEV59_BENCHMARK.json'
PAIRED = ROOT / 'verification/dev60/performance/DEV60_PERFORMANCE.json'
NEW = OUT / 'DEV62_REPETITION.json'
CENSUS = OUT / 'DEV61_CENSUS.json'
METRICS = OUT / 'metrics.json'
AXES = {'evaluations': 'Evaluations', 'wall_time': 'One second', 'memory': '128 MiB'}
ROUTES = ('direct', 'cached')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def tally(groups):
    raw, evidence, profiles, flags, prior = (Counter() for _ in range(5))
    for group in groups:
        n = group['count']
        require(type(n) is int and n > 0, 'Invalid group size')
        raw[group['raw']] += n
        evidence[group['evidence']] += n
        profiles[group['profile']] += n
        for label in group['subsets']:
            flags[label] += n
        if 'prior_422' in group['subsets']:
            prior[group['evidence']] += n
    require(raw.total() == 8028 and flags == {'prior_422': 422, 'raw_loss_58': 58,
            'discrepancy_39': 39, 'control_53': 53, 'interrupted_then_retried': 82},
            'Incomplete or duplicated population')
    require(evidence == {'DEV61 direct or original inputs': 7807, 'DEV61 separate replay': 217,
                         'Historical owner only': 4} and prior['Historical owner only'] == 0,
            'Evidence attribution changed')
    return dict(raw=raw, evidence=evidence, selected=profiles, overlapping_subsets=flags,
                previously_flagged=prior)


def measure(historical, campaign):
    """Use all planned requests for completion counts, successes only for times."""
    pairs = campaign['trials']
    require(len(pairs) == len(historical) == 180, 'Missing paired requests')
    require(campaign['scope']['synthetic_only'] is True and
            campaign['scope']['independent_acceptance'] is False, 'Invalid scope')
    examples, axes = [], {}
    for i, (old, pair) in enumerate(zip(historical, pairs)):
        require(i == pair['index'] and old['axis'] in AXES, 'Request sequence drift')
        for route in ROUTES:
            r = pair[route]
            require(r['request'] == old['request'], 'Changed workload')
            if r['status'] != 'OK':
                require('posterior_sha256' not in r and 'errors' not in r, 'Scored failure')
            elif old['status'] == 'OK':
                require(old['posterior_sha256'] == r['posterior_sha256'], 'Inherited result drift')
        d, c = pair['direct'], pair['cached']
        complete = d['status'] == c['status'] == 'OK'
        if complete:
            require(all(d[k] == c[k] for k in ('posterior_sha256', 'result_sha256', 'work', 'errors')),
                    'Solver outputs differ')
        examples.append(dict(index=i, axis=old['axis'], ceiling=old['ceiling'], case=old['case'],
                             algorithm=old['algorithm'], seed=old['seed'], particles=old['request']['particles'],
                             original=old['status'], direct=d['status'], cached=c['status'],
                             direct_seconds=d['solver_seconds'] if d['status'] == 'OK' else '',
                             cached_seconds=c['solver_seconds'] if c['status'] == 'OK' else ''))
    for axis in AXES:
        rows = [r for r in examples if r['axis'] == axis]
        both = [r for r in rows if r['direct'] == r['cached'] == 'OK']
        result = dict(planned=len(rows), both=len(both),
                      faster=sum(r['cached_seconds'] < r['direct_seconds'] for r in both))
        for route in ROUTES:
            times = [r[route + '_seconds'] * 1000 for r in rows if r[route] == 'OK']
            result[route] = dict(outcomes=Counter(r[route] for r in rows),
                                 median_ms=median(times) if times else None,
                                 maximum_ms=max(times, default=None))
        axes[axis] = result
    return axes, examples


def polynomials(campaign):
    result = {}
    for study, group in campaign['polynomials'].items():
        rows = group['rows']
        before = Counter(r['original_status'] for r in rows)
        after = Counter(r['report']['status'] for r in rows)
        require(before == group['original'] and after == group['successor'], 'Width outcome drift')
        require(all(r['report']['certificate_valid'] and
                    r['report']['tolerance_met'] == (r['report']['status'] == 'CERTIFIED_TOLERANCE_MET')
                    for r in rows), 'Invalid certificate')
        result[study] = dict(original=before, successor=after,
                             products=sum(r['report']['accounting']['product_terms'] for r in rows))
    return result


def display(t):
    return '—' if t is None else f'{t:.2f}'


def render(data):
    lines = [
        '# Synthetic experiments and historical results', '',
        'Which answers changed when the computation changed? Compare the same 180 requests, '
        'including the two where the historical solver hit its deadline. Each pair uses the same '
        'model, seed, particle count and resource contract. The direct and cached routes alternate '
        'execution order in blocks. Times exclude warmup and reference scoring.', '',
        '## Dynamic solver', '',
        '| Run | Ceiling | Pairs complete | Direct median / max (ms) | Cached median / max (ms) | Cached faster |',
        '| --- | --- | ---: | ---: | ---: | ---: |',
    ]
    for name, run in data['runs'].items():
        for axis, r in run.items():
            cells = [f"{display(r[k]['median_ms'])} / {display(r[k]['maximum_ms'])}" for k in ROUTES]
            lines.append(f"| {name} | {AXES[axis]} | {r['both']}/{r['planned']} | "
                         f"{cells[0]} | {cells[1]} | {r['faster']}/{r['both']} |")
    lines += [
        '', 'Times condition on successful executions of the named route. Faster counts condition '
        'on both routes completing. The [full comparison](trials.csv) includes unsuccessful requests '
        'and leaves their timings blank. No failure receives a numerical score. Every complete pair '
        'agrees on the result, posterior digest, logical work and scored errors.', '',
        'The first campaign completed 178 of 180 requests. The two timeouts at zero-based indices '
        '42 and 45 provide no historical posterior for comparison. In the DEV60 repeat, both direct '
        'requests completed. Caching cannot be credited with recovering them. The higher cached maximum '
        'under the evaluation limit also survives in the table. These shared Linux x86-64 runs give '
        'neither a universal speedup nor a latency or peak-memory guarantee.', '',
        'See the [protocol](../../diagnostics/dev59_benchmark_protocol.json), '
        '[original measurements](../../evidence/DEV59_BENCHMARK.json), '
        '[DEV60 comparison](../../dev60/performance/DEV60_PERFORMANCE.json) and '
        '[DEV62 repetition](DEV62_REPETITION.json). Each comparison records versions, host load, '
        'measurement digests, pilot outcomes and the historical fixed requests. Pilot-selected '
        'particle counts can differ across hosts. The table uses fixed requests only.', '',
        '## Polynomial integrals', '',
        '| Study | Target width | Original met | Successor met | Product terms |',
        '| --- | --- | ---: | ---: | ---: |',
    ]
    for k, label, width in [('numerical', 'Six models, two strategies', '1/20'),
                            ('matched_budget', 'Four models, three ceilings, two strategies', '1/10,000')]:
        p = data['polynomials'][k]
        values = [f"{p[j].get('CERTIFIED_TOLERANCE_MET', 0)}/{sum(p[j].values())}"
                  for j in ('original', 'successor')]
        lines.append(f"| {label} | {width} | {values[0]} | {values[1]} | {p['products']} |")
    lines += [
        '', 'A valid interval may still exceed its target width. The five original numerical '
        'shortfalls remain in the archive. Exact Bernstein products preserve within-cell dependence '
        'and cost more per cell. The [independent arithmetic checker](../../dev60/performance/campaign.py) '
        'uses power-series antiderivatives. The comparison covers the stated compact polynomial family.', '',
        '## Reproduce the tables', '',
        'Use the [reference environment](../../../docs/INSTALL.md) at the repository root.', '',
        '```bash',
        'python -I -B verification/diagnostics/dev59_numerical.py --check',
        'python -I -B verification/dev60/performance/campaign.py --check',
        'python -I -B verification/dev60/performance/campaign.py --check --receipt verification/dev62/results/DEV62_REPETITION.json',
        'python -I -B verification/dev62/tools/results.py --check', '```', '',
        'The first command reruns the numerical campaign. The next two replay the polynomial '
        'certificates and check recorded comparisons. The final command regenerates these tables, '
        '[metrics](metrics.json), [trial rows](trials.csv) and [research status](../../../RESEARCH_STATUS.md) '
        'in memory. Use `--write` to materialize them. To measure a fresh host, follow the '
        '[paired measurement procedure](../../dev60/performance/README.md#reproduction) in a new '
        'directory and keep every outcome. Timings are observations, not reproducibility thresholds.', '',
        '## Test accounting', '',
        'The [aggregate census](DEV61_CENSUS.json) contains grouped counts from the reviewed DEV61 '
        'ledger. Each row gives the selected evidence, raw outcome and overlapping subsets. '
        'The public summary is reproducible from these counts. Replaying all inputs requires additional '
        'restricted resources. The [reducer](../tools/summarize.py) accepts the reviewed ledger locally '
        'and checks all identities against the [frozen population](../../evidence/DEV54_SWEEP_IDENTITIES.csv). '
        'See the [review](../README.md) for what the evidence can support.',
    ]
    return '\n'.join(lines) + '\n'


def status(data, register):
    census = data['census']
    raw, selected = census['raw'], census['evidence']
    scopes = register['engineering_scope']
    return f"""# Research status

**15 December 2026 · DEV62-rc.1** · [Runtime baseline](https://github.com/HMarcusWH/FFBBP/commit/{register['source_revision']}) · [Earlier status](https://github.com/HMarcusWH/FFBBP/blob/{register['source_revision']}/RESEARCH_STATUS.md)

The research edition supports reproducible synthetic inference, finite examples, selected mathematical checks and historical comparisons. Independent reviewers have accepted **{register['independent_acceptances']} of {register['requirements']}** original decisions. A passing example demonstrates specific behavior. The full exit criteria cover more than a successful run.

## What has evidence?

| Kind of evidence in the DEV61 audit | Requirements |
| --- | ---: |
| Scoped behavior demonstrated | {scopes['scoped']} |
| Control or refusal tested | {scopes['control']} |
| Component record examined | {scopes['component record']} |
| Matching JRDB study absent | {scopes['no matching execution']} |
| Publication and release obligations assigned to DEV62 | {scopes['DEV62']} |

The [requirements review](verification/dev62/REQUIREMENTS.md) preserves all {register['subtasks']} subtasks across 68 build requirements and six final gates. All {register['open']} remain open for independent acceptance. The [claim register](verification/dev62/CLAIMS.md) records assumptions and limits for {register['claims']} claim families. The [proof map](docs/specification/proof-map.md) distinguishes formal statements from their correspondence to code.

## How to read 8,028 historical identities

| Strongest recorded context for each identity | IDs |
| --- | ---: |
| DEV61 direct tests or restored inputs | {selected['DEV61 direct or original inputs']:,} |
| Separate DEV61 verification | {selected['DEV61 separate replay']:,} |
| Exact historical source only | {selected['Historical owner only']} |

The raw staged sweep recorded {raw['passed']:,} passes, {raw['failed']} failures, {raw['error']} errors, {raw['skipped']} skips and {raw['unobserved']} unobserved identities. Another {raw['historical_overlay_inputs_required']} belong to separate suites. Two interrupted modules contributed 82 passes through documented serial retries. Replays preserve that history. Of the 422 previously flagged IDs, {census['previously_flagged']['DEV61 direct or original inputs']} have direct or restored evidence and {census['previously_flagged']['DEV61 separate replay']} have separate checks. The 39 source comparisons, 53 controls and 58 changed outcomes overlap these groups.

The [PR 66 public sweep](paper/source-sweep.json) used a different checkout. Its 7,419 passes are a separate observation. See the [preprint companion](paper/README.md#read-the-test-counts) for the full breakdown of both sweeps and the cross-run ledger. No single run passed all 8,028.

[Inspect the original engineering procedure](verification/DEV61_ENGINEERING.md) · [Rebuild the comparisons](verification/dev62/results/README.md) · [Review the scope](docs/SCIENTIFIC_VALIDATION.md)

## What remains open?

The finite calculations require the stated model, factorization and numerical assumptions. General continuous accuracy, calibration, privacy guarantees and external performance require separate evidence. B044 and B045 still need authorized scene and group data. B053–B056 need independently administered studies. Source and clock authority, the project license and third-party redistribution decisions remain open.

Use the [release review](release/README.md) for asset boundaries. This candidate carries no operational authorization or full-release approval. The [history](docs/history/README.md) indexes prior research, including superseded evidence.

Generated by [results.py](verification/dev62/tools/results.py) from the reviewed [aggregates](verification/dev62/results/metrics.json) and [programme summary](verification/dev62/summary.json).
"""


def outputs():
    old = read(OLD)['sections']['dynamic']['trials']
    require([i for i, t in enumerate(old) if t['status'] != 'OK'] == [42, 45], 'Original stops changed')
    data = dict(runs={}, census=tally(read(CENSUS)['groups']),
                inputs={p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                        for p in (OLD, PAIRED, NEW, CENSUS)})
    stream = io.StringIO()
    for key, path in [('DEV60', PAIRED), ('DEV62', NEW)]:
        receipt = read(path)
        data['runs'][key], rows = measure(old, receipt)
        if key == 'DEV60':
            data['polynomials'] = polynomials(receipt)
            writer = csv.DictWriter(stream, fieldnames=['run', *rows[0]], lineterminator='\n')
            writer.writeheader()
        else:
            require(polynomials(receipt) == data['polynomials'], 'Polynomial replay differs')
        writer.writerows(dict(run=key, **row) for row in rows)
    return {OUT / 'trials.csv': stream.getvalue(), OUT / 'README.md': render(data),
            METRICS: json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + '\n',
            ROOT / 'RESEARCH_STATUS.md': status(data, read(HERE / 'summary.json'))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for file, text in outputs().items():
        if args.write:
            file.write_bytes(text.encode())
        else:
            require(file.read_bytes() == text.encode(), f'Stale output {file}')
    print('Reconciled the two 180-pair series, both polynomial studies and all 8,028 identities.')
