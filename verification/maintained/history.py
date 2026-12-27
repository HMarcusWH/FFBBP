"""D24 maintenance witnesses, exclusively for disposable corrected stages.

Reissue the source graph and its pinned downstream checks. Derive expected certificates
by changing only quoted SHA-256 values along known dependency edges. Separately
regenerate the chain with no expected outputs present, then compare every byte
and verify the arithmetic in new, independent reviewer processes.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "runtime/source"
SOURCE_LOCK = ROOT / "verification/maintenance/source.json"
EXTENT = "ffbbp/finite_extent_reference.py"
CASES = ("C06_B1_unavailable_unscheduled", "C08_B1_shift_minus025")
U01 = "tests/test_u01_branch_integration.py"
AV = "tests/test_d24av_parent_quarter.py"
AZ = "tests/test_d24az_independent_reviewer.py"
BA = "tests/test_d24ba_independent_witness.py"
BD = "tests/test_d24bd_witness.py"
BP = "tests/test_d24bp_controlled_beta.py"
BQ = "tests/test_d24bq_sixteenth_whole_history.py"
AQ = "tests/test_d24aq_pointwise.py"
WITNESSES = frozenset((AQ, AV, AZ, BA, BD))
MODULES = WITNESSES | {BP, BQ} | {
    f"tests/test_d24b{name}.py" for name in (
        "h_source_factor_subdag", "i_positive_path_audit", "j_survivor_origin",
        "k_parent_grid", "l_complete_history", "m_rounding", "n_numerical",
        "n_trace_order_regression", "o_uniform_gamma", "r_finite_gate", "s_finite_transport",
        "t_vertex", "t_phase2_beta_shapes", "t_phase3_controlled_logbeta",
        "t_phase4_controlled_factors", "t_phase5_allw", "t_phase6_structural",
        "t_phase7_two_survivor_measure", "t_phase8_parent_dependent",
        "t_phase9_ten_history_normalization", "t_phase10_k1_late", "t_phase11_shared_survivor",
        "t_phase12_k2_one_survivor", "t_phase13_two_late_births",
        "t_phase14_hostile", "t_phase14_octant",
    )
}
DIRECTORIES = {
    "h": "evidence/d24bh_factor_dag",
    "i": "evidence/d24bi_positive_path",
    "j": "evidence/d24bj_survivor_origin",
    "m": "evidence/d24bm_rounding",
    "n": "evidence/d24bn_multi_origin",
}
DAG = DIRECTORIES["h"] + "/D24BH_SOURCE_FUNCTION_DAG.json"
SUMMARY = DIRECTORIES["m"] + "/D24BM_SCOPED_SUMMARY.json"

# Reference SHA-256s from the verified R6 source archive. Only digests travel
# with the maintained suite. All missing inputs are made by the staged code.
REVIEWS = {
    "h": ("68b9f66a580f53cf9d9707b9786c845eacb2b8de03299176a7636ce476669699",
          "7e49d4db6ee6349cdb2582b1dc06000df5379ba103ecd2ce8967a3fea65d3228"),
    "n": ("c244f7e6585712192bb5bcb195500c045c5f956da0798f7ab7db9130e4cb3853",
          "19e8a4ac37420a65af45874362cfb1d23f08bddc55c334c4f65ff6a13f2cecf7"),
}
AU_DIR = "evidence/d24au_survivor_cells"
AZ_FILE = "evidence/d24az_revisioned_owner/D24AZ_SYNTHETIC_WITNESS.json"
BA_FILE = "evidence/d24ba_native_joint/D24BA_FROZEN_COMMON_LAW_WITNESS.json"
BD_DIR = "evidence/d24bd"
BP_DIR = "evidence/d24bp_controlled_beta"
BQ_DIR = "evidence/d24bq_sixteenth_history"
INPUTS = {
    AV: {
        f"{AU_DIR}/{CASES[0]}.D24AU_CERT.json": "dbbb1215e0b9fc569c147c2d8c6fe7b1cdc347c443ac19eadf93430a3096dd3e",
        f"{AU_DIR}/{CASES[1]}.D24AU_CERT.json": "7b60b203636046a8e3cfd744b5d67036457323250d4bcd1ce4916f66452f6cb8",
        f"{AU_DIR}/{CASES[0]}.INDEPENDENT_REVIEW.json": "fda93bd720825d0214a83a64ce6cc6a8e8effc577d3aa2dfd19209825f6d1214",
        f"{AU_DIR}/{CASES[1]}.INDEPENDENT_REVIEW.json": "facd8af7a6e9e5c9ad1c79c4b576c4c6f225974028476e56904b58c830165c6e",
    },
    AZ: {AZ_FILE: "29f4882e80579806430d25893074eaf22e43c2ffe5cee4c5289a429b86ea1b64"},
    # R6's SkylakeX BA witness differs at 30 binary64 leaves by at most two
    # ULPs. Pin every byte of the Haswell regeneration and keep the independent
    # 27-scenario and six-revision checks unchanged.
    BA: {BA_FILE: "c1df5697e2fa05870d788f005c257942961137ed8e866afdbcd082bce17dad1f"},
    BD: {
        f"{BD_DIR}/D24BD_ADMISSION_JOINT_WITNESS.json": "9543f17314aee04a274091091e78a1d4bd5f7a85eae4547aca2208fef506325c",
        f"{BD_DIR}/D24BD_GUARDED_C_O_WORKER_PROBES.json": "b19887eda069622e84b16d936d506158d6eeb7245ce973fb9c15170fcd47552a",
        f"{BD_DIR}/D24BD_INDEPENDENT_READONLY_REVIEW.json": "2f027eb0cab2b1b97324f1a8c9ff22804de033308693c203899d8aaa844bc496",
    },
    BP: {f"{BP_DIR}/D24BP_INTEGRATION_GATE.json": "4510be022da23d5c7c89c9bffc8ad1fe7778b958714cb3a3491b410323489a3e"},
    BQ: {f"{BQ_DIR}/D24BQ_NATIVE_NUMERIC_GATE.json": "0d19c9676add4fc863562777d4433f900e06b21953c1297229766012a77c9403"},
}


def _projection():
    path = Path(__file__).with_name("d24-pins.json")
    if _digest(path) != "7065b38a865466fd3bd0b8aa16276797d7ef5e9f524912b536900d7a885d1a18":
        raise ValueError("Unreviewed D24 projection")
    return json.loads(path.read_bytes())


def runtime_pins():
    """Only these producer files can differ, exclusively in quoted digest fields."""
    return {path: digest for path, _, digest in _projection()["ordered"] if path.startswith("ffbbp/")}


def _digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing regular file {path}")
    return sha256(path.read_bytes()).hexdigest()


def _check(stage):
    lock = json.loads(SOURCE_LOCK.read_bytes())
    extent = lock["changed"][EXTENT]
    if (stage.resolve().is_relative_to(ROOT) or _digest(ARCHIVE / EXTENT) != extent["before"]
            or _digest(stage / EXTENT) != extent["after"]):
        raise ValueError("Expected disposable stage with the verified finite-extent correction")
    return extent


def _program(raw):
    tree = ast.parse(raw)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch("[a-f0-9]{64}", node.value):
            node.value = "<SHA256>"
    return ast.dump(tree)


def _cert(step, case):
    return f"{DIRECTORIES[step]}/{case}.D24B{step.upper()}_CERT.json"


def _pointwise(stage):
    """Retain the archived 40 samples. Only D24AQ gets the two new source pins."""
    _check(stage)
    files = ("ffbbp/continuous_influence.py", "ffbbp/variable_group.py")
    changes = json.loads(SOURCE_LOCK.read_bytes())["changed"]
    for name in files:
        if (_digest(ARCHIVE / name) != changes[name]["before"]
                or _digest(stage / name) != changes[name]["after"]):
            raise ValueError(f"Unverified D24AQ input {name}")
    # Restrict edits to each file's quoted digest, exactly once per document.
    for path, quote in (
        ("tools/verify_d24aq_pointwise.py", b"'"),
        ("evidence/d24aq_continuous_beta_pointwise/D24AQ_C06_C08_ORIGINAL_SOURCE_POINTWISE_WITNESS.json", b'"'),
    ):
        target = stage / path
        raw = (ARCHIVE / path).read_bytes()
        if target.resolve() != stage.resolve() / path or target.stat().st_nlink != 1 or target.read_bytes() != raw:
            raise ValueError(f"Expected original bytes for {path}")
        updated = raw
        for name in files:
            prior = quote + changes[name]["before"].encode() + quote
            if updated.count(prior) != 1:
                raise ValueError(f"Expected one D24AQ source pin for {name}")
            updated = updated.replace(prior, quote + changes[name]["after"].encode() + quote)
        if path.endswith(".py") and _program(raw) != _program(updated):
            raise ValueError("D24AQ reviewer logic changed")
        target.write_bytes(updated)


def _bind(stage):
    """Apply a reviewed, dependency-ordered series of SHA substitutions."""
    _check(stage)
    plan = _projection()
    inputs = json.loads(SOURCE_LOCK.read_bytes())["changed"]
    bindings, changed = {}, {}
    for name in (EXTENT, "ffbbp/continuous_influence.py", "ffbbp/variable_group.py"):
        pair = inputs[name]
        if _digest(ARCHIVE / name) != pair["before"] or _digest(stage / name) != pair["after"]:
            raise ValueError(f"Unverified D24 input {name}")
        bindings[pair["before"]] = pair["after"]

    def original(path):
        target = stage / path
        raw = (ARCHIVE / path).read_bytes()
        if target.resolve() != stage.resolve() / path or target.stat().st_nlink != 1 or target.read_bytes() != raw:
            raise ValueError(f"Expected original bytes for {path}")
        return raw

    def install(path, raw, updated, expected):
        if sha256(updated).hexdigest() != expected:
            raise ValueError(f"Unexpected D24 projection for {path}")
        bindings[sha256(raw).hexdigest()] = changed[path] = expected
        (stage / path).write_bytes(updated)

    # Rebuild line ranges and function digests from actual source. The set
    # of owners, dependencies and claims stays exactly as issued.
    raw = original(DAG)
    with tempfile.TemporaryDirectory() as work:
        target = Path(work) / "dag.json"
        _run(stage, "scripts.build_d24bh_dag", "--source", ".", "--output", str(target))
        updated = target.read_bytes()

    def structure(data):
        obj = json.loads(data)
        for node in obj["nodes"]:
            for key in ("line_start", "line_end", "source_file_sha256", "function_text_sha256"):
                del node[key]
        return obj

    if structure(raw) != structure(updated):
        raise ValueError("D24 function graph changed")
    install(DAG, raw, updated, plan["dag"])

    for path, count, expected in plan["ordered"]:
        raw = original(path)
        updated = raw
        replacements = 0
        for before, after in bindings.items():
            for quote in (b'"', b"'"):
                key = quote + before.encode() + quote
                replacements += updated.count(key)
                updated = updated.replace(key, quote + after.encode() + quote)
        if replacements != count or (path.endswith(".py") and _program(raw) != _program(updated)):
            raise ValueError(f"Unexpected digest sites or program changes in {path}")
        install(path, raw, updated, expected)
    return changed


def _run(stage, command, *args):
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TMPDIR", "NPY_DISABLE_CPU_FEATURES")
           if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", OPENBLAS_CORETYPE="Haswell",
               OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
    entry = [command] if isinstance(command, Path) else ["-m", command]
    return subprocess.run([sys.executable, "-B", "-s", *entry, *args], cwd=stage, env=env,
                          stdout=subprocess.PIPE, timeout=600, check=True).stdout


def _generate_input(stage, module):
    for path in INPUTS[module]:
        target = stage / path
        if target.exists() or target.resolve() != stage.resolve() / path:
            raise ValueError(f"Unexpected preexisting fixture {path}")
    if module == AV:
        _run(stage, "scripts.run_d24au_survivor_cells", "--output", AU_DIR)
    elif module == AZ:
        _run(stage, "scripts.run_d24az", AZ_FILE)
    elif module == BA:
        _run(stage, "scripts.run_d24ba", BA_FILE)
    elif module == BD:
        _run(stage, "scripts.run_d24bd", BD_DIR)
    elif module == BP:
        _run(stage, "scripts.generate_d24bp_gate", "--output", BP_DIR)
    elif module == BQ:
        with tempfile.TemporaryDirectory() as tmp:
            _run(stage, "scripts.generate_d24bq_summary", "--cert-dir", BQ_DIR, "--output", tmp)
            summary = "D24BQ_SCOPED_SUMMARY.json"
            if _digest(Path(tmp) / summary) != _digest(stage / BQ_DIR / summary):
                raise ValueError("D24BQ source TV or summary changed")
            gate = "D24BQ_NATIVE_NUMERIC_GATE.json"
            (stage / BQ_DIR / gate).write_bytes((Path(tmp) / gate).read_bytes())
    for path, digest in INPUTS[module].items():
        if _digest(stage / path) != digest:
            raise ValueError(f"Unexpected regenerated fixture {path}")


def prepare(stage: Path, module: str) -> dict[str, str]:
    """Prepare a fresh, writable maintenance copy for one historical module."""
    if module == AQ:
        _pointwise(stage)
    elif module in WITNESSES:
        _check(stage)
    elif module == U01 or module in MODULES:
        _bind(stage)
    else:
        raise ValueError(f"Unregistered history module {module}")
    if module in INPUTS:
        _generate_input(stage, module)
    if module == "tests/test_d24bt_phase2_beta_shapes.py":
        return {"D24BT_PHASE2_SOURCE_ROOT": str(stage.resolve())}
    return {}


def issued():
    """Reference certificate and review digests before any bindings change."""
    expected = {DAG: _digest(ARCHIVE / DAG),
                SUMMARY: "8793c9e39dc0b1392fcbd3d20e0dc1c8df1ec0afa4945ee5670155ac8ed21967"}
    for step in DIRECTORIES:
        for index, case in enumerate(CASES):
            cert = _cert(step, case)
            expected[cert] = _digest(ARCHIVE / cert)
            prefix = "D24BN_" if step == "n" else ""
            review = f"{DIRECTORIES[step]}/{case}.{prefix}INDEPENDENT_REVIEW.json"
            expected[review] = REVIEWS[step][index] if step in REVIEWS else _digest(ARCHIVE / review)
    return expected


def regenerate(stage: Path) -> dict:
    """Run the producers and reviewers in dependency order, independent of the tests."""
    sys.path.insert(0, str(ROOT / "verification/diagnostics"))
    import dev54_regression as sweep

    stage = stage.resolve()
    before = sweep.inventory(stage)
    if sweep.sha(sweep.canonical(before)) != json.loads(SOURCE_LOCK.read_bytes())["source_sha256"]:
        raise ValueError("Expected a complete verified maintenance stage")
    changed = _bind(stage)
    expected = {path: changed.get(path, digest) for path, digest in issued().items()}
    for path in expected:
        (stage / path).unlink(missing_ok=True)

    _run(stage, "scripts.build_d24bh_dag", "--source", ".", "--output", DAG)
    for step, folder in DIRECTORIES.items():
        _run(stage, f"scripts.run_d24b{step}", "--source", ".", "--output", folder)
        _run(stage, f"tools.verify_d24b{step}_independent", "--source", ".",
             "--cert-dir", folder, "--output", folder)
    controls = json.loads(_run(stage, Path(__file__).with_name("history_controls.py")))
    if len(controls) != 28:
        raise ValueError("Incomplete history rejection controls")
    actual = sweep.inventory(stage)
    for path, digest in (changed | expected).items():
        if actual.get(path) != digest:
            raise ValueError(f"Unexpected regenerated certificate, review or source {path}")
    if actual != before | changed | expected:
        raise ValueError("Unexpected change outside the D24 certificate chain")
    return {"rebound_sha256": changed, "regenerated_sha256": expected, "rejections": controls}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", required=True)
    parser.parse_args()
    sys.path.insert(0, str(SOURCE_LOCK.parent))
    import ffbbp_maintenance as maintenance

    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "source"
        lock = maintenance.materialize(source)
        print(json.dumps(dict(source_sha256=lock["source_sha256"], **regenerate(source)), sort_keys=True))
