"""Reconcile the public claim families with the original 74 decisions and their test examples."""
import argparse
import ast
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "dev61"))
import audit

REVISION = "b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433"
AUDIT = "8c27c2d6378b9e5c8abad3742e787603880e603c9acdfb2da4c7fa2a1286e72b"
OUTSIDE = "B009 B012 B013 B014 B015 B020 B022 B024 B028 B029 B032 B033 B039 B060".split()
SCOPES = {"scoped": 42, "control": 19, "component record": 6, "no matching execution": 2, "DEV62": 5}
# These are references to separate procedures. Running the named examples never
# promotes a procedure reference into a new execution or independent acceptance.
PROCEDURES = {
    "@build": ("verification/dev61/distribution.py", "Wheel, cold installation and software inventory"),
    "@native": ("verification/dev61/native/README.md", "Two campaigns of 272 identities each with restricted inputs"),
    "@journals": ("verification/dev61/journals.py", "Fresh synthetic journals and prepared-state checks"),
    "@linux": ("verification/dev61/host.py", "Ten Linux host checks and one container refusal"),
    "@gp": ("runtime/source/tests/test_u06_gp_graph_contract.py", "GP and graph contract suite"),
    "@optional": (".github/workflows/engineering.yml", "Optional CPU environment, distinct from the native campaigns"),
    "@certificates": ("verification/dev61/certificates/replay.py", "Seven arithmetic reviews and 52 refusal checks"),
    "@audit": ("verification/dev61/audit.py", "Original programme and graph"),
    "@census": ("verification/dev61/census.py", "Identity join, with nonpublic inputs for restored runs"),
}
SEARCH = ("runtime/source/tests", "runtime/tests", "verification/dev60/science",
          "verification/dev60/native", "verification/dev61/tests")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    item = ROOT / path
    require(".." not in item.parts and item.is_file() and not item.is_symlink() and item.resolve().is_relative_to(ROOT)
            and item.relative_to(ROOT).as_posix() == path, f"invalid evidence path {path}")
    return sha256(item.read_bytes()).hexdigest()


def rows(file):
    with (HERE / file).open(encoding="utf-8", newline="") as src:
        items = list(csv.DictReader(src, delimiter="\t"))
    require(all(None not in row and all(row.values()) for row in items), file + " field missing")
    return items


def example(selector):
    if selector.startswith("@"):
        path, scope = PROCEDURES[selector]
        return dict(path=path, sha256=digest(path), procedure=scope)
    module, *names = selector.split("::")
    require(module.startswith("test_") and module.isidentifier() and len(names) in (1, 2)
            and names[-1].startswith("test_"), selector)
    paths = [f"{folder}/{module}.py" for folder in (SEARCH[-1:] if module == "test_bounds" else SEARCH) if (ROOT / folder / (module + ".py")).is_file()]
    require(len(paths) == 1, selector + " module count " + str(len(paths)))
    path = paths[0]
    tree = ast.parse((ROOT / path).read_bytes())
    for name in names:
        nodes = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))
                 and node.name == name]
        require(len(nodes) == 1, selector + " declaration")
        tree = nodes[0]
    require(isinstance(tree, ast.FunctionDef), selector)
    return dict(path=path, sha256=digest(path), line=tree.lineno, test="::".join(names))


def selection(table):
    selectors = {s for r in table if r["examples"] != "-" for s in r["examples"].split(",")}
    require(len(selectors) == 118 and set(PROCEDURES) <= selectors, "example inventory")
    return {s: example(s) for s in sorted(selectors)}


def outside_b068(tasks):
    """Traverse original build edges alone, then require closure on all added edges."""
    by_id = {r["id"]: r for r in tasks}

    def ancestors(*keys):
        pending, seen = ["B068"], set()
        while pending:
            key = pending.pop()
            if key not in seen:
                seen.add(key)
                for field in keys:
                    pending.extend(by_id[key][field])
        return seen - {"B068"}

    require(set(by_id) == audit.IDS and len(tasks) == len(by_id), "decision inventory")
    old = ancestors("original_dependencies")
    missing = sorted(k for k in by_id if k.startswith("B") and k != "B068" and k not in old)
    require(missing == OUTSIDE, "original B068 dependencies")
    require(ancestors("original_dependencies", "additional_dependencies") == audit.IDS - {"B068"},
            "integrated dependencies")
    return missing


def requirements(report, table):
    require([r["id"] for r in table] == sorted(audit.IDS), "review ID inventory")
    require(Counter(r["scope"] for r in table) == SCOPES, "engineering scope")
    mapping = {r["id"]: r for r in table}
    items = []
    for pos, original in enumerate(report["tasks"]):
        code = original["id"]
        review = mapping[code]
        examples = [] if review["examples"] == "-" else review["examples"].split(",")
        require(len(examples) == len(set(examples)), code + " duplicate example")
        scope = review["scope"]
        require((scope == "no matching execution") == (code in ("B044", "B045"))
                and (scope == "DEV62") == ("B062" <= code <= "B066")
                and bool(examples) == (scope in {"scoped", "component record", "control"}),
                code + " unsupported scope")
        require(original["independent_acceptance"] is False and original["status"] == audit.OPEN,
                code + " decision")
        task = {k: original[k] for k in (
            "id", "title", "original_exit", "original_dependencies", "additional_dependencies",
            "status", "independent_acceptance", "authority", "math", "gates")}
        # Resolve actions in the immutable public register. Reference the exact text
        # rather than invent a pass per action from one requirement-level example.
        task["subtasks"] = []
        for j, sub in enumerate(original["subtasks"]):
            require(sub["id"] == f"{code}.{j + 1}" and sub["sequence"] == j + 1, code + " subtask order")
            task["subtasks"].append(dict(id=sub["id"], pointer=f"/tasks/{pos}/subtasks/{j}",
                                         action_sha256=sha256(sub["action"].encode()).hexdigest()))
        require(len(task["subtasks"]) == 5, code + " subtasks")
        task.update(engineering_scope=scope, observation=review["observation"],
                    remaining=review["remaining"], examples=examples)
        items.append(task)
    return sorted(items, key=lambda x: x["id"])


