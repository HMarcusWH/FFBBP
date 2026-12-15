"""Reproduce the two separately scoped synthetic H-law suites in isolation."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DIGEST = "356a51a3ff6fee457c1da6e55d3de08a6194d2842e725bbf739504ad6e5eef76"


def verify():
    raw = (HERE / "recovery.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("P2 source inventory mismatch")
    expected = {p: d for record in json.loads(raw).values() for p, d in record["files"].items()}
    actual = {}
    for p in HERE.rglob("*"):
        if p.is_symlink():
            raise ValueError("unexpected link in recovered source")
        if p.is_file() and p.parent != HERE and "__pycache__" not in p.parts:
            actual[p.relative_to(HERE).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError("missing, changed or unexpected P2 file")
    return len(actual)


class Audit:
    def __init__(self):
        self.passed = []
        self.nonpass = []

    def pytest_runtest_logreport(self, report):
        if not report.passed or hasattr(report, "wasxfail"):
            self.nonpass.append(report.nodeid)
        elif report.when == "call":
            self.passed.append(report.nodeid)


if __name__ == "__main__":
    count = verify()
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    os.environ.pop("PYTEST_ADDOPTS", None)
    os.chdir(HERE)
    sys.path.insert(0, str(HERE))
    import pytest
    audit = Audit()
    code = pytest.main(["-q", "-p", "no:cacheprovider", "tests"], plugins=[audit])
    cases = Counter(node.split("::")[0] for node in audit.passed)
    if code or audit.nonpass or len(audit.passed) != 401 or len(set(audit.passed)) != 401:
        raise SystemExit("P2 synthetic suites incomplete")
    print(json.dumps({"files": verify(), "passed": len(audit.passed), "by_module": cases,
                      "passed_identities": sorted(audit.passed), "inventory_sha256": DIGEST,
                      "historical_census_credit": 0, "independent_acceptance": False}, sort_keys=True))
