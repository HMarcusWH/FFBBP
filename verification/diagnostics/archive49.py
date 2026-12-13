"""Preserve and exercise the two public proof histories and six original Actions ZIPs."""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile
import zlib

spec = importlib.util.spec_from_file_location('kit', Path(__file__).with_name('check_batch12_47.py'))
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)
ROOT = kit.ROOT
REPO = "HMarcusWH/FFBBP"
ROTATION = "original-mathematics-captures"
BUNDLE = "mathematics.bundle"


def filename(item):
    return f"ci{item['run']}.zip"


def exact(item, data):
    if len(data) != item['bytes'] or 'sha256:' + sha256(data).hexdigest() != item['digest']:
        raise ValueError(f"capture does not match the reviewed bytes for {item['role']}")
    return data


def unpack_rotated(payload, records):
    """Treat the carrier as untrusted. No extraction or replacement of members."""
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if sorted(z.namelist()) != sorted(map(filename, records)):
            raise ValueError('carrier membership')
        result = {}
        for record in records:
            name = filename(record)
            info = z.getinfo(name)
            if info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise ValueError('unsupported carrier compression or encryption')
            if info.file_size != record['bytes']:
                raise ValueError('carrier size')
            result[name] = exact(record, z.read(name))
        return result


def api(path):
    return subprocess.check_output(['gh', 'api', '--hostname', 'github.com',
                                    f'repos/{REPO}/actions/{path}'], cwd=ROOT)


def retrieve(records, request=api):
    """Only public Actions artifacts are eligible. Use a retained copy after expiration."""
    rows = json.loads(request('artifacts?name=' + ROTATION + '&per_page=100'))['artifacts']
    for row in rows:
        if (row['name'] != ROTATION or row['expired'] or row['size_in_bytes'] > 500000
                or (row.get('workflow_run') or {}).get('head_branch') != 'main'):
            continue
        try:
            return unpack_rotated(request(f"artifacts/{int(row['id'])}/zip"), records)
        except (ValueError, zipfile.BadZipFile, zlib.error, subprocess.CalledProcessError) as err:
            print("Unusable retained copy", row['id'], str(err))
    return {filename(r): exact(r, request(f"artifacts/{r['artifact']}/zip")) for r in records}


def command(root, *args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=root,
                                   env=dict(os.environ, GIT_ALLOW_PROTOCOL='file')).decode().strip()


def create_bundle(output):
    # A disposable bare repository names exactly two tips. Do not copy local refs.
    head = command(ROOT, 'rev-parse', 'HEAD')
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        command(tmp, 'init', '-q', '--bare')
        (tmp/'objects/info/alternates').write_text(
            str((ROOT/command(ROOT, 'rev-parse', '--git-path', 'objects')).resolve())+'\n')
        command(tmp, 'update-ref', 'refs/heads/accepted', head)
        command(tmp, 'update-ref', 'refs/heads/analytical', kit.ANALYTICAL)
        command(tmp, 'bundle', 'create', str(output.resolve()), 'refs/heads/accepted', 'refs/heads/analytical')
    return head


def exercise(directory, head, output):
    """Restore from files only. Require an independently supplied, trusted commit ID."""
    bundle = (directory/BUNDLE).resolve()
    if not kit.re.fullmatch('[a-f0-9]{40}', head):
        raise ValueError('supply the complete trusted commit ID')
    output.mkdir()
    # Keep the unborn HEAD off both fetched tips regardless of init.defaultBranch.
    command(output, 'init', '-q', '--initial-branch=restore-staging')
    command(output, 'bundle', 'verify', str(bundle))
    if sorted(command(output, 'bundle', 'list-heads', str(bundle)).splitlines()) != sorted([
            head+' refs/heads/accepted', kit.ANALYTICAL+' refs/heads/analytical']):
        raise ValueError('bundle tips')
    command(output, 'fetch', '-q', '--no-tags', str(bundle), 'refs/heads/*:refs/heads/*')
    command(output, 'checkout', '-q', '--detach', head)
    command(output, 'fsck', '--full', '--strict', '--no-progress')
    if command(output, 'remote') or (output/'.git/objects/info/alternates').exists():
        raise ValueError('restoration still depends on another repository')
    subprocess.run(['bash', 'verification/diagnostics/verify_mathematics.sh'], cwd=output,
                   env=dict(os.environ, FFBBP_ARCHIVES=str((directory/'ci').resolve()),
                            GIT_ALLOW_PROTOCOL='file'), check=True)


def preserve(output, source):
    meta, _, trees, _, _ = kit.inputs()
    records = meta['archives']
    if source is not None:
        files = {filename(r): exact(r, (source/filename(r)).read_bytes()) for r in records}
    else:
        files = retrieve(records)
    output.mkdir()
    (output/'ci').mkdir()
    for name, data in files.items():
        (output/'ci'/name).write_bytes(data)
    kit.archives(output/'ci', meta, trees['strict']['lake-manifest.json'])
    head = create_bundle(output/BUNDLE)
    with tempfile.TemporaryDirectory() as work:
        exercise(output, head, Path(work)/'restored')
    summary = dict(commit=head, analytical=kit.ANALYTICAL, restored=True, native_build=False,
                   independent_review=False, release_authorized=False,
                   files={p.relative_to(output).as_posix(): kit.sha(p.read_bytes())
                          for p in sorted(output.rglob('*')) if p.is_file()})
    (output/'inventory.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    pack = commands.add_parser('preserve')
    pack.add_argument('output', type=Path)
    mode = pack.add_mutually_exclusive_group(required=True)
    mode.add_argument('--archives', type=Path)
    mode.add_argument('--github', action='store_true', help='read public GitHub Actions artifacts with gh')
    replay = commands.add_parser('restore')
    replay.add_argument('directory', type=Path)
    replay.add_argument('trusted_commit')
    replay.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'preserve':
        preserve(args.output, args.archives)
    else:
        exercise(args.directory, args.trusted_commit, args.output)


if __name__ == '__main__':
    main()
