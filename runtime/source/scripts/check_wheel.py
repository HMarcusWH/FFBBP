"""Build the research wheel offline and exercise it from an isolated Python environment.

No archive, signing key, editable install, source checkout or network appears on
the target interpreter's import path. All build inputs are copied into scratch.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


SOURCE = Path(__file__).resolve().parents[1]
ROOT = SOURCE.parent
ENV = {key: value for key, value in os.environ.items()
       if key in {'TMPDIR', 'PATH', 'LANG', 'LC_ALL', 'SYSTEMROOT',
                  'OPENBLAS_CORETYPE', 'NPY_DISABLE_CPU_FEATURES', 'MKL_CBWR'}}
ENV.update(PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1',
           OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
           PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
           PIP_CONFIG_FILE=os.devnull, SOURCE_DATE_EPOCH='1797033600')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cwd, *args):
    proc = subprocess.run([str(x) for x in args], cwd=cwd, env=ENV, text=True,
                          capture_output=True, timeout=300)
    if proc.returncode:
        raise RuntimeError(f'{args[0]} failed with status {proc.returncode}: {proc.stdout[-1500:]} {proc.stderr[-1500:]}')
    return proc.stdout


def pins(path):
    out = {}
    for line in path.read_text().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        name, version = line.strip().split('==')
        key = canonicalize_name(name)
        require(key not in out, f'duplicate pin: {name}')
        out[key] = version
    return out


def dependencies():
    locked = pins(ROOT / 'requirements-replay.txt')
    required = tomllib.loads((SOURCE / 'pyproject.toml').read_text())['project']['dependencies']
    pending = [Requirement(k) for k in required]
    found = {}
    while pending:
        req = pending.pop()
        if req.marker and not req.marker.evaluate():
            continue
        key = canonicalize_name(req.name)
        dist = md.distribution(key)
        require(dist.version == locked.get(key) and req.specifier.contains(dist.version),
                f'missing or incompatible pin for {req} (local {dist.version})')
        if key in found:
            continue
        found[key] = dist
        pending.extend(Requirement(r) for r in dist.requires or ())
    return dict(sorted(found.items()))


def stage_dependency(dist, dest):
    """Populate only the RECORD-listed import files of the pinned host distribution."""
    digest = hashlib.sha256()
    site = Path(dist.locate_file('')).resolve()
    require(dist.files, f'no file inventory for {dist.name}')
    for entry in sorted(dist.files, key=str):
        if '..' in entry.parts or entry.suffix == '.pyc':
            continue  # Entry scripts outside the site root are not needed.
        path = Path(dist.locate_file(entry))
        require(not entry.is_absolute() and path.resolve().is_relative_to(site)
                and path.is_file() and not path.is_symlink(),
                f'invalid dependency input {entry}')
        data = path.read_bytes()
        if entry.hash:
            actual = hashlib.new(entry.hash.mode, data).digest()
            encoded = base64.urlsafe_b64encode(actual).decode().rstrip('=')
            require(encoded == entry.hash.value, f'changed dependency {entry}')
        digest.update(str(entry).encode() + b'\0' + hashlib.sha256(data).digest())
        target = dest / entry
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open('xb') as f:
            f.write(data)
    return dict(version=dist.version, staged_sha256=digest.hexdigest())


def build(scratch):
    directory = scratch / 'source'
    directory.mkdir()
    for name in ('ffbbp', 'ffbbp_research_reference', 'release', 'runtime_fixtures',
                 'frozen', 'scripts', 'tools'):
        shutil.copytree(SOURCE/name, directory/name,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for name in ('pyproject.toml', 'MANIFEST.in', 'wheel_build.py', 'setup.cfg'):
        shutil.copyfile(SOURCE/name, directory/name)
    run(scratch, sys.executable, '-I', '-B', '-m', 'pip', 'wheel', '--no-index',
        '--no-deps', '--no-build-isolation', '--no-cache-dir', '--wheel-dir', scratch,
        directory)
    wheel, = scratch.glob('*.whl')
    with zipfile.ZipFile(wheel) as z:
        names = z.namelist()
        require(z.testzip() is None and len(set(names)) == len(names), 'bad wheel')
        for name in names:
            if '.dist-info/' in name:
                continue
            path = Path(name)
            require(not path.is_absolute() and '..' not in path.parts,
                    'invalid wheel path')
            src = name.replace('ffbbp/_assets/frozen/', 'frozen/').replace(
                'ffbbp/_assets/records/', 'runtime_fixtures/').replace(
                'ffbbp/_commands/', 'scripts/')
            require(path.parts[0] in {'ffbbp', 'ffbbp_research_reference', 'release', 'tools', 'scripts'}
                    and z.read(name) == (SOURCE/src).read_bytes(), f'unexpected content {name}')
    return wheel


PROBE = r"""
import sys,json,tempfile,importlib.metadata as md
import ctypes,os,platform
from pathlib import Path
import ffbbp
from ffbbp import cli
if 'scipy' in sys.modules or 'numpy' in sys.modules:
    raise ValueError('help imports numerical libraries')
