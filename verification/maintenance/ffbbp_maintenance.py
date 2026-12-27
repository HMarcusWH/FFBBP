"""Build the corrected research wheel from the separately reproducible DEV61 tree."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "verification/dev61"))
import edition

VERSION = edition.VERSION + ".2"
LOCK = HERE / "source.json"


def patches(layer):
    files = sorted(layer.glob("*.patch"))
    if not files or any(f.is_symlink() or not f.is_file() for f in files):
        raise ValueError("Missing or redirected maintenance patches")
    return files


def prepare(stage):
    """Apply textual corrections to a new disposable tree, retaining its original file set."""
    base = edition.materialize(stage)
    before = edition.inventory(stage)
    root = HERE / "patches"
    changes = {}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    # The patch set is bound to the exact input and output digests, including unchanged files.
    # Each correction uses the previous layer as its input, including files
    # touched in both rounds. Digest the very bytes supplied to Git.
    for layer in (root, root / "encabulator"):
        for path in patches(layer):
            raw = path.read_bytes()
            changes[path.relative_to(root).as_posix()] = raw
            subprocess.run(["git", "apply", "--no-index", "--whitespace=nowarn", "-"],
                           input=raw, cwd=stage, env=env, check=True)
    for name in edition.parent.VERSION_FILES:
        path = stage / name
        raw = path.read_bytes()
        if raw.count(edition.VERSION.encode()) != 1:
            raise ValueError("Ambiguous baseline version")
        path.write_bytes(raw.replace(edition.VERSION.encode(), VERSION.encode()))
    after = edition.inventory(stage)
    changed = {n: dict(before=before[n], after=after[n]) for n in sorted(before.keys() & after.keys())
               if before[n] != after[n]}
    if before.keys() != after.keys() or any(
        not n.startswith(("ffbbp/", "ffbbp_research_reference/", "release/", "schemas/", "tools/", "scripts/")) and n != "pyproject.toml"
        for n in changed
    ):
        raise ValueError("Unexpected change to the staged file set or frozen evidence")
    return dict(schema="FFBBP_DEV62_MAINTENANCE_V1", version=VERSION,
                baseline_source_sha256=base["source_sha256"], source_files=len(after),
                preparation={p.relative_to(ROOT).as_posix(): edition.digest(p) for p in (
                    ROOT / "pyproject.toml", Path(__file__).resolve(), edition.LOCK)},
                patches={name: sha256(raw).hexdigest() for name, raw in changes.items()},
                changed=changed, source_sha256=sha256(edition.canonical(after)).hexdigest(),
                release_authorized=False, independent_acceptance=False)


def materialize(target):
    target = target.absolute()
    if target.exists() or target.is_symlink() or target.resolve().is_relative_to(ROOT):
        raise ValueError("Use a new directory outside the checkout")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "runtime"
        result = prepare(stage)
        if edition.canonical(result) != LOCK.read_bytes():
            raise ValueError("Maintenance source lock mismatch")
        stage.rename(target)
    return result


@contextmanager
def _project():
    from setuptools import build_meta
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work) / "runtime"
        materialize(stage)
        original = Path.cwd()
        previous = sys.path[:]
        try:
            sys.path.insert(0, str(stage))
            os.chdir(stage)
            yield build_meta
        finally:
            os.chdir(original)
            sys.path[:] = previous


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    output = os.path.abspath(metadata_directory)
    with _project() as backend:
        return backend.prepare_metadata_for_build_wheel(output, config_settings)


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    output = os.path.abspath(wheel_directory)
    metadata = os.path.abspath(metadata_directory) if metadata_directory else None
    with _project() as backend:
        return backend.build_wheel(output, config_settings, metadata)


def build_sdist(sdist_directory, config_settings=None):
    output = os.path.abspath(sdist_directory)
    with _project() as backend:
        return backend.build_sdist(output, config_settings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--print-lock", action="store_true")
    mode.add_argument("--stage", type=Path)
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        dest = Path(work) / "runtime"
        if args.print_lock:
            sys.stdout.buffer.write(edition.canonical(prepare(dest)))
        else:
            report = materialize(args.stage or dest)
            print(json.dumps({k: report[k] for k in ("version", "source_files", "source_sha256")}))
