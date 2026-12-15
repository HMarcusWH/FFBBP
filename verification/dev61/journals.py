"""Reissue synthetic source histories for DEV61, retaining all original controls.

Run with Python -I -B. The default profile runs 34 N30 tests on regenerated
observations and eleven P0 tests on journals signed with N31 test identities.
It cannot certify a host.
--host invokes the unchanged N32 and N33 campaigns on a privileged Linux runner
and tests all 22 affected identities. Both profiles use only public inputs.
All journals, new archive bindings and campaign products stay in scratch space.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "diagnostics")]
import dev58_host as original
import edition

require = original.require
N32A = "n32/N32_SIGNED_EPOCH_1.sqlite"
N32B = "n32/N32_SIGNED_EPOCH_2.sqlite"
N33 = "n33/N33_GOVERNED_JOURNAL.sqlite"

# Computed from the unmodified R6 databases with trace_sha below. The entire
# N30 history is deterministic. Its implementation and N31 governance receipts
# are separate, version-specific commitments and must be generated anew.
TRACES = {
    N32A: "481b7f201b475f6ec9234efc15dffab9ce71cc4d93358e1869a0d06b1c5b7735",
    N32B: "7dc883c3441f957a5fbc9e2b397b83a33736944153cb519243b3a4c1c79e1a52",
    N33: "1091f06cd30f75c8339d6856b17cc2ce135fd046cedaca8e3ec55b75f43cc28f",
}
OLD_DB = "9e126b623a93c6e975ac6b2e3ae838de362801309c18fdd43c401ab8fdf0df80"
OLD_ARCHIVE = "82dfc795e1551e53c24b1344ad72857f35bbfd0a312aa9f9d502998c2c3328e5"
P0 = "tests/test_p0_posterior_witness.py"
HOST_TESTS = [
    "tests/test_n32_local_boundary.py::test_sealed_campaign_public_rival_oracle_review",
    "tests/test_n33_namespace_broker.py::test_independent_full_signed_journal_oracle_again",
    "tests/test_n33_namespace_broker.py::test_changed_worker_security_witness_refused",
    "tests/test_n33_namespace_broker.py::test_changed_kernel_measurement_refused",
    "tests/test_n33_namespace_broker.py::test_tampered_worker_joint_digest_refused",
]


def trace_sha(path):
    """Include the original canonical baseline and each complete event in order."""
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        meta = db.execute(
            "SELECT gen,head,baseline_json,baseline_sha,model_sha FROM journal_meta WHERE id=1"
        ).fetchone()
        rows = db.execute("SELECT * FROM journal_events ORDER BY gen").fetchall()
    raw = json.dumps([meta, rows], separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return sha256(raw.encode()).hexdigest()


def stage(source, supplied):
    if supplied is None:
        edition.materialize(source)
    else:
        shutil.copytree(supplied, source, symlinks=True,
                        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"))
    files = edition.inventory(source)
    digest = sha256(edition.canonical(files)).hexdigest()
    require(digest == json.loads(edition.LOCK.read_bytes())["source_sha256"], "wrong DEV61 source")
    require(original.file_sha(original.PROTOCOL) == original.PROTOCOL_SHA, "changed protocol")
    dest = source / original.OBSERVATIONS_REL
    # The original generator's source pins refer to the original runtime.
    subprocess.run([sys.executable, "-I", "-B", "-c", original.FIXTURE_PROGRAM,
                    str(original.SOURCE), str(original.PROTOCOL), str(dest)],
                   cwd=source, env=original.environment(), stdout=subprocess.PIPE,
                   check=True, timeout=60)
    require(edition.digest(dest) == original.OBSERVATIONS_SHA, "changed observations")
    return files, digest


def local_journals(evidence):
    """Replay the same observations and corrections with ordinary N31 test grants."""
    from ffbbp import n29_variable_hgco as model
    from ffbbp.n31_governed_worker import GovernedJournal
    from ffbbp_research_reference.n31_independent_audit import independent_audit
    from scripts import run_n31_governance_campaign as campaign

    h = model.make_op("H", 0, "A", status="ACTIVE", event="EMPTY")
    c = model.make_op("C", 1, "A", status="ACTIVE", event="EMPTY", exposure=.8)

    def replay(name, baseline, events):
        path = evidence / name
        path.parent.mkdir(exist_ok=True, mode=0o700)
        root = campaign.root()
        with closing(GovernedJournal.initialize(path, baseline, root)) as journal:
            for slot, op, event in events:
                campaign.commit_source(journal, slot, "CORRECT", op, event)
                grant = campaign.grant_to(journal, event)
                campaign.submit_claim(journal, grant)
                campaign.finish(journal, event)
            anchor = journal.anchor()
            case, _ = journal.journal.snapshot()
        audit = independent_audit(path, root, anchor, review_all_posteriors=True)
        checked = [(x["generation"], x["posterior_entries"]) for x in audit["past_independent_full_joint"]]
        require(audit["result"] == "PASS_SCOPED_ONLY" and
                checked == [(i + 1, 26800) for i in range(len(events))], "N31 replay failed")
        return case

    transported = replay(N32A, campaign.baseline(), [("H:0:A", h, "n32_old_epoch_update")])
    replay(N32B, transported, [("C:1:A", c, "n32_new_epoch_update")])
    replay(N33, campaign.baseline(), [
        ("H:0:A", h, "n33_h0_empty_update"), ("C:1:A", c, "n33_c1_revised_update")])


def host_journals(source, private):
    """Require the campaigns' real worker measurements and independent reviews."""
    from scripts import run_n32_security_campaign, run_n33_broker_campaign

    evidence = source / "evidence"
    first = run_n32_security_campaign.run(evidence / "n32", private_base=private)
    require(first["review"] == "PASS_SCOPED_ONLY", "N32 review failed")
    second = run_n33_broker_campaign.run(evidence / "n33", source_root=source, private_base=private)
    require(second["independent_review_result"] == "PASS_SCOPED_ONLY", "N33 review failed")