if ffbbp.__version__ != md.version('ffbbp-runtime'):
    raise ValueError('runtime version mismatch')
for symbol in ffbbp.__all__:
    getattr(ffbbp, symbol)
from ffbbp._resources import data_file
from ffbbp import p1_c2_contracts, p1_c1_operator, advance_precision, advance_conformance
from ffbbp import advance_science, advance_runtime, r93_external_custody_v1 as custody
from ffbbp.r92_synthetic_service_v1 import SyntheticResearchService
from ffbbp_research_reference import advance_dynamic_oracle
from ffbbp import advance_dynamic as dyn
from tools import verify_p1_product_admission_independent
with tempfile.TemporaryDirectory() as root:
    service=SyntheticResearchService(Path(root),fixture_path=data_file('records/science_r83_fixture.json'),
        source_protocol_path=data_file('records/R88_FROZEN_PROTOCOL.json'),mode='all_scores',create=True)
    state=service.state()
    if state['full_release_authorized'] or service.profiles()['registered_profile_count']!=6:
        raise ValueError('service claim or profile mismatch')
if json.loads(data_file('release/P1_C2_PORTFOLIO_CONTRACT.json').read_bytes())!=p1_c2_contracts.build_portfolio():
    raise ValueError('C2 source anchors changed')
custody.policy(data_file('release/P1_R93_EXTERNAL_CUSTODY_WITNESS_POLICY_V1.json'))
advance_science.fixture()
if len(advance_conformance.run()['tasks'])!=5:
    raise ValueError('missing adapter contract')
if not advance_precision.sources():
    raise ValueError('missing B16 members')
model=dyn.demo_model(continuous=False)
from ffbbp import advance_selection, advance_adaptive
from ffbbp.advance_batch import evaluate_hypotheses, Hypothesis
epochs=[dyn.synthetic_epoch(t) for t in range(2)]
first=dyn.infer(model,epochs,particles=8,seed=6,checkpoint_at=1)
changed=dyn.synthetic_epoch(1,reading=.2,revision=1)
revised=dyn.revise(model,epochs,position=1,replacement=changed,
    expected_digest=first['snapshot_sha256'],snapshot=first['revision_snapshot'],
    checkpoint=first['checkpoint'],checkpoint_sha256=first['checkpoint_sha256'])
if revised!=dyn.infer(model,[epochs[0],changed],particles=8,seed=6):
    raise ValueError('inconsistent installed checkpoint replay')
batch=evaluate_hypotheses(model,epochs,[Hypothesis(dyn.Kernel(),6,particles=8)],max_evaluations=64)
if batch['target_evaluations']!=64 or len(advance_selection.designs())!=3:
    raise ValueError('incomplete installed batch or sampler')

import numpy as np
import scipy
import scipy.special

