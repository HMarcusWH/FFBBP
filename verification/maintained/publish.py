"""Independently reconcile a complete workflow run against R8."""
import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan
from owners import require, sweep


def distinct(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate JSON key")
    return data


def check(rows, profile, commit, receipt):
    expected = plan.selection(rows, profile)
    require(receipt["profile"] == profile and receipt["commit"] == commit and receipt["source"] == plan.SOURCE,
            "foreign receipt")
    require(receipt["python"] == "3.12.16" and receipt["blas"] == "Haswell" and
            receipt["platform"].startswith("Linux-") and "x86_64" in receipt["platform"], "wrong environment")
    require(receipt["counts"] == plan.counts(expected) and receipt["errors"] == [], "incomplete run")
    require(receipt["modules"].keys() == {r["module"] for r in expected.values()}, "wrong module set")
    actual = {}
    for module, data in receipt["modules"].items():
        for key, verdict in data["results"].items():
            require(key in expected and key not in actual and expected[key]["module"] == module,
                    "unknown, misplaced or repeated identity")
            require(plan.fingerprint(verdict["identity"]) == key, "identity substitution")
            require(verdict["status"] == ("external" if expected[key]["external"] else "passed"),
                    "missing passing result or misclassified exception")
            actual[key] = verdict
    require(actual.keys() == expected.keys(), "incomplete coverage")
    return actual


def publish(directory, out, commit):
    rows = plan.manifest()
    out.mkdir(parents=True, exist_ok=True)
    total = {}
    reports = {}
    errors = {}
    require({f.name for f in directory.glob("*.json")} <= {p + ".json" for p in plan.PROFILES}, "unknown report")
    for profile in plan.PROFILES:
        try:
            body = json.loads((directory / (profile + ".json")).read_bytes(), object_pairs_hook=distinct)
            total.update(check(rows, profile, commit, body))
            reports[profile] = {k: v for k, v in body.items() if k != "modules"}
        except (ValueError, KeyError, OSError) as exc:
            errors[profile] = str(exc)
    for name in ("map", "external", "additional"):
        with (out / (name + ".csv")).open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["identity_sha256", "label", "profile", "module", "check", "status", "prerequisite"])
            for key, row in rows.items():
                if row["historical"] == (name == "additional") or name == "external" and not row["external"]:
                    continue
                verdict = total.get(key, {})
                writer.writerow([key, row["label"], row["profile"], row["module"], verdict.get("identity", ""),
                                 verdict.get("status", "unverified"), plan.REASONS.get(row["external"], "")])
    summary = dict(commit=commit, source=plan.SOURCE, planned=plan.counts(rows), profiles=reports,
                   errors=errors, complete=not errors and rows.keys() == total.keys(),
                   release_authorized=False, historical_verdicts_changed=False)
    (out / "summary.json").write_bytes(sweep.canonical(summary))
    print(json.dumps(summary, indent=2))
    require(summary["complete"], "missing or unsuccessful environment")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--commit", default="local")
    args = parser.parse_args()
    publish(args.reports, args.out, args.commit)
