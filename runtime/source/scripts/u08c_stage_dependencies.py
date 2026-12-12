#!/usr/bin/env python3
"""Extract only the exact admitted native runtime into a new directory.

This reproduces local research bytes. It does not rebuild the OS/compiler or
supply production rights. No network access, pip execution, or package substitution.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, stat, zipfile


def stage(archive, output, lock_path=None):
    lock_path = Path(lock_path) if lock_path else Path(__file__).resolve().parents[1] / 'release/U08C_BYTETRACK_NATIVE_LOCK.json'
    lock = json.loads(lock_path.read_text())
    data = Path(archive).read_bytes()
    if hashlib.sha256(data).hexdigest() != lock['runtime_archive_sha256']:
        raise ValueError('native runtime archive identity mismatch')
    expected = {key + '/' + name: h for key, mapping in lock['root_manifests'].items() for name, h in mapping.items()}
    output = Path(output)
    if output.exists() or output.is_symlink() or any(p.is_symlink() for p in output.parents):
        raise ValueError('new non-symlink destination required')
    with zipfile.ZipFile(archive) as z:
        records = z.infolist()
        if len(records) != len(expected) or {i.filename for i in records} != set(expected):
            raise ValueError('native runtime membership mismatch')
        if sum(i.file_size for i in records) > 100_000_000:
            raise ValueError('native runtime size budget')
        contents = {}
        for i in records:
            p = PurePosixPath(i.filename)
            if p.is_absolute() or '..' in p.parts or stat.S_ISLNK(i.external_attr >> 16):
                raise ValueError('unsafe native runtime path')
            raw = z.read(i)
            if hashlib.sha256(raw).hexdigest() != expected[i.filename]:
                raise ValueError('native runtime member identity mismatch')
            contents[i.filename] = raw
        output.mkdir(parents=True, exist_ok=False)
        for name, raw in contents.items():
            p = output / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw)
    env = {'U08C_' + key.upper() + '_ROOT': str((output / key).resolve()) for key in lock['root_manifests']}
    env['U08C_NATIVE_PROCESS'] = '1'
    result = {'environment': env, 'files': len(expected), 'native_dependency_archive_sha256': lock['runtime_archive_sha256'],
              'binary_rebuilt_by_staging': False, 'production_authorized': False}
    (output / 'ENVIRONMENT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--archive', required=True); p.add_argument('--out', required=True);p.add_argument('--lock')
    a = p.parse_args(); print(json.dumps(stage(a.archive, a.out, a.lock), indent=2))
