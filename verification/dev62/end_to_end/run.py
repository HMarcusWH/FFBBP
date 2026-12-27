"""Build and test the current checkout using locally installed, pinned dependencies."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import venv
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SUITES = {
    'replay': 'verification/dev62/replay.py --maintenance',
    'installed': 'verification/maintenance/check_existing.py',
    'maintenance': '-m pytest -p no:cacheprovider -q verification/maintenance/tests',
    'reader': 'verification/dev62/tools/reader.py --installed',
    'examples': 'docs/examples/verify.py -v',
    'inputs': 'docs/examples/check_inputs.py -v',
    'manual': 'docs/manual/guide_walkthrough.py',
    'commands': 'docs/manual/check_commands.py',
    'article': 'paper/current/reproduce.py',
    'comparison_controls': 'verification/dev62/end_to_end/test_compare.py -v',
    'census_controls': 'verification/maintained/test_gate.py -v',
}
PROFILE = {
    'OPENBLAS_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1',
    'OPENBLAS_CORETYPE': 'Haswell',
    'NPY_DISABLE_CPU_FEATURES': (
        'AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR'
    ),
}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')


def revision():
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=REPO, text=True).strip()

    if git('status', '--porcelain', '--untracked-files=all'):
        raise ValueError('Run in a clean checkout')
    return git('rev-parse', 'HEAD')


def seed(env):
    """Populate an empty environment from wheel RECORDs. Never copy an installed FFBBP."""
    venv.EnvBuilder(symlinks=True, with_pip=False).create(env)
    target = env / 'lib/python3.12/site-packages'
    pins = {}
    for group in ('replay', 'build', 'extended'):
        requirements = (REPO / f'runtime/requirements-{group}.txt').read_text()
        for line in requirements.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            name, version = line.split('==')
            if pins.setdefault(name, version) != version:
                raise ValueError(f'Conflicting pins for {name}')
    if len(pins) != 42:
        raise ValueError('Review the pinned dependency set')
    for name, version in pins.items():
        package = distribution(name)
        if package.version != version or not package.files:
            raise ValueError(f'Install {name}=={version} in the invoking environment')
        for path in package.files:
            # Console launchers are bound to the old interpreter. Run pip and pytest as modules.
            if path.suffix == '.pyc' or '..' in path.parts:
                continue
            dest = target / path
            if not dest.resolve().is_relative_to(target):
                raise ValueError(path)
            raw = Path(path.locate()).read_bytes()
            if path.hash:
                digest = hashlib.new(path.hash.mode, raw).digest()
                if base64.urlsafe_b64encode(digest).decode().rstrip('=') != path.hash.value:
                    raise ValueError(f'Installed file differs from RECORD for {path}')
            elif path.name != 'RECORD':
                raise ValueError(f'Unhashed file {path}')
            if dest.exists() and dest.read_bytes() != raw:
                raise ValueError(f'Conflicting dependencies at {path}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
    return pins


def extract_wheel(dist):
    bundle, = dist.glob('*.zip')
    with ZipFile(bundle) as archive:
        manifest = {}
        for line in archive.read('SHA256SUMS').decode().splitlines():
            digest, name = line.split(maxsplit=1)
            manifest[name] = digest
        if sorted(archive.namelist()) != sorted([*manifest, 'SHA256SUMS']):
            raise ValueError('Archive differs from manifest')
        for name, digest in manifest.items():
            raw = archive.read(name)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError(f'Archive digest differs for {name}')
            if re.fullmatch(r'dist/ffbbp_runtime-[\w.+-]+\.(whl|tar\.gz)', name):
                archive.extract(name, dist)
    wheel, = (dist / 'dist').glob('*.whl')
    return wheel


def run(work):
    if (platform.python_implementation(), sys.version_info[:3], sys.platform, platform.machine()) != (
        'CPython', (3, 12, 16), 'linux', 'x86_64'
    ):
        raise ValueError('Use the Linux x86_64 CPython 3.12.16 reference profile')
    if work.is_relative_to(REPO):
        raise ValueError('Choose a new directory outside the checkout')
    head = revision()
    os.umask(0o022)
    work.mkdir(mode=0o700, exist_ok=False)
    records, logs, dist, env, tmp = (work / name for name in ('records', 'logs', 'dist', 'env', 'tmp'))
    for path in (records, logs, dist, tmp):
        path.mkdir()
    (records / 'revision.txt').write_text(head + '\n')
    print('Testing', head, 'in', work, flush=True)
    save(records / 'dependencies.json', seed(env))
    save(records / 'environment.json', dict(
        python=platform.python_version(), system=platform.system(), machine=platform.machine(),
        numerical_profile=PROFILE,
    ))
    settings = dict(
        os.environ, **PROFILE, PATH=str(env / 'bin') + os.pathsep + os.environ['PATH'],
        TMPDIR=str(tmp), CHECKOUT=str(REPO), VIRTUAL_ENV=str(env), PIP_NO_INDEX='1',
        PIP_DISABLE_PIP_VERSION_CHECK='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',
        PYTHONDONTWRITEBYTECODE='1', UV_OFFLINE='1', PIP_CONFIG_FILE=os.devnull,
    )
    for key in ('FFBBP_DEV61_SOURCE', 'PYTHONHOME', 'PYTHONPATH', 'PYTHONOPTIMIZE',
                'PYTEST_ADDOPTS', 'PIP_TARGET', 'PIP_PREFIX', 'PIP_USER', 'PIP_FIND_LINKS'):
        settings.pop(key, None)
    python = [env / 'bin/python', '-I', '-B']
    pip = [*python, '-m', 'pip']

    def execute(label, cmd, *, cwd=work, output=None):
        path = output or logs / f'{label}.log'
        print(label, flush=True)
        with path.open('wb') as log:
            result = subprocess.run(cmd, cwd=cwd, env=settings, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f'{label} exited {result.returncode}. See {path}')

    execute('dependencies', [*pip, 'check'])
    backend = [*python, 'verification/maintenance/ffbbp_maintenance.py']
    execute('lock', [*backend, '--check'], cwd=REPO)
    execute('stage', [*backend, '--stage', work / 'stage'], cwd=REPO)
    execute('build', [*python, 'release/current/build.py', '--out', dist], cwd=REPO)
    wheel = extract_wheel(dist)
    execute('install', [*pip, 'install', '--no-cache-dir', '--no-compile', '--no-index', '--no-deps', wheel])
    execute('installed-dependencies', [*pip, 'check'])
    execute('packages', [*pip, 'list', '--format=json'], output=records / 'packages.json')
    execute('doctor', ['ffbbp', 'doctor'], output=records / 'doctor.json')
    execute('specification', [*python, REPO / 'docs/specification/check.py', '--out', records / 'specification'])
    execute('calibration', [*python, REPO / 'docs/examples/calibration.py', '--out', work / 'calibration'])

    def suite(name):
        args = SUITES[name]
        execute(name, [*python, *args.split()], cwd=REPO)
        result = dict(exit_code=0, command='python -I -B ' + args)
        if name == 'manual':
            reference = REPO / 'docs/manual/guide_walkthrough.txt'
            result['matches_reference'] = (logs / 'manual.log').read_bytes() == reference.read_bytes()
        save(records / f'{name}.json', result)

    def check(name, *args):
        execute(name, [*python, HERE / f'{name}.py', *args])

    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(check, 'revisions'), *(pool.submit(suite, name) for name in SUITES)]
        check('fixtures', 'stage', 'inputs')
        check('exercise')
        check('independent', 'final')
        check('service')
        check('recovery')
        execute('adaptive', [
            'ffbbp', 'infer', '--model', '../stage/examples/gaussian_field_model.json',
            '--observations', 'scans.jsonl', '--particles', '6', '--seed', '17', '--adaptive',
            '--hypotheses', '2', '--compare', '--out', 'adaptive',
        ], cwd=work / 'final')
        for job in jobs:
            job.result()
    if revision() != head:
        raise ValueError('Checkout changed during verification')
    check('verify')
    print((logs / 'verify.log').read_text().strip(), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='new directory outside this checkout')
    run(parser.parse_args().out.resolve())
