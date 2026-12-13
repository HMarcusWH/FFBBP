"""Verify or reconstruct the eight missing Build3G3 synthetic shard fixtures.

No historical hash is changed. Reconstruction succeeds only if all eight fresh
outputs match the previously published receipt hashes and their complete merged
record is byte-identical to the published aggregate. Outputs use an unused path.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "runtime" / "source"
RELATIVE = "evidence/b017_build3g3_stage/BUILD3G3_FULL_SPATIAL_AND_ASSEMBLY.json"
AGGREGATE_SHA256 = "51c35b3d396509d8f86bfbea9ee0b487ed042aa0726b9920d007f2ed88f6b7e2"
sys.path.insert(0, str(SOURCE))
from ffbbp.b017_build3g3_spatial_assembly import canonical, merge_shards  # noqa: E402
from tools.verify_b017_build3g3_independent import review  # noqa: E402


def authenticate(directory):
    raw = (SOURCE / RELATIVE).read_bytes()
    if sha256(raw).hexdigest() != AGGREGATE_SHA256:
        raise ValueError("historical aggregate bytes changed")
    original = json.loads(raw)
    if original["shard_count"] != 8 or len(original["shard_receipt_sha256s"]) != 8:
        raise ValueError("historical shard inventory changed")
    rows = []
    for (start, stop), expected in zip(original["shard_ranges"], original["shard_receipt_sha256s"], strict=True):
        name = f"SHARD_{start:04d}_{stop:04d}.json"
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing or redirected shard " + name)
        data = path.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError("historical receipt mismatch " + name)
        parsed = json.loads(data)
        if canonical(parsed) != data:
            raise ValueError("noncanonical shard " + name)
        rows.append({"file": name, "sha256": expected, "bytes": len(data)})
    if {p.name for p in directory.iterdir()} != {row["file"] for row in rows}:
        raise ValueError("unexpected shard directory entries")
    shards = [json.loads((directory / row["file"]).read_bytes()) for row in rows]
    if canonical(merge_shards(shards)) != raw:
        raise ValueError("reconstructed aggregate is not byte-identical")
    independent = review(SOURCE, directory, SOURCE / RELATIVE)
    return {"schema": "FFBBP_DEV54_BUILD3G3_RECONSTRUCTION_V1",
            "historical_aggregate_sha256": AGGREGATE_SHA256,
            "all_original_shard_hashes_matched": True,
            "merged_aggregate_byte_identical": True,
            "shards": rows,
            "source_conditional_parent_rows": original["source_conditional_parent_rows_covered"],
            "source_conditional_arcs": original["source_conditional_arcs_covered"],
            "separate_rational_review": independent,
            "external_independent_acceptance": False,
            "historical_assertions_changed": False,
            "release_authorized": False}


def reconstruct(destination):
    # Stage in a temporary directory. No output is copied unless every original
    # receipt and the entire aggregate have authenticated successfully.
    if destination.exists() or destination.is_symlink():
        raise ValueError("reconstruction requires an unused output directory")
    raw = (SOURCE / RELATIVE).read_bytes()
    if sha256(raw).hexdigest() != AGGREGATE_SHA256:
        raise ValueError("historical aggregate bytes changed")
    with tempfile.TemporaryDirectory(prefix="ffbbp-build3g3-") as temporary:
        folder = Path(temporary)
        for start, stop in json.loads(raw)["shard_ranges"]:
            output = folder / f"SHARD_{start:04d}_{stop:04d}.json"
            subprocess.run([sys.executable, "-B", str(SOURCE / "scripts/build3g3_shard.py"),
                            "--root", str(SOURCE), "--start", str(start), "--stop", str(stop),
                            "--out", str(output)], check=True, timeout=180, stdout=sys.stderr)
        result = authenticate(folder)
        destination.mkdir()
        created = []
        try:
            for row in result["shards"]:
                path = destination / row["file"]
                with path.open("xb") as output:
                    created.append(path)
                    output.write((folder / row["file"]).read_bytes())
        except BaseException:
            for path in created:
                path.unlink()
            destination.rmdir()
            raise
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reconstruct", type=Path, help="Recompute into an unused directory; requires the pinned arithmetic profile")
    parser.add_argument("--check", type=Path, default=SOURCE / "evidence/b017_build3g3_stage/shards",
                        help="Verify an existing directory (default: recovered checkout fixtures)")
    parser.add_argument("--receipt", type=Path, help="Write the complete result to an unused path")
    options = parser.parse_args()
    try:
        result = reconstruct(options.reconstruct) if options.reconstruct else authenticate(options.check)
        output = json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
        if options.receipt:
            with options.receipt.open("x", encoding="utf-8") as destination:
                destination.write(output)
        print(output, end="")
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
