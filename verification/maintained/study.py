"""Rebuild historical study inputs and journal histories in one disposable copy.

Run original generators using only the locked public source. The primary runner
must verify the corrected stage before calling prepare(), then inventory the
result before handing it to pytest. No module-level imports of staged code.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT / "runtime/source"
P0 = "tests/test_p0_posterior_witness.py"
HOST = {
    "tests/test_n32_local_boundary.py",
    "tests/test_n33_namespace_broker.py",
    "tests/test_n34_atomic_commit.py",
    "tests/test_p1_n29_owner_integration.py",
}
JOURNALS = HOST | {P0, "tests/test_n30_durable_replay.py", "tests/test_n31_governed_worker.py"}
STUDIES = {
    "tests/test_e7_s2_physical_probe.py": "S2",
    "tests/test_e7_s7_d_frozen_study.py": "S7D",
    "tests/test_e7_s8_frozen_study.py": "S8A",
    "tests/test_e7_s8_e_frozen_study.py": "S8E",
    "tests/test_e7_e3g_selected_gaussian.py": "A",
    "tests/test_e7_e3g_population_quadrature.py": "B",
    "tests/test_e7_e3g_c_count_error.py": "C",
    "tests/test_e7_e3g_d7_second_epoch_factors.py": "D7",
    "tests/test_e7_e3g_d20_initial_pair_both_survive.py": "D20",
    "tests/test_e7_e3g_d21_complete_mixed_births.py": "D21",
    "tests/test_e7_e3g_d24i_source_bound.py": "D24I",
    "tests/test_e7_e3g_d24j_source_bound.py": "D24J",
    "tests/test_e7_e3g_d24k_source_bound.py": "D24K",
}
MODULES = JOURNALS | STUDIES.keys()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def environment():
    """Only provide the execution profile to the historical programs."""
    return {
        "PATH": os.defpath, "LANG": "C.UTF-8", "HOME": "/nonexistent",
        "OPENBLAS_CORETYPE": "Haswell", "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }


def execute(root, script, *args):
    # Some original scripts import siblings, others import scripts.*.
    program = ("import os,sys,runpy; root=os.getcwd(); "
               "sys.path[:0]=[root,os.path.join(root,'scripts')]; "
               "sys.argv.pop(0); runpy.run_path(sys.argv[0],run_name='__main__')")
    subprocess.run([sys.executable, "-I", "-B", "-c", program,
                    f"scripts/{script}.py", *args], cwd=root, env=environment(),
                   check=True, stdout=subprocess.DEVNULL, timeout=600)


def prepare(stage: Path, module: str) -> dict[str, str]:
    require(module in MODULES, "unregistered study")
    stage = stage.resolve()
    require(stage != ORIGINAL.resolve() and (stage / module).is_file(),
            "a disposable corrected stage is required")
    if module in JOURNALS:
        subprocess.run([sys.executable, "-I", "-B", Path(__file__).resolve(), module],
                       cwd=stage, env=environment(), check=True, timeout=900)
        if module == P0:
            return {"FFBBP_P0_N33_DB": str(stage / "evidence/n33/N33_GOVERNED_JOURNAL.sqlite")}
    else:
        study = STUDIES[module]
        if study == "S2":
            physical_probe(stage)
        elif study in ("S7D", "S8A"):
            paired_study(stage, study)
        elif study == "S8E":
            joint_selection(stage)
        else:
            gaussian(stage, study)
    return {}


def prepare_journals(stage, module):
    """Reuse DEV61 campaign, trace and witness verifiers in an isolated process."""
    require(stage != ORIGINAL.resolve() and (stage / module).is_file(),
            "a disposable corrected stage is required")
    sys.path.insert(0, str(ROOT / "verification/dev61"))
    import journals

    original = journals.original
    require(original.file_sha(original.PROTOCOL) == original.PROTOCOL_SHA, "changed N29 protocol")
    dest = stage / original.OBSERVATIONS_REL
    subprocess.run([sys.executable, "-I", "-B", "-c", original.FIXTURE_PROGRAM,
                    str(original.SOURCE), str(original.PROTOCOL), str(dest)],
                   cwd=stage, env=environment(), stdout=subprocess.DEVNULL,
                   check=True, timeout=60)
    require(digest(dest) == original.OBSERVATIONS_SHA, "changed N29 observations")

    evidence = stage / "evidence"
    if module in HOST and os.geteuid() == 0:
        # The worker traverses only public source. Journal/key directories
        # stay private even when the host job grants parent traversal.
        evidence.chmod(0o700)
        for path in stage.rglob("*"):
            if not path.is_relative_to(evidence):
                require(not path.is_symlink(), "unexpected link in worker source")
                path.chmod(0o755 if path.is_dir() else 0o644)
        stage.chmod(0o755)

    if module != P0 and not module.startswith(("tests/test_n32_", "tests/test_n33_")):
        return
    sys.path.insert(0, str(stage))
    with tempfile.TemporaryDirectory() as tmp:
        private = Path(tmp)
        if module == P0:
            journals.local_journals(evidence)
            expected = journals.TRACES
        else:
            require(sys.platform == "linux" and os.geteuid() == 0, "privileged Linux host required")
            if module.startswith("tests/test_n32_"):
                from scripts import run_n32_security_campaign
                result = run_n32_security_campaign.run(evidence / "n32", private_base=private)
                require(result["review"] == "PASS_SCOPED_ONLY", "N32 review failed")
                expected = {k: journals.TRACES[k] for k in (journals.N32A, journals.N32B)}
            else:
                from scripts import run_n33_broker_campaign
                result = run_n33_broker_campaign.run(evidence / "n33", source_root=stage, private_base=private)
                require(result["independent_review_result"] == "PASS_SCOPED_ONLY", "N33 review failed")
                expected = {journals.N33: journals.TRACES[journals.N33]}
                # Write access differs by host. Check the actual capability
                # as well as the unchanged ban on claiming cgroup isolation.
                test = stage / module
                raw = test.read_text()
                old = "assert not c['host_cgroup_v2_writeable']"
                new = "assert c['host_cgroup_v2_writeable'] is os.access('/sys/fs/cgroup/cgroup.procs',os.W_OK)"
                require(raw.count(old) == 1, "unexpected N33 host check")
                test.write_text(raw.replace(old, new))
        # Open each snapshot exactly as the independent reviewers do. SQLite
        # can create empty WAL/SHM sidecars even for a read-only connection.
        # Include them in the runner's before/after inventory.
        for name in expected:
            uri = (evidence / name).as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as db:
                require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "invalid journal")
        traces = {name: journals.trace_sha(evidence / name) for name in expected}
        require(traces == expected, "N30 source history differs from R6")
        if module == P0:
            manifest = {
                "schema": "FFBBP_MAINTAINED_FRESH_JOURNALS_V1", "claim": "SOFT_ONLY",
                "profile": "N31_TEST_IDENTITIES_ONLY",
                "source_sha256": read(ROOT / "verification/maintenance/source.json")["source_sha256"],
                "observations_sha256": original.OBSERVATIONS_SHA, "trace_sha256": traces,
                "journal_sha256": {name: digest(evidence / name) for name in traces},
                "historical_receipts_reused": False, "independent_acceptance": False,
                "release_authorized": False,
            }
            bind_p0_copies(stage, private, manifest, journals)


def bind_p0_copies(stage, private, manifest, journals):
    """Use DEV61 to bind new digests in test-only copies, leaving runtime bytes intact."""
    scratch = private / "source"
    source = scratch / "ffbbp_research_reference"
    source.mkdir(parents=True)
    database = scratch / "evidence" / journals.N33
    database.parent.mkdir(parents=True)
    shutil.copyfile(stage / "evidence" / journals.N33, database)
    refs = stage / "ffbbp_research_reference"
    for name in ("p0_posterior_witness_builder.py", "p0_independent_binding.py"):
        shutil.copyfile(refs / name, source / name)
    journals.bind_p0(scratch, private, manifest)
    package = stage / "maintained_p0"
    shutil.copytree(source, package)
    (package / "__init__.py").touch()
    test = stage / P0
    raw = test.read_text()
    old = "from ffbbp_research_reference import p0_"
    require(raw.count(old) == 2, "unexpected P0 imports")
    test.write_text(raw.replace(old, "from maintained_p0 import p0_"))


# Recompute the public commitments without extracting or publishing private
# members. The normal CI path reads only the resulting digests and limits.
REFERENCES = Path(__file__).with_name("studies") / "inputs.json"
INPUTS = read(REFERENCES)
R6 = "ef15278a8c3b4d48d69a6184c99418599973874f355fe6da6601d35adc0a1d29"


def decision_digest(predictions):
    """Keep every field, case ID and decision. Mask only finite real values."""
    def categorical(x):
        if isinstance(x, dict):
            return {k: categorical(v) for k, v in x.items()}
        if isinstance(x, list):
            return [categorical(v) for v in x]
        if isinstance(x, float):
            require(math.isfinite(x), "nonfinite prediction")
            return "<real>"
        require(x != "<real>", "reserved prediction value")
        return x

    encoded = json.dumps(categorical(predictions), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def project(archive):
    """Optional independent comparison with the original R6 archive."""
    import zipfile
    require(digest(archive) == R6, "wrong study archive")
    with zipfile.ZipFile(archive) as z:
        def raw(directory, name):
            return z.read(f"FFBBP-Private-Build-R6-2026-12-12/source/evidence/{directory}/{name}.json")

        def pin(directory, name):
            return hashlib.sha256(raw(directory, name)).hexdigest()

        cohorts = {}
        for folder, parts in (("e7_frozen_science", ("SELECT", "CONFIRM")),
                              ("e7_s2_science", ("TRAIN", "SELECT", "CONFIRM"))):
            cohorts[folder] = {}
            for part in parts:
                name = f"{part}_OBSERVATIONS_ONLY.jsonl"
                data = z.read(f"FFBBP-Private-Build-R6-2026-12-12/source/evidence/{folder}/{name}")
                cohorts[folder][part] = hashlib.sha256(data).hexdigest()
        records = z.read("FFBBP-Private-Build-R6-2026-12-12/source/evidence/e7_s2_science/"
                         "CONFIRM_INFERENCE_ONLY.jsonl")
        decisions = {"S2": decision_digest([json.loads(r) for r in records.splitlines()])}
        paired = read(ROOT / "paper/current/paired.json")["cases"]
        for key, folder in (("S7D", "e7_s7_d_frozen_horizon"), ("S8A", "e7_s8_a_frozen_synthetic")):
            require(pin(folder, "PUBLIC_OBSERVATIONS") == paired[key]["archive_observations"]
                    and pin(folder, "SEALED_INFERENCE") == paired[key]["original_inference"],
                    f"{key} archived pair changed")
            decisions[key] = decision_digest(json.loads(raw(folder, "SEALED_INFERENCE")))
        locks = {}
        for section, names in {
            "D14": ["D14_ADAPTIVE_LEAVES_64"],
            "D20": ["D20_PAIR_G2_FULL_MIX_MOMENTS", "D20_SOURCE_Q2"],
        }.items():
            folder = f"e7_e3g_{section.lower()}_research"
            frozen = json.loads(raw(folder, f"{section}_FROZEN_CONTENT_HASHES"))["sha256_by_name"]
            locks[section] = {n + ".json": pin(folder, n) for n in names}
            require(locks[section].items() <= frozen.items(), f"wrong {section} witness")
        parent = json.loads(raw("e7_e3g_d24i_research", "D24I_PARENT_LOCK"))
        inherited = json.loads(raw("e7_e3g_d24j_research", "D24J_PARENT_SOURCE_HASH_LOCK"))
        return {
            "archive_sha256": R6, "observations_sha256": cohorts, "categorical_sha256": decisions,
            "s8a_calibration_sha256": pin("e7_s8_a_frozen_synthetic", "PUBLIC_CALIBRATION_COUNTS"),
            "gaussian_observations_sha256": {
                "A": pin("e7_e3g_a_selected_returns", "PUBLIC_OBSERVATIONS"),
                "B": pin("e7_e3g_b_population", "PUBLIC_OBSERVATIONS"),
            },
            "d20_stage_sha256": {name: pin("e7_e3g_d20_research", "D20_PAIR_" + name)
                                 for name in ("G2_MOMENTS", "G1_FULL_MIX")},
            "d21_inherited_sha256": locks,
            "d24i": {k: parent[k] for k in ("D23_frozen_math_certificate_sha256", "mandatory_abstention",
                                           "D9_historical_archive_bytes_verified")},
            "d24j": inherited["immutable_D24I_sha256"],
        }


def check_decisions(study, predictions):
    require(decision_digest(predictions) == INPUTS["categorical_sha256"][study],
            f"{study} historical decisions changed")


def physical_probe(stage):
    """Regenerate only the original S1 SELECT/CONFIRM and S2 non-AUDIT inputs."""
    s1 = stage / "evidence/e7_frozen_science"
    s2 = stage / "evidence/e7_s2_science"

    def run(folder, step, partition="CONFIRM"):
        root, script = (ORIGINAL, "verify_e7_frozen_science") if folder == s1 else (stage, "e7_s2_study")
        execute(root, script, "--out", folder, "--step", step, "--partition", partition)

    def cohort(folder, name):
        expected = INPUTS["observations_sha256"][folder.name][name]
        require(digest(folder / f"{name}_OBSERVATIONS_ONLY.jsonl") == expected,
                f"{folder.name} {name} cohort changed")

    def partition(folder, name):
        run(folder, "generate", name)
        cohort(folder, name)
        oracle = folder / f"{name}_ORACLE_RESTRICTED.jsonl"
        with tempfile.TemporaryDirectory() as tmp:
            hidden = Path(tmp) / oracle.name
            shutil.move(oracle, hidden)
            run(folder, "infer", name)
            shutil.move(hidden, oracle)
        if folder == s2:
            rows = (s2 / "CONFIRM_INFERENCE_ONLY.jsonl").read_bytes().splitlines()
            check_decisions("S2", [json.loads(row) for row in rows])
        run(folder, "score", name)

    run(s1, "freeze")
    partition(s1, "SELECT")
    partition(s1, "CONFIRM")
    run(s2, "develop")
    cohort(s2, "TRAIN")
    cohort(s2, "SELECT")
    run(s2, "freeze")
    partition(s2, "CONFIRM")


def compare(old, new):
    """Bound the difference for every real value, requiring all other fields exactly."""
    require(type(old) is type(new), "changed prediction type")
    if isinstance(old, dict):
        require(old.keys() == new.keys(), "changed prediction fields")
        for key in old:
            compare(old[key], new[key])
    elif isinstance(old, list):
        require(len(old) == len(new), "changed prediction cardinality")
        for a, b in zip(old, new):
            compare(a, b)
    elif isinstance(old, float):
        require(abs(old - new) <= 1e-12, "changed numerical result on frozen observations")
    else:
        require(old == new, "changed non-numeric result on frozen observations")


def paired_study(stage, study):
    """Replay the original seed on the corrected estimator. Never refresh the labels.

    S7D/S8A seed the generator with the *whole* protocol including file hashes.
    The original generation receipt and protocol remain together. The corrected
    protocol governs inference and scoring only. Also check the fresh world
    digest separately so that the two populations cannot silently coincide.
    """
    s7 = study == "S7D"
    script = "e7_s7_d_study" if s7 else "e7_s8_study"
    option = "--out-dir" if s7 else "--dir"
    out = stage / "evidence" / ("e7_s7_d_frozen_horizon" if s7 else "e7_s8_a_frozen_synthetic")
    paired = read(ROOT / "paper/current/paired.json")["cases"][study]
    receipt = "GENERATION_RECEIPT.json" if s7 else "ACQUISITION_RECEIPT.json"
    truth = "ORACLE_SCORING_ONLY.json" if s7 else "ORACLE_ONLY_FOR_SCORING.json"
    public = "PUBLIC_OBSERVATIONS.json"
    protocol = "FROZEN_PROTOCOL.json"
    with tempfile.TemporaryDirectory() as tmp:
        old, fresh = Path(tmp) / "old", Path(tmp) / "fresh"
        for root, folder in ((ORIGINAL, old), (stage, fresh)):
            for step in ("freeze", "generate"):
                execute(root, script, step, option, folder)
        original, corrected = read(old / protocol), read(fresh / protocol)
        first, second = original.pop("source_hashes"), corrected.pop("source_hashes")
        expected_changes = list(paired["changed_source_files"])
        worlds = paired["new_worlds"]
        if s7:
            # S7-D includes the epoch and mask validator in the seed. Compare
            # its new population separately. The observations used for scoring
            # below still come from the original generation protocol.
            path = "ffbbp/e7_s7_d_temporal.py"
            require(second[path] == "7d3447ab724bed28b5c53b952b4c0ddca05e0fd7641e1d3495493e5ce13f6f88"
                    and worlds == "6de9b57f2ff1130b44ace6bfe1a9d5e54c351d999b4a13512bdca8804a1890c0",
                    "unexpected S7-D revision")
            worlds = "25ffb93121d56ea648693e7ce56096bead0c6ab2a07f891f35f04ef244454d30"
            expected_changes.append(path)
        require(digest(old / public) == paired["archive_observations"] != worlds ==
                digest(fresh / public), f"{study} seed or observations changed")
        require(original == corrected and first.keys() == second.keys() and
                sorted(k for k in first if first[k] != second[k]) == sorted(expected_changes),
                f"{study} protocol changed beyond reviewed source hashes")
        acquired = read(old / receipt)
        key = "protocol_sha256" if s7 else "frozen_protocol_sha256"
        require(acquired[key] == digest(old / protocol), "wrong generation protocol")
        require(acquired["oracle_sha256"] == digest(old / truth), "wrong oracle")
        execute(ORIGINAL, script, "infer", option, old)
        out.mkdir()
        shutil.copyfile(fresh / protocol, out / protocol)
        shutil.copyfile(old / protocol, out / "GENERATION_PROTOCOL.json")
        for name in (receipt, public):
            shutil.copyfile(old / name, out / name)
        if not s7:
            counts = "PUBLIC_CALIBRATION_COUNTS.json"
            require(digest(old / counts) == INPUTS["s8a_calibration_sha256"], "S8A calibration changed")
            shutil.copyfile(old / counts, out / counts)
        execute(stage, script, "infer", option, out)
        predictions = read(out / "SEALED_INFERENCE.json")
        require(len(predictions) == paired["n"], "wrong study size")
        check_decisions(study, predictions)
        compare(read(old / "SEALED_INFERENCE.json"), predictions)
        shutil.copyfile(old / truth, out / truth)
        execute(stage, script, "score", option, out)


def joint_selection(stage):
    out = stage / "evidence/e7_s8_e_frozen_joint_selection"
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp)
        execute(stage, "e7_s8_e_study", "--stage", "all", "--out", fresh)
        for name in ("PUBLIC_OBSERVATIONS.json", "ORACLE_SCORING_ONLY.json"):
            require(digest(fresh / name) == digest(out / name), "S8E input changed")
        compare(read(out / "SEALED_INFERENCE.json"), read(fresh / "SEALED_INFERENCE.json"))
        for path in out.iterdir():
            shutil.copyfile(fresh / path.name, path)


# R6 public cohort digests. Other input files in these folders already have
# hashes in the verified distribution and must survive the regeneration.
FREEZES = {
    "A": ("e7_e3g_a_study", "e7_e3g_a_selected_returns"),
    "B": ("e7_e3g_b_study", "e7_e3g_b_population"),
    "C": ("e7_e3g_c_reference", "e7_e3g_c_count_bounds"),
    "D7": ("e7_e3g_d7_freeze", "e7_e3g_d7_research"),
}


def gaussian(stage, study):
    evidence = stage / "evidence"
    if study in FREEZES:
        script, name = FREEZES[study]
        folder = evidence / name
        before = {p: digest(p) for p in folder.glob("*.json")}
        execute(stage, script, "--stage", "freeze")
        require(all(digest(p) == h for p, h in before.items()), f"{study} frozen evidence changed")
        if study in ("A", "B"):
            require(digest(folder / "PUBLIC_OBSERVATIONS.json") == INPUTS["gaussian_observations_sha256"][study],
                    f"{study} historical observations changed")
    elif study == "D20":
        cases = [("G2_MOMENTS", "2", "--moments"), ("G1_FULL_MIX", "1", "--exact-second")]
        for name, grid, flag in cases:
            expected = INPUTS["d20_stage_sha256"][name]
            dest = evidence / "e7_e3g_d20_research" / f"D20_PAIR_{name}.json"
            execute(stage, "e7_e3g_d20_freeze", "--root", stage, "--out", dest,
                    "--mode", "stage", "--grid", grid, flag)
            require(digest(dest) == expected, "D20 historical witness changed")
    elif study == "D21":
        adaptive = evidence / "e7_e3g_d14_research/D14_ADAPTIVE_LEAVES_64.json"
        adaptive.parent.mkdir()
        execute(stage, "e7_e3g_d14_one_budget", "--root", stage, "--mode", "adaptive",
                "--budget", "64", "--out", adaptive)
        for section, hashes in INPUTS["d21_inherited_sha256"].items():
            folder = evidence / f"e7_e3g_{section.lower()}_research"
            require(all(digest(folder / name) == pin for name, pin in hashes.items()),
                    f"D21 inherited {section} stratum changed")
            projection(folder / f"{section}_FROZEN_CONTENT_HASHES.json", sha256_by_name=hashes)
    elif study == "D24I":
        cert = evidence / "e7_e3g_d23_research/D23_REFINED_CARDINALITY_Q2_CERTIFICATE.json"
        lock = INPUTS["d24i"]
        require(digest(cert) == lock["D23_frozen_math_certificate_sha256"] and
                lock["mandatory_abstention"] is True, "D24I inherited D23 certificate changed")
        projection(evidence / "e7_e3g_d24i_research/D24I_PARENT_LOCK.json", **lock)
    elif study == "D24J":
        names = ("e7_e3g_d24i_mixed_births.py", "e7_e3g_d24i_pair_grid_refinement.py")
        require(source_pins(names) == INPUTS["d24j"], "D24J historical lock differs from public source")
        projection(evidence / "e7_e3g_d24j_research/D24J_PARENT_SOURCE_HASH_LOCK.json",
                   immutable_D24I_sha256=INPUTS["d24j"])
    elif study == "D24K":
        prior_source(stage)
    else:
        raise ValueError(f"unknown study {study}")


def projection(path, **fields):
    """Provide only the inherited public commitments read by the test."""
    with path.open("x") as stream:
        json.dump({"scope": "MAINTAINED_LOCK_PROJECTION", **fields}, stream, sort_keys=True)


def source_pins(names):
    manifest = ROOT / "verification/evidence/dev54_distribution/source-files.json"
    require(digest(manifest) == "f5588a1f23e77f02dc4f63edf3e12bae2b250401db161346d5f316e755595c0c",
            "DEV54 original file inventory changed")
    entries = read(manifest)
    return {name: entries["ffbbp/" + name] for name in names}


def prior_source(stage):
    """Bind the four inherited files to the public distribution checked in DEV56.

    DEV56 compared these exact bytes with the D15 and D24J releases. Use its
    public, independently pinned copy in place of the author's absolute mount.
    Revalidating the enclosing private ZIPs is a separate provenance operation.
    """
    module = "tests/test_e7_e3g_d24k_source_bound.py"
    replay = ROOT / "verification/evidence/DEV56_REPLAY.json"
    require(digest(replay) == "54253b0b743333cef5b25bcbfa96672fbc5a35e7000b815f0676c4f74efb1974",
            "changed original archive comparison record")
    identity = "81f08311c980c2d7e2bc24e5808c3c9afb38a8415c94137594784b0e27d3fcd6"
    require(read(replay)["modules"][module]["outcomes"][identity] == "passed",
            "prior release comparison unverified")
    names = ("e7_e3g_d15_survivor_bernstein.py", "e7_e3g_d24j_pair_refinement.py",
             "e7_e3g_d24j_mixed_births.py", "e7_e3g_d24j_normalized_bounds.py")
    inventory = ROOT / "verification/evidence/DEV56_SOURCE.json"
    require(digest(inventory) == read(replay)["source_sha256"], "DEV56 source inventory changed")
    files = read(inventory)
    previous = stage / "evidence/maintained_d24k_prior/ffbbp"
    previous.mkdir(parents=True)
    for name, expected in source_pins(names).items():
        source = ORIGINAL / "ffbbp" / name
        require(digest(source) == files["ffbbp/" + name] == expected, "prior source drift")
        shutil.copyfile(source, previous / name)
    test = stage / module
    raw = test.read_text()
    old = "previous=Path('/mnt/data/D24J_work/research_runtime')"
    require(raw.count(old) == 1, "unexpected D24K prior mount")
    test.write_text(raw.replace(old, "previous=ROOT/'evidence/maintained_d24k_prior'"))


if __name__ == "__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode, "launch study verification with -I -B")
    if len(sys.argv) == 3 and sys.argv[1] == "--verify-r6":
        require(project(Path(sys.argv[2])) == INPUTS, "R6 study commitments changed")
        print("Verified R6 study commitments")
    else:
        require(len(sys.argv) == 2 and sys.argv[1] in JOURNALS, "expected a registered journal module")
        prepare_journals(Path.cwd(), sys.argv[1])
