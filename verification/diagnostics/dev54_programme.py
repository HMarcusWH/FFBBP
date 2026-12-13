"""Reconcile current engineering with the immutable programme; grant no acceptance."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import programme_paths

BASELINE = '00dd28cdaa278ef1e995b5d5fbd971af6a27081a'
RECORD = ROOT / 'verification/register/DEV54_PROGRAMME_ASSESSMENT.json'
DOCUMENT = ROOT / 'verification/DEV54_PROGRAMME.md'
CHANGES = (
    ('worker_integration', ('B003', 'B008', 'B048', 'B049', 'B050', 'B067', 'F003'),
     'Workers retain the coordinator numerical profile; the cgroup launcher is packaged and refusal closes its input pipe. Local protocol tests do not qualify a delegated host.',
     ('runtime/source/ffbbp/u04_service.py', 'runtime/source/ffbbp/p1_c4b_supervisor.py',
      'runtime/source/scripts/p1_c4b_cgroup_entry.sh', 'verification/diagnostics/test_dev54_worker_profile.py',
      'verification/DEV54_RUNTIME.md')),
    ('epoch_publication', ('B001', 'B064', 'B067', 'F003'),
     'Epoch inputs and posterior are staged together, with exclusive publication and bound run metadata.',
     ('runtime/source/ffbbp/cli.py', 'verification/diagnostics/test_dev54_epoch_outputs.py')),
    ('finite_error_transport', ('B015', 'B028', 'B063'),
     'Exact finite probability bounds and error transport check their supplied finite inputs and retain explicit hypotheses.',
     ('runtime/source/ffbbp/dev54_finite_bounds.py', 'runtime/tests/test_dev54_finite_bounds.py',
      'verification/DEV54_MATHEMATICS.md', 'verification/evidence/DEV54_MATH.json')),
    ('native_backends', ('B003', 'B025', 'B026', 'B027', 'B051'),
     'Native output validation, binary64 GP parameters, small noise and graph random-state ownership are repaired; proposal normalisation is linear.',
     ('runtime/source/ffbbp/u06_exact_gp_contract.py', 'runtime/source/ffbbp/u06b_native_adapters.py',
      'runtime/source/ffbbp/u06b_u05_bridge.py', 'runtime/source/tests/test_dev54_native_backends.py',
      'runtime/requirements-native-dev54.txt', 'verification/DEV54_BACKENDS.md')),
    ('distribution', ('B001', 'B003', 'B061', 'B067', 'F001'),
     'Source and wheel metadata are reproducible; distribution verification binds payload files and records dependency provenance without assigning rights.',
     ('runtime/source/wheel_build.py', 'runtime/source/pyproject.toml',
      'verification/diagnostics/dev54_distribution.py', 'verification/DEV54_DISTRIBUTION.md')),
    ('regression_accounting', ('B052', 'B058', 'F003'),
     'One frozen source snapshot is reconciled with all 8,028 historical identities. Incomplete and unavailable cases cannot count as qualified passes.',
     ('verification/diagnostics/dev54_regression.py', 'verification/diagnostics/test_dev54_regression.py',
      'verification/evidence/DEV54_SWEEP_CLASSIFICATION.json', 'verification/evidence/DEV54_SWEEP_IDENTITIES.csv')),
    ('current_documentation', ('B001', 'B062', 'B063', 'B064', 'B065', 'B068', 'F001', 'F005'),
     'Current architecture and all 74 requirements are separated from dated results and independent acceptance.',
     ('docs/CURRENT_ARCHITECTURE.md', 'verification/DEV54_PLAN.md', 'verification/DEV54_VERIFICATION.md')),
)
RESIDUALS = {
    'B001': 'Current code, dependency and evidence inventories do not settle component rights or independently reconstruct the entire historical R93 payload.',
    'B003': 'The DEV54 optional CPU environment is a separate synthetic test profile. Independently qualify every declared worker, ABI and accelerator before claiming the wider native portfolio.',
    'B015': 'Finite supplied-weight truncation and transport bounds are available. General branch/global loss estimates require justified upstream bounds and supported compute budgets.',
    'B025': 'Synthetic native GP conditional calculations are checked in the recorded DEV54 CPU environment. The temporal objective, calibrated production range and external data still need qualification.',
    'B026': 'Synthetic native graph proposals, random-state ownership and normalisation are checked. General reset/support behaviour, memory use and workload-matched scientific gains require separate evidence.',
    'B028': 'Exact finite error transport is added beside the eleven U07 enclosures and conditional B16 calculation. General upstream TV, continuous discretisation, formal implementation proof and external review remain open; B15 remains failed.',
    'B061': 'A dependency/source inventory and reproducible packages identify the observed payload. Project licensing, third-party redistribution rights and independently attested binary provenance remain open.',
    'B062': 'The current architecture and research limits are explicit. A final manuscript must map each scientific claim to the independently qualified study that actually supports it.',
    'B063': 'Current H/G/C/O roles and finite error-transport derivations are documented. This does not constitute a formal proof of every runtime algorithm or the complete final mathematical manuscript.',
    'B064': 'Current tables are generated from their named records with historical failures retained. Complete publication tables still require the final independently sealed study evidence.',
    'B065': 'Active status pages are reconciled. The planned 31-section final manuscript and its complete bibliography remain a separate editorial and scientific acceptance task.',
    'B066': 'The historical manuscript is preserved. Its final successor still needs an approved complete source, canonical LuaLaTeX/Biber build and page-level review; a current engineering addendum does not close this requirement.',
    'B067': 'DEV54 distribution checks cover the declared research payload and observed dependency environment. Independently qualify the full worker portfolio and final release installation.',
    'F003': 'The older programme failure totals are historical. R8 records 8,008 R6 passes, two source-identity mismatches and eighteen cases pending at capture; PR #57 later verified all eighteen. DEV54 current-source and guest receipts have their own source pins. Missing historical inputs and independent final-candidate reproduction remain explicit obligations.',
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode()


def assessment():
    programme = ROOT / 'runtime/records/programme.json'
    data = programme.read_bytes()
    if sha(data) != programme_paths.PROGRAMME:
        raise ValueError('historical programme changed')
    plan = json.loads(data)
    required = {f'B{i:03}' for i in range(1, 69)} | {f'F{i:03}' for i in range(1, 7)}
    if ({t['id'] for t in plan['tasks']} != required or len(plan['tasks']) != 74
            or plan['independent_acceptances'] != 0
            or any(t['status'] != 'OPEN_UNQUALIFIED' or t['independent_acceptance'] is not False
                   for t in plan['tasks'])):
        raise ValueError('historical qualification boundary changed')
    table, availability = programme_paths.reconcile(plan, dev54=True)
    if table != (ROOT / 'verification/register/PROGRAMME_PUBLIC_PATHS_DEV54.csv').read_bytes():
        raise ValueError('historical DEV54 paths changed')
    live, _ = programme_paths.reconcile(plan)
    if live != programme_paths.TABLE.read_bytes():
        raise ValueError('current programme paths changed')
    rows = {r['runtime_path']: r for r in csv.DictReader(io.StringIO(table.decode()))}
    changes = []
    for key, ids, description, paths in CHANGES:
        if not set(ids) <= required:
            raise ValueError('unknown requirement in engineering mapping')
        hashes = {}
        for name in paths:
            path = ROOT / name
            if not path.is_file() or path.is_symlink():
                raise ValueError('missing or linked engineering input: ' + name)
            hashes[name] = sha(path.read_bytes())
        changes.append(dict(id=key, requirements=list(ids), description=description,
                            evidence_sha256=hashes, grants_acceptance=False))
    tasks = []
    for task in plan['tasks']:
        related = [c['id'] for c in changes if task['id'] in c['requirements']]
        paths = {p: rows[p]['status'] for p in task['evidence_paths']}
        tasks.append(dict(id=task['id'], title=task['title'], original_exit=task['original_exit'],
                          historical_scope_and_gap=task['current_scope_and_gap'],
                          current_changes=related,
                          remaining=RESIDUALS.get(task['id'], task['current_scope_and_gap']),
                          historical_reference_availability=paths,
                          status='OPEN_UNQUALIFIED', independent_acceptance=False))
    return dict(schema='FFBBP_DEV54_PROGRAMME_ASSESSMENT_V1', date='2026-12-13',
                baseline=BASELINE, historical_programme_sha256=sha(data),
                historical_programme_as_of=plan['as_of'],
                current_reference_table_sha256=sha(table),
                meaning='Current engineering mapping and source availability. Linked tests and records retain their own execution profiles. No independent acceptance is granted.',
                historical_reference_summary=availability, changes=changes, tasks=tasks,
                summary=dict(requirements=len(tasks), requirements_with_engineering_changes=sum(bool(t['current_changes']) for t in tasks),
                             open_qualification_requirements=len(tasks), independent_acceptances=0),
                release_authorized=False)


def markdown(report):
    summary = report['summary']
    lines = ['# Current programme assessment · Development build 54', '',
             'The original programme and its 258 reference digests remain historical inputs. This assessment adds the current engineering changes and remaining exit criteria for every requirement. It grants no acceptance.', '',
             f"**{summary['requirements']} requirements accounted for; {summary['requirements_with_engineering_changes']} have mapped engineering changes; 74 qualification decisions remain open; zero independent acceptances.**", '',
             'The machine-readable [assessment](register/DEV54_PROGRAMME_ASSESSMENT.json) binds its inputs. The [DEV54 reference table](register/PROGRAMME_PUBLIC_PATHS_DEV54.csv) records current file availability; the [DEV53 table](register/PROGRAMME_PUBLIC_PATHS.csv) is preserved. A matching file digest establishes availability, not scientific adequacy.', '',
             '## Engineering changes', '', '| Change | Requirements | Scope |', '| --- | --- | --- |']
    for change in report['changes']:
        lines.append('| ' + change['id'].replace('_', ' ') + ' | ' + ', '.join(change['requirements']) + ' | ' + change['description'] + ' |')
    lines += ['', '## All remaining qualification criteria', '',
              'For requirements without a DEV54-specific update, the remaining criterion is carried from the dated programme. It is not a new finding that the entire implementation is absent.', '',
              '| Requirement | Title | Remaining work |', '| --- | --- | --- |']
    for task in report['tasks']:
        fields = [task['id'], task['title'], task['remaining']]
        lines.append('| ' + ' | '.join(x.replace('|', '\\|').replace('\n', ' ') for x in fields) + ' |')
    lines += ['', '## Reproduce the assessment', '',
              'From a full clone, run `python3 -I -B verification/diagnostics/dev54_programme.py`. It checks the immutable programme and all evidence hashes, regenerates the current path mapping in memory, and requires exact agreement with both committed outputs. `--write` deliberately regenerates those two outputs after a reviewed source change.', '',
              'The pre-R8 failure totals in F003 and the eighteen pending rows in R8 remain untouched. Read the current regression and strict-guest receipts for the candidate being reviewed. Publishing this assessment is not permission to merge, deploy or release.', '']
    return '\n'.join(lines).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    report = assessment()
    outputs = {RECORD: canonical(report), DOCUMENT: markdown(report)}
    for path, data in outputs.items():
        if args.write:
            path.write_bytes(data)
        elif path.read_bytes() != data:
            raise ValueError('current assessment is out of date: ' + str(path.relative_to(ROOT)))
    print(json.dumps(report['summary'], sort_keys=True))


if __name__ == '__main__':
    main()