def bind_p0(source, private, manifest):
    """Commit this run's admitted DB and enclosing ZIP in both fresh P0 copies."""
    path = source / "evidence" / N33
    archive = private / "synthetic.zip"
    with zipfile.ZipFile(archive, "x") as z:
        z.writestr("manifest.json", edition.canonical(manifest))
        z.write(path, N33)
    db_sha = manifest["journal_sha256"][N33]
    with zipfile.ZipFile(archive) as z:
        require(sha256(z.read(N33)).hexdigest() == db_sha != OLD_DB, "wrong journal")
    archive_sha = edition.digest(archive)
    changes = {}
    for module in ("p0_posterior_witness_builder", "p0_independent_binding"):
        target = source / "ffbbp_research_reference" / (module + ".py")
        raw = target.read_bytes()
        for field, before, after in (("DB_SHA", OLD_DB, db_sha),
                                     ("ARCHIVE_SHA", OLD_ARCHIVE, archive_sha)):
            old = f"{field}='{before}'".encode()
            require(raw.count(old) == 1, "missing or ambiguous P0 input commitment")
            raw = raw.replace(old, f"{field}='{after}'".encode())
        target.write_bytes(raw)
        changes[target.relative_to(source).as_posix()] = sha256(raw).hexdigest()
    return {"archive_sha256": archive_sha, "p0_copies_sha256": changes}


def run_tests(source, private, host):
    """Run the unchanged identities with a clean interpreter and no inherited plugins."""
    xml = private / "tests.xml"
    env = original.environment({"FFBBP_P0_N33_DB": str(source / "evidence" / N33),
                                "TMPDIR": str(private)})
    program = ("import sys, os; sys.path.insert(0, os.getcwd()); import pytest; "
               "raise SystemExit(pytest.main(sys.argv[1:]))")
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", program, "-q", "-p", "no:cacheprovider",
         "--junitxml", str(xml), P0, *(HOST_TESTS if host else ["tests/test_n30_durable_replay.py"])],
        env=env, cwd=source, timeout=900, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        # Keep pytest output in the private workspace. Surface failed test names only.
        if xml.exists():
            for case in ET.parse(xml).iter("testcase"):
                if any(c.tag in ("error", "failure") for c in case):
                    print(case.get("name"), file=sys.stderr)
        raise RuntimeError(f"journal pytest exit {result.returncode}")
    cases = list(ET.parse(xml).iter("testcase"))
    require(not any(c.tag in ("error", "failure", "skipped") for t in cases for c in t),
            "incomplete journal test run")
    names = [f'{t.attrib["classname"]}::{t.attrib["name"]}' for t in cases]
    expected = {"tests.test_p0_posterior_witness": 11}
    if host:
        expected.update({"tests.test_n32_local_boundary": 1, "tests.test_n33_namespace_broker": 10})
    else:
        expected["tests.test_n30_durable_replay"] = 34
    require(Counter(t.attrib["classname"] for t in cases) == expected
            and len(names) == len(set(names)), "journal test census changed")
    return sorted(names)


def run(supplied=None, host=False):
    require(__debug__ and sys.flags.isolated and sys.dont_write_bytecode, "use python -I -B")
    if host:
        require(sys.platform == "linux" and os.geteuid() == 0, "privileged Linux host required")
    with tempfile.TemporaryDirectory(dir="/tmp" if host else None) as tmp:
        base = Path(tmp)
        source, private = base / "source", base / "private"
        private.mkdir(mode=0o700)
        files, source_sha = stage(source, supplied)
        evidence = source / "evidence"
        sys.path.insert(0, str(source))
        if host:
            # Traverse only the public source copy. All campaign products and
            # temporary keys stay under private directories throughout.
            evidence.chmod(0o700)
            for path in source.rglob("*"):
                if not path.is_relative_to(evidence):
                    path.chmod(0o755 if path.is_dir() else 0o644)
            source.chmod(0o755)
            base.chmod(0o711)
            try:
                host_journals(source, private)
            finally:
                base.chmod(0o700)
        else:
            local_journals(evidence)
        traces = {name: trace_sha(evidence / name) for name in TRACES}
        require(traces == TRACES, "source history differs from R6")
        manifest = {
            "schema": "FFBBP_DEV61_FRESH_JOURNALS_V1", "claim": "SOFT_ONLY",
            "profile": "N32_N33_HOST" if host else "N31_TEST_IDENTITIES_ONLY",
            "source_sha256": source_sha, "observations_sha256": original.OBSERVATIONS_SHA,
            "trace_sha256": traces, "journal_sha256": {k: edition.digest(evidence / k) for k in traces},
            "historical_receipts_reused": False, "independent_acceptance": False,
            "release_authorized": False,
        }
        pins = bind_p0(source, private, manifest)
        passed = run_tests(source, private, host)
        require(all(edition.digest(source / k) == v for k, v in
                    (files | pins["p0_copies_sha256"]).items()), "staged source or test changed")
        require(all(edition.digest(evidence / k) == v for k, v in manifest["journal_sha256"].items()),
                "tested journal changed")
        return {**manifest, **pins, "passed": passed, "passed_count": len(passed)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="copy an already materialized locked DEV61 stage")
    parser.add_argument("--host", action="store_true", help="run both original Linux worker campaigns")
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.host), sort_keys=True))
