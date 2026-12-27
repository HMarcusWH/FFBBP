"""Run the pinned RE3 twin over tracked Python and a verified maintenance stage.

Use a separate local cache and output for each view. Never publish twin state.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

RE3 = "aeeec0fb397c9024d988d3e2b786302a06c00d27"
V3_SHA = "203ae27b2e0ee8b9ffdcf489a09e03ce349908d717f09c5b56a0d0eaed3e9994"
PACKAGE = ("ffbbp/", "ffbbp_research_reference/")


def digest(mapping):
    return sha256(json.dumps(mapping, sort_keys=True).encode()).hexdigest()


def verified_source(folder):
    inventory = {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
                 for p in folder.rglob("*") if p.is_file()
                 and not {"__pycache__", ".pytest_cache"}.intersection(p.parts)}
    return sha256((json.dumps(inventory, sort_keys=True, indent=2) + "\n").encode()).hexdigest()


def inputs(repo, source, view):
    from v3.twin.build import taken, texts

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo)

    # Read committed source, including tests and build scripts. Require a clean
    # tracked tree and ignore all local products and untracked files.
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("use a clean checkout")
    revision = git("rev-parse", "HEAD").decode().strip()
    paths = sorted(p for p in git("ls-files", "-z").decode().split("\0") if p)
    inventory = dict(revision=revision, tracked=len(paths), tracked_python=sum(p.endswith(".py") for p in paths))
    files = {}
    if view != "package":
        for path in paths:
            if path.endswith(".py"):
                value = taken(path, (repo / path).read_bytes())
                if value is None:
                    raise ValueError("RE3 omitted Python input " + path)
                files[path] = value
    if view != "repository":
        if source is None or not source.is_dir():
            raise ValueError("supply the materialized --source")
        lock = json.loads((repo / "verification/maintenance/source.json").read_bytes())
        identity = verified_source(source)
        if identity != lock["source_sha256"]:
            raise ValueError("stage differs from this checkout's maintenance lock")
        inventory["source_sha256"] = identity
        stage = texts(source)
        if set(stage) != {p.relative_to(source).as_posix() for p in source.rglob("*.py")}:
            raise ValueError("unexpected staged language or missing Python inputs")
        if view == "package":
            files = {k: v for k, v in stage.items() if k.startswith(PACKAGE)}
        else:
            files = {k: v for k, v in files.items() if not k.startswith("runtime/source/")}
            files.update({"runtime/source/" + k: v for k, v in stage.items()})
    if not files:
        raise ValueError("empty input")
    inventory["python_text_sha256"] = digest({n: sha256(v.encode()).hexdigest() for n, v in files.items()})
    return files, inventory


def export(twin, result, folder, inventory):
    from v3.twin.look import gaps, overview, twice

    name = result["codebase"]
    rows = twin.functions(name)
    marks = overview(twin)[name]
    if len(rows) != result["functions"] or len(rows) != marks["functions"]:
        raise ValueError("incomplete function inventory")
    groups = twice(twin, name, "deep")
    places = gaps(twin, name)["places"]
    by_folder = {}
    with (folder / "functions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["path", "line", "function", "mark"])
        for row in rows:
            _, _, function, path, line, _, mark = row[:7]
            writer.writerow([path, line, function, mark])
            part = path.removeprefix("runtime/source/").split("/")[0]
            by_folder.setdefault(part, Counter())[mark] += 1
    summary = dict(re3=RE3, **inventory, files=result["files"], unparsed=result["not parsed"],
                   waiting=result["waiting"], read_this_run=result["read"], seconds=result["seconds"],
                   overview=marks, by_folder=by_folder, duplicate_groups=len(groups), cost_suggestions=len(places))
    for key, data in [("summary", summary), ("duplicates", groups), ("suggestions", places)]:
        (folder / (key + ".json")).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    if result["waiting"] or result["not parsed"]:
        raise ValueError("unfinished RE3 scan")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("re3", "checkout", "cache", "out"):
        parser.add_argument("--" + key, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--source", type=lambda s: Path(s).resolve())
    parser.add_argument("--view", choices=("repository", "overlay", "package"), required=True)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    tool = {p.relative_to(args.re3).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in (args.re3 / "v3").rglob("*.py")}
    if digest(tool) != V3_SHA:
        raise ValueError("RE3 v3 Python files differ from pin " + RE3)
    if args.jobs < 1 or any(p.is_relative_to(args.checkout) for p in (args.cache, args.out)):
        raise ValueError("use positive jobs and external cache and output directories")
    sys.path.insert(0, str(args.re3))
    from v3.twin.build import build
    from v3.twin.store import Twin

    source, inventory = inputs(args.checkout, args.source, args.view)
    inventory["view"] = args.view
    name = "package" if args.view == "package" else "ffbbp"
    label = args.view + "-" + inventory["revision"][:12]
    args.out.mkdir(parents=True, exist_ok=False)
    with Twin(args.cache, make=True) as db:
        start = time.monotonic()
        result = build(db, name, source, label, jobs=args.jobs, everything=True)
        inventory["elapsed_seconds"] = round(time.monotonic() - start, 3)
        export(db, result, args.out, inventory)


if __name__ == "__main__":
    main()
