"""Reconcile two frozen Git trees, scoped inventories and optional compiler evidence."""

import argparse
from collections import Counter
from functools import cache
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = "verification/evidence/"
REGISTER = "verification/register/"
STRICT = "5bc31d47b95be6350804ead655ca6bb9ccb3dc5f"
ANALYTICAL = "266e63fba4c32ea33d66b65f38299153a802cd54"
# The first merge containing the full, reconciled statement and capture records.
# This pin stays separate from the strict proof and analytical source revisions.
REVIEW = "50e147745d674a4ba5f95a2a1259ed15ccfc836d"
CAPTURE = EVIDENCE + "BATCH12_47_REPRODUCTION.json"
LEDGER = EVIDENCE + "BATCH12_46_EVIDENCE_LEDGER.json"
REVIEW_FILES = (CAPTURE, LEDGER,
                REGISTER + "BATCH12_43_44_CORRESPONDENCE.json",
                REGISTER + "BATCH12_46_DECLARATION_EXTENSION.json",
                REGISTER + "BATCH12_46_STATEMENT_RECONCILIATION.json")
SOURCE_SPECS = ("*.lean", "*.olean", "examples/*.py", "lean-toolchain",
                "lakefile.toml", "lake-manifest.json", "mathematics/*.md")
COMPILER = "eb6cafb7290e8bd5f2937522d8d804f58f02bafc"
EDITION = "editions/ABSTRACT_MATH_0.1.0_RC1.md"
RC1 = {"commit": "8bda6958f7176665b29a6768cadeaecba750d493",
       "tree": "49eef0bace5c2a9f7fa98ed5447d5f91920596c4", "paths": 19,
       "ls_tree_sha256": "f5cbeefa2b067cfadf2133e91853a1cb8d2863297d1c8285ceebae467bc8b163"}
PRIMITIVES = {
    "int-primitive-audit.log": "BATCH12_25_R1_INT_PRIMITIVE_AUDIT.txt",
    "fixed-event-primitive-audit.log": "BATCH12_27_R3_FIXED_EVENT_DIAGNOSTIC.txt",
}
# Two upstream probes print types as well as axiom reports. Retain their full
# output identity from the original hosted capture, including those types.
TYPE_PROBES = {
    "AnalyticalDependencies.lean": "17aa594b71d688b420119d994c84d00a518750fe693b9cb9aa5c2d9ff0f023e2",
    "AnalyticalPreflight.lean": "2e3f67f0ffd5a49efcfb25fe456258c4b786344b850ac07fdb825d12d568927f",
}
SUITES = {
    "strict": {"abstract_counterexamples": 126, "finite_evidence_checks": 5, "residual_finite_checks": 3},
    "analytical": {"structural_correspondence_checks": 3, "real_residual_checks": 3,
                   "measure_residual_checks": 2, "strong_law_residual_checks": 3},
}
ROLES = ["strict", "original", "B", "C", "D", "E"]
REPORT = re.compile(r"^'([^']+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])", re.M)


def check(valid, error):
    if not valid:
        raise ValueError(error)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def git(*args, data=None):
    return subprocess.check_output(["git", "--no-replace-objects", *args], input=data, cwd=ROOT)


@cache
def reviewed_bytes(name):
    """The reviewed commit anchors each record independently of the live JSON."""
    return git("show", REVIEW + ":" + name)


def exact_file(root, name, data):
    path = root / name
    check(path.is_file() and path.resolve() == root.resolve() / name and
          path.read_bytes() == data, "changed or missing reviewed input " + name)


def check_checkout(root, strict, names):
    # Compare actual file bytes as well as committed and indexed path sets.
    # This catches a modified theorem with the same name and axiom report.
    expected = {p for p in strict if p.endswith(".lean") or
                (p.startswith("examples/") and p.endswith(".py")) or
                (p.startswith("mathematics/") and p.endswith(".md")) or
                p in ("lean-toolchain", "lakefile.toml", "lake-manifest.json")}
    check(names == expected, "formal input set changed " + str(sorted(names ^ expected)))
    for name in sorted(expected):
        exact_file(root, name, strict[name])
    for name in REVIEW_FILES:
        exact_file(root, name, reviewed_bytes(name))
    return len(expected)


