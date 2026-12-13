#!/usr/bin/env python3
"""Replay the 109 frozen R90–R92 tests on the candidate and print JSON to stdout."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SOURCE = BASE / 'source'
R93_MAP = BASE / 'records' / 'programme_r93.json'
R93_SHA = '003bfec5ce666f38cdf83fd4d9ef79ab015198248f677cbdf4112a628ed6a091'
KERNEL = 'test_r92_process.Process::test_09_actual_kernel_cgroup_refuses_non_delegated_host'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_files(base, manifest):
    bad = [name for name, value in manifest.items()
           if not (base / name).is_file() or sha(base / name) != value]
    if bad:
        raise RuntimeError(f'Digest mismatch in {bad}')


def original_differences(manifest, source):
    changes = {}
    for rel, expected in manifest.items():
        path = source / rel
        actual = sha(path) if path.is_file() else None
        if actual != expected:
            changes[rel] = {'expected_sha256': expected, 'candidate_sha256': actual}
    return changes


def name(test):
    return '::'.join(test.id().rsplit('.', 1))


def flatten(suite):
    for case in suite:
        if isinstance(case, unittest.TestSuite):
            yield from flatten(case)
        else:
            yield name(case)


class Ledger(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(name(test))


def main():
    sys.dont_write_bytecode = True
    if sha(R93_MAP) != R93_SHA:
        raise RuntimeError('Expected the original R93 source map.')
    original = json.loads(R93_MAP.read_bytes())
    inputs = {path: h for h, path in (line.split('  ', 1) for line in
              (HERE / 'inputs.sha256').read_text().splitlines())}
    check_files(HERE, inputs)
    if sys.argv[1:] not in ([], ['--parent']):
        raise SystemExit('usage: run.py [--parent]')
    baseline = bool(sys.argv[1:])
    expected = (HERE / 'identities109.txt').read_text().splitlines()
    if len(set(expected)) != 109 or len(expected) != 109:
        raise RuntimeError('Invalid inherited test census.')

    # Isolate test fixtures, including temporary staging of the parent variant.
    with tempfile.TemporaryDirectory(prefix='ffbbp-legacy-') as tmp:
        root = Path(tmp).resolve()
        for rel in inputs:
            if rel.startswith('fixtures/'):
                target = root / rel.removeprefix('fixtures/')
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(HERE / rel, target)
        source = root / 'r93' / 'source'
        if baseline:
            # Only the 2,918 historical members belong to the parent candidate.
            source.mkdir()
            for rel,digest in original.items():
                supplied=BASE/'parent'/rel
                if not supplied.is_file():
                    supplied=SOURCE/rel
                if sha(supplied)!=digest:
                    raise RuntimeError('wrong historical bytes '+rel)
                (source/rel).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(supplied,source/rel)
        else:
            source.symlink_to(SOURCE, target_is_directory=True)
        before = original_differences(original, source)
        os.environ.update(FFBBP_R92_PARENT_WORK_ROOT=str(root), PYTHONDONTWRITEBYTECODE='1',
                          PYTHONPATH=str(source), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          NO_PROXY='localhost,127.0.0.1', no_proxy='localhost,127.0.0.1')
        sys.path.insert(0, str(source))
        suite = unittest.defaultTestLoader.discover(str(root / 'r93' / 'tests'))
        actual = list(flatten(suite))
        if sorted(actual) != sorted(expected):
            raise RuntimeError(f'Unexpected collection {set(actual)^set(expected)}')
        result = Ledger()
        suite.run(result)
        # Reject accidental use of another preinstalled FFBBP distribution.
        for key, module in tuple(sys.modules.items()):
            if key == 'ffbbp' or key.startswith('ffbbp.'):
                if not Path(module.__file__).resolve().is_relative_to(source.resolve()):
                    raise RuntimeError(f'Wrong module path for {key}')
        after = original_differences(original, source)
    check_files(HERE, inputs)
    status = {key: {'outcome': 'passed'} for key in result.passed}
    for kind, items in [('skipped', result.skipped), ('failed', result.failures),
                        ('error', result.errors)]:
        for case, detail in items:
            status[name(case)] = {'outcome': kind, 'reason': detail}
    complete = result.testsRun == len(expected) and set(status) == set(expected)
    expected_skips = all(name(t) == KERNEL and reason.startswith('no cgroup2 mount present')
                         for t, reason in result.skipped)
    ok = result.wasSuccessful() and complete and expected_skips and not before and not after
    summary = {'suite': 'R90_R91_R92_INHERITED_UNMODIFIED', 'runner': 'unittest',
               'python': sys.version.split()[0], 'source_map_sha256': R93_SHA,
               'original_source_hashes_checked_before_and_after': len(original),
               'r93_differences_before': before, 'r93_differences_after': after,
               'input_manifest_sha256': sha(HERE / 'inputs.sha256'),
               'expected_identities_sha256': sha(HERE / 'identities109.txt'),
               'expected': len(expected), 'run': result.testsRun, 'passed': len(result.passed),
               'failed': len(result.failures), 'errors': len(result.errors),
               'skipped': len(result.skipped), 'all_identities_accounted_for': complete,
               'host_qualified': False, 'programme_release': 'DENY_FULL_RELEASE',
               'status': ('PASS_WITH_HOST_SKIP' if result.skipped else 'PASS') if ok else 'FAIL',
               'identities': status}
    summary['variant'] = 'R93_EXACT_2918' if baseline else 'CURRENT_CANDIDATE'
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
