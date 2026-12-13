"""Replay the two superseded records with the original owner in isolation.

Run on the Linux public arithmetic profile from a clone containing PR #56.
This never opens an operator's database. Each owner gets disposable fixtures.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
BASE = 'cfbc8f1d97afbcebbee5d27aaf399d2922f793f0'
MANIFEST = '596bd7cb9868b9746829338b3581e3fb203ec56c35e8ac33b2f105df34887326'
PINNED = {
    'runtime_demo': '3e73e748951f317dd0cd5c2fce9445e44766b3475435d716d19691a5b7dc1b2f',
    'bounds': '688f3470ff568518ca3ab4f6da6dc05d16a3773a2fa1bbdeb246fb31498b5382',
}


def run(root, *args):
    return json.loads(subprocess.check_output([sys.executable, '-I', '-B',
        str(root / 'ffbbp_build.py'), *args], cwd=root))


def fixture(root, directory, action):
    """Use a clean interpreter for each import tree, including refusals."""
    return json.loads(subprocess.check_output([sys.executable, '-I', '-B', '-c', """
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / 'source'))
from ffbbp.common import Refusal
from ffbbp.u08_co_journal import COJournal
from ffbbp.advance_runtime import BoundedJournal, initial_model

directory, action = Path(sys.argv[1]), sys.argv[2]
results = {}
for key, owner in [('bounded', BoundedJournal), ('durable', COJournal)]:
    folder = directory / key
    if action == 'create':
        if key == 'bounded':
            owner.initialize(folder)
        else:
            owner.initialize(folder, initial_model())
    if action == 'reject':
        try:
            owner(folder)
        except Refusal as exc:
            results[key] = str(exc)
        else:
            raise RuntimeError('different owner accepted ' + key)
    else:
        results[key] = owner(folder).token()
print(json.dumps(results, sort_keys=True))
""", str(directory), action], cwd=root))


def main():
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        old, current = work / 'runtime', ROOT / 'runtime'
        # Extract only the pinned public runtime. No remote access is required.
        with tempfile.TemporaryFile() as archive:
            subprocess.run(['git', '-c', 'core.autocrlf=false', '--no-replace-objects',
                            'archive', '--format=tar', BASE, 'runtime'], cwd=ROOT,
                           stdout=archive, check=True)
            archive.seek(0)
            with tarfile.open(fileobj=archive) as source:
                source.extractall(work, filter='data')
        if hashlib.sha256((old/'PUBLIC_MANIFEST.json').read_bytes()).hexdigest() != MANIFEST:
            raise ValueError('historical manifest identity')
        for stage in PINNED:
            path = Path('records') / (stage + '.json')
            if (old/path).read_bytes() != (current/path).read_bytes():
                raise ValueError('historical record changed ' + stage)
        report = run(old, 'replay', '--only', *PINNED)
        if report['canonical_sha256'] != PINNED or report['release_authorized'] is not False:
            raise ValueError('historical numerical identity or scope')
        refused = {}
        for name, owner, other in [('dev52', old, current), ('dev53', current, old)]:
            directory = work / name
            directory.mkdir(mode=0o700)
            before = fixture(owner, directory, 'create')
            refused[name] = fixture(other, directory, 'reject')
            after = fixture(owner, directory, 'read')
            if before != after:
                raise ValueError('cross-version open changed a journal')
        print(json.dumps(dict(commit=BASE, historical_digests=PINNED,
                              cross_owner_refusals=refused, automatic_migration=False,
                              release_authorized=False), indent=2))


if __name__ == '__main__':
    main()
