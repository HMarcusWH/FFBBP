"""Run only the public tests named in the requirement review on a temporary DEV61 stage or its --maintenance correction."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register
from dev54_regression import EXECUTION_ENVIRONMENT, inventory, canonical


# Keep one import owner for runtime, tools and tests. pytest parameterizes two
# selected functions. Inspect collection *and* teardown so skips cannot earn credit.
def checked_counts(observations, expected):
    counts = Counter()
    seen = set()
    for node, stages in observations:
        register.require(node not in seen and stages == ["setup", "call", "teardown"], node)
        seen.add(node)
        counts[node] += 1
    register.require(counts == expected, f"test cases differ: {counts - expected}, {expected - counts}")


class Results:
    def __init__(self):
        self.passed = {}

    def pytest_collection_finish(self, session):
        self.items = {item.nodeid: str(item.path) + "::" + item.nodeid.split("::", 1)[1]
                      for item in session.items}

    def pytest_runtest_logreport(self, report):
        if report.passed and not hasattr(report, "wasxfail"):
            self.passed.setdefault(self.items[report.nodeid], []).append(report.when)


def worker():
    import pytest
    stage = Path.cwd()
    sys.path.insert(0, str(stage))
    import ffbbp
    register.require(Path(ffbbp.__file__).resolve().parent == stage / "ffbbp", "edition import")
    wanted = Counter(json.loads(sys.stdin.read()))
    plugin = Results()
    code = pytest.main(["-q", "-p", "no:cacheprovider", "--rootdir=.", "--tb=short", *wanted],
                       plugins=[plugin])
    if code:
        raise SystemExit(code)
    checked_counts(plugin.passed.items(), wanted)


def run(maintenance=False):
    selected = register.selection(register.rows("review.tsv"))
    with tempfile.TemporaryDirectory() as work:
        base = Path(work).resolve()
        stage = base / "source"
        if maintenance:
            sys.path.insert(0, str(register.ROOT / "verification/maintenance"))
            import ffbbp_maintenance
            lock = ffbbp_maintenance.materialize(stage)
        else:
            lock = register.audit.edition.materialize(stage)
        for sub in ("tests", "records"):
            shutil.copytree(register.ROOT / "runtime" / sub, base / sub)
        wanted = Counter()
        for row in selected.values():
            if "procedure" in row:
                continue
            path = row["path"]
            suite = base / path.removeprefix("runtime/") if path.startswith("runtime/") else register.ROOT / path
            register.require(sha256(suite.read_bytes()).hexdigest() == row["sha256"], path)
            key = str(suite) + "::" + row["test"]
            suffixes = {
                "test_mutable_raw_bytearray_refused": ("[metadata_bytes]", "[detection_bytes]"),
                "test_opportunity_and_duplicate_refusal": ("[frames0]", "[frames1]", "[None]", "[frames3]"),
            }
            for suffix in suffixes.get(row["test"], ("",)):
                wanted[key + suffix] += 1
        functions = {name.split("[")[0] for name in wanted}
        register.require(len(functions) == 109 and len(wanted) == wanted.total() == 113, "review counts")
        env = {k: v for k, v in os.environ.items() if k in EXECUTION_ENVIRONMENT}
        env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONDONTWRITEBYTECODE="1",
                   HF_HUB_OFFLINE="1",
                   OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                   FFBBP_DEV61_SOURCE=str(stage))
        # Isolate test modules, including incompatible import environments.
        modules = sorted({key.split("::")[0] for key in wanted})
        for module in modules:
            cases = {k: n for k, n in wanted.items() if k.startswith(module + "::")}
            print(Path(module).name, flush=True)
            subprocess.run([sys.executable, "-I", "-B", __file__, "--worker"], env=env, cwd=stage,
                           input=json.dumps(cases), text=True, check=True)
        register.require(sha256(canonical(inventory(stage))).hexdigest() == lock["source_sha256"],
                         "stage changed during review")
        print(json.dumps({"selected_test_functions": len(functions), "passed": wanted.total(),
                          "edition_source_sha256": lock["source_sha256"],
                          "independent_acceptances": 0, "release_authorized": False}))


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--worker":
        worker()
    elif sys.argv[1:] == ["--maintenance"]:
        run(maintenance=True)
    elif len(sys.argv) == 1:
        run()
    else:
        raise SystemExit(__doc__)
