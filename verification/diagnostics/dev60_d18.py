"""Replay the recovered D18 driver in an isolated copy. Never replace frozen evidence."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev59_source as source
import dev60_baseline as freeze
from dev55_recovery import file_digest, parse, require

DRIVER = "e7_e3g_d18_freeze_all.sh"
PIN = "76883e62b41a9d929ebef003ebc70ee88cec9f558c85aae661ba50bfddcd3d50"
FOLDER = "evidence/e7_e3g_d18_research"
OUTPUTS = {"D18_INITIAL_PAIR_EXTINCT_GRID_" + str(i) + ".json" for i in (1, 2, 3)} | {
    "D18_INDEPENDENT_105DIGIT_WITNESSES.json", "D18_INDEPENDENT_FRACTION.json",
    "D18_INDEPENDENT_GAUSS_JACOBI.json", "D18_FINAL_MATHEMATICAL_CERTIFICATE.json",
    "D18_SOURCE_Q2_DIAGNOSTIC.json"}


def replay():
    template = freeze.OUT / (DRIVER + ".in")
    require(file_digest(template) == PIN and source.check_current()["source_sha256"] == freeze.SOURCE,
            "D18 driver or DEV59 source changed")
    with tempfile.TemporaryDirectory(prefix="ffbbp-d18-") as directory:
        root = Path(directory) / "copy"
        shutil.copytree(source.SOURCE, root, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"))
        driver = root / "scripts" / DRIVER
        require(not driver.exists(), "unexpected script in frozen source")
        shutil.copyfile(template, driver)
        folder = root / FOLDER
        expected = {name: file_digest(folder / name) for name in OUTPUTS}
        for name in OUTPUTS:
            (folder / name).unlink()
        subprocess.run(["sh", str(driver)], cwd=root, env=source.sanitized_environment(),
                       stdout=sys.stderr, check=True, timeout=1200)
        observed = {name: file_digest(folder / name) for name in OUTPUTS}
        final = parse((folder / "D18_FINAL_MATHEMATICAL_CERTIFICATE.json").read_bytes())
        fraction = parse((folder / "D18_INDEPENDENT_FRACTION.json").read_bytes())
        require(final["decision"] == "ABSTAIN_INCOMPLETE_HISTORY_BUDGET"
                and final["full_continuous_W_posterior_or_global_q2_bias_certified"] is False
                and final["new_full_observation_evidence_lower_exact"] == fraction["new_floor_exact"],
                "D18 changed mathematical scope or independent floor")
        require(source.check_current()["source_sha256"] == freeze.SOURCE, "source mutated")
    return {"driver_sha256": PIN, "source_sha256": freeze.SOURCE,
            "generated_sha256": observed, "byte_differences": sorted(k for k in OUTPUTS if observed[k] != expected[k]),
            "decision": final["decision"], "original_evidence_replaced": False,
            "new_historical_test_credit": 0, "release_authorized": False}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
