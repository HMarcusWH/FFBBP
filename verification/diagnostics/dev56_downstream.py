"""Rebuild the shorter sampling proofs and their importers outside the strict tree.

Run under lake env after the stock Lean smoke test and native inventory.
No project build products are visible on the candidate's Lean search path.
"""
from __future__ import annotations

import graphlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import optimize51 as sampling
from BATCH12_36_CHECK_ENVIRONMENT import read_environment

kit = sampling.kit
ROOT = kit.ROOT
AUDIT = HERE / "BATCH12_36_ENVIRONMENT_AUDIT.lean"


def staged_sources(strict):
    files = {path: data for path, data in strict.items() if path.endswith(".lean")
             and (path == "FFBBP.lean" or path.startswith("FFBBP/"))}
    files[sampling.SOURCE], _ = sampling.generate(files[sampling.SOURCE])
    paths = {path[:-5].replace("/", "."): path for path in files}
    graph = {m: set(re.findall(r"^(?:public )?import (FFBBP[.\w]+)", files[path].decode(), re.M))
             for m, path in paths.items()}
    ordered = list(graphlib.TopologicalSorter(graph).static_order())
    kit.check(len(ordered) == len(paths) == 51 and ordered[-1] == "FFBBP", "unexpected module graph")
    affected = {sampling.SOURCE[:-5].replace("/", ".")}
    for module in ordered:
        if graph[module] & affected:
            affected.add(module)
    kit.check(len(affected) == 29 and "FFBBP" in affected, "downstream graph changed")
    return {paths[m]: files[paths[m]] for m in ordered}, sorted(affected)


def lean(binary, work, paths, *args, stock_warning=False):
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, paths)))
    flags = [] if stock_warning else ["-DwarningAsError=true"]
    run = subprocess.run([binary, *flags, *args], cwd=work, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if run.returncode:
        sys.stderr.buffer.write(run.stdout)
        run.check_returncode()
    return run.stdout


def rebuild(binary, stock, scratch, files, expected, original_inventory):
    work = scratch / "candidate"
    stock_probe = scratch / "stock-probe"
    work.mkdir()
    stock_probe.mkdir()
    kit.check(all(not p.is_relative_to(scratch) for p in stock), "stock path overlaps staged build")
    # Exclude the entire stock project directory. Resolving all paths before
    # changing cwd preserves relative Lake entries for the pinned packages.
    deps = [p for p in stock if not (p / "FFBBP").exists() and not (p / "FFBBP.olean").exists()]
    kit.check(len(deps) < len(stock), "missing stock FFBBP library")
    isolated = [work, *deps]
    for name, data in files.items():
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        target = path.with_suffix(".olean")
        # The frozen module has one defProp linter warning. Require exactly
        # the same output on both paths. All other warnings are errors.
        inherited = name == "FFBBP/Foundations/FiniteRareOutlier.lean"
        reference = expected if name == "FFBBP.lean" else b""
        if inherited:
            (stock_probe / name).parent.mkdir(parents=True)
            (stock_probe / name).write_bytes(data)
            reference = lean(binary, stock_probe, stock, name, stock_warning=True)
            kit.check(reference.count(b"warning:") == 1 and b"rareDenPositive" in reference,
                      "stock linter inventory changed")
        out = lean(binary, work, isolated, "-o", target.relative_to(work), name,
                   stock_warning=inherited)
        kit.check(target.is_file() and out == reference, "unexpected elaboration output in " + name)
    audit = work / "Audit.lean"
    audit.write_bytes(AUDIT.read_bytes())
    candidate_inventory = lean(binary, work, isolated, audit.name)
    kit.check(candidate_inventory == original_inventory, "native constants or axiom reports changed")
    rows, modules = read_environment(candidate_inventory.decode())
    kit.check(len(modules) == len(files) and len(rows) == 2435, "incomplete native audit")

    # Compare the elaborated kernel types in the same compiler, including
    # private and generated declarations. Keep proof bodies out of this test.
    marker = '("unsafe", toJson ci.isUnsafe),'
    probe = audit.read_text()
    kit.check(probe.count(marker) == 1, "unexpected native audit template")
    audit.write_text(probe.replace(marker, marker + '\n      ("type", toJson (reprStr ci.type)),'))
    (stock_probe / audit.name).write_bytes(audit.read_bytes())
    original_types = lean(binary, stock_probe, stock, audit.name)
    candidate_types = lean(binary, work, isolated, audit.name)
    kit.check(candidate_types == original_types, "native type inventory changed")
    typed, _ = read_environment(candidate_types.decode())
    kit.check(len(typed) == len(rows) and all(r.get("type") for r in typed), "missing native types")
    return dict(native_constants=len(rows), empty_axioms=sum(not r["axioms"] for r in rows),
                environment_sha256=kit.sha(candidate_inventory),
                typed_environment_sha256=kit.sha(candidate_types),
                named_reports=len(expected.splitlines()), named_reports_sha256=kit.sha(expected))


def main():
    kit.check_toolchain(kit.run(ROOT, "lean", "--version"), kit.run(ROOT, "lake", "--version"))
    _, _, trees, ordered, _ = kit.inputs()
    files, affected = staged_sources(trees["strict"])
    expected = b"".join(ordered)
    kit.check((ROOT / "lean-smoke.log").read_bytes() == expected, "stock smoke mismatch")
    original = (ROOT / "environment-audit.log").read_bytes()
    stock = [Path(p).resolve() for p in os.environ["LEAN_PATH"].split(os.pathsep) if p]
    # Use the already selected binary directly outside the elan project.
    binary = Path(kit.run(ROOT, "lean", "--print-prefix").decode().strip()) / "bin/lean"
    with tempfile.TemporaryDirectory(prefix="ffbbp-downstream-") as tmp:
        work = Path(tmp).resolve()
        kit.check(not work.is_relative_to(ROOT), "use an external temporary directory")
        result = rebuild(binary, stock, work, files, expected, original)
    print(json.dumps(dict(result, baseline=kit.STRICT, candidate_sha256=kit.sha(files[sampling.SOURCE]),
                          rebuilt_modules=len(files), affected_modules=affected,
                          downstream_modules=len(affected) - 1, compiler=kit.COMPILER,
                          admitted=False, independent_acceptance=False, release_authorized=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
