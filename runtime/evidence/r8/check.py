"""Verify the normalized R8 snapshot without executing the solver or its tests."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SUMMARY = "6b41f382d8c82f89540cf32c84ba881779cc220227b7a15a1fde914c6a332cf7"
FIELDS = [
    "test_identity", "frozen_identity_sha256", "selection", "selected_source",
    "selected_outcome", "receipt_sha256", "r6_outcome", "r6_comparison_sha256",
]
LABEL = re.compile(r"[A-Za-z_]\w*(?:\.\w+)*::test\w+(?:\[case-(\d{3})\])?", re.ASCII)
DIGEST = re.compile(r"[0-9a-f]{64}")
NATIVE = {"u06", "u08b", "u08c", "r01", "r02", "r03"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(summary_bytes, csv_bytes):
    require(sha256(summary_bytes).hexdigest() == SUMMARY, "summary digest changed")
    summary = json.loads(summary_bytes)
    require(sha256(csv_bytes).hexdigest() == summary["identities_csv_sha256"], "CSV digest changed")
    reader = csv.DictReader(StringIO(csv_bytes.decode("ascii")), strict=True)
    require(reader.fieldnames == FIELDS, "column order")
    rows = list(reader)
    require(len(rows) == summary["frozen_identities"] == 8028, "identity count")
    for field in ("test_identity", "frozen_identity_sha256"):
        require(len({r[field] for r in rows}) == len(rows), "duplicate " + field)

    ordinals = Counter()
    for r in rows:
        key = r["test_identity"]
        match = LABEL.fullmatch(key)
        require(match and set(r) == set(FIELDS), "invalid label or fields")
        if match[1]:
            name = key.partition("[")[0]
            ordinals[name] += 1
            require(int(match[1]) == ordinals[name], "case sequence")
        require(DIGEST.fullmatch(r["frozen_identity_sha256"]), "invalid identity digest")
        if r["selection"] == "strict":
            require(r["selected_outcome"] == r["r6_outcome"] == "pending", "pending status")
            require(not any(r[k] for k in ("receipt_sha256", "r6_comparison_sha256",
                                          "selected_source")), "premature result")
            continue
        require(r["selected_outcome"] == "passed" and DIGEST.fullmatch(r["receipt_sha256"]),
                "missing selected receipt")
        if r["selection"] == "R93_parent_only":
            require(r["selected_source"] == "R93" and r["r6_outcome"] == "failed"
                    and DIGEST.fullmatch(r["r6_comparison_sha256"]), "parent comparison")
        else:
            require(r["selected_source"] == "R6" and r["r6_outcome"] == "passed"
                    and not r["r6_comparison_sha256"], "candidate outcome")

    require(sum(ordinals.values()) == summary["parameterized_rows"]
            and len(ordinals) == summary["parameterized_functions"], "parameter counts")
    for field, summary_field in (("selection", "selection_sizes"), ("selected_source", "selected_source"),
                                 ("r6_outcome", "r6_outcomes"),
                                 ("selected_outcome", "selected_across_source_versions")):
        require(Counter(r[field] for r in rows if r[field]) == summary[summary_field], field)
    sizes = summary["selection_sizes"]
    require(sum(summary["selected_source"].values()) == summary["covered_identities"] == 8010,
            "coverage")
    require(sizes["strict"] == summary["pending_identities"] == 18, "pending total")
    require(summary["earlier_92"] == {
        "native_passed": sum(sizes[g] for g in NATIVE),
        "host_passed": sizes["kernel"] + sizes["cgroup"],
        "strict_pending": sizes["strict"],
    } and sum(summary["earlier_92"].values()) == 92, "targeted subset")
    require(summary["controls_included"] == {k: sizes[k] for k in ("assets", "stack")}, "controls")
    require(summary["coverage_complete"] is summary["release_authorized"] is False, "scope")


if __name__ == "__main__":
    try:
        verify((HERE / "summary.json").read_bytes(), (HERE / "identities.csv").read_bytes())
    except (ValueError, KeyError, TypeError, csv.Error, OSError) as exc:
        sys.exit(f"R8 snapshot check failed ({exc})")
    print("R8 snapshot verified. R6 has 8,008 passes, two parent mismatches and 18 pending results.")