def blas_core(package, suffix):
    directory = Path(package.__file__).resolve().parent.parent / (package.__name__ + '.libs')
    libraries = list(directory.glob('*openblas*.so*'))
    if len(libraries) != 1:
        return {'observed': False, 'reason': 'Linux OpenBLAS library not uniquely identifiable'}
    function = getattr(ctypes.CDLL(str(libraries[0])), 'scipy_openblas_get_corename' + suffix)
    function.restype = ctypes.c_char_p
    return {'observed': True, 'core': function().decode('ascii')}

functions = np.lib.introspect.opt_func_info(func_name='^(exp|log)$', signature='float64')
arithmetic = {'python':platform.python_version(), 'machine':platform.machine(),
              'libc':list(platform.libc_ver()), 'numpy':np.__version__, 'scipy':scipy.__version__,
              'numpy_blas':blas_core(np, '64_'), 'scipy_blas':blas_core(scipy, ''),
              'float64':{name:functions[name]['dd']['current'] for name in ('exp','log')},
              'selectors':{key:os.environ.get(key) for key in ('OPENBLAS_CORETYPE','NPY_DISABLE_CPU_FEATURES','MKL_CBWR')}}
print(json.dumps({'arithmetic_profile':arithmetic,'version':ffbbp.__version__,'R92_profiles':6,'adapter_contracts':5,
                  'R93_policy_checked':True,'C2_frozen_anchors_checked':True,
                  'B16_members_checked':True,'checkpoint_parity':True,'hypotheses_checked':True,'synthetic_dynamic_smoke':True,
                  'lazy_numerical_imports':True,'full_release_authorized':False}))
"""


def smoke(scratch, wheel, installed):
    empty = scratch/'empty'
    empty.mkdir()
    env = scratch/'env'
    run(empty, sys.executable, '-I', '-B', '-m', 'venv', '--without-pip', env)
    python = env/'bin/python'
    pip = (sys.executable, '-I', '-B', '-m', 'pip', '--python', python)
    site = Path(run(empty, python, '-I', '-B', '-c',
                    'import sysconfig;print(sysconfig.get_paths()["purelib"])').strip())
    require(site.resolve().is_relative_to(env) and site.is_dir(), 'unisolated venv')
    staged = {name: stage_dependency(dist, site) for name, dist in installed.items()}
    run(empty, *pip, 'install', '--no-index', '--no-deps', '--no-compile', wheel)
    run(empty, *pip, 'check')
    report = json.loads(run(empty, python, '-I', '-B', '-c', PROBE))
    cli = env/'bin/ffbbp'
    journal = env/'bin/ffbbp-journal'
    run(empty, cli, '--help')
    run(empty, journal, '--help')
    for label, args in (
        ('finite', ['demo','--family','finite-state','--engine','finite','--steps','2']),
        ('continuous', ['demo','--family','continuous','--steps','2','--particles','6']),
        ('epoch', ['epoch-demo','--epochs','2'])):
        out = scratch / label
        result = json.loads(run(empty, cli, *args, '--out', out))
        require((out/'posterior.json').is_file(), 'missing demo result')
        report[label] = result['status']
    demo = json.loads(run(empty, journal, 'demo'))
    require(len(demo['journey']) == 6 and
            demo['contract']['scope']['programme_release'] == 'DENY_FULL_RELEASE',
            'unexpected journal result')
    report['journal_states'] = len(demo['journey'])
    report['runtime_dependencies'] = staged
    report['build_tools'] = {k: md.version(k) for k in pins(ROOT/'requirements-build.txt')}
    report['wheel'] = wheel.name
    report['wheel_sha256'] = sha(wheel)
    report['python'] = sys.version.split()[0]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='New directory outside the package')
    target = parser.parse_args().destination.resolve()
    require(not target.exists() and not target.is_relative_to(ROOT),
            'use a new output directory outside the source bundle')
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        wheel = build(scratch)
        report = smoke(scratch, wheel, dependencies())
        target.mkdir(parents=True)
        shutil.copyfile(wheel, target/wheel.name)
        (target/'wheel-smoke.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        print(report['wheel_sha256'], wheel.name)


if __name__ == '__main__':
    main()