def check_live(strict):
    specs = (*SOURCE_SPECS, *REVIEW_FILES)
    for rev in ("HEAD", "--cached"):
        changed = git("diff", "--no-ext-diff", "--name-only", REVIEW, rev, "--", *specs)
        check(not changed, "reviewed Git inputs changed " + changed.decode(errors="replace"))
    # Do not let a local ignore rule hide a shadow module in a source directory.
    names = git("ls-files", "-z", "--cached", "--others", "--exclude=/.lake/",
                "--exclude=/build/", "--", *SOURCE_SPECS)
    return check_checkout(ROOT, strict, set(names.decode().rstrip("\0").split("\0")))


def frozen(pin):
    """Read regular files directly from Git, without smudge filters or a checkout."""
    rev = pin["commit"]
    check(git("rev-parse", rev + "^{tree}").decode().strip() == pin["tree"], "tree ID")
    inventory = git("ls-tree", "-r", "-z", rev)
    check(sha(inventory) == pin["ls_tree_sha256"], "tree listing digest")
    names = {}
    for entry in inventory.rstrip(b"\0").split(b"\0"):
        meta, name = entry.decode().split("\t", 1)
        mode, kind, oid = meta.split()
        path = PurePosixPath(name)
        check(mode == "100644" and kind == "blob" and name not in names, f"source entry {name}")
        check(not path.is_absolute() and ".." not in path.parts and "\\" not in name, "unsafe path")
        check(not {".git", ".lake", "node_modules", "vendor", "third_party", "dist"}.intersection(path.parts),
              f"separate distribution review required for {name}")
        names[name] = oid
    check(len(names) == pin["paths"], "source count")
    stream = io.BytesIO(git("cat-file", "--batch", data="".join(v + "\n" for v in names.values()).encode()))
    sources = {}
    for name, oid in names.items():
        seen, kind, size = stream.readline().decode().split()
        content = stream.read(int(size))
        check(seen == oid == blob(content) and kind == "blob" and stream.read(1) == b"\n", f"blob {name}")
        sources[name] = content
    check(not stream.read(), "trailing Git output")
    return sources


def source_zip(path, sources):
    """Compare the exact source payload. No extraction or authorization to redistribute."""
    with zipfile.ZipFile(path) as z:
        files = set()
        for item in z.infolist():
            name = item.filename
            mode = stat.S_IFMT(item.external_attr >> 16)
            if item.is_dir():
                check(mode in (0, stat.S_IFDIR) and item.file_size == 0
                      and any(p.startswith(name) for p in sources), f"extra directory {name}")
                continue
            check(name in sources and name not in files and mode in (0, stat.S_IFREG),
                  f"unexpected, repeated or non-file member {name}")
            check(item.file_size == len(sources[name]) and z.read(item) == sources[name], f"source bytes {name}")
            files.add(name)
        check(files == sources.keys(), "missing source members")


def verify_edition(text, files):
    rows = re.findall(r"^\| `([^`]+)` \| (\d+) \| `([a-f0-9]{40})` \|$", text, re.M)
    check(len(rows) == len(files) == 19 and {name for name, _, _ in rows} == files.keys(),
          "RC1 inventory")
    check(RC1["commit"] in text and sum(map(len, files.values())) == 65580, "RC1 baseline")
    for name, size, oid in rows:
        check(len(files[name]) == int(size) and blob(files[name]) == oid, "RC1 member " + name)


