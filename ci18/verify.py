"""Reconstruct strict numerical receipts from the guest streams. Standard library only."""
import argparse
import base64
import collections
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
PLAN = 'f1e9f21ea922dd0ae300b92fdf668785703b8f79da63f5ce6642e921b1a37fde'
KERNEL = 'ed8f0dbdbefe3994093937f5ee934818ae902b88cb0b6bc423811c10d55b87b0'
GROUPS = {'a': range(12), 'b': range(12, 15), 'c': range(15, 18)}
TEST_FILES = {
    'tests/test_e7_e3g_d18_initial_pair_extinct.py':
        '646c35eaa37d44e7e380b6d730340721e42c97e7465ea6fcc6219a72f193a457',
    'tests/test_e7_s8_e_frozen_study.py':
        '188e47d3ed6516bf5d44d5b62051e7fd4d1a3b6c0eb45985613c7d5f1d73e182',
    'tests/test_p1p2_r83_scalar_interval.py':
        '07765cd4ba35bcf4412e37544e24dcfe17489c9e0df22d343319ab1e58a7a077',
}
BLAS = {
    '/usr/lib/python3/dist-packages/numpy.libs/libscipy_openblas64_-fdde5778.so': 'SkylakeX',
    '/usr/lib/python3/dist-packages/scipy.libs/libscipy_openblas-6cdc3b4a.so': 'SkylakeX',
}
RAW_RECORDS = ('boot.exit', 'serial.log', 'console.log', 'shutdown.log', 'bochsrc', 'build.json')


class VerificationError(ValueError):
    """A failed check whose diagnostic contains no untrusted receipt content."""


def require(ok, reason):
    if not ok:
        raise VerificationError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate field')
        result[key] = value
    return result


def check_plan():
    data = (HERE / 'plan.json').read_bytes()
    require(sha(data) == PLAN, 'plan digest')
    keys = json.loads(data)['lanes']['strict']
    require(len(keys) == len(set(keys)) == 18, 'strict test count')
    require([i for part in GROUPS.values() for i in part] == list(range(18)), 'partition')
    require({k.split('::')[0].replace('.', '/') + '.py' for k in keys} == set(TEST_FILES),
            'selector files')
    return keys


