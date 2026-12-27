"""Optional, read-only corroboration against R6. No R6 files are needed in CI."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "diagnostics"), str(HERE.parent / "maintenance")]
import dev55_recovery as r6
import ffbbp_maintenance as maintenance
import history


def compare_ba(issued, maintained):
    """Compare every field, including the complete inputs, structure and types."""
    changes = Counter()

    def compare(left, right, path):
        if type(left) is not type(right):
            raise ValueError(f"Witness field type changed at {path}")
        if isinstance(left, dict):
            if left.keys() != right.keys():
                raise ValueError(f"Witness fields changed at {path}")
            for name in left:
                compare(left[name], right[name], (*path, name))
        elif isinstance(left, list):
            for i, (a, b) in enumerate(zip(left, right, strict=True)):
                compare(a, b, (*path, i))
        elif isinstance(left, float) and left.hex() != right.hex():
            field = next((name for name in ("X_posterior_mean", "X_posterior_covariance") if name in path), None)
            if field is None or not ("producer" in path or "snapshot" in path):
                raise ValueError(f"Unexpected numerical difference at {path}")
            changes[f"{field}/{(left-right) / math.ulp(right):g}"] += 1
        elif left != right:
            raise ValueError(f"Witness changed at {path}")

    compare(json.loads(issued), json.loads(maintained), ())
    if changes != {"X_posterior_covariance/-1": 1, "X_posterior_mean/1": 26, "X_posterior_mean/2": 3}:
        raise ValueError(f"Unexpected signed ULP differences {changes}")
    return dict(changes)


def compare(archive):
    if r6.file_digest(archive) != r6.R6_SHA:
        raise ValueError("Expected the recorded R6 archive")
    pins = {k: v for group in history.INPUTS.values() for k, v in group.items()}
    pins[history.BA_FILE] = "95470aac2735e00549ea58ba1f3d74299eeeab2c28e1427062ef2597ca27f6ca"
    pins.update(history.issued())
    with ZipFile(archive) as source:
        root = "FFBBP-Private-Build-R6-2026-12-12/source/"
        for path, digest in pins.items():
            if r6.digest(source.read(root + path)) != digest:
                raise ValueError(f"Unexpected R6 witness {path}")
        issued = source.read(root + history.BA_FILE)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "source"
        maintenance.materialize(stage)
        history.prepare(stage, history.BA)
        deltas = compare_ba(issued, (stage / history.BA_FILE).read_bytes())
    return {"r6_sha256": r6.R6_SHA, "matched_reference_hashes": len(pins),
            "D24BA_issued_minus_haswell_ulps": deltas}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(compare(parser.parse_args().archive), sort_keys=True))