def dependencies(manifest, strict, analytical):
    licenses = manifest["source_license_observations"]
    for path in ["lake-manifest.json", "lakefile.toml", "lean-toolchain"]:
        check(strict[path] == analytical[path], f"dependency input {path}")
    locked = json.loads(strict["lake-manifest.json"])["packages"]
    pins = {item["name"]: item["rev"] for item in locked}
    observed = json.loads(strict[EVIDENCE + "BATCH12_36_DEPENDENCY_REVISIONS.json"])
    check(len(locked) == len(pins) == len(observed) == 9, "Lake package count")
    check(all(e["expected"] == e["observed"] == pins[e["name"]] for e in observed)
          and {e["name"] for e in observed} == pins.keys(), "previously observed Lake revisions")
    check(licenses.keys() == pins.keys() | {"lean", "elan", "checkout", "upload-artifact"}, "license rows")
    prior = strict["verification/BATCH12_9_DEPENDENCY_LICENSE_INVENTORY.md"].decode()
    for pkg in locked:
        record = licenses[pkg["name"]]
        check(pkg["type"] == "git" and pkg["url"].removesuffix(".git") == "https://github.com/" + record["repo"]
              and pkg["rev"] == record["rev"], f"package pin {pkg['name']}")
        check(any(record["rev"] in line and record["license_sha"] in line
                  and record["root_license"] in line for line in prior.splitlines()), "historical license join")
    check(licenses["lean"]["rev"] == COMPILER, "Lean source")
    for key, tree in (("strict", strict), ("analytical", analytical)):
        paths = [p for p in tree if p.startswith(".github/workflows/") and
                 (key == "strict" or "analytical" in p)]
        check(len(paths) == (1 if key == "strict" else 5), "workflow set")
        for path in paths:
            workflow = tree[path].decode()
            actions = re.findall(r"uses:\s+(\S+)", workflow)
            expected = [licenses[x]["repo"] + "@" + licenses[x]["rev"] for x in ("checkout", "upload-artifact")]
            check(set(actions) == set(expected) and licenses["elan"]["rev"] in workflow, f"tool pin {path}")
    check(licenses == json.loads(reviewed_bytes(CAPTURE))["source_license_observations"],
          "source license observations changed")


def reports(log):
    return [{"declaration": m[1], "axioms": sorted(s.strip() for s in (m[2] or "").split(",") if s.strip())}
            for m in REPORT.finditer(log.decode())]


def original_output(record, data):
    source = record["source"]
    check(reports(data) == record["reports"], "analytical reports " + source)
    if source in TYPE_PROBES:
        check(sha(data) == TYPE_PROBES[source], "analytical probe " + source)
    else:
        check(not REPORT.sub("", data.decode()).strip(), "unexpected analytical output " + source)


def scope(ledger, strict, analytical):
    ordered = []
    for r in ledger["strict"]["ordered_report_sources"]:
        data = strict[r["path"]]
        check(blob(data) == r["blob"] and len(data.splitlines()) == r["count"], r["path"])
        ordered.append(data)
    named = reports(b"".join(ordered))
    approved = {r["declaration"] for r in named}
    check(len(approved) == len(named) == 1102 and all(not r["axioms"] for r in named), "strict baseline")
    original = json.loads(analytical[ledger["analytical"]["original_manifest"]["path"]])
    review = {}
    upstream = []
    check(len(original["records"]) == 16 and original["compiler_commit"] == COMPILER, "analytical manifest")
    for entry in original["records"]:
        source = analytical["verification/analytical/" + entry["source"]]
        check(sha(source) == entry["source_sha256"], entry["source"])
        for row in entry["reports"]:
            if row["declaration"].startswith("FFBBP"):
                review[row["declaration"]] = row["axioms"]
            else:
                upstream.append(row["declaration"])
    check(len(review) == 96 and len(set(upstream)) == len(upstream) == 11, "original counts")
    for b in ledger["analytical"]["batches"]:
        check(blob(analytical[b["source"]]) == b["source_blob"] and len(b["reports"]) == b["count"], "B–E source")
        for row in b["reports"]:
            review[row["declaration"]] = row["axioms"]
    check(len(review) == 144 and approved.isdisjoint(review), "scoped inventories")
    check(Counter(",".join(a) or "EMPTY" for a in review.values()) == ledger["analytical"]["axiom_distribution"],
          "analytical axiom distribution")
    historical = json.loads(strict[REGISTER + "BATCH12_43_44_CORRESPONDENCE.json"])["analytical_declarations"]
    additions = json.loads(strict[REGISTER + "BATCH12_46_DECLARATION_EXTENSION.json"])["verified_new"]
    mapped = set()
    for e in historical + additions:
        name = e["declaration"]
        if e["acceptance"] == "REVIEW_ONLY":
            check(name in review and review[name] == e["axioms"], name)
            source = analytical[e["source"] if "/" in e["source"] else "verification/analytical/" + e["source"]]
            mapped.add(name)
        else:
            check(name in approved and not e["axioms"], name)
            source = strict[e["source"]]
        check(name.split(".")[-1] in source.decode().splitlines()[e["line"] - 1], "anchor " + name)
    check(mapped == review.keys(), "analytical declaration crosswalk")
    reg = json.loads(strict[REGISTER + "BATCH12_46_STATEMENT_RECONCILIATION.json"])
    rows = reg["historical_groups"] + reg["additional_components"]
    check(len({row["id"] for row in rows}) == 51 and
          Counter(r["current_disposition"] for r in rows) == {"STRICT_SCOPED": 18, "ANALYTICAL_MATCH": 33},
          "statement counts")
    for r in rows:
        finite = r.get("strict_endpoints", []) + r.get("strict_extensions", []) + r["added_strict_endpoints"]
        if "original_strict_endpoint" in r:
            finite.append(r["original_strict_endpoint"])
        analytic = r["analytical_reports"] + r["added_analytical_reports"]
        check(set(finite) <= approved and set(analytic) <= review.keys() and r["current_boundary"]
              and (finite if r["current_disposition"] == "STRICT_SCOPED" else analytic), r["id"])
    return ordered, original


