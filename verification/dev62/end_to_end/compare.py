"""Reconcile two fresh offline runs and export or check a small public evidence set."""
import argparse
from hashlib import sha256
import json
import math
import re
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RECEIPTS = HERE / 'receipts'
TIMED = {f'{name}/run.json' for name in ('adaptive', 'demo', 'demo_finite', 'gaussian')}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(item):
    return (json.dumps(item, allow_nan=False, sort_keys=True, indent=2) + '\n').encode()


def tree_digest(rev):
    """Cover every tracked path, mode and blob except the receipts being generated."""
    require(re.fullmatch(r'[0-9a-f]{40}', rev), 'Expected a full revision ID')
    raw = subprocess.check_output(
        ['git', 'ls-tree', '-rz', '--full-tree', rev, '--'], cwd=REPO
    )
    prefix = (RECEIPTS.relative_to(REPO).as_posix() + '/').encode()
    records = [row for row in raw.split(b'\0') if row and not row.split(b'\t', 1)[1].startswith(prefix)]
    return sha256(b'\0'.join(records) + b'\0').hexdigest()


def outputs(work):
    folder = work / 'final'
    return {
        p.relative_to(folder).as_posix(): p for p in folder.rglob('*')
        if p.is_file() and p.suffix in ('.json', '.jsonl', '.ckpt')
        and not p.name.startswith('result-') and not p.name.endswith('-oracle-input.json')
    }


def normalized(name, raw):
    if name not in TIMED:
        return raw
    report = json.loads(raw)
    elapsed = report.pop('elapsed_seconds')
    require(type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0, name)
    return encode(report)


def compare_files(a, b):
    left, right = outputs(a), outputs(b)
    require(left.keys() == right.keys(), 'Different sets of output files')
    require(len(left) == 121 and TIMED <= left.keys(), 'Incomplete output set')
    digests, changed = {}, []
    for name in sorted(left):
        first, second = left[name].read_bytes(), right[name].read_bytes()
        value = normalized(name, first)
        require(value == normalized(name, second), f'Output differs at {name}')
        if first != second:
            changed.append(name)
        digests[name] = sha256(value).hexdigest()
    return dict(output_files=len(left), byte_identical=len(left) - len(changed),
                only_elapsed_seconds_differ=changed, sha256=digests)


def receipts(a, b):
    require(not a.samefile(b), 'Two different run folders are required')

    def both(name):
        left = (a / 'records' / name).read_bytes()
        require(left == (b / 'records' / name).read_bytes(), f'Runs disagree on {name}')
        return left

    summary = json.loads(both('summary.json'))
    require(summary['status'] == 'PASS', 'A successful verification report is required')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip()
    require(head == both('revision.txt').decode().strip() == summary['revision'],
            'Use the checkout tested by both runs')
    summary['tree_excluding_receipts_sha256'] = tree_digest(head)
    env = json.loads(both('environment.json'))
    env['packages'] = json.loads(both('packages.json'))
    both('dependencies.json')
    result = {
        'summary.json': encode(summary),
        'environment.json': encode(env),
        'commands.csv': both('commands.csv'),
        'comparison.json': encode(compare_files(a, b)),
    }
    for key in ('service', 'recovery', 'journal', 'independent'):
        name = 'revisions' if key == 'journal' else key
        result[name + '.json'] = encode(json.loads(both(key + '.json')))
    return result


def check(files):
    require({p.name for p in RECEIPTS.iterdir()} == set(files), 'Receipt set changed')
    for name, raw in files.items():
        expected = (RECEIPTS / name).read_bytes()
        if name == 'summary.json':
            current, baseline = json.loads(raw), json.loads(expected)
            # Adding the receipts and merging changes Git HEAD. Verify the measured tree instead.
            old = baseline['revision']
            require(tree_digest(old) == current['tree_excluding_receipts_sha256'],
                    'The recorded revision has different inputs')
            current['revision'] = old
            raw = encode(current)
        require(raw == expected, f'Receipt differs at {name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first', type=Path)
    parser.add_argument('second', type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--out', type=Path, help='new directory for the public records')
    action.add_argument('--check', action='store_true', help='match the committed records')
    args = parser.parse_args()
    evidence = receipts(args.first.resolve(), args.second.resolve())
    if args.check:
        check(evidence)
    else:
        args.out.mkdir(exist_ok=False)
        for key, raw in evidence.items():
            (args.out / key).write_bytes(raw)
    report = json.loads(evidence['comparison.json'])
    print(f"Matched {report['output_files']} outputs, {report['byte_identical']} byte-identical.")
