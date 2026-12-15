"""Validate the preserved DEV59 native execution without invoking Lean."""
from __future__ import annotations

import io
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_mathematics as check

ROOT = check.ROOT
EVIDENCE = ROOT / "verification/evidence"
RECEIPT_SHA256 = "0750b56707cbf428ccbbfeec261d79bd39ca06d81000819940c6197dce98f434"
BUNDLE_SHA256 = "7ab2c5c207414945e950a9d966998ab5c99a1eb3df02c8d4945eda9fedc5da7c"
RUNNER_SHA256 = "7b34e8798416e7da3dd5ac2a9d6f19398e7d5383664d24e012f5d8bf475bc90d"


def validate_snapshot(raw, archive):
    """Semantic refusal controls are exposed independently of byte pinning."""
    result = check.previous_receipt._json(raw)
    strict, candidate, extras, reports, metadata = check.edition()
    check.require(type(result) is dict and
                  check.canonical({key: result.get(key) for key in metadata}) == check.canonical(metadata),
                  "saved edition metadata/source map differs")
    for key, value in {"strict_named_reports":1102,"strict_native_constants":2435,
                       "inherited_native_constants":2515,"candidate_modules":58}.items():
        check.require(type(result.get(key)) is int and result[key] == value,"saved native count mismatch")
    check.require(result.get("native") is True and
                  result.get("strict_types_owners_kinds_axioms_equal") is True and
                  result.get("inherited_candidate_constants_and_dependencies_equal") is True and
                  type(result.get("native_exit_code")) is int and result["native_exit_code"] == 0,
                  "saved record is not a successful native comparison")
    check.require("version 4.35.0," in result.get("compiler", "") and
                  check.previous.sampling.kit.COMPILER in result["compiler"],"saved compiler differs")
    expected_names={"result.json","strict-named.log","strict-native.jsonl","candidate-native.jsonl"}
    expected_names |= {"logs/"+path+".log" for path in metadata["candidate_source_map"]}
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        entries=bundle.infolist()
        check.require(len(entries) == len(expected_names) and
                      {entry.filename for entry in entries} == expected_names,"unexpected archive paths")
        check.require(all(entry.file_size <= 32*1024*1024 and not entry.is_dir() for entry in entries)
                      and sum(entry.file_size for entry in entries) <= 64*1024*1024,
                      "oversized native archive")
        files={entry.filename:bundle.read(entry) for entry in entries}
    check.require(files["result.json"] == raw,"archive and public receipt differ")
    for path,field in (("strict-native.jsonl","strict_native_sha256"),
                       ("candidate-native.jsonl","candidate_native_sha256")):
        check.require(check.sha(files[path]) == result.get(field),"native inventory hash mismatch")
    original,original_modules=check.previous.read_environment(files["strict-native.jsonl"].decode())
    rows,modules=check.previous.read_environment(files["candidate-native.jsonl"].decode())
    check.require(len(original) == 2435 and len(original_modules) == 51 and len(modules) == 58,
                  "native module/constant inventory differs")
    delta=check.previous.compare_baseline(original,rows)
    check.require(delta == result.get("dependency_changes"),"saved proof dependency changes differ")
    check.compare_previous(check.inherited_inventory(),rows)
    added=[row for row in rows if row["module"].startswith(("FFBBPDev58.","FFBBPDev59."))]
    new=[row for row in rows if row["module"].startswith("FFBBPDev59.")]
    check.require(new and all(not row["unsafe"] and not row["axioms"] for row in added),
                  "saved candidate has unreviewed trust dependencies")
    by_name={row["user_name"]:row for row in added}
    explicit=[row for name,source in extras.items() for row in check.previous.source_entries(name,source.decode())]
    for module,name,kind,private in explicit:
        row=by_name.get(name)
        check.require(row and (row["module"],row["kind"],row["private"]) == (module,kind,private),
                      "saved source/native mismatch")
    actual_counts={"strict_empty_axioms":sum(not row["axioms"] for row in original),
                   "native_constants":len(rows),"extra_native_constants":len(added),
                   "new_native_constants":len(new),"extra_native_empty_axioms":len(added),
                   "extra_explicit_declarations_total":len(explicit)}
    check.require(all(type(result.get(key)) is int and result[key] == value
                      for key,value in actual_counts.items()),"saved generated-constant accounting differs")
    expected=b"".join((EVIDENCE/name).read_bytes() for name in (
        "BATCH12_27_R3_AXIOM_REPORT.txt","FINITE_EVIDENCE_STRICT.txt","BATCH12_45A_OBSERVED_AXIOMS.txt"))
    check.require(files["strict-named.log"] == expected,"saved strict named reports differ")
    compiled=result.get("compiled_modules")
    check.require(type(compiled) is list and len(compiled) == 58 and
                  {row.get("module") for row in compiled} == set(metadata["candidate_source_map"]),
                  "saved compile coverage differs")
    for row in compiled:
        name=row["module"]
        output=files["logs/"+name+".log"]
        check.require(type(row.get("exit_code")) is int and row["exit_code"] == 0 and
                      row.get("source_sha256") == metadata["candidate_source_map"][name] and
                      row.get("output_sha256") == check.sha(output),"saved compilation record differs")
        if name == "FFBBP/Foundations/FiniteRareOutlier.lean":
            check.require(output.count(b"warning:") == 1 and b"rareDenPositive" in output,
                          "saved stock linter warning differs")
        else:
            check.require(output == reports.get(name,expected if name == "FFBBP.lean" else b""),
                          "saved candidate named report differs")
    return {"schema":"FFBBP_DEV59_SAVED_MATHEMATICS_CHECK_V1", "saved_evidence_verified":True,
            "fresh_native_execution":False,"candidate_source_map_sha256":metadata["candidate_source_map_sha256"],
            "candidate_modules":58,"native_constants":len(rows),"new_native_constants":len(new),
            "new_named_reports":sum(len(reports[f"FFBBPDev59/{name}.lean"].splitlines()) for name in check.MODULES),
            "inherited_candidate_constants_and_dependencies_equal":True,
            "strict_types_owners_kinds_axioms_equal":True,"admitted":False,
            "formal_python_equivalence":False,"independent_acceptance":False,"release_authorized":False}


def check_saved():
    receipt=EVIDENCE/"DEV59_MATHEMATICS.json"
    bundle=EVIDENCE/"DEV59_MATHEMATICS.zip"
    runner=ROOT/"verification/diagnostics/dev59_mathematics.py"
    for path in (receipt,bundle,runner):
        check.require(path.resolve() == path and path.is_file(),"redirected or missing saved math input")
    raw,archive=receipt.read_bytes(),bundle.read_bytes()
    check.require(check.sha(raw) == RECEIPT_SHA256,"saved native receipt identity differs")
    check.require(check.sha(archive) == BUNDLE_SHA256,"saved native archive identity differs")
    check.require(check.sha(runner.read_bytes()) == RUNNER_SHA256,"native checker differs from preserved execution")
    return validate_snapshot(raw,archive)


if __name__ == "__main__":
    import json
    print(json.dumps(check_saved(),indent=2,sort_keys=True))