def check_metadata(meta, ledger, strict, analytical):
    check(meta["strict"]["commit"] == ledger["reconciled_main"] == STRICT, "strict pin")
    check(meta["analytical"]["commit"] == ledger["analytical_head"] == ANALYTICAL, "analytical pin")
    merge = ledger["final_reconciliation_merge"]
    check(merge["merge"] == STRICT and merge["pr"] == 52 and merge["conclusion"] == "success"
          and merge["tree_exact_match"] is True, "PR #52 merge record")
    check(merge["tree"] == meta["strict"]["tree"] == git("rev-parse", STRICT + "^2^{tree}").decode().strip()
          and merge["head"] == git("rev-parse", STRICT + "^2").decode().strip(), "PR #52 tree")
    check([a["role"] for a in meta["archives"]] == ROLES, "archive roles")
    check(len({a["artifact"] for a in meta["archives"]}) == len(ROLES), "duplicate archive")
    check(len({a["run"] for a in meta["archives"]}) == len(ROLES), "duplicate run")
    for record in meta["archives"]:
        check(type(record["bytes"]) is int and 0 < record["bytes"] <= 1_000_000 and
              re.fullmatch("sha256:[a-f0-9]{64}", record["digest"]), "artifact metadata")
    strict_run = meta["archives"][0]
    check((strict_run["run"], strict_run["artifact"]) == (merge["run"], merge["native_artifact"])
          and len(strict_run["jobs"]) == 2
          and {job["name"]: job["id"] for job in strict_run["jobs"]} ==
          {"Lean bootstrap": merge["native_job"], "Exact arithmetic examples": merge["python_job"]},
          "PR archive join")
    replays = ledger["final_analytical_post_merge"]
    check(replays["head"] == ANALYTICAL and replays["status_at_capture"] == "SUCCESS"
          and replays["runs"] == [
              dict(id=a["run"], scope=a["role"], status="success", job=a["jobs"][0]["id"],
                   artifact_id=a["artifact"]) for a in meta["archives"] if a["head"] == ANALYTICAL
          ], "replay ledger")
    captured = json.loads(reviewed_bytes(CAPTURE))
    for a, expected in zip(meta["archives"], captured["archives"], strict=True):
        check(a["jobs"] and all(j["conclusion"] == "success" for j in a["jobs"]), "job result")
        # Input equivalence cannot identify a run, job, or artifact. Bind the
        # whole capture, including each C/D head, before using that head in Git.
        check(a == expected, "archive identity changed " + a["role"])
        if a["role"] in ("C", "D"):
            # Cross-check every workflow input used by these older jobs.
            check(not git("diff", "--name-only", a["head"], ANALYTICAL,
                          "--", "lakefile.toml", "lake-manifest.json", "lean-toolchain",
                          f"verification/analytical-residual/Batch12_45{a['role']}.lean",
                          f"verification/analytical-residual/check_batch12_45{a['role'].lower()}.py",
                          f".github/workflows/analytical-residual-{a['role'].lower()}.yml",
                          "examples/" + list(SUITES["analytical"])[ROLES.index(a["role"]) - 2] + ".py"),
                  "older analytical inputs changed")
        else:
            check(a["head"] == (merge["head"] if a["role"] == "strict" else ANALYTICAL), "run head")
    # Keep documentary corrections independent of the frozen mathematical content.
    for name, fields in [("DECLARATION_EXTENSION", ["verified_new", "pending_candidates"]),
                         ("STATEMENT_RECONCILIATION", ["historical_groups", "additional_components", "counts"])]:
        path = REGISTER + "BATCH12_46_" + name + ".json"
        exact_file(ROOT, path, reviewed_bytes(path))
        before, now = json.loads(strict[path]), json.loads(reviewed_bytes(path))
        check(all(now[k] == before[k] for k in fields) and now["reconciled_main"] == STRICT, "register drift")
    check(strict[EDITION] == (ROOT / EDITION).read_bytes(), "changed RC1 document")
    verify_edition(strict[EDITION].decode(), frozen(RC1))
    prior_ledger = json.loads(strict[EVIDENCE + "BATCH12_46_EVIDENCE_LEDGER.json"])
    check(all(ledger[k] == prior_ledger[k] for k in ("strict", "analytical", "completed_E")), "baseline ledger")
    dependencies(meta, strict, analytical)
    check(meta == captured, "reproduction metadata changed")
    check(ledger == json.loads(reviewed_bytes(LEDGER)), "reconciliation ledger changed")


