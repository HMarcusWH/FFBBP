"""Run the frozen independent R92 tests with the edition-specific policy commitment."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import edition
from dev54_custody import PINS as CUSTODY, TEST

FIXTURES = edition.ROOT / "runtime/regression/legacy/fixtures"
CONSUMER = "r93/code/r92_independent_consumer.py"
POLICY = "release/P1_R92_AUTHENTICATED_SYNTHETIC_SERVICE_POLICY_V1.json"
MATRIX = "release/P1_C1_CAPABILITY_MATRIX_R91_V2.json"
FILES = {
    CONSUMER: "c520e999655f5012122745afe9a7526aef406a40c99398a20f2bc3f00cfafb17",
    "r93/tests/test_r92.py": "2ba145427f8740e462e94345d34afd5051cc50ef91216025e6d9ed9a93ad7855",
    "r93/tests/test_r92_independent.py": "d2aa7b447ca1fd55decc098fca260560ee7c623f603245d03a67ca41a969549b",
    **{str((edition.ROOT / path).relative_to(FIXTURES)): sha for path, sha in CUSTODY.items() if path != TEST},
}


def replace_once(data, before, after):
    if data.count(before) != 1 or before == after:
        raise ValueError("ambiguous R92 dependency")
    return data.replace(before, after)


def issue(source, root):
    """Derive the new policy from archived bytes without trusting the service."""
    expected = json.loads(edition.LOCK.read_bytes())["changed"]
    for path in (MATRIX, POLICY):
        if (edition.digest(edition.ROOT / "runtime/source" / path) != expected[path]["before"]
                or edition.digest(source / path) != expected[path]["after"]):
            raise ValueError("R92 dependency drift")
    original = (edition.ROOT / "runtime/source" / POLICY).read_bytes()
    projected = replace_once(original, expected[MATRIX]["before"].encode(), expected[MATRIX]["after"].encode())
    if projected != (source / POLICY).read_bytes():
        raise ValueError("R92 policy changed beyond the capability matrix")
    for path, sha in FILES.items():
        if edition.digest(FIXTURES / path) != sha:
            raise ValueError("R92 fixture changed")
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FIXTURES / path, target)
    reader = root / CONSUMER
    reader.write_bytes(replace_once(reader.read_bytes(), expected[POLICY]["before"].encode(),
                                    expected[POLICY]["after"].encode()))
    return edition.digest(reader)


# Execute the original assertions in another process. Check both negative controls
# against their intended errors so a premature policy rejection cannot pass.
PROGRAM = """
import json, sys, unittest
from pathlib import Path
root = Path.cwd()
sys.path.insert(0, str(root / "r93/tests"))
import test_r92_independent as tests
if Path(tests.IND.__file__).resolve() != root / "r93/code/r92_independent_consumer.py":
    raise ValueError("incorrect consumer")
if not Path(tests.S.__file__).resolve().is_relative_to(root / "r93/source"):
    raise ValueError("incorrect service")
suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.Independent)
ids = ["r92.tests.test_r92_independent.Independent::" + t._testMethodName for t in suite]
events = []
def observe(frame, event, args):
    if event == "exception" and frame.f_code is tests.IND.replay.__code__:
        events.append(str(args[1]))
    return observe
sys.settrace(observe)
try:
    result = unittest.TextTestRunner(verbosity=2).run(suite)
finally:
    sys.settrace(None)
if not result.wasSuccessful() or result.skipped or result.testsRun != 7:
    raise ValueError("R92 replay incomplete")
print(json.dumps({"identities": ids, "rejections": events}))
"""


def replay():
    with tempfile.TemporaryDirectory() as work:
        root = Path(work).resolve()
        source = root / "r93/source"
        source.parent.mkdir()
        lock = edition.materialize(source)
        consumer = issue(source, root)
        before = edition.inventory(root)
        env = dict(os.environ, FFBBP_R92_PARENT_WORK_ROOT=str(root))
        completed = subprocess.run([sys.executable, "-I", "-B", "-c", PROGRAM], cwd=root,
                                   env=env, stdout=subprocess.PIPE, check=True, timeout=180)
        result = json.loads(completed.stdout)
        if result["rejections"] != ["R92_CONSUMER_COMMITTED_HEAD", "R92_CONSUMER_MODEL_FIXTURE_PIN"]:
            raise ValueError("wrong independent refusal reasons " + repr(result["rejections"]))
        if edition.inventory(root) != before:
            raise ValueError("R92 input mutated")
        return dict(result, source_sha256=lock["source_sha256"], consumer_sha256=consumer,
                    independent_acceptance=False, historical_credit=0, release_authorized=False)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
