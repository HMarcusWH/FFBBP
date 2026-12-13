"""Reconcile the immutable programme and public paths without changing acceptance."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = 'cfbc8f1d97afbcebbee5d27aaf399d2922f793f0'
PROGRAMME = '0d6169dc92f51481373779907d8b2a2f13e56f2229312c3be8f3e05d3f6f8620'
# The DEV53 and DEV54 tables remain dated records. New source bytes get a new table.
TABLE = ROOT / 'verification/register/PROGRAMME_PUBLIC_PATHS_DEV56.csv'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def crosswalk(path, plan):
    # The private CSV includes storage links. Only check it locally, never copy
    # the file, echo the links, or use a row to grant acceptance.
    data = path.read_bytes()
    if sha(data) != plan['references_sha256']['records/programme_20261109.csv']:
        raise ValueError('November crosswalk SHA-256 mismatch')
    rows = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
    indexed = {row['id']: row for row in rows}
    if len(rows) != len(indexed) or len(rows) != 74:
        raise ValueError('crosswalk identity count')
    for task in plan['tasks']:
        row = indexed[task['id']]
        if row['full_task_accepted_by_this_audit'] != 'False':
            raise ValueError('unexpected acceptance')
        for column, key in [('title','title'), ('status','historical_status'),
                            ('original_exit','original_exit'), ('owner_role','owner'),
                            ('work_packages','work_packages')]:
            if row[column] != task[key]:
                raise ValueError((task['id'], column))
        for column, key in [('original_dependencies','original_dependencies'),
                            ('additional_dependencies','additional_dependencies'),
                            ('gate','gates'), ('math','math')]:
            if sorted(filter(None, row[column].split('; '))) != sorted(task[key]):
                raise ValueError((task['id'], column))
    return dict(identities=len(indexed), sha256=sha(data), accepted=0)


def disposition(name, state, old, expected):
    if state == 'match':
        return 'current path'
    if old == expected:
        return 'original bytes at ' + BASE
    if state == 'changed':
        return 'public variant, historical digest unavailable here'
    if name == 'records/programme_20261109.csv':
        return 'restricted links, verify locally with --crosswalk'
    if name.startswith('docs/supplement'):
        return 'publication outside public scope'
    if name.startswith(('regression/', 'records/')):
        return 'historical evidence unavailable, see R8 for limited comparison'
    return 'unresolved public reference'


def reconcile(plan, *, dev54=False):
    base = subprocess.check_output(['git', '--no-replace-objects', 'show',
                                    BASE + ':runtime/PUBLIC_MANIFEST.json'], cwd=ROOT)
    if sha(base) != '596bd7cb9868b9746829338b3581e3fb203ec56c35e8ac33b2f105df34887326':
        raise ValueError('prior manifest mismatch')
    previous = json.loads(base)['files']
    if dev54:
        # Historical assessment only. The default invocation still hashes
        # every live path and compares the separate DEV56 reference table.
        raw = subprocess.check_output(['git', '--no-replace-objects', 'show',
                                       '010bb7e5e43f23f637b4f5745ad1ce1e9166e1e4:runtime/PUBLIC_MANIFEST.json'],
                                      cwd=ROOT)
        if sha(raw) != '9f10e766dc2d072565305217d5c1eff401d2e93c462e77791f3407f3f2d0bdf9':
            raise ValueError('DEV54 manifest mismatch')
        snapshot = json.loads(raw)['files']
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['runtime_path','tasks','historical_sha256','cfbc8f1_sha256',
                     'public_sha256','status','disposition'])
    states, exact = {}, set()
    for name, expected in sorted(plan['references_sha256'].items()):
        target = ROOT / 'runtime' / name
        current = snapshot.get(name, '') if dev54 else (sha(target.read_bytes()) if target.is_file() else '')
        old = previous.get(name, '')
        state = 'absent' if not current else 'match' if current == expected else 'changed'
        states[name] = state
        if expected in (old, current):
            exact.add(name)
        ids = [t['id'] for t in plan['tasks'] if name in t['evidence_paths']]
        writer.writerow([name, ' '.join(ids), expected, old, current, state,
                         disposition(name, state, old, expected)])
    tasks = [set(t['evidence_paths']) for t in plan['tasks']]
    if any(not paths or not paths <= states.keys() for paths in tasks):
        raise ValueError('invalid cited paths')
    return buf.getvalue().encode(), dict(
        paths=Counter(states.values()), cited_paths=len(set.union(*tasks)),
        tasks_matching_now=sum(all(states[p] == 'match' for p in s) for s in tasks),
        tasks_matching_across_both_trees=sum(s <= exact for s in tasks),
        tasks_no_public_files=[t['id'] for t, s in zip(plan['tasks'], tasks)
                               if all(states[p] == 'absent' for p in s)],
        independent_acceptances=plan['independent_acceptances'], release_authorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--crosswalk', type=Path, help='optional local November CSV')
    parser.add_argument('--write', action='store_true', help='regenerate the public reference table')
    args = parser.parse_args()
    data = (ROOT / 'runtime/records/programme.json').read_bytes()
    if sha(data) != PROGRAMME:
        raise ValueError('historical programme changed')
    plan = json.loads(data)
    output, report = reconcile(plan)
    if args.crosswalk:
        report['local_crosswalk'] = crosswalk(args.crosswalk, plan)
    if args.write:
        TABLE.write_bytes(output)
    elif TABLE.read_bytes() != output:
        raise ValueError('public reference table out of date')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
