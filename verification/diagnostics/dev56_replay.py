"""Private replay of missing-input cases on the pinned DEV56 public source.

Run on a disposable research host. Raw results, logs and fixture inputs stay
private. The derived receipt omits all fixture bodies and assertion messages.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
import csv
import io
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_regression as sweep
import dev55_recovery as recovery
from dev55_recovery import require, parse, digest, file_digest, safe_path

ROOT, SOURCE = sweep.ROOT, sweep.SOURCE
EVIDENCE = HERE.parent / 'evidence'
CSV = EVIDENCE / 'DEV54_SWEEP_IDENTITIES.csv'
CSV_SHA = '016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18'
CATALOG = EVIDENCE / 'DEV54_SWEEP_CLASSIFICATION.json'
CATALOG_SHA = '10e58305030ca8d6a136365696f45f6b3976e2dc6867167c1b238d4486c982de'
ORIGINAL = EVIDENCE / 'dev54_distribution/source-files.json'
PUBLIC = EVIDENCE / 'DEV56_SOURCE.json'
SOURCE_SHA = 'cf02ebd5177b86277ca54ad7b6cd33a23d0d3f5b47e87ca74254d92d04da6416'
PRIOR = Path('/mnt/data/D24J_work/research_runtime')
D15 = '1cc7378e3c75c8631af4eba76848685b6e1048cafac63df52620072be43135c7'
D24J = '917c34b659e9861bed82b879f10b62b6403d889a2fb3e183eeb8cb530d9cddee'
LEGACY = 'LEGACY109_ORIGINAL_CONTEXT'
EXTERNAL = {'R02_NATIVE_INPUTS', 'BYTETRACK_ARCHIVE'}
NATIVE = {'TRACKEVAL_ARCHIVE', 'U08_NATIVE_ROOTS'}


def baseline():
    require(file_digest(CSV) == CSV_SHA and file_digest(CATALOG) == CATALOG_SHA, 'ledger changed')
    require(file_digest(ORIGINAL) == recovery.PUBLIC_SHA and file_digest(PUBLIC) == SOURCE_SHA,
            'source manifest changed')
    old, current = parse(ORIGINAL.read_bytes()), parse(PUBLIC.read_bytes())
    require(old.keys() == current.keys() and {k for k in old if old[k] != current[k]} ==
            {'tests/test_n31_governed_worker.py'}, 'unexpected public delta')
    require(sweep.inventory(SOURCE) == parse(PUBLIC.read_bytes()), 'source mismatch')
    with CSV.open(newline='') as stream:
        rows = {r['frozen_identity_sha256']: r for r in csv.DictReader(stream)}
    require(len(rows) == 8028 and set(rows) == {r['frozen_identity_sha256'] for r in sweep.historical()},
            'R8 identity drift')
    return rows


def write_verified(base, rel, data, expected):
    path = base / safe_path(rel)
    require(digest(data) == expected, 'staging hash mismatch')
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('xb') as stream:
        stream.write(data)


def stage(runtime, r6_path):
    recovery.audit(r6_path, ORIGINAL, CATALOG)
    target = runtime / 'source'
    shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache', '*.pyc'))
    public = parse(PUBLIC.read_bytes())
    require(sweep.inventory(target) == public, 'copy differs')
    supplemental = {}
    with zipfile.ZipFile(r6_path) as z:
        prefix, files = recovery.verify_members(z, recovery.MANIFEST_SHA)
        for path, expected in files.items():
            if path.startswith('source/'):
                rel = path[7:]
                if rel in public or Path(rel).suffix.lower() not in {
                        '.json', '.jsonl', '.sqlite', '.md', '.txt', '.log', '.xml', '.exit', '.pid', '.pdf'}:
                    continue
                supplemental[rel] = expected
            elif path.startswith('regression/legacy/'):
                if path.endswith('.py'):
                    data = (ROOT / 'runtime' / path).read_bytes()
                    write_verified(runtime, path, data, expected)
                    continue
            elif not (path.startswith('regression/fixtures/') or path == 'records/programme_r93.json'):
                continue
            write_verified(runtime, path, z.read(prefix + path), expected)
    require(sweep.inventory(target) == public | supplemental, 'staged inventory mismatch')
    # Read-only SQLite opens still create transient WAL metadata. Initialize
    # the disposable copies first, then bind and recheck the *whole* tree,
    # including the empty WAL and its shared-memory index, on every replay.
    for rel in supplemental:
        if rel.endswith('.sqlite') and rel.startswith(('evidence/n32/', 'evidence/n33/')):
            db = target / rel
            connection = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
            try:
                connection.execute('SELECT count(*) FROM sqlite_master').fetchone()
            finally:
                connection.close()
            require(file_digest(db) == supplemental[rel] and Path(str(db) + '-wal').stat().st_size == 0,
                    'unexpected database mutation')
    return supplemental


def prior_files(fixtures):
    """Recover the three D24J additions and inherited survivor from prior releases only."""
    result = {}
    for pin, names in [(D15, ['d15_survivor_bernstein']),
                       (D24J, ['d24j_mixed_births', 'd24j_normalized_bounds', 'd24j_pair_refinement'])]:
        archive, = [p for p in fixtures.glob('*.zip') if file_digest(p) == pin]
        with zipfile.ZipFile(archive) as z:
            if pin == D24J:
                manifest = parse(z.read('D24J_RELEASE_MANIFEST.json'))
                entries = manifest['new_files']
                require(len(entries) == manifest['new_file_count'] == 23, 'D24J census')
                for name, meta in entries.items():
                    data = z.read(safe_path(name))
                    require(len(data) == meta['bytes'] and digest(data) == meta['sha256'], 'D24J content')
            for name in names:
                rel = 'ffbbp/e7_e3g_' + name + '.py'
                key = 'research_runtime/' + rel
                if pin == D24J:
                    require(key in entries, 'unbound addition')
                result[rel] = z.read(key)
    return result


@contextmanager
def prior_source(fixtures, path=PRIOR):
    files = prior_files(fixtures)
    # The original D24K test uses this absolute path. Never overwrite an owner tree.
    made = []
    try:
        for parent in [*reversed(path.parents), path, path / 'ffbbp']:
            if parent.exists():
                require(parent not in (path, path / 'ffbbp') and parent.is_dir()
                        and not parent.is_symlink(), 'prior path already in use')
                continue
            parent.mkdir(mode=0o700)
            made.append(parent)
        with ExitStack() as cleanup:
            for rel, data in files.items():
                write_verified(path, rel, data, digest(data))
                cleanup.callback((path / rel).unlink)
            yield
            require(sweep.inventory(path) == {k: digest(v) for k, v in files.items()}, 'prior source changed')
    finally:
        for directory in reversed(made):
            directory.rmdir()


def native_roots(inputs, dest):
    locks = parse((SOURCE / 'release/U08_NATIVE_SOURCE_LOCKS.json').read_bytes())
    for package, lock in locks.items():
        archive = inputs / safe_path(lock['archive_name'])
        require(file_digest(archive) == lock['archive_sha256'], 'native archive mismatch')
        with zipfile.ZipFile(archive) as z:
            for rel, expected in lock['manifest'].items():
                write_verified(dest / package, rel, z.read(archive.stem + '/' + safe_path(rel)), expected)
        os.environ['U08_' + package.upper() + '_ROOT'] = str(dest / package)
    os.environ['FFBBP_U08_TRACKEVAL_ARCHIVE'] = str(inputs / locks['trackeval']['archive_name'])
    return {k: v['archive_sha256'] for k, v in locks.items()}


def legacy(runtime, out, expected):
    script = runtime / 'regression/legacy/run.py'
    env = {k: v for k, v in os.environ.items() if k in sweep.EXECUTION_ENVIRONMENT}
    result = subprocess.run([sys.executable, '-I', '-B', str(script)], cwd=runtime, env=env,
                            capture_output=True, timeout=1200)
    (out / 'legacy.json').write_bytes(result.stdout)
    (out / 'legacy.log').write_bytes(result.stderr)
    data = parse(result.stdout)
    status = {digest(('r92.tests.' + k).encode()): v['outcome'] for k, v in data['identities'].items()}
    require(data['variant'] == 'CURRENT_CANDIDATE' and data['all_identities_accounted_for'] is True
            and data['run'] == data['expected'] == 109 and set(status) == expected
            and data['r93_differences_before'] == data['r93_differences_after']
            and data['original_source_hashes_checked_before_and_after'] == 2918
            and result.returncode == int(data['status'] == 'FAIL'), 'invalid legacy result')
    return {'status': data['status'], 'owner_differences': len(data['r93_differences_before']),
            'returncode': result.returncode, 'receipt_sha256': digest(result.stdout), 'outcomes': status}


def run(args):
    rows = baseline()
    require(not args.out.resolve().is_relative_to(ROOT), 'private output must be outside repository')
    args.out.mkdir(mode=0o700, parents=True)
    for name in sweep.FIXTURE_ENVIRONMENT:
        os.environ.pop(name, None)
    reasons = EXTERNAL | ({'D24K_PRIOR_SOURCE'} if not args.stage_prior else set())
    if not args.native:
        reasons |= NATIVE
    selected = {key: row for key, row in rows.items() if row['classification'] == 'MISSING_ORIGINAL_INPUTS'
                and row['reason_key'] not in reasons}
    modules = sorted({r['source_module'] for r in selected.values() if r['reason_key'] != LEGACY},
                     key=lambda name: ('d24k_source_bound' not in name, name))
    legacy_ids = {k for k, v in selected.items() if v['reason_key'] == LEGACY}
    with tempfile.TemporaryDirectory(prefix='ffbbp-private-') as temp:
        runtime = Path(temp) / 'runtime'
        source = runtime / 'source'
        supplements = stage(runtime, args.r6)
        fixtures = runtime / 'regression/fixtures'
        index, = fixtures.glob('*3I3*.zip')
        os.environ.update(FFBBP_N24_INPUT_DIR=str(fixtures), N21_INDEXED_ARCHIVE=str(index),
                          N22_INDEXED_ARCHIVE=str(index),
                          FFBBP_P0_N33_DB=str(source / 'evidence/n33/N33_GOVERNED_JOURNAL.sqlite'))
        native = native_roots(args.native, Path(temp) / 'native') if args.native else {}
        before = sweep.inventory(Path(temp))
        source_map = sweep.inventory(source)

        def execute(module):
            expected = {k for k, r in rows.items() if r['source_module'] == module}
            with ExitStack() as context:
                if module == 'tests/test_e7_e3g_d24k_source_bound.py':
                    context.enter_context(prior_source(fixtures))
                result = sweep.run_module(module, source, source_map, args.out, 1200, True)
            (args.out / (Path(module).stem + '.json')).write_bytes(sweep.canonical(result))
            outcomes = {digest(k.encode()): v['outcome'] for k, v in result['outcomes'].items()}
            print(module, result['receipt_valid'], dict(Counter(outcomes.values())), flush=True)
            require(result['receipt_valid'] and outcomes.keys() == expected, 'incomplete replay ' + module)
            return {'outcomes': outcomes, 'returncode': result['returncode'], 'files': result['files']}

        with ThreadPoolExecutor(max_workers=3) as pool:
            tasks = {m: pool.submit(execute, m) for m in modules}
            inherited = pool.submit(legacy, runtime, args.out, legacy_ids)
            results = {m: task.result() for m, task in tasks.items()}
        require(sweep.inventory(Path(temp)) == before, 'original staged files changed')
        report = {'schema': 'FFBBP_DEV56_REPLAY_1', 'source_sha256': SOURCE_SHA,
                  'supplement_count': len(supplements), 'supplement_sha256': digest(sweep.canonical(supplements)),
                  'staged_sha256': digest(sweep.canonical(source_map)), 'staged_files': len(source_map),
                  'r6_sha256': recovery.R6_SHA, 'native_archive_sha256': native,
                  'prior_sha256': [D15, D24J] if args.stage_prior else [],
                  'runner_sha256': file_digest(__file__), 'sweep_sha256': sweep.RUNNER_SHA256,
                  'environment': sweep.environment(), 'modules': results, 'legacy': inherited.result(),
                  'independent_acceptance': False, 'release_authorized': False}
    (args.out / 'receipt.json').write_bytes(sweep.canonical(report))
    return int(report['legacy']['status'] != 'PASS' or any(
        outcome != 'passed' for m in results.values() for outcome in m['outcomes'].values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('r6', type=Path)
    parser.add_argument('--native', type=Path, help='directory containing the two original U08 archives')
    parser.add_argument('--stage-prior', action='store_true', help='temporarily stage the fixed D24J path')
    parser.add_argument('--out', type=Path, required=True)
    options = parser.parse_args()
    options.out = options.out.resolve()
    if options.native:
        options.native = options.native.resolve()
    sys.exit(run(options))