def materialize(directory, files):
    directory.mkdir()
    for name, content in files.items():
        dest = directory / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)


def run(cwd, *cmd):
    result = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise ValueError(f"{cmd} failed in {cwd}\n{result.stdout.decode(errors='replace')[-3000:]}")
    return result.stdout


def python_suites(roots):
    results = {}
    for branch, tests in SUITES.items():
        for filename, count in tests.items():
            output = run(roots[branch], sys.executable, "-I", "-B", "examples/" + filename + ".py")
            check(re.search(rb"Ran " + str(count).encode() + rb" tests? in [0-9.]+s\s+OK\s*$", output),
                  f"unexpected result for {filename}")
            results[filename] = count
    return results


def archives(directory, meta, lake):
    """Only parse complete, byte-identical hosted ZIPs. Never extract user-specified paths."""
    check(meta["archives"] == json.loads(reviewed_bytes(CAPTURE))["archives"], "archive identity changed")
    out = {}
    for record in meta["archives"]:
        path = directory / f"ci{record['run']}.zip"
        check(path.stat().st_size == record["bytes"], f"archive size {path}")
        data = path.read_bytes()
        check("sha256:" + sha(data) == record["digest"], f"archive digest {path}")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            check(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None, f"ZIP integrity {path}")
            check(z.read("lake-manifest.json") == lake, f"lockfile {path}")
            out[record["role"]] = {name: z.read(name) for name in z.namelist()}
    return out


def strict_replay(root, logs, ordered, ledger):
    check(logs["lean-smoke.log"] == b"".join(ordered), "strict order or content")
    check(logs["integrated-extension-report.txt"] == b"".join(ordered[1:]), "strict extension")
    for log, name in PRIMITIVES.items():
        check(logs[log] == (root / EVIDENCE / name).read_bytes(), "primitive diagnostic " + log)
    check((root / EVIDENCE / "BATCH12_45A_EXPECTED_AXIOMS.txt").read_bytes() == ordered[-1],
          "expected extension differs from observations")
    (root / "environment-audit.log").write_bytes(logs["environment-audit.log"])
    (root / "integrated-extension-report.txt").write_bytes(logs["integrated-extension-report.txt"])
    run(root, sys.executable, "-I", "-B", "verification/diagnostics/BATCH12_36_CHECK_ENVIRONMENT.py",
        ".", "environment-audit.log", "environment-summary.json",
        "--extension-report", "integrated-extension-report.txt")
    # This pinned script imports a sibling validator from the same materialized Git tree.
    run(root, sys.executable, "-E", "-s", "-B", "verification/diagnostics/check_batch12_45a_integration.py")
    summary = json.loads((root / "environment-summary.json").read_bytes())
    for name in ["environment-summary.json", "batch12-45a-native-delta.json"]:
        if name in logs:
            check(json.loads(logs[name]) == json.loads((root / name).read_bytes()), name)
    check(summary["by_axiom_class"] == ledger["strict"]["native_axiom_distribution"]
          and summary["explicit_source_matched"] == 1678 and summary["visible_native_constants"] == 2435
          and summary["modules"] == 51 and not summary["unsafe_constants"], "native inventory")
    return {"named": summary["named_count"], "constants": summary["visible_native_constants"],
            "matched_explicit": summary["explicit_source_matched"], "modules": summary["modules"]}


