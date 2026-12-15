"""Regression exercises for the corrected FFBBP wheel and detailed user guide.

Activate the corrected wheel environment. From a checkout run
python -I -B /path/to/guide_walkthrough.py
or add --repo /path/to/FFBBP from any directory. No downloads or source imports.
"""
from argparse import ArgumentParser
from base64 import urlsafe_b64encode
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from importlib.metadata import distribution
from itertools import product
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory

VERSION = "2.0.0.post2.dev61+build20261215.1"
STATUS = "FINITE_JOINT_ENUMERATION_BINARY64"


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def near(actual, expected, label, atol=1e-12):
    require(math.isclose(actual, expected, rel_tol=0, abs_tol=atol),
            f"{label} expected {expected}, got {actual}")


def read(path):
    return json.loads(Path(path).read_bytes())


def digest(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return sha256(raw).hexdigest()


def installed_cli():
    import ffbbp
    dist = distribution("ffbbp-runtime")
    require(dist.version == ffbbp.__version__ == VERSION, "activate the corrected wheel")
    package = Path(sysconfig.get_path("purelib")) / "ffbbp"
    require(Path(ffbbp.__file__).resolve() == package.resolve() / "__init__.py",
            "expected the installed Python package")
    exe = Path(sysconfig.get_path("scripts")) / "ffbbp"
    require(shutil.which("ffbbp") and Path(shutil.which("ffbbp")).samefile(exe),
            "the active CLI and interpreter must share an environment")
    records = {Path(item.locate()).resolve(): item.hash for item in dist.files or [] if item.hash}
    for path in [exe, *(package / name for name in (
            "__init__.py", "cli.py", "multisensor_group.py", "observations.py"))]:
        record = records[path.resolve()]
        value = urlsafe_b64encode(sha256(path.read_bytes()).digest()).decode().rstrip("=")
        require(record.mode == "sha256" and record.value == value, f"wheel RECORD {path.name}")
    # Multiple maintenance builds share a distribution version. Match their checked source.
    manifest = read(repo / "verification/maintenance/source.json")
    for name, hashes in manifest["changed"].items():
        if name.startswith(("ffbbp/", "ffbbp_research_reference/")) and name.endswith(".py"):
            source = dist.locate_file(name)
            require(sha256(source.read_bytes()).hexdigest() == hashes["after"],
                    f"installed file and checkout differ for {name}")
    return exe


def command(*args, refusal=None):
    result = subprocess.run([CLI, *args], capture_output=True, text=True, timeout=180)
    expected = 0 if refusal is None else 2
    require(result.returncode == expected, f"{args[0]} exited {result.returncode} {result.stderr}")
    if refusal is None:
        return json.loads(result.stdout)
    error = json.loads(result.stderr)
    require(error["status"] == "REFUSED" and refusal in error["reason"], error)
    require(not Path(args[args.index("--out") + 1]).exists(), "unexpected output after refusal")


def read_run(folder, algorithm):
    folder = Path(folder)
    run = read(folder / "run.json")
    require(run["algorithm"] == algorithm and run["claim"] == "SOFT_ONLY", "algorithm or claim")
    data = {}
    for key in ("model", "epochs", "posterior"):
        data[key] = read(folder / f"{key}.json")
        require(digest(data[key]) == run[key + "_digest"], f"{folder} {key} digest")
    post = data["posterior"]
    require(post["input_digest"] == run["epochs_digest"] and
            post["model_digest"] == run["model_digest"], "input binding")
    require(post["status"] == STATUS and post["numeric_certification"] == "NOT_INTERVAL_CERTIFIED",
            "enumeration scope")
    require((post["physical_epochs"], post["sensor_opportunities"], post["posterior_states"])
            == (2, 4, 26), "two epochs and four opportunities")
    return data["model"], data["epochs"], post


def state_law(model, epochs, algorithm, post):
    from ffbbp.multisensor_group import ExactGroupFieldFilter, FiniteGroupFieldModel, PhysicalEpoch
    engine = ExactGroupFieldFilter(FiniteGroupFieldModel.from_dict(model))
    result = engine.run([PhysicalEpoch.from_dict(row) for row in epochs], algorithm=algorithm)
    near(post["log_evidence"], result["log_evidence"], "API and CLI evidence")
    law = {(r["field_index"], r["entity_states"], r["group_partition"]): r["probability"]
           for r in engine.posterior_as_rows()}
    require(len(law) == 26 and min(law.values()) >= 0, "state support")
    near(math.fsum(law.values()), 1, "state normalization")
    # Compute events directly from membership in each state, independently of the summary.
    both = math.fsum(p for (_, states, _), p in law.items() if -1 not in states)
    shared = math.fsum(p for (_, _, groups), p in law.items() if (0, 1) in groups)
    pair, = post["pairwise_group"]
    near(pair["p_both_exist"], both, "both")
    near(pair["p_exist_and_cogroup"], shared, "joint")
    near(pair["p_cogroup_given_both_exist"], shared / both, "conditional")
    return law, (both, shared, shared / both)


def camera_exercise():
    command("epoch-demo", "--epochs", "2", "--out", "original")
    model, base, original = read_run("original", "A")
    require(original["pairwise_group"][0]["pair"] == ["a", "b"], "entity order")
    print("Camera B at time 1     both       joint      conditional    active")
    for label, status, marks, active, both, joint in (
        ("return", "ACTIVE", [0], 2, 0.485326, 0.188884),
        ("empty", "ACTIVE", [], 2, 0.290546, 0.112353),
        ("off", "INACTIVE", [], 1, 0.542466, 0.207987),
        ("unknown", "UNKNOWN", [], None, None, None),
    ):
        epochs = deepcopy(base)
        camera, = [op for op in epochs[1]["opportunities"] if op["source_id"] == "camera_b"]
        if label == "return":
            require(camera["status"] == status and camera["marks"] == marks, "original return")
        else:
            report = dict(camera="camera_b", event="B1", status=status, marks=marks)
            camera.update(status=status, marks=marks, source_sha256=digest(report))
        path = Path(f"{label}.json")
        path.write_text(json.dumps(epochs), encoding="utf-8")
        args = ("epoch-infer", "--model", "original/model.json", "--epochs-json", path)
        if label == "unknown":
            command(*args, "--out", label, refusal="UNKNOWN availability")
            print("Unknown availability refused without publishing a result")
            continue
        laws, evidence = [], []
        for algorithm in ("A", "B"):
            folder = Path(label + algorithm)
            command(*args, "--algorithm", algorithm, "--out", folder)
            loaded_model, inputs, post = read_run(folder, algorithm)
            require((loaded_model, inputs) == (model, epochs), "exact supplied data")
            require(post["trace"][-1]["active_factors"] == active, "active factors")
            law, values = state_law(model, epochs, algorithm, post)
            laws.append(law)
            evidence.append(post["log_evidence"])
            near(values[0], both, "published both", 5e-7)
            near(values[1], joint, "published joint", 5e-7)
        require(laws[0].keys() == laws[1].keys(), "A/B state identities")
        for key in laws[0]:
            near(laws[0][key], laws[1][key], "A/B state probability")
        near(*evidence, "A/B evidence")
        if label == "return":
            near(values[2], 0.389189, "published conditional", 5e-7)
            def files(directory):
                return {p.name: p.read_bytes() for p in Path(directory).iterdir()}

            require(files("original") == files("returnA"), "byte replay")
        print(f"{label:<22} {values[0]:.6f}   {values[1]:.6f}   {values[2]:.6f}       {active}")
    print("Canonical digests and byte replay passed. A/B agree on 26 states in each case.")


def scan_exercise(eg):
    from ffbbp.common import Refusal
    from ffbbp.observations import Scan
    raw = eg / "measurement_input.csv"
    cal = eg / "measurement_calibration.json"
    args = ("adapt-csv", "--input", raw, "--calibration", cal, "--out", "scans.jsonl")
    require(command(*args)["scans"] == 5, "five rows")
    def records(path):
        return [json.loads(line) for line in Path(path).read_bytes().splitlines()]

    scans = records("scans.jsonl")
    require(scans == records(eg / "measurement_expected.jsonl"), "calibrated scan fixture")
    first = scans[0]
    near(first["event_time"], 10 - 10, "clock")
    near(first["marks"][0][0], 1.2 * 0 - 0.1, "affine mark")
    near(first["extra_covariance"][0][0], 1.2**2 * 0.02, "variance")
    print("CSV produced 5 scans. First time 0, mark -0.1, variance 0.0288.")
    # Rebind a modified synthetic input so that parsing, rather than a stale hash, is exercised.
    bad = Path("invalid.csv")
    bad.write_bytes(raw.read_bytes().replace(b"[[0.0]],true,", b"[[0.0]],false,", 1))
    require(bad.read_bytes() != raw.read_bytes(), "invalid test row")
    invalid = ("adapt-csv", "--input", bad, "--calibration")
    command(*invalid, cal, "--out", "stale.jsonl", refusal="CSV source hash mismatch")
    new_cal = dict(read(cal), source_sha256=sha256(bad.read_bytes()).hexdigest())
    Path("rebound.json").write_text(json.dumps(new_cal), encoding="utf-8")
    command(*invalid, "rebound.json", "--out", "inactive.jsonl", refusal="inactive scan")
    # Singular covariance is admissible. A one-ULP reduction makes the determinant negative.
    def parse_noise(x):
        return Scan.from_dict(dict(first, marks=[[1., 1.]], extra_covariance=[[1., 1.], [1., x]]))
    parse_noise(1.)
    try:
        parse_noise(math.nextafter(1., 0.))
    except Refusal as error:
        require("positive semidefinite" in str(error), "expected covariance refusal")
    else:
        raise AssertionError("indefinite noise accepted")
    print("Refused stale digest, inactive scan with marks and indefinite noise. Singular noise accepted.")
    summary = command("infer", "--model", eg / "gaussian_field_model.json",
                      "--observations", "scans.jsonl", "--particles", "6", "--out", "inferred")
    require(summary["status"] == "APPROXIMATE_DIAGNOSTIC" and
            summary["decision"] == "SOFT_ONLY", "Gaussian run scope")
    near(summary["log_evidence"], -9.015647509876588, "Gaussian estimate", 1e-9)
    results = []
    for method in ("A", "B"):
        out = "ref-" + method + ".json"
        command("reference", "--model", eg / "finite_model.json", "--observations",
                eg / "reference_scans.jsonl", "--algorithm", method, "--out", out)
        result = read(out)
        require(result["status"] == "EXHAUSTIVE_FINITE_BINARY64", "finite reference")
        near(result["log_evidence"], -5.811663922957806, "finite evidence", 1e-11)
        results.append(result["field_mean"])
    require(len(results[0]) == 3, "finite reference horizon")
    for (a,), (b,) in zip(*results, strict=True):
        near(a, b, "finite field mean", 1e-11)
    print(f"Gaussian diagnostic log evidence {summary['log_evidence']:.6f}. "
          f"Separate finite A/B example {result['log_evidence']:.6f}.")


def group_exercise(eg):
    group = eg / "e4_interacting_groups"
    inputs = ("--model", group / "model.json", "--epochs-json", group / "epochs.json")
    command("e4-group-joint", *inputs, "--verify-alternate", "--out", "joint.json")
    exact = read("joint.json")
    independent = exact["independent_reference"]
    require(independent["status"] == "PASS" and independent["worlds"] == 170 and
            independent["transition_terms"] == 29070, "group comparison")
    near(exact["log_evidence"], -6.660334545002904, "group evidence")
    command("b019-group-smc", *inputs, "--particles", "256", "--seed", "17",
            "--compare-exact", "--out", "particles.json")
    sample = read("particles.json")
    diag = sample["exact_overlap_diagnostic"]
    gap = abs(sample["log_evidence_estimate"] - exact["log_evidence"])
    near(gap, diag["absolute_log_evidence_error"], "evidence discrepancy")
    near(gap, 0.025915385361452437, "seeded gap", 1e-9)
    tv = diag["posterior_total_variation_empirical"]
    near(tv, 0.3653207230986107, "seeded TV", 1e-9)
    print(f"Groups with 256 particles and seed 17. Log evidence gap {gap:.6f}, current-state TV {tv:.6f}.")


def mask_exercise():
    from ffbbp.e7_s7_automaton import exact_one_epoch_tv
    from ffbbp.e7_s7_causal_counterexample import construct_worlds
    command("e7-s7-identifiability", "--out", "alias.json")
    report = read("alias.json")
    require(report["restricted_Y_all_horizon_observational_equality"]["status"] == "EXACT_EQUALITY"
            and report["enriched_YZ_exact_distinct"]["status"] == "PROVED_DISTINCT_BY_OBSERVABLE_WITNESS",
            "observable laws")
    require(report["truthful_Z11_tv_event_lower"]["TV_lower"] == "1/16" and
            report["enriched_full_one_epoch_tv_exact"] == "3/16", "observable witness")
    # Enumerate (U, X1, X2) and the four reported bits directly for both worlds.
    worlds = construct_worlds(True)
    complete = []
    for coupled in (True, False):
        joint = defaultdict(F)
        for u, x, y in product((0, 1), repeat=3):
            mass = F(int(x == y == u), 2) if coupled else F(1, 8)
            offset = F(0) if coupled else F(1, 8)
            rates = [F(1+2*u, 4) + offset*(2*z-1) for z in (x, y)] + [F(1+2*z, 4) for z in (x, y)]
            for bits in product((0, 1), repeat=4):
                joint[bits] += mass * math.prod(p if flag else 1-p for p, flag in zip(rates, bits))
        require(sum(joint.values()) == 1, "observation normalization")
        complete.append(joint)
    tvs = {}
    for mask in product((False, True), repeat=4):
        difference = defaultdict(F)
        for bits in complete[0]:
            observed = tuple(bit for bit, seen in zip(bits, mask) if seen)
            difference[observed] += complete[0][bits] - complete[1][bits]
        tv = sum(map(abs, difference.values())) / 2
        require(tv == exact_one_epoch_tv(*worlds, mask), f"mask {mask}")
        tvs["".join(str(int(b)) for b in mask)] = tv
    require(tvs["1100"] == 0 and tvs["0011"] == F(1, 8) and tvs["1111"] == F(3, 16),
            "mask examples")
    print("All 16 masks agree with direct enumeration. TV for Y only 0, Z only 1/8, all four 3/16.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="FFBBP checkout root")
    repo = parser.parse_args().repo.resolve()
    fixtures = repo / "runtime/source/examples"
    require((fixtures / "measurement_input.csv").is_file(), "pass --repo /path/to/FFBBP")
    require(sys.flags.isolated, "run with python -I -B")
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[name] = "1"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ.pop("PYTHONPATH", None)
    os.environ.pop("PYTHONHOME", None)
    old = Path.cwd()
    with TemporaryDirectory(prefix="FFBBP guide ") as work:
        require(not Path(work).resolve().is_relative_to(repo), "set TMPDIR outside the checkout")
        try:
            os.chdir(work)
            CLI = installed_cli()
            require(command("doctor")["runtime"] == "LOCAL_RESEARCH", "doctor")
            print(f"Installed ffbbp-runtime {VERSION} verified outside the checkout")
            camera_exercise()
            scan_exercise(fixtures)
            group_exercise(fixtures)
            mask_exercise()
            print("All guide exercises passed.")
        finally:
            os.chdir(old)
