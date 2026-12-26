"""Small pytest plugin copied into the private helper directory for one process."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from _pytest.junitxml import mangle_test_address

helper = Path(__file__).parent
plan = json.loads((helper / "plan.json").read_bytes())
receipt = {"collected": {}, "problems": [], "phases": {}}


def pytest_collectreport(report):
    if not report.passed:
        receipt["problems"].append([report.nodeid, report.outcome])


def pytest_collection_modifyitems(session, config, items):
    selected, external = [], []
    for item in items:
        parts = mangle_test_address(item.nodeid)
        full = ".".join(parts[:-1]) + "::" + parts[-1]
        key = sha256(full.encode()).hexdigest()
        if key in receipt["collected"]:
            raise ValueError("duplicate test identity")
        receipt["collected"][key] = full
        if key in plan["external"]:
            external.append(item)
        else:
            receipt["phases"][item.nodeid] = []
            selected.append(item)
    if set(receipt["collected"]) != set(plan["expected"]):
        raise ValueError("collection differs from frozen identities")
    items[:] = selected
    config.hook.pytest_deselected(items=external)


def pytest_runtest_logreport(report):
    receipt["phases"][report.nodeid].append([report.when, report.outcome, hasattr(report, "wasxfail")])


def pytest_sessionfinish(session, exitstatus):
    source = Path(plan["source"])
    for name, module in list(sys.modules.items()):
        if name.split(".")[0] in ("ffbbp", "ffbbp_research_reference") and getattr(module, "__file__", None):
            if not Path(module.__file__).resolve().is_relative_to(source):
                receipt["problems"].append([name, "foreign import"])
    (helper / "events.json").write_text(json.dumps(receipt))
