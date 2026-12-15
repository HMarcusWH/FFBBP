"""Run all frozen P2 selectors plus the new R4 numerical checks on DEV61."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edition

# SHA-256 over the sorted DEV60 node IDs separated by single LF bytes.
ORIGINAL_TESTS = '9559449daa6a06197f43a494f6a6bf46c2c817ff47bc2dd85adaddbf50813c77'


class Audit:
    def __init__(self):
        self.passed = []
        self.nonpasses = []

    def pytest_runtest_logreport(self, report):
        if not report.passed or hasattr(report, 'wasxfail'):
            self.nonpasses.append(report.nodeid)
        elif report.when == 'call':
            self.passed.append(report.nodeid)


def run(root):
    files = edition.materialize(root)
    os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
    os.environ.pop('PYTEST_ADDOPTS', None)
    sys.path.insert(0, str(root))
    import pytest
    audit = Audit()
    cwd = Path.cwd()
    try:
        os.chdir(root)
        status = pytest.main(['-q', '-p', 'no:cacheprovider', '--rootdir=.', 'tests'], plugins=[audit])
    finally:
        os.chdir(cwd)
    extra = sorted(x for x in audit.passed if x.startswith(edition.CONTROLS + '::'))
    original = sorted(set(audit.passed) - set(extra))
    if (status or audit.nonpasses or len(set(audit.passed)) != len(audit.passed)
            or len(original) != 401 or len(extra) != 29
            or sha256('\n'.join(original).encode()).hexdigest() != ORIGINAL_TESTS):
        raise SystemExit('DEV61 P2 suite incomplete')
    for module in ('ffbbp_r4.reference_a', 'ffbbp_r4.reference_b', 'ffbbp_r4.evidence',
                   'ffbbp.p2_r4_finite_h_gateway'):
        path = root / (module.replace('.', '/') + '.py')
        if Path(sys.modules[module].__file__).resolve() != path:
            raise SystemExit('wrong P2 import origin')
    if {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts} != files:
        raise SystemExit('staged P2 source changed')
    print(json.dumps(dict(schema='FFBBP_DEV61_P2_REPLAY_V1', files=files,
                          parent_inventory_sha256=edition.INVENTORY, original_passes=len(original),
                          original_selectors_sha256=ORIGINAL_TESTS, new_controls=extra,
                          historical_census_credit=0, independent_acceptance=False,
                          release_authorized=False), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='keep the verified edition in a new directory')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        run(args.out.absolute() if args.out else Path(tmp) / 'p2')
