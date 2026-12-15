"""Explicit DEV59 cold replay, wheel isolation and numeric environment probes.

Historical exact receipts and admission locks are never changed. Numerical
equivalence is a separate, versioned contract, and unavailable profiles remain
unexecuted. Windows/Linux CI may collect these records for an explicit join.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
from hashlib import sha256
from importlib import metadata, util
import json
import math
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter
import venv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
SCHEMA = "FFBBP_DEV59_PORTABILITY_V1"
NUMERIC_CONTRACT = "FFBBP_DEV59_NUMERIC_REPLAY_V1"
CORE_CONTRACT = "FFBBP_DEV59_EXACT_FINITE_REPLAY_V1"
NATIVE_CONTRACT = "FFBBP_DEV59_CPU_NATIVE_REPLAY_V1"
TOLERANCES = {"rational_solve_max_abs": 1e-12, "rational_inverse_max_abs": 1e-11,
              "native_gp_mean_covariance_max_abs": 1e-7, "native_graph_logits_max_abs": 1e-6}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def load_runtime(installed=False):
    if not installed:
        sys.path.insert(0, str(SOURCE))
    from ffbbp import dev59_budget, dev59_certified_inference, dev58_certified_inference, dev54_finite_bounds
    modules = (dev59_budget, dev59_certified_inference, dev58_certified_inference, dev54_finite_bounds)
    if installed:
        prefix = Path(sys.prefix).resolve()
        require(all(Path(m.__file__).resolve().is_relative_to(prefix) for m in modules),
                "cold install imported checkout or global runtime source")
    return modules


def runtime_source(modules):
    result = {m.__name__: sha256(Path(m.__file__).read_bytes()).hexdigest() for m in modules}
    package = Path(modules[0].__file__).resolve().parent
    for name in ("u06b_native_adapters", "u06_exact_gp_contract", "u06b_u05_bridge", "u05_joint", "advance_dynamic"):
        result["ffbbp." + name] = sha256((package / (name + ".py")).read_bytes()).hexdigest()
    return result


def environment():
    names = ("numpy", "scipy", "torch", "gpytorch", "linear-operator", "torch-geometric", "psutil", "threadpoolctl")
    versions = {}
    for name in names:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return dict(python=platform.python_version(), implementation=platform.python_implementation(),
                compiler=platform.python_compiler(), platform=platform.system(), machine=platform.machine(),
                platform_tag=sysconfig.get_platform(), libc=platform.libc_ver(), byteorder=sys.byteorder,
                pointer_bits=struct.calcsize("P") * 8, packages=versions,
                thread_requests={k: os.environ.get(k) for k in
                                 ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")},
                requested_blas_core=os.environ.get("OPENBLAS_CORETYPE"))


def finite_queries(b):
    return [b.FiniteQuery("finite-" + str(j), sha256(("DEV59-frozen-finite-target-" + str(j)).encode()).hexdigest(),
                          (F(1, 2), F(1, 3), F(1, 6)),
                          ((F(1, 4), F(1, 2)), (F(1, 2), F(3, 4)), (F(1), F(3, 2))),
                          ((F(-1), F(0)), (F(0), F(1)), (F(1), F(2))), (1, 2, 1), F(j + 1))
            for j in range(2)]


def exact_probe(b, adaptive):
    queries = finite_queries(b)
    def selected(q, i):
        return b.CellObservation(q.binding, q.target_sha256, i,
                                 sum(q.likelihoods[i]) / 2, sum(q.observables[i]) / 2)
    reports = []
    for strategy in ("round_robin", "width_per_cost"):
        for budget in (3, 8):
            value = b.allocate(queries, selected, budget=budget, strategy=strategy, steps=20)
            b.verify_allocation(queries, value)
            reports.append(value)
    payload = dict(schema=adaptive.ADAPTIVE_SCHEMA,
                   target=dict(model="DEV59-portability-polynomial", observation="exact-defined-synthetic"),
                   domain=["0", "1"], density=["1"], likelihood=["1", "3"],
                   observables=[dict(name="mean", coefficients=["0", "1"])], strategy="uncertainty",
                   budget=dict(max_cells=8, max_evaluations=15, max_depth=8, initial_precision_bits=20,
                               max_precision_bits=40, bisection_steps=24, tolerance="1/100"))
    poly = adaptive.adaptive_polynomial_inference(payload)
    require(poly["certificate_valid"], "portable polynomial did not certify")
    lo, hi = map(F, poly["results"][0]["posterior"])
    require(lo <= F(3, 5) <= hi, "portable polynomial misses its exact integral")
    # Source hashes travel separately; canonical mathematical output must not
    # encode install paths, timestamps, interpreter or wheel container bytes.
    poly.pop("implementation_sha256")
    return dict(contract=CORE_CONTRACT, finite_certificates=reports, polynomial_input=payload,
                polynomial_certificate=poly, exact_polynomial_integral="3/5")


def exact_solve(matrix, vector):
    n = len(matrix)
    rows = [[F(x) for x in matrix[i]] + [F(vector[i])] for i in range(n)]
    for col in range(n):
        pivot = next((i for i in range(col, n) if rows[i][col]), None)
        require(pivot is not None, "singular rational reference")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        value = rows[col][col]
        rows[col] = [x / value for x in rows[col]]
        for i in range(n):
            if i != col:
                factor = rows[i][col]
                rows[i] = [x - factor * y for x, y in zip(rows[i], rows[col])]
    return [row[-1] for row in rows]


def numeric_probe():
    if util.find_spec("numpy") is None:
        return dict(contract=NUMERIC_CONTRACT, status="NOT_EXECUTED", reason="NumPy unavailable")
    import numpy as np
    n = 6
    a = [[F(1, i + j + 1) + (F(1, 16) if i == j else 0) for j in range(n)] for i in range(n)]
    truth = [F((-1) ** i * (i + 1), 7) for i in range(n)]
    rhs = [sum(x * y for x, y in zip(row, truth)) for row in a]
    reference = exact_solve(a, rhs)
    inverse_columns = [exact_solve(a, [int(i == j) for i in range(n)]) for j in range(n)]
    af, bf = np.asarray(a, dtype=np.float64), np.asarray(rhs, dtype=np.float64)
    solution = np.linalg.solve(af, bf)
    inverse = np.linalg.inv(af)
    require(np.isfinite(solution).all() and np.isfinite(inverse).all(), "nonfinite native linear algebra")
    error = max(abs(float(value) - float(ref)) for value, ref in zip(solution, reference))
    inverse_error = max(abs(float(inverse[i, j]) - float(inverse_columns[j][i])) for i in range(n) for j in range(n))
    require(error <= TOLERANCES["rational_solve_max_abs"]
            and inverse_error <= TOLERANCES["rational_inverse_max_abs"], "BLAS output exceeds versioned tolerance")
    try:
        from threadpoolctl import threadpool_info
        loaded = [{k: v for k, v in row.items() if k != "filepath"} for row in threadpool_info()]
    except ImportError:
        loaded = None
    configuration = np.show_config(mode="dicts")
    dependencies = configuration.get("Build Dependencies", {})
    build = {name: {k: v for k, v in dependencies.get(name, {}).items()
                    if k in ("name", "found", "version", "openblas configuration", "detection method")}
             for name in ("blas", "lapack")}
    values = dict(solution=[float(x).hex() for x in solution], inverse=[[float(x).hex() for x in row] for row in inverse])
    return dict(contract=NUMERIC_CONTRACT, status="PASS", dtype="float64", shape=[n, n],
                input_sha256=digest(dict(matrix=[[str(v) for v in row] for row in a], rhs=[str(v) for v in rhs])),
                exact_float_sha256=digest(values), values=values,
                maximum_solution_abs_error=error, maximum_inverse_abs_error=inverse_error,
                rational_reference_sha256=digest(dict(solution=[str(v) for v in reference],
                    inverse_columns=[[str(v) for v in row] for row in inverse_columns])),
                tolerances=TOLERANCES, loaded_numeric_libraries=loaded, numeric_build_dependencies=build,
                simd_extensions=configuration.get("SIMD Extensions", {}),
                tolerance_does_not_replace_exact_hash=True, historical_acceptance_changed=False)


def native_probe():
    names = ("torch", "gpytorch", "linear_operator", "torch_geometric")
    missing = [name for name in names if util.find_spec(name) is None]
    if missing:
        return dict(contract=NATIVE_CONTRACT, status="NOT_EXECUTED", missing=missing,
                    default_admission_changed=False)
    import torch
    from ffbbp.u06b_native_adapters import native_gpytorch_exact_regression, native_pyg_logits
    from ffbbp.u05_joint import demo_model
    gp = native_gpytorch_exact_regression(
        train_points=((0., 0., 0.), (1., .5, 0.), (2., .25, .75)), train_values=(.5, -.25, 1.),
        query_points=((.5, .25, .1), (1.5, .4, .5)), noise_variances=(.1, .2, .15),
        time_lengthscale_seconds=1.8, spatial_lengthscale_meters=.65, kernel_variance=.32)
    model = demo_model(continuous=False, max_live=1, max_ever_born=1)
    worlds = [row[0] for row in model.group.transition_events(None)][:8]
    before_rng = torch.random.get_rng_state().clone()
    graph = native_pyg_logits(model, worlds, seed=590113, allow_untrained_research=True)
    replay = native_pyg_logits(model, worlds, seed=590113, allow_untrained_research=True)
    require(torch.equal(before_rng, torch.random.get_rng_state()), "native graph changed caller CPU RNG")
    require(graph == replay, "same-process native graph replay differs")
    require(max(gp["max_reference_mean_abs_error"], gp["max_reference_cov_abs_error"])
            <= TOLERANCES["native_gp_mean_covariance_max_abs"], "native GP parity threshold exceeded")
    values = dict(gp_mean=gp["latent_mean"], gp_covariance=gp["latent_covariance"],
                  graph_logits=graph["graph_logits"], graph_proposal=graph["proposal_q"])
    return dict(contract=NATIVE_CONTRACT, status="PASS", device="cpu", graph_worlds=len(worlds),
                values=values, exact_output_sha256=digest(values), tolerances=TOLERANCES,
                gp_reference_mean_abs_error=gp["max_reference_mean_abs_error"],
                gp_reference_covariance_abs_error=gp["max_reference_cov_abs_error"],
                caller_rng_preserved=True, same_process_graph_replay=True,
                trained_model_qualified=False, independent_worker_qualified=False,
                default_admission_changed=False, historical_acceptance_changed=False)


def probe(installed=False):
    modules = load_runtime(installed)
    b, adaptive, _, _ = modules
    core = exact_probe(b, adaptive)
    return dict(environment=environment(), source_sha256=runtime_source(modules),
                exact_core=core, exact_core_sha256=digest(core), numerical=numeric_probe(), native=native_probe(),
                installed_runtime_isolated=installed,
                modules_from_environment_prefix=all(Path(m.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
                                                     for m in modules))


def fresh_probe(interpreter, *, installed=False, timeout=180):
    if installed:
        # The diagnostic source is imported explicitly; load_runtime does not
        # insert the checkout and requires every runtime module inside sys.prefix.
        code = ("import sys,json; sys.path.insert(0," + repr(str(HERE)) + "); "
                "import dev59_portability as p; print(json.dumps(p.probe(installed=True),sort_keys=True,allow_nan=False))")
        argv = [str(interpreter), "-I", "-B", "-c", code]
    else:
        argv = [str(interpreter), "-I", "-B", str(Path(__file__).resolve()), "--probe"]
    begin = perf_counter()
    completed = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    require(completed.returncode == 0, "fresh portability probe failed: " + completed.stderr[-2000:])
    value = json.loads(completed.stdout)
    return dict(seconds_including_startup=perf_counter() - begin, result=value,
                stderr=completed.stderr[-2000:], subprocess_returncode=completed.returncode)


def cold_install(wheel, expected_source):
    wheel = wheel.resolve()
    require(wheel.is_file() and wheel.suffix == ".whl", "a built wheel is required")
    wheel_hash = sha256(wheel.read_bytes()).hexdigest()
    begin = perf_counter()
    with TemporaryDirectory(prefix="ffbbp-dev59-cold-") as temporary:
        folder = Path(temporary)
        venv.EnvBuilder(with_pip=True, system_site_packages=False).create(folder)
        interpreter = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        command = [str(interpreter), "-I", "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)]
        done = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
        require(done.returncode == 0, "isolated wheel install failed: " + done.stderr[-1000:])
        first = fresh_probe(interpreter, installed=True)
        second = fresh_probe(interpreter, installed=True)
        for row in (first, second):
            require(row["result"]["source_sha256"] == expected_source, "wheel source differs from measured checkout")
            require(row["result"]["installed_runtime_isolated"]
                    and row["result"]["modules_from_environment_prefix"], "cold wheel import escaped its environment")
        require(first["result"]["exact_core_sha256"] == second["result"]["exact_core_sha256"],
                "cold wheel exact replay differs")
    return dict(status="PASS", wheel_filename=wheel.name, wheel_sha256=wheel_hash,
                elapsed_seconds=perf_counter() - begin, network_used_for_install=False,
                dependencies_installed=False, system_site_packages=False, exact_stdlib_api_only=True,
                dependency_complete_install_qualified=False, probes=[first, second])


def compare_numeric(left, right):
    a, b = left["numerical"], right["numerical"]
    if a["status"] != "PASS" or b["status"] != "PASS":
        return dict(status="NOT_COMPARABLE", reason="one or both numerical profiles unexecuted")
    require(a["contract"] == b["contract"] == NUMERIC_CONTRACT and a["input_sha256"] == b["input_sha256"]
            and a["rational_reference_sha256"] == b["rational_reference_sha256"], "numeric reference mismatch")
    errors = []
    for x, y in zip(a["values"]["solution"], b["values"]["solution"], strict=True):
        errors.append(abs(float.fromhex(x) - float.fromhex(y)))
    inverse = []
    for xrow, yrow in zip(a["values"]["inverse"], b["values"]["inverse"], strict=True):
        inverse.extend(abs(float.fromhex(x) - float.fromhex(y)) for x, y in zip(xrow, yrow, strict=True))
    ok = max(errors) <= TOLERANCES["rational_solve_max_abs"] and max(inverse) <= TOLERANCES["rational_inverse_max_abs"]
    return dict(status="PASS" if ok else "FAIL", contract=NUMERIC_CONTRACT,
                exact_hash_equal=a["exact_float_sha256"] == b["exact_float_sha256"],
                maximum_solution_abs_difference=max(errors), maximum_inverse_abs_difference=max(inverse),
                tolerance_contract=TOLERANCES, original_exact_verdict_preserved=True)


def compare_native(left, right):
    a, b = left["native"], right["native"]
    if a["status"] != "PASS" or b["status"] != "PASS":
        return dict(status="NOT_COMPARABLE", reason="one or both native profiles unexecuted")
    require(a["contract"] == b["contract"] == NATIVE_CONTRACT, "different native profile contracts")
    def flatten(value):
        if type(value) is list:
            return [x for item in value for x in flatten(item)]
        return [float(value)]
    differences = {}
    for key in ("gp_mean", "gp_covariance", "graph_logits", "graph_proposal"):
        av, bv = flatten(a["values"][key]), flatten(b["values"][key])
        require(len(av) == len(bv) and all(math.isfinite(v) for v in av + bv), "different native shapes or nonfinite values")
        differences[key] = max(abs(x - y) for x, y in zip(av, bv))
    ok = all(v <= TOLERANCES["native_gp_mean_covariance_max_abs"] for k, v in differences.items() if k.startswith("gp_"))
    ok &= all(v <= TOLERANCES["native_graph_logits_max_abs"] for k, v in differences.items() if k.startswith("graph_"))
    return dict(status="PASS" if ok else "FAIL", contract=NATIVE_CONTRACT,
                exact_hash_equal=a["exact_output_sha256"] == b["exact_output_sha256"], maximum_abs_differences=differences,
                tolerance_contract=TOLERANCES, original_exact_verdict_preserved=True)


def compare(left, right):
    require(left["source_sha256"] == right["source_sha256"], "different runtime source cannot qualify as a portability pair")
    numerical, native = compare_numeric(left, right), compare_native(left, right)
    return dict(source_equal=True, exact_core_equal=left["exact_core_sha256"] == right["exact_core_sha256"],
                numerical=numerical, native=native, environments_equal=left["environment"] == right["environment"],
                independent_administration=False, historical_acceptance_changed=False, release_authorized=False)


def collect(*, wheel=None, require_numpy=False, require_native=False, other=None):
    rows = [fresh_probe(sys.executable), fresh_probe(sys.executable)]
    pair = compare(rows[0]["result"], rows[1]["result"])
    require(pair["exact_core_equal"], "fresh-process exact finite replay differs")
    for section in ("numerical", "native"):
        require(pair[section]["status"] != "FAIL", "same-host numerical replay failed")
    required_ok = ((not require_numpy or pair["numerical"]["status"] == "PASS") and
                   (not require_native or pair["native"]["status"] == "PASS"))
    installed = (dict(status="NOT_EXECUTED", reason="wheel not supplied") if wheel is None else
                 cold_install(wheel, rows[0]["result"]["source_sha256"]))
    external = None
    if other is not None:
        previous = json.loads(other.read_bytes())
        check(previous)
        external = compare(previous["probes"][0]["result"], rows[0]["result"])
        external["other_report_sha256"] = sha256(other.read_bytes()).hexdigest()
        external["other_probe"] = previous["probes"][0]["result"]
    return dict(schema=SCHEMA, runner_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                required_profiles=dict(numpy=require_numpy, native=require_native), required_profiles_executed=required_ok,
                probes=rows, fresh_process_comparison=pair, cold_install=installed, cross_environment_comparison=external,
                historical_receipts_modified=False, exact_acceptance_replaced_by_tolerance=False,
                independent_acceptance=False, release_authorized=False)


def verify_probe(row, modules, expected_core):
    require(row["source_sha256"] == runtime_source(modules) and digest(row["exact_core"]) == row["exact_core_sha256"],
            "portable source or exact record digest differs")
    require(row["exact_core"] == expected_core, "portable finite or polynomial certificate differs from its fixed case")
    for section, key in (("numerical", "exact_float_sha256"), ("native", "exact_output_sha256")):
        value = row[section]
        require(value["status"] in ("PASS", "NOT_EXECUTED"), "unknown optional profile outcome")
        if value["status"] == "PASS":
            require(digest(value["values"]) == value[key] and value["tolerances"] == TOLERANCES,
                    "optional numeric record digest or contract differs")
            require(value["historical_acceptance_changed"] is False, "numeric profile changed exact admission")
    value = row["numerical"]
    if value["status"] == "PASS":
        require(value["contract"] == NUMERIC_CONTRACT and value["dtype"] == "float64"
                and value["shape"] == [6, 6], "different numeric replay contract")
        n = 6
        a = [[F(1, i + j + 1) + (F(1, 16) if i == j else 0) for j in range(n)] for i in range(n)]
        truth = [F((-1) ** i * (i + 1), 7) for i in range(n)]
        rhs = [sum(x * y for x, y in zip(line, truth)) for line in a]
        inverse = [exact_solve(a, [int(i == j) for i in range(n)]) for j in range(n)]
        require(value["input_sha256"] == digest(dict(matrix=[[str(v) for v in line] for line in a], rhs=[str(v) for v in rhs]))
                and value["rational_reference_sha256"] == digest(dict(solution=[str(v) for v in truth],
                    inverse_columns=[[str(v) for v in line] for line in inverse])), "changed rational reference")
        solution = value["values"]["solution"]
        inv = value["values"]["inverse"]
        require(len(solution) == n and len(inv) == n and all(len(line) == n for line in inv), "numeric output shape")
        floats = [float.fromhex(x) for x in solution] + [float.fromhex(x) for line in inv for x in line]
        require(all(math.isfinite(x) for x in floats), "nonfinite numeric replay")
        error = max(abs(float.fromhex(x) - float(y)) for x, y in zip(solution, truth))
        inv_error = max(abs(float.fromhex(inv[i][j]) - float(inverse[j][i])) for i in range(n) for j in range(n))
        require(error == value["maximum_solution_abs_error"] <= TOLERANCES["rational_solve_max_abs"]
                and inv_error == value["maximum_inverse_abs_error"] <= TOLERANCES["rational_inverse_max_abs"],
                "numeric error or tolerance verdict differs")
        require(value["tolerance_does_not_replace_exact_hash"] is True, "tolerance replaced exact hash")
    value = row["native"]
    require(value["contract"] == NATIVE_CONTRACT and value["default_admission_changed"] is False,
            "native profile or default admission changed")
    if value["status"] == "PASS":
        require(value["device"] == "cpu" and value["caller_rng_preserved"] is True
                and value["same_process_graph_replay"] is True,
                "native CPU or replay observation missing")
        require(all(value[k] is False for k in ("trained_model_qualified", "independent_worker_qualified")),
                "native scope promotion")
        require(0 <= value["gp_reference_mean_abs_error"] <= TOLERANCES["native_gp_mean_covariance_max_abs"]
                and 0 <= value["gp_reference_covariance_abs_error"] <= TOLERANCES["native_gp_mean_covariance_max_abs"],
                "native GP parity error exceeds contract")


def check(report):
    require(report["schema"] == SCHEMA and report["runner_sha256"] == sha256(Path(__file__).read_bytes()).hexdigest(),
            "portability runner or schema changed")
    require(len(report["probes"]) == 2, "exactly two fresh replay records required")
    modules = load_runtime()
    expected_core = exact_probe(modules[0], modules[1])
    for record in report["probes"]:
        require(record["subprocess_returncode"] == 0 and record["seconds_including_startup"] > 0,
                "fresh probe was not successfully observed")
        verify_probe(record["result"], modules, expected_core)
    expected_pair = compare(report["probes"][0]["result"], report["probes"][1]["result"])
    require(report["fresh_process_comparison"] == expected_pair and expected_pair["exact_core_equal"],
            "incorrect fresh-process comparison")
    required = report["required_profiles"]
    require(type(required) is dict and set(required) == {"numpy", "native"}
            and all(type(v) is bool for v in required.values()), "invalid required profile set")
    required_ok = ((not required["numpy"] or expected_pair["numerical"]["status"] == "PASS") and
                   (not required["native"] or expected_pair["native"]["status"] == "PASS"))
    require(report["required_profiles_executed"] is required_ok, "unexecuted required profile promoted")
    installed = report["cold_install"]
    require(installed["status"] in ("PASS", "NOT_EXECUTED"), "invalid install observation")
    if installed["status"] == "PASS":
        require(len(installed["probes"]) == 2 and installed["wheel_filename"].endswith(".whl")
                and type(installed["wheel_sha256"]) is str and len(installed["wheel_sha256"]) == 64,
                "incomplete cold wheel identity or probes")
        require(installed["exact_stdlib_api_only"] is True and all(installed[k] is False for k in
                ("network_used_for_install", "dependencies_installed", "system_site_packages", "dependency_complete_install_qualified")),
                "cold installation scope changed")
        for record in installed["probes"]:
            verify_probe(record["result"], modules, expected_core)
            require(record["result"]["installed_runtime_isolated"] is True
                    and record["result"]["modules_from_environment_prefix"] is True,
                    "cold install escaped its environment")
        require(installed["probes"][0]["result"]["exact_core_sha256"] ==
                installed["probes"][1]["result"]["exact_core_sha256"], "cold exact replay differs")
    external = report["cross_environment_comparison"]
    if external is not None:
        verify_probe(external["other_probe"], modules, expected_core)
        comparison = compare(external["other_probe"], report["probes"][0]["result"])
        require({k: v for k, v in external.items() if k not in ("other_report_sha256", "other_probe")} == comparison,
                "incorrect cross-environment comparison")
    require(all(report[k] is False for k in ("historical_receipts_modified", "exact_acceptance_replaced_by_tolerance",
                                            "independent_acceptance", "release_authorized")), "portability scope promotion")
    return dict(valid=True, source_bound=True, required_profiles_executed=required_ok,
                exact_certificate_arithmetic_rechecked=True, fresh_process_execution_in_check=False,
                native_execution_in_check=False, independent_acceptance=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--require-numpy", action="store_true")
    parser.add_argument("--require-native", action="store_true")
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe(), sort_keys=True, allow_nan=False))
        return
    if args.check is not None:
        print(json.dumps(check(json.loads(args.check.read_bytes())), sort_keys=True))
        return
    require(args.output is not None and not args.output.exists(), "a new output path is required")
    result = collect(wheel=args.wheel, require_numpy=args.require_numpy, require_native=args.require_native, other=args.compare)
    check(result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(result, indent=2, sort_keys=True, allow_nan=False).encode() + b"\n")
    print(json.dumps(dict(output=str(args.output), required_profiles_executed=result["required_profiles_executed"],
                          sha256=sha256(args.output.read_bytes()).hexdigest()), sort_keys=True))
    if not result["required_profiles_executed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
