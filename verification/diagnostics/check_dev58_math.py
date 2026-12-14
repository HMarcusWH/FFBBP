"""Assemble and check an isolated DEV58 mathematical review edition.

Run static checks with Python alone. Run native checks under ``lake env``
after building the frozen library. --lean-bin and repeated --dependency
arguments support an existing, separately installed pinned compiler.
Neither mode edits the accepted library or admits the review edition.
"""
from __future__ import annotations

import argparse
from collections import Counter
import graphlib
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import optimize51 as sampling
import check_dev56_partition as partition
from BATCH12_36_CHECK_ENVIRONMENT import read_environment, source_entries, mask

spec = importlib.util.spec_from_file_location("dev58_extensions", HERE.parent / "extensions/check.py")
extensions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extensions)

TRANSPORT_SHA256 = "5ddbd0fad39860fc4eb25e2528cc0ce7a3372dbdbb1ac275b010c92e5596e602"
SOURCE_PATH = "verification/diagnostics/Dev58Transport.lean.in"
EXPECTED_PATH = "verification/evidence/DEV58_TRANSPORT_EXPECTED.txt"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def named(raw, namespace):
    body = mask(raw.decode())
    require(not re.search(r"\b(sorry|axiom|unsafe|partial|opaque)\b", body),
            "unadmitted proof construction")
    declarations = re.findall(r"^(def|theorem) (\w+)", body, re.M)
    names = [namespace + "." + name for _, name in declarations]
    require(len(names) == len(set(names)) and names, "invalid source inventory")
    commands = re.findall(r"^#print axioms (\S+)$", raw.decode(), re.M)
    require(commands == names, "missing, duplicate or reordered named report")
    expected = "".join(f"'{name}' does not depend on any axioms\n" for name in names).encode()
    return declarations, expected


def checked_transport(raw, expected):
    require(sha(raw) == TRANSPORT_SHA256, "changed DEV58 transport source")
    declarations, generated = named(raw, "FFBBP.Dev58Transport")
    require(Counter(k for k, _ in declarations) == {"theorem": 12, "def": 2},
            "changed DEV58 declaration counts")
    require(expected == generated, "changed expected DEV58 report")
    return declarations


def edition():
    extension_source, extension_expected = extensions.check_sources()
    partition_source, partition_expected = partition.inventory()
    transport_path = ROOT / SOURCE_PATH
    expected_path = ROOT / EXPECTED_PATH
    require(transport_path.resolve() == transport_path and expected_path.resolve() == expected_path,
            "redirected DEV58 input")
    transport_source = transport_path.read_bytes()
    transport_expected = expected_path.read_bytes()
    checked_transport(transport_source, transport_expected)
    strict = {p.relative_to(ROOT).as_posix(): p.read_bytes()
              for p in (ROOT / "FFBBP").rglob("*.lean")}
    strict["FFBBP.lean"] = (ROOT / "FFBBP.lean").read_bytes()
    require(len(strict) == 51, "incomplete strict source set")
    replacement, details = sampling.generate(strict[sampling.SOURCE])
    candidate = dict(strict)
    candidate[sampling.SOURCE] = replacement
    extras = {
        "FFBBPDev58/Extensions.lean": extension_source,
        "FFBBPDev58/Partition.lean": partition_source,
        "FFBBPDev58/Transport.lean": transport_source,
    }
    reports = {
        "FFBBPDev58/Extensions.lean": extension_expected,
        "FFBBPDev58/Partition.lean": partition_expected,
        "FFBBPDev58/Transport.lean": transport_expected,
    }
    source_inventory = {name: sha(raw) for name, raw in sorted({**candidate, **extras}.items())}
    original_inventory = {name: sha(raw) for name, raw in sorted(strict.items())}
    metadata = {
        "schema": "FFBBP_DEV58_MATHEMATICAL_EDITION_V1",
        "edition": "FFBBP_ABSTRACT_MATH_DEV58_REVIEW_1",
        "status": "REVIEW_CANDIDATE",
        "strict_baseline_commit": sampling.kit.STRICT,
        "strict_source_map_sha256": sha(canonical(original_inventory)),
        "strict_modules": 51,
        "candidate_modules": 54,
        "sampling_replacement_sha256": sha(replacement),
        "sampling_replacement_bodies": sorted(sampling.BODIES),
        "sampling_public_headers": len(sampling.headers(replacement.decode())),
        "candidate_source_map": source_inventory,
        "candidate_source_map_sha256": sha(canonical(source_inventory)),
        "extra_named_reports": {name: len(raw.splitlines()) for name, raw in reports.items()},
        "extra_explicit_declarations": {
            name: len(source_entries(name, raw.decode())) for name, raw in extras.items()},
        "admitted": False,
        "strict_default_replaced": False,
        "python_implementation_proved": False,
        "continuous_model_certified": False,
        "independent_acceptance": False,
        "release_authorized": False,
    }
    return strict, candidate, extras, reports, metadata


