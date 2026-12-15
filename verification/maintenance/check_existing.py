"""Run 555 existing regression cases against the installed maintenance wheel.

From the checkout root, after installing the wheel and verification dependencies,
run `python -I -B verification/maintenance/check_existing.py`. Only the historical
scripts namespace and the named tests and fixtures come from runtime/source.
This selection supplements the new maintenance tests and the frozen census.
"""
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import sys
import types

EXPECTED = 555
SUITES = (
    "b017_continuous_influence", "field", "comparison",
    "e7_s7_identifiability", "e7_s8_d_selection_identifiability",
    "e3_multireturn_markov_nuisance", "u07_count_operator",
    "p1p2_r80_joint_hgco", "p1p2_r80_witness", "e3_cluster_pmbm",
    "p1p2_r74_continuous_field",
)
GROUP_CASES = (
    "exact_perm_kernel_intertwining_suffices_when_observations_equal",
    "perm_quotient_observation_witness_blocks_reduction",
    "perm_quotient_intervention_can_break_baseline_compatibility",
)


class Results:
    def __init__(self):
        self.collected = set()
        self.passed = set()
        self.skipped = set()

    def pytest_collection_finish(self, session):
        self.collected = {item.nodeid for item in session.items}
        if len(session.items) != EXPECTED or len(self.collected) != EXPECTED:
            import pytest
            raise pytest.UsageError(
                f"Expected {EXPECTED} distinct tests, collected {len(session.items)} "
                f"with {len(self.collected)} distinct IDs"
            )

    def pytest_collectreport(self, report):
        if report.skipped:
            self.skipped.add(report.nodeid)

    def pytest_runtest_logreport(self, report):
        if report.skipped or hasattr(report, "wasxfail"):
            self.skipped.add(report.nodeid)
        elif report.when == "call" and report.passed:
            self.passed.add(report.nodeid)


def main():
    root = Path(__file__).resolve().parents[2]
    lock = Path("verification/maintenance/source.json")
    if not (root / lock).is_file():
        root = Path.cwd()
    os.chdir(root)
    # One inherited CLI test launches Python from runtime/source. Keep that
    # child on the installed wheel and suppress bytecode in both processes.
    sys.dont_write_bytecode = True
    for name in ("PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
        os.environ.pop(name, None)
    os.environ.update(PYTHONSAFEPATH="1", PYTHONDONTWRITEBYTECODE="1",
                      PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", OPENBLAS_NUM_THREADS="1",
                      OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")

    import ffbbp
    import ffbbp_research_reference
    import pytest

    wheel = distribution("ffbbp-runtime")
    if wheel.version != json.loads(lock.read_bytes())["version"]:
        raise SystemExit("Install the maintenance wheel from this checkout first")
    for package in (ffbbp, ffbbp_research_reference):
        installed = Path(wheel.locate_file(package.__name__ + "/__init__.py")).resolve()
        if Path(package.__file__).resolve() != installed or installed.is_relative_to(root / "runtime/source"):
            raise SystemExit(f"{package.__name__} must come from the installed wheel")

    print(f"Testing ffbbp-runtime {wheel.version} from {ffbbp.__file__}", flush=True)
    scripts = types.ModuleType("scripts")
    scripts.__path__ = [str(root / "runtime/source/scripts")]
    sys.modules["scripts"] = scripts
    tests = "runtime/source/tests/test_"
    targets = [tests + suite + ".py" for suite in SUITES]
    targets.extend(tests + "multisensor_group_extension.py::test_" + case for case in GROUP_CASES)
    results = Results()
    code = pytest.main(["-q", "-p", "no:cacheprovider", "--import-mode=importlib", *targets],
                       plugins=[results])
    if code:
        return int(code)
    if results.skipped or results.passed != results.collected or len(results.passed) != EXPECTED:
        print(f"Expected {EXPECTED} passes. Got {len(results.passed)} passes, "
              f"{len(results.skipped)} skipped or xfail-marked tests.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