def claims(table):
    require([r["id"] for r in table] == [f"C{i:02}" for i in range(1, 51)], "claim ID inventory")
    items = []
    for row in table:
        ids = row["requirements"].split()
        sources = row["sources"].split()
        require(row["kind"] in {"Record", "Derivation", "Lean", "Control", "Contract", "Design", "Aggregate"},
                row["id"] + " category")
        require(ids and len(ids) == len(set(ids)) and set(ids) <= audit.IDS, row["id"] + " requirement")
        require(sources and len(sources) == len(set(sources)) and row["claim"].strip()
                and row["limitation"].strip(), row["id"] + " scope")
        items.append(dict(row, requirements=ids, sources={p: digest(p) for p in sources},
                          independent_acceptance=False, review="PENDING_INDEPENDENT_REVIEW"))
    return items


def claim_table(items):
    lines = ["# Scientific claims and limits", "",
             "Generated from [families.tsv](families.tsv). [Evidence hashes](claims.json) bind each "
             "row to its sources. All 50 families await independent review. The [register guide](README.md) "
             "explains the evidence types. The [requirement index](REQUIREMENTS.md) lists the original decisions.",
             "", "| Family | Result or condition | Limit | Evidence |", "|---|---|---|---|"]
    for row in items:
        links = " · ".join(f"[{Path(p).name}](../../{p})" for p in row["sources"])
        lines.append(f'| **{row["id"]}** {row["domain"]} | {row["claim"]} | {row["limitation"]} '
                     f'| {row["kind"]} · {links} |')
    return "\n".join(lines) + "\n"


def review_table(items, examples):
    lines = ["# Requirement review", "",
             "All 74 decisions remain open. The scope column describes the DEV61 observations. "
             "An example can inform several rows. The [register guide](README.md) explains the categories. "
             "[Original exits and subtask references](requirements.json) remain separate from this assessment.",
             "", "A dagger marks a build requirement outside the original B068 dependency chain. "
             "Test links give declaration line numbers. Named links describe additional procedures whose "
             "execution is separate from the [public replay](replay.py).", "",
             "| Requirement | DEV61 scope | Observation | Outstanding review | Evidence |", "|---|---|---|---|---|"]
    for task in items:
        links = []
        for selector in task["examples"]:
            item = examples[selector]
            if "procedure" in item:
                label = selector[1:]
            else:
                label = f'test L{item["line"]}'
            section = f'#L{item["line"]}' if "line" in item else ""
            links.append(f'[{label}](../../{item["path"]}{section})')
        mark = " †" if task["id"] in OUTSIDE else ""
        lines.append(f'| **{task["id"]}**{mark} {task["title"]} | {task["engineering_scope"]} '
                     f'| {task["observation"]} | {task["remaining"]} | {" · ".join(links) or "—"} |')
    return "\n".join(lines) + "\n"


def render():
    report = audit.render()
    require(sha256(audit.encode(report)).hexdigest() == AUDIT, "DEV61 programme audit changed")
    table = rows("review.tsv")
    req = requirements(report, table)
    families = claims(rows("families.tsv"))
    examples = selection(table)
    common = dict(source_revision=REVISION, release_authorized=False, independent_acceptances=0)
    law = "runtime/records/programme.json"
    decisions = dict(common, schema="FFBBP_DEV62_REQUIREMENTS_V1", programme=law,
                     programme_sha256=digest(law), review_sha256=digest("verification/dev62/review.tsv"),
                     edition_source_sha256=report["edition_source_sha256"], audit_sha256=AUDIT,
                     requirements=req, examples=examples, profiles=report["profiles"])
    record = dict(common, schema="FFBBP_DEV62_CLAIMS_V1", claims=families,
                  families_sha256=digest("verification/dev62/families.tsv"))
    summary = dict(common, schema="FFBBP_DEV62_REVIEW_V1", requirements=len(req),
                   open=sum(t["status"] == audit.OPEN for t in req), claims=len(families),
                   subtasks=sum(len(t["subtasks"]) for t in req),
                   engineering_scope=Counter(t["engineering_scope"] for t in req),
                   public_test_functions=sum("test" in item for item in examples.values()),
                   separate_procedures=len(PROCEDURES), outside_original_b068=outside_b068(req),
                   reference_status=report["summary"]["references"]["edition"],
                   optional_profiles=len(report["profiles"]), mathematical_obligations=len(report["math"]),
                   evidence_gates=len(report["gates"]))
    return {"requirements.json": audit.encode(decisions), "claims.json": audit.encode(record),
            "summary.json": audit.encode(summary), "CLAIMS.md": claim_table(families).encode(),
            "REQUIREMENTS.md": review_table(req, examples).encode()}


def emit(outputs, write=False):
    for name, raw in outputs.items():
        path = HERE / name
        require(not path.is_symlink(), name + " is a symlink")
        if write:
            path.write_bytes(raw)
        require(path.is_file() and path.read_bytes() == raw, name + " differs from review inputs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="compare all committed outputs")
    mode.add_argument("--write", action="store_true", help="regenerate the five review outputs")
    args = parser.parse_args()
    outputs = render()
    emit(outputs, args.write)
    print(outputs["summary.json"].decode(), end="")
