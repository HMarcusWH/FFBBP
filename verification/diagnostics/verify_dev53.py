"""Exercise repair regressions and the original 695-case post-merge selection."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / 'runtime/source'
# SHA-256 of sorted SHA-256(classname::name) lines, without final newline.
# The list was collected and matched to R8 on cfbc8f1, before any repairs.
SELECTION = '38c668965310a295f358b025c25ddcbd429a3c62ba472c72cb8b4b2efd035257'


def regressions():
    sys.path.insert(0, str(HERE))
    suite = unittest.TestSuite()
    for name, minimum in [('test_owner_repairs', 9), ('test_probability_edges', 7),
                          ('test_cli_outputs', 12)]:
        tests = unittest.defaultTestLoader.loadTestsFromName(name)
        if tests.countTestCases() < minimum:
            raise ValueError('incomplete regression selection ' + name)
        suite.addTests(tests)
    total = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if (result.testsRun != total or not result.wasSuccessful() or result.skipped
            or result.expectedFailures):
        raise ValueError('incomplete repair regression pass')


def check_results(xml):
    root = ET.parse(xml).getroot()
    ids = set()
    for case in root.iter('testcase'):
        if any(case.find(key) is not None for key in ('skipped', 'error', 'failure')):
            raise ValueError('unpassed extended case')
        key = case.attrib['classname'] + '::' + case.attrib['name']
        hashed = hashlib.sha256(key.encode()).hexdigest()
        if hashed in ids:
            raise ValueError('duplicate extended case')
        ids.add(hashed)
    actual = hashlib.sha256('\n'.join(sorted(ids)).encode()).hexdigest()
    if len(ids) != 695 or actual != SELECTION:
        raise ValueError('extended identities differ from the post-merge selection')
    print(f'All {len(ids)} original extended cases passed. Identity SHA-256 {actual}')


def extended():
    paths = (HERE / 'extended_cases.txt').read_text().splitlines()
    if len(paths) != 26 or len(set(paths)) != 26:
        raise ValueError('incomplete or repeated file selection')
    with tempfile.TemporaryDirectory() as work:
        xml = Path(work) / 'results.xml'
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1',
                   PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
        subprocess.run([sys.executable, '-B', '-m', 'pytest', '-p', 'no:cacheprovider',
                        '-W', 'error', '-q', '--tb=short', '--junitxml', str(xml), *paths],
                       cwd=SOURCE, env=env, check=True)
        check_results(xml)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extended', action='store_true', help='also replay the pinned pytest selection')
    args = parser.parse_args()
    regressions()
    if args.extended:
        extended()
