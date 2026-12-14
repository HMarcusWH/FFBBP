"""Validate the preserved DEV58 native execution; does not run Lean."""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_dev58_math as check

ROOT = check.ROOT
EVIDENCE = ROOT / "verification/evidence"
RECEIPT_SHA256 = "908514d370263b61fa35e4695246dc955c87cd8b9a90f0c0a3dbe1e3cec08ea9"
BUNDLE_SHA256 = "f429499812d03551dc9996425233c20a524a2daeab9d190914425b3edc144807"
RUNNER_SHA256 = "5d8670878be9f50f130b96b53cbd332ddc347a51cddb3930674a51d2d660ce1c"


def _object(pairs):
    out = {}
    for key, value in pairs:
        check.require(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def _json(raw):
    def reject(value):
        raise ValueError("nonfinite JSON value: " + value)
    return json.loads(raw, object_pairs_hook=_object, parse_constant=reject)


def validate_snapshot(raw, archive):
    """Reconcile a native snapshot against current pinned proof inputs.

    Public saved validation also pins the complete raw receipt and archive.
    This lower-level routine exposes semantic refusal checks to unit tests.
    """
    result = _json(raw)
    strict, candidate, extras, reports, metadata = check.edition()
    check.require(type(result) is dict and
                  check.canonical({k: result.get(k) for k in metadata}) == check.canonical(metadata),
                  "saved edition metadata/source map differs")
    integer_counts = {"strict_named_reports": 1102, "strict_native_constants": 2435}
    for key, value in integer_counts.items():
        check.require(type(result.get(key)) is int and result[key] == value, "saved native count mismatch")
    check.require(result.get("native") is True and result.get("strict_types_owners_kinds_axioms_equal") is True
                  and type(result.get("native_exit_code")) is int and result["native_exit_code"] == 0,
                  "saved record is not a successful native comparison")
    check.require("version 4.35.0," in result.get("compiler", "") and
                  check.sampling.kit.COMPILER in result["compiler"], "saved compiler differs")
    expected_names = {"result.json", "strict-named.log", "strict-native.jsonl", "candidate-native.jsonl"}
    expected_names |= {"logs/" + name + ".log" for name in metadata["candidate_source_map"]}
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        entries = bundle.infolist()
        check.require(len(entries) == len(expected_names) and
                      {entry.filename for entry in entries} == expected_names, "unexpected archive paths")
        check.require(all(entry.file_size <= 32 * 1024 * 1024 and not entry.is_dir() for entry in entries)
                      and sum(entry.file_size for entry in entries) <= 64 * 1024 * 1024,
                      "oversized native archive")
        files = {entry.filename: bundle.read(entry) for entry in entries}
    check.require(files["result.json"] == raw, "archive and public receipt differ")
    for name, field in (("strict-native.jsonl", "strict_native_sha256"),
                        ("candidate-native.jsonl", "candidate_native_sha256")):
        check.require(check.sha(files[name]) == result.get(field), "native inventory hash mismatch")
    original_rows, original_modules = check.read_environment(files["strict-native.jsonl"].decode())
    rows, modules = check.read_environment(files["candidate-native.jsonl"].decode())
    check.require(len(original_rows) == 2435 and len(original_modules) == 51 and len(modules) == 54,
                  "native module/constant inventory differs")
    delta = check.compare_baseline(original_rows, rows)
    check.require(delta == result.get("dependency_changes"), "saved proof dependency changes differ")
    extra_rows = [r for r in rows if r["module"].startswith("FFBBPDev58.")]
    extra_by_name = {r["user_name"]: r for r in extra_rows}
    explicit = [row for name, source in extras.items() for row in check.source_entries(name, source.decode())]
    for module, name, kind, private in explicit:
        row = extra_by_name.get(name)
        check.require(row and (row["module"], row["kind"], row["private"]) == (module, kind, private)
                      and not row["axioms"] and not row["unsafe"], "saved source/native mismatch")
    check.require(all(not r["axioms"] and not r["unsafe"] for r in extra_rows),
                  "saved candidate has unreviewed trust dependencies")
    actual_counts = {"strict_empty_axioms": sum(not r["axioms"] for r in original_rows),
                     "native_constants": len(rows), "extra_native_constants": len(extra_rows),
                     "extra_native_empty_axioms": len(extra_rows),
                     "extra_explicit_declarations_total": len(explicit)}
    check.require(all(type(result.get(k)) is int and result[k] == value for k, value in actual_counts.items()),
                  "saved generated-constant accounting differs")
    expected = b"".join((EVIDENCE / name).read_bytes() for name in (
        "BATCH12_27_R3_AXIOM_REPORT.txt", "FINITE_EVIDENCE_STRICT.txt", "BATCH12_45A_OBSERVED_AXIOMS.txt"))
    check.require(files["strict-named.log"] == expected, "saved strict named reports differ")
    compiled = result.get("compiled_modules")
    check.require(type(compiled) is list and len(compiled) == 54 and
                  {row.get("module") for row in compiled} == set(metadata["candidate_source_map"]),
                  "saved compile coverage differs")
    for row in compiled:
        name = row["module"]
        output = files["logs/" + name + ".log"]
        check.require(type(row.get("exit_code")) is int and row["exit_code"] == 0 and
                      row.get("source_sha256") == metadata["candidate_source_map"][name] and
                      row.get("output_sha256") == check.sha(output), "saved compilation record differs")
        if name == "FFBBP/Foundations/FiniteRareOutlier.lean":
            check.require(output.count(b"warning:") == 1 and b"rareDenPositive" in output,
                          "saved stock linter warning differs")
        else:
            check.require(output == reports.get(name, expected if name == "FFBBP.lean" else b""),
                          "saved candidate named report differs")
    return dict(schema="FFBBP_DEV58_SAVED_MATHEMATICS_CHECK_V1", saved_evidence_verified=True,
                fresh_native_execution=False, candidate_source_map_sha256=metadata["candidate_source_map_sha256"],
                native_constants=len(rows), extra_named_reports=sum(len(x.splitlines()) for x in reports.values()),
                new_transport_named_reports=len(reports["FFBBPDev58/Transport.lean"].splitlines()),
                strict_types_owners_kinds_axioms_equal=True,
                admitted=False, independent_acceptance=False, release_authorized=False)


def check_saved():
    receipt = EVIDENCE / "DEV58_MATHEMATICS.json"
    bundle = EVIDENCE / "DEV58_MATHEMATICS.zip"
    runner = ROOT / "verification/diagnostics/check_dev58_math.py"
    for path in (receipt, bundle, runner):
        check.require(path.resolve() == path and path.is_file(), "redirected or missing saved math input")
    raw, archive = receipt.read_bytes(), bundle.read_bytes()
    check.require(check.sha(raw) == RECEIPT_SHA256, "saved native receipt identity differs")
    check.require(check.sha(archive) == BUNDLE_SHA256, "saved native archive identity differs")
    check.require(check.sha(runner.read_bytes()) == RUNNER_SHA256, "native checker differs from preserved execution")
    return validate_snapshot(raw, archive)


if __name__ == "__main__":
    print(json.dumps(check_saved(), indent=2, sort_keys=True))