def sources(root):
    files = {}
    for item in sorted(root.rglob('*')):
        require(not item.is_symlink(), 'linked input')
        if item.is_dir():
            continue
        require(item.is_file(), 'non-regular input')
        rel = item.relative_to(root)
        require('__pycache__' not in rel.parts and item.suffix not in ('.pyc', '.pyo'),
                'supply a clean source extraction')
        with item.open("rb") as stream:
            files[rel.as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    for name, value in TEST_FILES.items():
        require(files.get(name) == value, 'original test file changed or missing')
    return files


def selection(group):
    keys = check_plan()
    chosen = [keys[i] for i in GROUPS[group]]
    selectors = b''.join((module.replace('.', '/') + '.py::' + name + '\n').encode()
                         for module, name in (key.split('::') for key in chosen))
    return chosen, selectors


def identity(group, source_digest):
    chosen, selectors = selection(group)
    return dict(group=group, plan_sha256=PLAN, indices=list(GROUPS[group]),
                selectors_sha256=sha(selectors), identities=chosen,
                source_sha256=source_digest, test_files=TEST_FILES, kernel_sha256=KERNEL,
                wrapper_sha256=sha((HERE / 'launch.py').read_bytes()),
                init_sha256=sha((HERE / 'init').read_bytes()),
                wheels_sha256=sha((HERE / 'requirements.txt').read_bytes()),
                packages_sha256=sha((HERE / 'debian.sha256').read_bytes()))


def driver(folder, serial):
    require((folder / 'boot.exit').read_text().strip() == '1', 'unexpected Bochs exit')
    require(re.fullmatch(r'\[\s*\d+\.\d+\] reboot: Power down', serial.rstrip().splitlines()[-1]),
            'guest power down')
    console = (folder / 'console.log').read_bytes().decode(errors='replace').splitlines()
    require(console[-4:] == ['=' * 72, 'Bochs is exiting with the following message:',
                            '[ACPI  ] ACPI control: soft power off', '=' * 72], 'Bochs console')
    log = (folder / 'shutdown.log').read_text().splitlines()
    events = [line for line in log if '>>PANIC<<' in line]
    require(len(events) == 1 and re.fullmatch(
        r'\d+p\[ACPI  \] >>PANIC<< ACPI control: soft power off', events[0]), 'ACPI event')
    stamp = events[0].split('p[')[0]
    require(log[-1] == stamp + 'i[SIM   ] quit_sim called with exit code 1', 'shutdown timestamp')


def profile(raw):
    cpu = json.loads(raw, object_pairs_hook=unique)
    require(type(cpu) is dict, 'guest profile')
    simd = cpu.get('simd')
    require(type(simd) is list and all(type(x) is str for x in simd) and
            'AVX512_SKX' in simd and cpu.get('machine') == 'x86_64', 'instruction set')
    require(cpu.get('blas') == BLAS, 'OpenBLAS dispatch')
    for key, expected in [('python', '3.13.5'), ('numpy', '2.3.5'),
                          ('scipy', '1.17.0'), ('pytest', '9.0.2')]:
        value = cpu.get(key)
        if key == 'python' and isinstance(value, str) and value.strip():
            value = value.split()[0]
        require(value == expected, f'guest requires {key} {expected}')
    return cpu


def junit(raw, expected, status):
    parsed = ET.fromstring(raw)
    require(parsed.tag == 'testsuites' and len(parsed) == 1 and parsed[0].tag == 'testsuite',
            'single JUnit suite')
    suite = parsed[0]
    rows = {}
    for case in suite:
        require(case.tag == 'testcase', 'unexpected JUnit entry')
        key = case.attrib['classname'] + '::' + case.attrib['name']
        require(key not in rows, 'duplicate test identity')
        marks = [c.tag for c in case if c.tag not in ('properties', 'system-out', 'system-err')]
        require(len(marks) <= 1, 'ambiguous verdict')
        rows[key] = ({'failure': 'failed', 'error': 'error', 'skipped': 'skipped'}[marks[0]]
                     if marks else 'passed')
    require(list(rows) == expected, 'test identities or order changed')
    counts = collections.Counter(rows.values())
    for k, n in [('tests', len(expected)), ('failures', counts['failed']),
                 ('errors', counts['error']), ('skipped', counts['skipped'])]:
        require(int(suite.attrib[k]) == n, 'JUnit total ' + k)
    require(status == int(counts['failed'] + counts['error'] > 0), 'pytest exit')
    return rows, dict(counts)


def decode(group, folder):
    build = json.loads((folder / 'build.json').read_bytes(), object_pairs_hook=unique)
    source = build['identity']['source_sha256']
    require(re.fullmatch('[0-9a-f]{64}', source), 'source hash')
    meta = identity(group, source)
    require(canonical(build['identity']) == canonical(meta), 'guest identity')
    for key in ('iso_sha256', 'initrd_sha256', 'inventory_sha256'):
        require(re.fullmatch('[0-9a-f]{64}', build[key]), 'image digest')
    require(build['source_files'] >= len(TEST_FILES) and
            build['readback_members'] > build['source_files'], 'image inventory')
    serial = (folder / 'serial.log').read_bytes().decode().replace('\r\n', '\n')
    driver(folder, serial)
    lines = serial.splitlines()

    def index(prefix, *, full=False):
        found = [i for i, line in enumerate(lines) if line.startswith(prefix)]
        require(len(found) == 1 and (not full or lines[found[0]] == prefix),
                'missing or repeated ' + prefix)
        return found[0]

    markers = [index('START STRICT', full=True), index('IDENTITY '), index('ARITHMETIC '),
               index('STATUS strict '), index('START strict tests.xml', full=True),
               index('END strict tests.xml', full=True), index('FINISHED', full=True)]
    require(markers == sorted(markers) and markers[-1] == len(lines) - 2, 'serial order')
    _, ident, arithmetic, result, begin, end, _ = markers
    require(lines[ident] == 'IDENTITY ' + sha(canonical(meta)), 'booted identity')
    cpu = profile(lines[arithmetic][len('ARITHMETIC '):])
    require(lines[result] in ('STATUS strict 0', 'STATUS strict 1'), 'test status')
    status = int(lines[result][-1])
    raw = base64.b64decode(''.join(lines[begin + 1:end]), validate=True)
    rows, counts = junit(raw, meta['identities'], status)
    hashes = {name: sha((folder / name).read_bytes()) for name in RAW_RECORDS}
    return raw, dict(schema='FFBBP_CI18_RECEIPT_V1', group=group, identity=meta,
                     passed=status == 0 and counts == {'passed': len(rows)},
                     test_xml_sha256=sha(raw), serial_sha256=hashes['serial.log'],
                     raw_sha256=hashes, observed_profile=cpu, counts=counts, outcomes=rows,
                     returncode=status, driver={'exit': 1, 'cause': 'ACPI soft power off'},
                     acceptance_changed=False, release_authorized=False)


def verify(group, folder, export=False):
    try:
        return _verify(group, folder, export)
    except VerificationError as err:
        raise VerificationError(f'group {group}: {err}') from err
    except FileNotFoundError as err:
        name = Path(err.filename).name
        label = name if name in RAW_RECORDS + ('tests.xml', 'result.json') else 'runner input'
        raise VerificationError(f'group {group}: missing {label}') from err
    except (ValueError, KeyError, TypeError, ET.ParseError, IndexError) as err:
        raise VerificationError(f'group {group}: malformed receipt ({type(err).__name__})') from err


def _verify(group, folder, export):
    raw, result = decode(group, folder)
    for name, payload in [('tests.xml', raw), ('result.json', (json.dumps(
            result, sort_keys=True, indent=2) + '\n').encode())]:
        path = folder / name
        if export:
            with path.open('xb') as f:
                f.write(payload)
        require(path.read_bytes() == payload, 'changed ' + name)
    return result


def aggregate(folder, source=None):
    results = [verify(group, folder / group) for group in GROUPS]
    require(len({r['identity']['source_sha256'] for r in results}) == 1, 'mixed source trees')
    if source is not None:
        require(sha(canonical(sources(source))) == results[0]['identity']['source_sha256'],
                'checkout differs from guest inputs')
    combined = [key for record in results for key in record['outcomes']]
    require(combined == check_plan(), 'joint plan coverage')
    counts = collections.Counter(status for r in results for status in r['outcomes'].values())
    return dict(passed=all(r['passed'] for r in results), counts=dict(counts),
                source_sha256=results[0]['identity']['source_sha256'], identities=len(combined),
                plan_sha256=PLAN, release_authorized=False, acceptance_changed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--all', type=Path)
    mode.add_argument('--group', choices=list(GROUPS))
    parser.add_argument('folder', type=Path, nargs='?')
    parser.add_argument('--source', type=Path, help='bind --all to this clean source directory')
    parser.add_argument('--export', action='store_true')
    opts = parser.parse_args()
    if opts.source and not opts.all:
        parser.error('--source requires --all')
    if opts.check:
        import importlib.metadata
        import platform
        check_plan()
        require(platform.machine() == 'x86_64' and platform.python_version() == '3.13.5', 'platform')
        for line in (HERE / 'requirements.txt').read_text().splitlines():
            name, expected = line.split()[0].split('==')
            require(importlib.metadata.version(name) == expected, name)
        print('Pinned profile and 18 disjoint selectors verified.')
        return 0
    if opts.all:
        result = aggregate(opts.all, opts.source)
        print(json.dumps(result, sort_keys=True))
    else:
        if not opts.folder:
            parser.error('specify the receipt directory')
        result = verify(opts.group, opts.folder, opts.export)
        print(opts.group, result['counts'])
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except VerificationError as err:
        print(f'Rejected incomplete or inconsistent evidence ({err})', file=sys.stderr)
        sys.exit(2)
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, IndexError) as err:
        print('Rejected incomplete or inconsistent evidence (' + type(err).__name__ + ')', file=sys.stderr)
        sys.exit(2)
