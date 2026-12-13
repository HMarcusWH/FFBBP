"""Generate a pinned mathematical index, compare a separate candidate or check a completed review."""
import argparse
from collections import Counter
import datetime
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


kit = sibling("check_batch12_47")
audit = sibling("BATCH12_36_CHECK_ENVIRONMENT")
check, sha = kit.check, kit.sha
PINS = {"strict": kit.STRICT, "analytical": kit.ANALYTICAL, "review": kit.REVIEW}
DISPOSITIONS = ("MATCH_WITHIN_SCOPE", "MISMATCH", "UNRESOLVED")
NO_APPROVAL = {"independence_verified": False, "analytical_promotion": False, "release_authorized": False}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def write_new(path, value):
    with path.open("x", encoding="utf-8") as out:
        out.write(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def unique(pairs):
    data = {}
    for key, value in pairs:
        check(key not in data, "duplicate JSON key " + key)
        data[key] = value
    return data


def read_review(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    canonical(data)  # Reject NaN and infinities, including overflowed numbers.
    return data


def field_set(row, expected, label):
    check(type(row) is dict and row.keys() == set(expected), label + " fields")


def prose(value, label):
    check(type(value) is str and value.strip().casefold() not in
          {"", "none", "null", "n/a", "na", "tbd", "todo", "-", "pending"} and
          any(c.isalnum() for c in value), label)


def native_receipts(work, original):
    """Bind the reviewer form to specific output bytes after kit.compare_native."""
    digests, tools = [], {}
    for branch in kit.SUITES:
        paths = ["compiler.txt", "lake.txt", "lake-manifest.json", "build.log"]
        if branch == "strict":
            paths += ["diagnostic-build.log", "lean-smoke.log", "environment-audit.log",
                      "integrated-extension-report.txt", *kit.PRIMITIVES]
        else:
            paths += ["analytical-logs/" + Path(r["source"]).stem + ".log" for r in original["records"]]
            paths += [f"batch12-45{x}-lean.log" for x in "bcde"]
        for name in sorted(paths):
            path = work / branch / name
            check(path.is_file() and path.resolve() == work.resolve() / branch / name,
                  "missing or redirected evidence " + str(path))
            data = path.read_bytes()
            if name == "diagnostic-build.log":
                kit.check_build(data, "strict diagnostic")
            if name in ("compiler.txt", "lake.txt"):
                tools[branch + "/" + name] = data.decode().strip()
            digests.append({"file": branch + "/" + name, "sha256": sha(data)})
    return digests, tools


def review_template(inputs, work):
    _, ledger, trees, ordered, original = inputs
    evidence, tools = native_receipts(work, original)
    comparison = kit.compare_native(work, trees, ordered, original, ledger)
    check((evidence, tools) == native_receipts(work, original), "evidence changed during comparison")
    # Use the existing blank sheet format, including its validated scope and row order.
    return template(trees, comparison, evidence, tools)


def template(trees, comparison, evidence, tools):
    reg = json.loads(kit.reviewed_bytes(kit.REGISTER + "BATCH12_46_STATEMENT_RECONCILIATION.json"))
    records = reg["historical_groups"] + reg["additional_components"]
    check(len(records) == 51 and len({r["id"] for r in records}) == 51, "review population")
    sheet = {
        "scope": {"scope": "PINNED_GIT_INPUTS", "strict": kit.STRICT, "analytical": kit.ANALYTICAL,
                  "review_baseline": kit.REVIEW, "live_inputs_match": True, "rc1_files": kit.RC1["paths"],
                  "lake_packages": len(json.loads(trees["strict"]["lake-manifest.json"])["packages"]),
                  "source_license_records": len(json.loads(kit.reviewed_bytes(kit.CAPTURE))["source_license_observations"]),
                  "statement_rows": len(records), "fresh_native_run": False, "independent_review": False,
                  "release_authorized": False, "submitted_native_outputs": comparison},
        "reviewer": {"identifier": None, "signed_at_utc": None, "signoff": None},
        "independence": {"independent_of_authors": None, "reviewer_controlled_host": None, "statement": None},
        "environment": {"tools": tools, "operating_system": None, "host_administration": None,
                        "tool_acquisition": None, "commands_and_flags": None, "cache_policy": None},
        "evidence_digests": evidence,
        "rows": [dict(record=row, hypotheses_checked=None, counterexamples=None,
                      review_disposition=None, reasons=None) for row in records],
    }
    return sheet


def validate_review(sheet, expected):
    field_set(sheet, expected, "sheet")
    for field in ("scope", "evidence_digests"):
        check(canonical(sheet[field]) == canonical(expected[field]), "changed " + field)
    for field in ("reviewer", "independence", "environment"):
        section = sheet[field]
        field_set(section, expected[field], field)
        for key in expected[field]:
            if key == "tools":
                check(canonical(section[key]) == canonical(expected[field][key]), "tool identity")
            elif key in ("independent_of_authors", "reviewer_controlled_host"):
                check(section[key] is True, key + " attestation")
            else:
                prose(section[key], field + "." + key)
    stamp = sheet["reviewer"]["signed_at_utc"]
    parsed = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    check(parsed.strftime("%Y-%m-%dT%H:%M:%SZ") == stamp, "UTC signoff format")
    rows = sheet["rows"]
    check(type(rows) is list and len(rows) == len(expected["rows"]), "review length")
    counts = Counter()
    for row, original in zip(rows, expected["rows"], strict=True):
        name = original["record"]["id"]
        field_set(row, original, name)
        check(canonical(row["record"]) == canonical(original["record"]), "changed or reordered record " + name)
        check(row["hypotheses_checked"] is True, "hypotheses " + name)
        check(row["review_disposition"] in DISPOSITIONS, "disposition " + name)
        for key in ("counterexamples", "reasons"):
            prose(row[key], key + " " + name)
        counts[row["review_disposition"]] += 1
    return {"form_complete": True, "reviewer_dispositions": dict(counts),
            "rows_requiring_attention": len(rows) - counts["MATCH_WITHIN_SCOPE"],
            "form_sha256": sha(canonical(sheet).encode()), **NO_APPROVAL}


# This scanner is deliberately limited to the source conventions in the pinned
# histories. File hashes also cover scope commands, imports and opaque syntax.
DECL = re.compile(r"^(?P<mod>(?:(?:private|protected|noncomputable|local|scoped|partial|unsafe|nonrec|public)\s+)*)"
                  r"(?P<kind>theorem|lemma|def|abbrev|structure|inductive|class|axiom|opaque)\s+"
                  r"(?P<name>[^\s(:{\[⟨]+)")


def split_header(mask, start, stop):
    """Skip arguments, binder defaults and local let assignments in a statement."""
    brackets, end = {"(": ")", "[": "]", "{": "}", "⦃": "⦄", "⟨": "⟩"}, []
    pending_lets = 0
    saw_let = False
    tokens = r"[:]=|[(){}\[\]⦃⦄⟨⟩]|(?<![\w'.])let(?![\w'!?])|\bwhere\b|^\s*\|"
    for token in re.finditer(tokens, mask[start:stop], re.M):
        value = token.group().strip()
        if value in brackets:
            end.append(brackets[value])
        elif value in brackets.values():
            if not end or end.pop() != value:
                return stop
        elif end:
            continue
        elif value == "let":
            saw_let = True
            pending_lets += 1
        elif value == ":=" and pending_lets:
            pending_lets -= 1
        elif saw_let and value != ":=":
            # A local equation or match arm can also start with a bar.
            # Keep the entire declaration when the split is ambiguous.
            return stop
        else:
            return start + token.start()
    return stop


def source_spans(path, data):
    text = data.decode()
    mask = audit.mask(text)
    starts = list(re.finditer(r"^\S.*", mask, re.M))
    rows, stack, context = {}, [], []
    for i, match in enumerate(starts):
        start = match.start()
        stop = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        command = re.sub(r"^@\[[^\]]+\]\s*", "", match.group().strip())
        ns = re.fullmatch(r"namespace\s+(\S+)", command)
        section = re.fullmatch(r"(?:(?:public|noncomputable)\s+)?section(?:\s+(\S+))?", command)
        if ns:
            stack.append(("namespace", ns[1]))
        elif section:
            stack.append(("section", section[1] or ""))
        elif re.fullmatch(r"end(?:\s+\S+)?", command):
            check(stack, "unbalanced scope " + path)
            stack.pop()
        declaration = DECL.match(command)
        if not declaration:
            context.append(text[start:stop])
            continue
        name = declaration["name"]
        prefix = [n for kind, n in stack if kind == "namespace"]
        full = name[7:] if name.startswith("_root_.") else ".".join(prefix + [name])
        check(full not in rows, f"ambiguous declaration {path} {full}")
        # A conservative source split, never a kernel type or dependency claim.
        split = split_header(mask, start, stop)
        kind = audit.KINDS[declaration["kind"]]
        rows[full] = {
            "path": path, "line": text.count("\n", 0, start) + 1,
            "kind": kind, "private": bool(re.search(r"\b(private|local)\b", declaration["mod"])),
            "source_header": text[start:split].rstrip(),
            "body_sha256": sha(text[split:stop].encode()), "span_sha256": sha(text[start:stop].encode()),
            "context_sha256": sha(canonical(context).encode()),
        }
    return rows


def pinned_index(inputs):
    _, ledger, trees, ordered, original = inputs
    reports = {"strict": kit.reports(b"".join(ordered)),
               "analytical": [row for entry in original["records"] + ledger["analytical"]["batches"]
                              for row in entry["reports"] if row["declaration"].startswith("FFBBP")]}
    result = {"pins": PINS, "views": {}, **NO_APPROVAL}
    for scope, tree in trees.items():
        names = {r["declaration"]: r["axioms"] for r in reports[scope]}
        check(len(names) == len(reports[scope]), "duplicate named report")
        prefix = ("FFBBP/", "FFBBP.lean") if scope == "strict" else ("verification/analytical/", "verification/analytical-residual/")
        modules, seen, records = {}, set(), []
        for path, data in sorted(tree.items()):
            if not (path.startswith(prefix) and path.endswith(".lean")):
                continue
            modules[path] = sha(data)
            for name, row in source_spans(path, data).items():
                public_thm = row["kind"] == "theorem" and not row["private"]
                reported = public_thm and name in names
                if scope == "strict" and public_thm:
                    check(reported, "strict public theorem absent from reports " + name)
                if reported:
                    check(name not in seen, "ambiguous public theorem " + name)
                    seen.add(name)
                records.append({"name": name, **row, "reported_axioms": names[name] if reported else None})
        check(seen == names.keys(), "unmapped report " + str(sorted(names.keys() - seen)))
        if scope == "strict":
            check(len(records) == ledger["strict"]["explicit_source_matched"] and
                  len(modules) == ledger["strict"]["native_modules"], "strict source totals")
        summary = {"modules": len(modules), "explicit_declarations": len(records), "named_reports": len(seen),
                   "axiom_distribution": dict(Counter(",".join(v) or "EMPTY" for v in names.values())),
                   "by_kind": dict(Counter(r["kind"] for r in records))}
        result["views"][scope] = {"summary": summary, "modules": modules, "declarations": records,
                                  "admission": "ACCEPTED_STRICT_ROOT" if scope == "strict" else "REVIEW_ONLY"}
    return result


def compare_file(path, old, new):
    before = source_spans(path, old) if old is not None else {}
    after = source_spans(path, new) if new is not None else {}
    changes = []
    for name in sorted(before.keys() | after.keys()):
        pre, post = before.get(name), after.get(name)
        if pre is None or post is None:
            labels = ["added" if pre is None else "removed"]
        else:
            labels = [label for key, label in [
                ("source_header", "header_or_hypotheses"), ("context_sha256", "scope_or_imports"),
                ("body_sha256", "proof" if pre["kind"] == post["kind"] == "theorem" else "definition"),
                ("kind", "kind"), ("private", "visibility")] if pre[key] != post[key]]
            if pre["span_sha256"] != post["span_sha256"] and not labels:
                labels.append("source_span")
            if not labels:
                continue
        changes.append({"name": name, "changes": labels, "before": pre, "after": post})
    return changes


def candidate_diff(scope, commit, baseline):
    check(re.fullmatch("[0-9a-f]{40}", commit), "expected full candidate commit ID")
    pin = PINS[scope]
    check(commit != pin and kit.git("cat-file", "-t", commit) == b"commit\n", "expected a separate candidate commit")
    kit.git("merge-base", "--is-ancestor", pin, commit)
    changed = kit.git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", pin, commit, "--")
    files = {}
    for raw in changed.split(b"\0"):
        if not raw:
            continue
        path = raw.decode()
        if path not in kit.REVIEW_FILES and not (path.endswith((".lean", ".lean.in", ".olean")) or
                path.startswith("verification/extensions/") or
                (path.startswith("examples/") and path.endswith(".py")) or
                (path.startswith("mathematics/") and path.endswith(".md")) or
                path in {"lean-toolchain", "lake-manifest.json", "lakefile.toml"}):
            continue
        old, new = baseline.get(path), None
        entry = kit.git("ls-tree", "-z", commit, "--", ":(literal)" + path)
        if entry:
            meta, tracked = entry.rstrip(b"\0").split(b"\t", 1)
            check(tracked == raw and meta.startswith(b"100644 blob "), "unsupported candidate input " + path)
            new = kit.git("cat-file", "blob", meta.split()[2].decode())
        row = {"before_sha256": sha(old) if old is not None else None,
               "after_sha256": sha(new) if new is not None else None}
        if path.endswith((".lean", ".lean.in")):
            row["source_delta"] = compare_file(path, old, new)
        files[path] = row
    # The five reconciliation records were frozen after the strict proof commit.
    # A reversion to old metadata is invisible in a proof-commit-only comparison.
    review_delta = None
    if scope == "strict":
        raw_delta = kit.git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z",
                            kit.REVIEW, commit, "--", *kit.REVIEW_FILES)
        review_delta = [p.decode() for p in raw_delta.split(b"\0") if p]
    return {"scope": scope, "baseline": pin, "candidate": commit, "changed_inputs": files,
            "review_baseline": kit.REVIEW, "review_metadata_drift": review_delta,
            "candidate_axioms": "REQUIRES_FRESH_NATIVE_REPORTS", "baseline_changed": False, **NO_APPROVAL}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--index", type=Path, help="write the pinned theorem and assumption inventory")
    modes.add_argument("--prepare", type=Path, help="write an evidence-bound blank reviewer sheet")
    modes.add_argument("--review", type=Path, help="validate a completed reviewer sheet")
    modes.add_argument("--candidate", help="full Git commit ID of a separate candidate")
    parser.add_argument("--native", type=Path, help="two-tree output of replay_batch12_47.sh")
    parser.add_argument("--diff", type=Path, help="write the candidate source comparison")
    parser.add_argument("--against", choices=kit.SUITES, help="candidate baseline, default strict")
    args = parser.parse_args()
    if bool(args.prepare or args.review) != bool(args.native):
        parser.error("--native is required only with --prepare or --review")
    if (args.candidate is not None) != bool(args.diff) or (args.against and not args.candidate):
        parser.error("--candidate requires --diff and optionally --against")
    inputs = kit.inputs()
    if args.index:
        index = pinned_index(inputs)
        write_new(args.index, index)
        result = {k: v["summary"] for k, v in index["views"].items()}
    elif args.candidate is not None:
        scope = args.against or "strict"
        diff = candidate_diff(scope, args.candidate, inputs[2][scope])
        write_new(args.diff, diff)
        result = {"changed_inputs": len(diff["changed_inputs"]),
                  "review_metadata_drift": diff["review_metadata_drift"], **NO_APPROVAL}
    else:
        blank = review_template(inputs, args.native)
        if args.prepare:
            write_new(args.prepare, blank)
            result = {"blank_rows": len(blank["rows"]), **NO_APPROVAL}
        else:
            result = validate_review(read_review(args.review), blank)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        sys.exit(f"Review input error: {err}")
