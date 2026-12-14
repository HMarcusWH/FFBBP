"""Assemble, elaborate and inventory the isolated DEV59 mathematical edition.

Default execution is static. --native executes the pinned compiler on all 58
staged modules. --saved checks a separately pinned preserved native receipt.
No mode adopts the review edition, modifies the strict library or proves Python.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import check_dev58_math as previous
import check_dev58_math_receipt as previous_receipt

canonical = previous.canonical
require = previous.require
sha = previous.sha
MODULES = ("Arithmetic", "Contraction", "Normalization", "Composition")
SOURCE_HASHES = {
    "Arithmetic": "aad2bbd33d9940d432e381ec9dedda5a9538770210093b1e6ad1244445cc4968",
    "Composition": "82a2e04cf781087a1fa48b9735ffed4c4941a3338a2481eb18ef3a88de2328ff",
    "Contraction": "d5a2ebbb448ae40385ed891dcb4a87bcdba18adcb2b7422eac3b2a0730550c61",
    "Normalization": "d81ac7824117daf4147e4b45767229d88965b21dc9136b2cec0e34aaa5441e71"
}


def named(raw, namespace):
    body = previous.mask(raw.decode())
    require(not re.search(r"\b(sorry|axiom|unsafe|partial|opaque)\b", body),
            "unadmitted proof construction")
    declarations = re.findall(r"^(def|theorem|structure|inductive) (\w+)", body, re.M)
    names = [namespace + "." + name for _, name in declarations]
    require(names and len(set(names)) == len(names), "missing or duplicate declaration")
    commands = re.findall(r"^#print axioms (\S+)$", raw.decode(), re.M)
    require(commands == names, "missing, duplicate or reordered named report")
    expected = "".join(f"'{name}' does not depend on any axioms\n" for name in names).encode()
    return declarations, expected


def checked_source(module, raw, expected):
    require(module in SOURCE_HASHES and sha(raw) == SOURCE_HASHES[module],
            "changed DEV59 proof source: " + module)
    declarations, generated = named(raw, "FFBBP.Dev59" + module)
    require(expected == generated, "changed expected DEV59 report: " + module)
    return declarations


def edition():
    strict, candidate, extras, reports, prior = previous.edition()
    require(prior["candidate_modules"] == 54, "changed inherited edition")
    declarations = {}
    for module in MODULES:
        source = ROOT / f"verification/diagnostics/Dev59{module}.lean.in"
        report = ROOT / f"verification/evidence/DEV59_{module.upper()}_EXPECTED.txt"
        require(source.resolve() == source and report.resolve() == report,
                "redirected DEV59 mathematical input")
        raw, expected = source.read_bytes(), report.read_bytes()
        declarations[module] = Counter(k for k, _ in checked_source(module, raw, expected))
        extras[f"FFBBPDev59/{module}.lean"] = raw
        reports[f"FFBBPDev59/{module}.lean"] = expected
    mapping = {path: sha(raw) for path, raw in sorted((candidate | extras).items())}
    metadata = dict(prior,
        schema="FFBBP_DEV59_MATHEMATICAL_EDITION_V1",
        edition="FFBBP_ABSTRACT_MATH_DEV59_REVIEW_1",
        inherited_edition=prior["edition"],
        inherited_source_map_sha256=prior["candidate_source_map_sha256"],
        inherited_modules=54, inherited_native_constants=2515,
        candidate_modules=len(mapping),
        candidate_source_map=mapping, candidate_source_map_sha256=sha(canonical(mapping)),
        extra_named_reports={path: len(raw.splitlines()) for path, raw in reports.items()},
        extra_explicit_declarations={path: len(previous.source_entries(path, raw.decode()))
                                     for path, raw in extras.items()},
        new_declaration_counts={module: dict(count) for module, count in declarations.items()},
        coverage={"sharp_dobrushin": True, "perturbed_likelihood": True,
                  "finite_mixed_operations": True, "current_marginal_only": True,
                  "upstream_enclosure_proved": False, "resource_guarantee_proved": False},
    )
    require(metadata["candidate_modules"] == 58, "incomplete DEV59 module set")
    return strict, candidate, extras, reports, metadata


def inherited_inventory():
    previous_receipt.check_saved()
    with zipfile.ZipFile(io.BytesIO((ROOT / "verification/evidence/DEV58_MATHEMATICS.zip").read_bytes())) as z:
        rows, modules = previous.read_environment(z.read("candidate-native.jsonl").decode())
    require(len(rows) == 2515 and len(modules) == 54, "changed inherited native inventory")
    return rows


def compare_previous(old, current):
    """Preserve all old candidate constants, including direct proof dependencies."""
    before = {row["name"]: row for row in old}
    inherited = [row for row in current if not row["module"].startswith("FFBBPDev59.")]
    after = {row["name"]: row for row in inherited}
    require(len(before) == len(old) == 2515 and len(after) == len(inherited) and set(before) == set(after),
            "missing, extra or duplicate inherited candidate constants")
    require(before == after, "inherited candidate type/owner/kind/trust/dependency mismatch")


def audit_source(extra=False):
    raw = previous._audit_source(extra).decode()
    if extra:
        anchor = "import FFBBPDev58.Transport\n"
        require(raw.count(anchor) == 1, "changed inherited audit imports")
        raw = raw.replace(anchor, anchor + "".join(f"import FFBBPDev59.{m}\n" for m in MODULES))
        anchor = 'm.toString.startsWith "FFBBPDev58."'
        require(raw.count(anchor) == 1, "changed inherited audit filter")
        raw = raw.replace(anchor, anchor + ' || m.toString.startsWith "FFBBPDev59."')
    return raw.encode()


def native(binary, paths, out):
    strict, candidate, extras, reports, metadata = edition()
    legacy = inherited_inventory()
    version = subprocess.check_output([str(binary), "--version"]).decode().strip()
    require("version 4.35.0," in version and previous.sampling.kit.COMPILER in version,
            "native edition check requires pinned Lean4.35.0")
    paths = [Path(p).resolve() for p in paths if str(p)]
    require(paths and all(p.is_dir() for p in paths), "missing Lean library paths")
    stock = [p for p in paths if (p / "FFBBP.olean").is_file()]
    require(len(stock) == 1, "one stock FFBBP library is required")
    deps = [p for p in paths if not (p / "FFBBP").exists() and not (p / "FFBBP.olean").exists()]
    require(deps and len(deps) < len(paths), "stock project exclusion failed")
    require(not out.exists(), "native output directory must be unused")
    require(all(not p.is_relative_to(out) for p in paths), "output overlaps stock libraries")
    out.mkdir(parents=True)
    work, stock_probe = out / "candidate", out / "stock-probe"
    work.mkdir(); stock_probe.mkdir()
    expected = b"".join((ROOT / "verification/evidence" / name).read_bytes() for name in (
        "BATCH12_27_R3_AXIOM_REPORT.txt", "FINITE_EVIDENCE_STRICT.txt", "BATCH12_45A_OBSERVED_AXIOMS.txt"))
    require(len(expected.splitlines()) == 1102, "incomplete strict named reports")
    (stock_probe / "FFBBP.lean").write_bytes(strict["FFBBP.lean"])
    stock_named = previous._run(binary, stock_probe, paths, "-DwarningAsError=true", "FFBBP.lean")
    require(stock_named == expected, "stock named report mismatch")
    (out / "strict-named.log").write_bytes(stock_named)
    (stock_probe / "Audit.lean").write_bytes(audit_source())
    stock_raw = previous._run(binary, stock_probe, paths, "-DwarningAsError=true", "Audit.lean")
    (out / "strict-native.jsonl").write_bytes(stock_raw)
    stock_rows, stock_modules = previous.read_environment(stock_raw.decode())
    require(len(stock_rows) == 2435 and len(stock_modules) == 51, "stock native inventory mismatch")
    compiled = []
    sources = candidate | extras
    for name in previous._ordered(sources):
        data = sources[name]
        source = work / name
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(data)
        inherited_warning = name == "FFBBP/Foundations/FiniteRareOutlier.lean"
        reference = reports.get(name, expected if name == "FFBBP.lean" else b"")
        if inherited_warning:
            probe = stock_probe / name
            probe.parent.mkdir(parents=True, exist_ok=True)
            probe.write_bytes(strict[name])
            reference = previous._run(binary, stock_probe, paths, name)
            require(reference.count(b"warning:") == 1 and b"rareDenPositive" in reference,
                    "stock linter disposition changed")
        flags = [] if inherited_warning else ["-DwarningAsError=true"]
        output = previous._run(binary, work, [work, *deps], *flags,
                               "-o", source.with_suffix(".olean").relative_to(work), name)
        require(output == reference and source.with_suffix(".olean").is_file(),
                "unexpected candidate compiler output: " + name)
        log = out / "logs" / (name + ".log")
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_bytes(output)
        compiled.append({"module": name, "source_sha256": sha(data), "exit_code": 0,
                         "output_sha256": sha(output)})
        print("DEV59 elaborated " + name, flush=True)
    (work / "Audit.lean").write_bytes(audit_source(True))
    candidate_raw = previous._run(binary, work, [work, *deps], "-DwarningAsError=true", "Audit.lean")
    (out / "candidate-native.jsonl").write_bytes(candidate_raw)
    rows, modules = previous.read_environment(candidate_raw.decode())
    delta = previous.compare_baseline(stock_rows, rows)
    compare_previous(legacy, rows)
    added = [row for row in rows if row["module"].startswith(("FFBBPDev58.", "FFBBPDev59."))]
    new = [row for row in rows if row["module"].startswith("FFBBPDev59.")]
    require(len(modules) == 58 and new, "candidate native module inventory incomplete")
    by_name = {row["user_name"]: row for row in added}
    explicit = [row for name, raw in extras.items() for row in previous.source_entries(name, raw.decode())]
    for module, name, kind, private in explicit:
        row = by_name.get(name)
        require(row and (row["module"], row["kind"], row["private"]) == (module, kind, private),
                "missing or ambiguous new source declaration: " + name)
        require(not row["axioms"] and not row["unsafe"], "new named declaration is not axiom-free: " + name)
    require(all(not row["unsafe"] and not row["axioms"] for row in added),
            "candidate generated constants require additional trust")
    require({name: sha((work / name).read_bytes()) for name in metadata["candidate_source_map"]}
            == metadata["candidate_source_map"], "candidate sources changed during native check")
    result = dict(metadata, native=True, compiler=version, native_exit_code=0,
        compiler_sha256=sha(Path(binary).read_bytes()),
        strict_named_reports=1102, strict_native_constants=2435,
        strict_empty_axioms=sum(not row["axioms"] for row in stock_rows),
        strict_types_owners_kinds_axioms_equal=True,
        inherited_candidate_constants_and_dependencies_equal=True,
        strict_native_sha256=sha(stock_raw), candidate_native_sha256=sha(candidate_raw),
        native_constants=len(rows), extra_native_constants=len(added), new_native_constants=len(new),
        extra_native_empty_axioms=len(added), extra_explicit_declarations_total=len(explicit),
        dependency_changes=delta, compiled_modules=compiled)
    (out / "result.json").write_bytes(json.dumps(result, indent=2, sort_keys=True).encode() + b"\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--native", action="store_true")
    mode.add_argument("--saved", action="store_true")
    parser.add_argument("--lean-bin", type=Path)
    parser.add_argument("--dependency", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.saved:
        require(args.output is None, "saved validation does not write output")
        from dev59_math_receipt import check_saved
        result = check_saved()
    elif args.native:
        require(args.output, "native execution needs --output (unused directory)")
        binary = args.lean_bin or Path(shutil.which("lean") or "")
        paths = args.dependency or [Path(p) for p in os.environ.get("LEAN_PATH", "").split(os.pathsep) if p]
        result = native(binary, paths, args.output.resolve())
    else:
        result = dict(edition()[-1], native=False, native_exit_code=None)
        if args.output:
            require(not args.output.exists(), "output must be unused")
            args.output.write_bytes(json.dumps(result, indent=2, sort_keys=True).encode() + b"\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
