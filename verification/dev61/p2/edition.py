"""Materialize the corrected synthetic P2 reference in a new directory."""
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parents[1] / 'dev60' / 'p2'
INVENTORY = '356a51a3ff6fee457c1da6e55d3de08a6194d2842e725bbf739504ad6e5eef76'
CONTROLS = 'tests/test_dev61_evidence.py'


def _replace(source: bytes, old: str, new: str) -> bytes:
    if source.count(old.encode()) != 1:
        raise ValueError('unexpected R4 source')
    return source.replace(old.encode(), new.encode())


def _solver(source: bytes, q: str, v: str) -> bytes:
    """Replace only the final two display conversions and their imports."""
    source = _replace(source, 'from math import factorial, exp, log',
                      'from math import factorial\nfrom .evidence import displays')
    return _replace(
        source,
        f'    return dict(evidence_poly={q},void_rate={v},evidence_float=float({q})*exp(-float({v})),\n'
        f'                log_evidence=log(float({q}))-float({v}),',
        f'    value, log_value = displays({q}, {v})\n'
        f'    return dict(evidence_poly={q},void_rate={v},evidence_float=value,\n'
        '                log_evidence=log_value,',
    )


def materialize(destination: Path) -> dict[str, str]:
    """Create an importable source root. Never overwrite an existing edition."""
    if destination.exists() or destination.is_symlink() or destination.resolve().is_relative_to(HERE.parents[2]):
        raise ValueError('use a new directory outside the checkout')
    raw = (ORIGINAL / 'recovery.json').read_bytes()
    if sha256(raw).hexdigest() != INVENTORY:
        raise ValueError('P2 inventory drift')
    files = {}
    for part in json.loads(raw).values():
        for name, digest in part['files'].items():
            file = ORIGINAL / name
            data = file.read_bytes()
            if file.is_symlink() or sha256(data).hexdigest() != digest:
                raise ValueError(f'P2 input drift in {name}')
            files[name] = data
    for route, q, v in [('a', 'evidence_poly', 'void_rate'), ('b', 'Z', 'vr')]:
        name = f'ffbbp_r4/reference_{route}.py'
        files[name] = _solver(files[name], q, v)
    files['ffbbp_r4/evidence.py'] = (HERE / 'evidence.py').read_bytes()
    files[CONTROLS] = (HERE / 'controls.py').read_bytes()
    # Make the staged package take precedence over a separately installed
    # runtime. This gateway is for standalone reference use only.
    files['ffbbp/__init__.py'] = b''
    destination.mkdir(parents=True)
    for name, data in files.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(data)
    return {name: sha256(data).hexdigest() for name, data in files.items()}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    print(json.dumps(materialize(parser.parse_args().destination), sort_keys=True))
