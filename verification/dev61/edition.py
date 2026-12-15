"""Construct the public DEV61 runtime outside the immutable source editions."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import json
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "dev60/distribution")]
import candidate as parent
from dev54_regression import inventory, canonical

VERSION = "2.0.0.post2.dev61+build20261215"
LOCK = HERE / "source.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def additions(root, previous):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid DEV61 source directory")
    files = inventory(root)
    if files.keys() & previous.keys() or not all(
            re.fullmatch(r"ffbbp/dev61_[a-z][a-z0-9_]*\.py", name) for name in files):
        raise ValueError("Unexpected module in DEV61 overlay")
    return files


def prepare(target):
    """Apply the reviewed transformations to a freshly verified DEV60 copy."""
    import closing
    import tails
    from native import admission
    if target.exists() or target.is_symlink() or target.resolve().is_relative_to(ROOT):
        raise ValueError("Use a new directory outside the checkout")
    previous = parent.contract()
    parent.materialize(target, previous)
    before = inventory(target)
    extra = additions(HERE / "runtime", before)
    for name in extra:
        shutil.copyfile(HERE / "runtime" / name, target / name)
    for name in parent.VERSION_FILES:
        p = target / name
        raw = p.read_bytes()
        if raw.count(parent.VERSION.encode()) != 1:
            raise ValueError("Ambiguous DEV60 version")
        p.write_bytes(raw.replace(parent.VERSION.encode(), VERSION.encode()))
    tails.apply(target)
    admission.apply(target)
    closing.apply(target)
    after = inventory(target)
    if set(after) != set(before) | set(extra) or any(after[k] != v for k, v in extra.items()):
        raise ValueError("Unexpected DEV61 file set")
    changed = {n: {"before": v, "after": after[n]} for n, v in before.items() if v != after[n]}
    if any(n.startswith(("tests/", "tests_subset/")) for n in changed):
        raise ValueError("Frozen test altered")
    return {
        "schema": "FFBBP_DEV61_EDITION_V1", "version": VERSION,
        "parent_commit": "475a120e0609b611e92270bda625ea375f036099",
        "parent_source_sha256": previous["source_sha256"],
        "dependency_locks": previous["dependency_locks"],
        "preparation": {str(p.relative_to(ROOT)): digest(p) for p in (
            HERE / "pyproject.toml", HERE / "ffbbp_backend.py", Path(__file__).resolve(),
            HERE / "tails.py", HERE / "closing.py", HERE / "native/admission.py", parent.LOCK)},
        "additions": {k: after[k] for k in sorted(extra.keys() | previous["additions"].keys())},
        "changed": changed, "source_files": len(after),
        "source_sha256": sha256(canonical(after)).hexdigest(),
        "release_authorized": False, "independent_acceptance": False,
    }


def materialize(target):
    """Publish a complete checked stage or leave the destination absent."""
    target = target.absolute()
    if target.exists() or target.is_symlink() or target.resolve().is_relative_to(ROOT):
        raise ValueError("Use a new directory outside the checkout")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "runtime"
        result = prepare(stage)
        if canonical(result) != LOCK.read_bytes():
            raise ValueError("DEV61 source lock mismatch")
        stage.rename(target)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--print-lock", action="store_true", help="print a proposed manifest for review")
    mode.add_argument("--stage", type=Path)
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work) / "runtime"
        if args.print_lock:
            sys.stdout.buffer.write(canonical(prepare(stage)))
        else:
            report = materialize(args.stage or stage)
            print(json.dumps({k: report[k] for k in ("version", "source_files", "source_sha256")}))