def analytical_replay(root, logs, original, ledger):
    original_logs = logs["original"]
    check(COMPILER.encode() in original_logs["compiler.txt"], "analytical compiler")
    (root / "analytical-logs").mkdir(exist_ok=True)
    for record in original["records"]:
        log = "analytical-logs/" + Path(record["source"]).stem + ".log"
        original_output(record, original_logs[log])
        (root / log).write_bytes(original_logs[log])
    run(root, sys.executable, "-I", "-B", "verification/analytical/check_reports.py")
    for role, batch in zip("BCDE", ledger["analytical"]["batches"], strict=True):
        prefix = "batch12-45" + role.lower()
        part = logs[role]
        check(COMPILER.encode() in part[prefix + "-compiler.txt"], "residual compiler " + role)
        check(reports(part[prefix + "-lean.log"]) == batch["reports"], "residual reports " + role)
        (root / (prefix + "-lean.log")).write_bytes(part[prefix + "-lean.log"])
        run(root, sys.executable, "-I", "-B", f"verification/analytical-residual/check_batch12_45{role.lower()}.py")
        receipt = prefix + "-observed-reports.json"
        if receipt in part:
            check(json.loads(part[receipt]) == json.loads((root / receipt).read_bytes()), receipt)
    return {"review_only": ledger["analytical"]["project_named"], "upstream": original["upstream_checks"]}


def check_toolchain(compiler, lake):
    check(re.fullmatch(rb"Lean \(version 4\.35\.0, [^,\r\n]+, commit " + COMPILER.encode()
                       + rb", Release\)\r?\n?", compiler), "compiler identity")
    expected = f"Lake version 5.0.0-src+{COMPILER[:7]} (Lean version 4.35.0)"
    check(lake.decode().strip() == expected, "Lake identity")


def check_build(data, branch):
    # A previous success followed by a failed command is not a successful build.
    lines = data.decode().splitlines()
    pattern = r"Build completed successfully \([1-9][0-9]* jobs?\)\."
    check(lines and re.fullmatch(pattern, lines[-1]) and
          sum(line.startswith("Build completed successfully") for line in lines) == 1
          and not any(line.startswith(("error:", "Build failed")) for line in lines),
          "build log " + branch)


def check_dependencies(root, lock):
    check((root / "lake-manifest.json").read_bytes() == lock, "changed Lake manifest")
    for dep in json.loads(lock)["packages"]:
        package = root / ".lake/packages" / dep["name"]
        check((package / ".git").exists(), "no Git identity for " + dep["name"])
        actual = run(package, "git", "rev-parse", "HEAD").decode().strip()
        check(actual == dep["rev"] and not run(package, "git", "status", "--porcelain",
                                               "--untracked-files=normal"),
              "dirty or mismatched dependency " + dep["name"])


def compare_native(work, trees, ordered, original, ledger):
    """Check externally produced logs. This cannot establish reviewer independence."""
    review = {}
    for branch, sources in trees.items():
        root = work / branch
        for name, content in sources.items():
            path = root / name
            check(path.resolve() == root.resolve() / name and path.read_bytes() == content,
                  "changed input " + name)
        for folder in ("verification", "FFBBP", "examples"):
            for path in (root / folder).rglob("*"):
                if path.suffix in (".lean", ".olean", ".py"):
                    check(path.relative_to(root).as_posix() in sources, "unexpected input " + str(path))
        compiler = (root / "compiler.txt").read_bytes()
        check_toolchain(compiler, (root / "lake.txt").read_bytes())
        check_dependencies(root, sources["lake-manifest.json"])
        check_build((root / "build.log").read_bytes(), branch)
        if branch == "strict":
            output = {name: (root / name).read_bytes() for name in
                      ("lean-smoke.log", "integrated-extension-report.txt", "environment-audit.log", *PRIMITIVES)}
        else:
            logs = {"original": {"compiler.txt": compiler}}
            for r in original["records"]:
                name = "analytical-logs/" + Path(r["source"]).stem + ".log"
                logs["original"][name] = (root / name).read_bytes()
            for role in "BCDE":
                prefix = "batch12-45" + role.lower()
                log = prefix + "-lean.log"
                logs[role] = {log: (root / log).read_bytes(), prefix + "-compiler.txt": compiler}
        with tempfile.TemporaryDirectory() as workdir:
            temp = Path(workdir) / branch
            materialize(temp, sources)
            if branch == "strict":
                review[branch] = strict_replay(temp, output, ordered, ledger)
            else:
                review[branch] = analytical_replay(temp, logs, original, ledger)
    return review