def _run(binary, work, paths, *args):
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, paths)))
    run = subprocess.run([str(binary), *map(str, args)], cwd=work, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    if run.returncode:
        sys.stderr.buffer.write(run.stdout)
        raise ValueError(f"Lean invocation exited {run.returncode}: {args}")
    return run.stdout


def _audit_source(extra=False):
    raw = (HERE / "BATCH12_36_ENVIRONMENT_AUDIT.lean").read_text()
    raw = raw.replace('import FFBBP\n', 'import FFBBP\n' + (
        'import FFBBPDev58.Extensions\nimport FFBBPDev58.Partition\nimport FFBBPDev58.Transport\n'
        if extra else ''))
    raw = raw.replace('m.toString.startsWith "FFBBP."',
                      'm.toString.startsWith "FFBBP." || m.toString.startsWith "FFBBPDev58."')
    marker = '("unsafe", toJson ci.isUnsafe),'
    require(raw.count(marker) == 1, "changed base audit template")
    raw = raw.replace(marker, marker + '\n      ("type", toJson (reprStr ci.type)),\n'
        '      ("value_dependencies", toJson (((ci.value? (allowOpaque := true)).map '
        '(fun v => (v.getUsedConstants.qsort Name.lt).map Name.toString)).getD #[])),')
    return raw.encode()


def _ordered(files):
    paths = {name[:-5].replace("/", "."): name for name in files}
    graph = {module: set(re.findall(r"^(?:public )?import ((?:FFBBP|FFBBPDev58)[.\w]*)",
                                    files[path].decode(), re.M))
             for module, path in paths.items()}
    ordered = list(graphlib.TopologicalSorter(graph).static_order())
    require(set(ordered) == set(paths), "incomplete local module graph")
    return [paths[module] for module in ordered]


def compare_baseline(stock, candidate):
    """All kernel types, owners, kinds, flags and axiom lists must agree.

    Proof dependencies are compared separately rather than hidden by the
    type comparison. This allows exactly the selected sampling bodies.
    """
    def key(row):
        return {k: v for k, v in row.items() if k != "value_dependencies"}
    original = {r["name"]: r for r in stock}
    revised = {r["name"]: r for r in candidate if r["module"] == "FFBBP" or r["module"].startswith("FFBBP.")}
    require(len(original) == len(stock) == 2435 and set(original) == set(revised),
            "missing, extra or duplicate strict constants")
    require(all(key(original[n]) == key(revised[n]) for n in original),
            "strict native type/owner/kind/axiom mismatch")
    delta = []
    for name in sorted(original):
        before, after = original[name]["value_dependencies"], revised[name]["value_dependencies"]
        if before != after:
            require(original[name]["module"] == "FFBBP.Foundations.SamplingArithmetic" and
                    name in {"FFBBP.SamplingArithmetic." + x for x in sampling.BODIES},
                    "unreviewed dependency change outside selected proof bodies")
            delta.append({"name": name, "removed": sorted(set(before) - set(after)),
                          "added": sorted(set(after) - set(before))})
    return delta


def native(binary, paths, out):
    strict, candidate, extras, reports, metadata = edition()
    version = subprocess.check_output([str(binary), "--version"]).decode().strip()
    require("version 4.35.0," in version and sampling.kit.COMPILER in version,
            "native edition check requires the pinned Lean 4.35.0 compiler")
    paths = [Path(p).resolve() for p in paths if str(p)]
    require(paths and all(p.is_dir() for p in paths), "missing Lean library paths")
    project_paths = [p for p in paths if (p / "FFBBP.olean").is_file()]
    require(len(project_paths) == 1, "one stock FFBBP library is required")
    deps = [p for p in paths if not (p / "FFBBP").exists() and not (p / "FFBBP.olean").exists()]
    require(deps and len(deps) < len(paths), "stock project exclusion failed")
    require(not out.exists(), "native output directory must be unused")
    out.mkdir(parents=True)
    work = out / "candidate"
    stock_probe = out / "stock-probe"
    work.mkdir(); stock_probe.mkdir()
    require(all(not p.is_relative_to(out) for p in paths), "output overlaps stock libraries")
    expected = b"".join((ROOT / "verification/evidence" / name).read_bytes() for name in (
        "BATCH12_27_R3_AXIOM_REPORT.txt", "FINITE_EVIDENCE_STRICT.txt", "BATCH12_45A_OBSERVED_AXIOMS.txt"))
    require(len(expected.splitlines()) == 1102, "incomplete strict named reports")
    (stock_probe / "FFBBP.lean").write_bytes(strict["FFBBP.lean"])
    stock_named = _run(binary, stock_probe, paths, "-DwarningAsError=true", "FFBBP.lean")
    require(stock_named == expected, "stock named report mismatch")
    (out / "strict-named.log").write_bytes(stock_named)
    (stock_probe / "Audit.lean").write_bytes(_audit_source())
    stock_raw = _run(binary, stock_probe, paths, "-DwarningAsError=true", "Audit.lean")
    (out / "strict-native.jsonl").write_bytes(stock_raw)
    stock_rows, stock_modules = read_environment(stock_raw.decode())
    require(len(stock_rows) == 2435 and len(stock_modules) == 51, "stock native inventory mismatch")
    compile_records = []
    for name in _ordered({**candidate, **extras}):
        data = (candidate | extras)[name]
        source = work / name
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(data)
        inherited = name == "FFBBP/Foundations/FiniteRareOutlier.lean"
        reference = reports.get(name, expected if name == "FFBBP.lean" else b"")
        if inherited:
            probe = stock_probe / name
            probe.parent.mkdir(parents=True, exist_ok=True)
            probe.write_bytes(strict[name])
            reference = _run(binary, stock_probe, paths, name)
            require(reference.count(b"warning:") == 1 and b"rareDenPositive" in reference,
                    "stock linter disposition changed")
        flags = [] if inherited else ["-DwarningAsError=true"]
        output = _run(binary, work, [work, *deps], *flags, "-o", source.with_suffix(".olean").relative_to(work), name)
        require(output == reference and source.with_suffix(".olean").is_file(),
                "unexpected candidate compiler output: " + name)
        log = out / "logs" / (name + ".log")
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_bytes(output)
        compile_records.append({"module": name, "source_sha256": sha(data), "exit_code": 0,
                                "output_sha256": sha(output)})
        print("DEV58 elaborated " + name, flush=True)
    (work / "Audit.lean").write_bytes(_audit_source(True))
    candidate_raw = _run(binary, work, [work, *deps], "-DwarningAsError=true", "Audit.lean")
    (out / "candidate-native.jsonl").write_bytes(candidate_raw)
    rows, modules = read_environment(candidate_raw.decode())
    delta = compare_baseline(stock_rows, rows)
    added = [r for r in rows if r["module"].startswith("FFBBPDev58.")]
    require(len(modules) == 54 and added, "candidate module inventory incomplete")
    by_name = {r["user_name"]: r for r in added}
    explicit = [row for name, raw in extras.items() for row in source_entries(name, raw.decode())]
    for module, name, kind, private in explicit:
        row = by_name.get(name)
        require(row and (row["module"], row["kind"], row["private"]) == (module, kind, private),
                "missing or ambiguous new source declaration: " + name)
        require(not row["axioms"] and not row["unsafe"], "new named declaration is not axiom-free: " + name)
    require(all(not r["unsafe"] and not r["axioms"] for r in added),
            "candidate generated constants require additional trust")
    require({name: sha((work / name).read_bytes()) for name in metadata["candidate_source_map"]}
            == metadata["candidate_source_map"], "candidate sources changed during native check")
    result = dict(metadata, native=True, compiler=version, native_exit_code=0,
        compiler_sha256=sha(Path(binary).read_bytes()),
        strict_named_reports=1102, strict_native_constants=2435,
        strict_empty_axioms=sum(not r["axioms"] for r in stock_rows),
        strict_types_owners_kinds_axioms_equal=True,
        strict_native_sha256=sha(stock_raw), candidate_native_sha256=sha(candidate_raw),
        native_constants=len(rows), extra_native_constants=len(added),
        extra_native_empty_axioms=len(added), extra_explicit_declarations_total=len(explicit),
        dependency_changes=delta, compiled_modules=compile_records)
    (out / "result.json").write_bytes(json.dumps(result, indent=2, sort_keys=True).encode() + b"\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--lean-bin", type=Path)
    parser.add_argument("--dependency", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.native:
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
