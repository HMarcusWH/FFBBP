"""Audit the isolated path-law candidate after the DEV59 native build."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev59_mathematics as old
import dev59_math_receipt as saved

require, sha = old.require, old.sha
SOURCE = HERE / "Dev60Joint.lean.in"
SOURCE_HASH = "cf7910a5e2005d4012ab151b650a5a3b5b75c08dd38d788bbd42c3cb909e6b51"
MODULE = "FFBBPDev60/Joint.lean"
NAME = "FFBBPDev60.Joint"
RECORD = HERE.parent / "evidence/DEV60_JOINT_KERNEL.json"


def edition():
    saved.check_saved()
    with zipfile.ZipFile(saved.EVIDENCE / "DEV59_MATHEMATICS.zip") as z:
        native = z.read("candidate-native.jsonl")
    inherited, modules = old.previous.read_environment(native.decode())
    require(len(inherited) == 2650 and len(modules) == 58, "incomplete DEV59")
    raw = SOURCE.read_bytes()
    require(SOURCE.resolve() == SOURCE and sha(raw) == SOURCE_HASH, "joint source changed")
    decls, reports = old.named(raw, "FFBBP.Dev60Joint")
    inventory = {**old.edition()[-1]["candidate_source_map"], MODULE: sha(raw)}
    return raw, reports, inherited, modules, inventory, dict(Counter(d for d, _ in decls))


def audited(raw, reports, inherited, modules, inventory, counts, candidate, observed):
    rows, current = old.previous.read_environment(candidate.decode())
    require(set(current) == set(modules) | {NAME}, "unexpected module set")
    added = [row for row in rows if row["module"] == NAME]
    original = [row for row in rows if row["module"] != NAME]
    require(original == inherited, "an inherited kernel declaration or dependency changed")
    require(observed == reports, "incorrect named axiom reports")
    require(all(row["axioms"] == [] and row["unsafe"] is False for row in added),
            "candidate requires additional trust")
    for module, name, kind, private in old.previous.source_entries(MODULE, raw.decode()):
        matches = [r for r in added if (r["module"], r["user_name"], r["kind"], r["private"])
                   == (module, name, kind, private)]
        require(len(matches) == 1, "unmapped explicit declaration " + name)
    return {
        "schema": "FFBBP_DEV60_JOINT_KERNEL_V1",
        "strict_default_replaced": False, "admitted": False, "release_authorized": False,
        "formal_python_equivalence": False, "independent_acceptance": False,
        "candidate_modules": len(current), "inherited_native_constants": len(original),
        "inherited_constants_and_dependencies_equal": True, "native_constants": len(rows),
        "candidate_source_map_sha256": sha(old.canonical(inventory)),
        "new_source_sha256": sha(raw), "candidate_native_sha256": sha(candidate),
        "new_native_constants": len(added), "new_named": counts, "new_axiom_reports": observed.decode().splitlines(),
        "new_native_rows": added,
    }


def native(base, out):
    inputs = edition()
    raw, _, _, _, sources, _ = inputs
    binary = Path(shutil.which("lean") or "")
    version = subprocess.check_output([str(binary), "--version"]).decode().strip()
    require("version 4.35.0," in version and old.previous.sampling.kit.COMPILER in version,
            "Lean 4.35.0 required")
    core = base / "candidate"
    meta = json.loads((base / "result.json").read_bytes())
    require(meta["compiler"] == version and meta["native"] is True and meta["native_exit_code"] == 0,
            "DEV59 must first run natively with this compiler")
    for name, digest in sources.items():
        if name != MODULE:
            src = core / name
            require(src.resolve() == src and src.with_suffix(".olean").is_file() and
                    sha(src.read_bytes()) == digest, "inherited source or module missing: " + name)
    deps = [Path(p).resolve() for p in os.environ["LEAN_PATH"].split(os.pathsep)
            if p and Path(p).is_dir() and not (Path(p) / "FFBBP").exists()]
    require(deps and not out.exists() and not out.is_relative_to(base), "unused output required")
    out.mkdir(parents=True)
    (out / MODULE).parent.mkdir()
    (out / MODULE).write_bytes(raw)
    audit = old.audit_source(True).decode()
    anchor = 'm.toString.startsWith "FFBBPDev59."'
    require(audit.count(anchor) == 1, "inherited filter changed")
    audit = "import " + NAME + "\n" + audit.replace(anchor, anchor + ' || m.toString.startsWith "FFBBPDev60."')
    (out / "Audit.lean").write_text(audit, encoding="utf-8")
    args = (binary, out, [out, core, *deps], "-DwarningAsError=true")
    output = old.previous._run(*args, "-o", Path(MODULE).with_suffix(".olean"), MODULE)
    (out / "named.log").write_bytes(output)
    candidate = old.previous._run(*args, "Audit.lean")
    (out / "candidate-native.jsonl").write_bytes(candidate)
    record = audited(*inputs, candidate, output)
    record["compiler"] = version
    (out / "result.json").write_text(json.dumps(record, sort_keys=True, indent=2)+"\n", encoding="utf-8")
    return record


def check_record():
    raw, reports, inherited, modules, inventory, counts = edition()
    record = RECORD.read_bytes()
    require(RECORD.resolve() == RECORD and
            sha(record) == "af3b89ff2973d0cc3a760c1ffdfc292b53761a09242c6064921ec7470f80dafc",
            "changed or redirected saved kernel record")
    data = json.loads(record)
    # Canonical row order is the Lean name order. Store only the delta in
    # Git. The native job rechecks the full inventory and retained result.
    require(data["new_source_sha256"] == sha(raw) and data["new_named"] == counts and
            data["candidate_source_map_sha256"] == sha(old.canonical(inventory)) and
            data["new_axiom_reports"] == reports.decode().splitlines(), "saved source disagreement")
    rows = data["new_native_rows"]
    require(data["candidate_modules"] == 59 and data["inherited_native_constants"] == len(inherited)
            and data["native_constants"] == len(inherited) + len(rows)
            and data["new_native_constants"] == len(rows) == len({row["name"] for row in rows})
            and all(row["module"] == NAME and not row["axioms"] and not row["unsafe"] for row in rows),
            "saved inventory disagreement")
    require(all(data[k] is False for k in ("strict_default_replaced", "admitted", "release_authorized",
                                          "formal_python_equivalence", "independent_acceptance")),
            "authority changed")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, help="directory produced by dev59_mathematics.py --native")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    require(bool(args.native) == bool(args.output), "supply both --native and --output for a fresh build")
    result = check_record()
    if args.native:
        fresh = native(args.native.resolve(), args.output.resolve())
        require(old.canonical(fresh) == old.canonical(result), "fresh kernel inventory differs")
    print(json.dumps({**{k: v for k, v in result.items() if k != "new_native_rows"},
                      "fresh_native_execution": bool(args.native)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
