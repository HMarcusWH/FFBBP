"""Run the pinned Linux cases against the staged DEV61 edition.

The original host ledger stays bound to its own source. Reuse its test selector,
process isolation, collection, import and JUnit checks. Only the public summary
survives the temporary directory.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journals

original = journals.original
require = original.require


def run(group):
    require(__debug__ and sys.flags.isolated and sys.dont_write_bytecode, "use python -I -B")
    require(sys.platform == "linux" and group in ("public", "legacy"), "expected a Linux group")
    if group == "public":
        require(os.geteuid() == 0, "use the dedicated Ubuntu host job")
    original.validate_inputs()
    selected = original.GROUPS[group]
    with tempfile.TemporaryDirectory(dir="/tmp") as name:
        base = Path(name)
        source = base / "source"
        files, source_sha = journals.stage(source, None)
        expected = files | {original.OBSERVATIONS_REL: original.OBSERVATIONS_SHA}
        require(original.inventory(source) == expected, "changed staged inputs")
        require(all(files.get(k) == v for k, v in original.TEST_PINS.items()), "test pin mismatch")
        private = base / "private"
        private.mkdir(mode=0o700)
        helper, legacy = private / "helpers", private / "legacy"
        helper.mkdir()
        (helper / "dev58_host_plugin.py").write_text(original.PLUGIN)
        if group == "legacy":
            for rel, digest in original.LEGACY_PINS.items():
                target = legacy / rel.replace("r93/", "r92/", 1)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(original.LEGACY / rel, target)
                require(original.file_sha(target) == digest, "legacy pin mismatch")
            (legacy / "r92/source").symlink_to(source, target_is_directory=True)
        else:
            # Only the public source copy and synthetic observations are
            # traversable by the worker. Process products remain private.
            for path in source.rglob("*"):
                path.chmod(0o755 if path.is_dir() else 0o644)
            source.chmod(0o755)
            base.chmod(0o711)
        temporary, output = private / "tmp", private / "cases"
        temporary.mkdir()
        output.mkdir()
        passed = {}
        try:
            for index, identity in enumerate(selected):
                row = original.execute_case(identity, index, source, legacy, helper, temporary, output)
                require(row["collection_complete"] and row["identity"] == identity and
                        row["outcome"] == "passed", f"{identity} {row['outcome']}")
                passed[identity] = row["outcome"]
        finally:
            base.chmod(0o700)
        require(len(passed) == len(selected), "incomplete host selection")
        require(original.inventory(source) == expected, "changed staged source")
        original.validate_inputs()
        return {"schema": "FFBBP_DEV61_LINUX_REPLAY_V1", "group": group,
                "source_sha256": source_sha, "identities": passed,
                "fixture_sha256": original.OBSERVATIONS_SHA, **original.FLAGS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=("public", "legacy"))
    print(json.dumps(run(parser.parse_args().group), sort_keys=True))