def inputs():
    meta = json.loads(reviewed_bytes(CAPTURE))
    ledger = json.loads(reviewed_bytes(LEDGER))
    check(meta["strict"]["commit"] == STRICT and meta["analytical"]["commit"] == ANALYTICAL, "commit pair")
    trees = {key: frozen(meta[key]) for key in SUITES}
    check_live(trees["strict"])
    check_metadata(meta, ledger, **trees)
    ordered, original = scope(ledger, **trees)
    return meta, ledger, trees, ordered, original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", action="store_true", help="execute all seven pinned example suites")
    parser.add_argument("--archives", type=Path, help="directory with the six unmodified workflow ZIPs")
    parser.add_argument("--source-zip", type=Path, help="verify a source ZIP against the strict Git payload")
    parser.add_argument("--installed", action="store_true", help="check the live Lean, Lake and resolved packages")
    parser.add_argument("--prepare-native", type=Path, help="populate a new directory with both source trees")
    parser.add_argument("--compare-native", type=Path, help="check the outputs of the reviewer build script")
    parser.add_argument("--review-sheet", type=Path, help="write a blank, statement-by-statement review form")
    args = parser.parse_args()
    meta, ledger, trees, ordered, original = inputs()
    result = {"scope": "PINNED_GIT_INPUTS", "strict": STRICT, "analytical": ANALYTICAL,
              "review_baseline": REVIEW, "live_inputs_match": True,
              "rc1_files": RC1["paths"],
              "lake_packages": 9, "source_license_records": 13, "statement_rows": 51,
              "fresh_native_run": False, "independent_review": False, "release_authorized": False}
    if args.prepare_native:
        args.prepare_native.mkdir()
        for branch, sources in trees.items():
            materialize(args.prepare_native / branch, sources)
        result["review_inputs_written"] = True
    if args.installed:
        check_toolchain(run(ROOT, "lean", "--version"), run(ROOT, "lake", "--version"))
        for path in ("lean-toolchain", "lakefile.toml"):
            check((ROOT / path).read_bytes() == trees["strict"][path], "changed setup " + path)
        check_dependencies(ROOT, trees["strict"]["lake-manifest.json"])
        result["installed_packages_checked"] = 9
    if args.compare_native:
        result["submitted_native_outputs"] = compare_native(args.compare_native, trees, ordered, original, ledger)
    if args.source_zip:
        source_zip(args.source_zip, trees["strict"])
        result["strict_source_zip"] = sha(args.source_zip.read_bytes())
    if args.python or args.archives:
        with tempfile.TemporaryDirectory() as work:
            roots = {role: Path(work) / role for role in trees}
            for role, files in trees.items():
                materialize(roots[role], files)
            if args.python:
                result["python"] = python_suites(roots)
            if args.archives:
                logs = archives(args.archives, meta, trees["strict"]["lake-manifest.json"])
                check(logs["strict"]["lean-build.log"].rstrip().endswith(b"Build completed successfully (210 jobs)."),
                      "archived strict build")
                result["hosted_strict"] = strict_replay(roots["strict"], logs["strict"], ordered, ledger)
                result["hosted_analytical"] = analytical_replay(roots["analytical"], logs, original, ledger)
                result["hosted_zips"] = len(logs)
    if args.review_sheet:
        reg = json.loads(trees["strict"][REGISTER + "BATCH12_46_STATEMENT_RECONCILIATION.json"])
        form = {"scope": result, "reviewer": None, "independence": None, "environment": None,
                "evidence_digests": [], "rows": []}
        for row in reg["historical_groups"] + reg["additional_components"]:
            form["rows"].append({"record": row, "hypotheses_checked": None, "counterexamples": None,
                                 "review_disposition": None, "reasons": None})
        with args.review_sheet.open("x", encoding="utf-8") as output:
            json.dump(form, output, ensure_ascii=False, indent=2)
            output.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
