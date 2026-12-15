"""Frozen synthetic DEV59 resource and certificate comparison campaign.

Equal declared limits are measured on separate evaluation, wall-time and RSS
axes. Actual resource use, failures and cold/setup costs are retained. Nothing
in this descriptive campaign supplies independent scientific qualification.
"""
from __future__ import annotations

import argparse
from collections import Counter
import cProfile
from fractions import Fraction as F
from hashlib import sha256
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import platform
import pstats
import random
from statistics import median
import sys
from time import perf_counter, sleep

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
PROTOCOL = HERE / "dev59_benchmark_protocol.json"
PROTOCOL_SHA256 = "8505d3b43c38b12b6e4894fd00bf4e957a9e09fd1d650009acf2a2665049c580"
SCHEMA = "FFBBP_DEV59_BENCHMARK_V1"
sys.path.insert(0, str(SOURCE))
sys.path.insert(0, str(HERE))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def protocol():
    raw = PROTOCOL.read_bytes()
    require(sha256(raw).hexdigest() == PROTOCOL_SHA256, "benchmark protocol differs from its frozen version")
    result = json.loads(raw)
    require(set(result["pilot_seeds"]).isdisjoint(result["evaluation_seeds"]), "pilot/evaluation seed overlap")
    return result


def stats(values):
    if not values:
        return None
    require(all(math.isfinite(v) for v in values), "non-finite descriptive statistic")
    ordered = sorted(values)
    return dict(count=len(values), median=median(values), p95_nearest_rank=ordered[math.ceil(.95 * len(values)) - 1],
                maximum=ordered[-1], minimum=ordered[0])


def portfolio_fixture(seed, spec):
    """The scheduler receives boxes; selected callbacks alone receive values."""
    from ffbbp.dev59_budget import FiniteQuery, CellObservation
    rng = random.Random(seed)
    queries, truths = [], {}
    for task in range(spec["task_count"]):
        n = spec["cells_per_task"]
        weights = [rng.randint(1, 8) for _ in range(n)]
        masses = [F(v, sum(weights)) for v in weights]
        amplitude = F(1, 4 ** task)
        likelihoods, observables, actual = [], [], []
        for i in range(n):
            base = F(rng.randint(1, 4), 4)
            f = (base, base + amplitude)
            g = (F(task) - amplitude, F(task) + amplitude)
            likelihoods.append(f)
            observables.append(g)
            actual.append((f[0] + F(rng.randint(0, 16), 16) * (f[1] - f[0]),
                           g[0] + F(rng.randint(0, 16), 16) * (g[1] - g[0])))
        target = digest(dict(seed=seed, task=task, truth=[[str(v) for v in pair] for pair in actual]))
        q = FiniteQuery(f"query-{task}", target, tuple(masses), tuple(likelihoods), tuple(observables), (1,) * n)
        queries.append(q)
        truths[q.binding] = actual
    def callback(q, selected):
        ff, gg = truths[q.binding][selected]
        return CellObservation(q.binding, q.target_sha256, selected, ff, gg)
    exact = []
    for q in queries:
        cells = truths[q.binding]
        z = sum(m * ff for m, (ff, _) in zip(q.masses, cells))
        exact.append(sum(m * ff * gg for m, (ff, gg) in zip(q.masses, cells)) / z)
    return queries, callback, exact


def run_portfolio(p):
    from ffbbp.dev59_budget import allocate, verify_allocation
    rows = []
    for seed in p["evaluation_seeds"]:
        queries, callback, exact = portfolio_fixture(seed, p["portfolio"])
        for budget in p["portfolio"]["evaluation_budgets"]:
            strategies = p["portfolio"]["strategies"]
            for strategy in strategies[seed % 2:] + strategies[:seed % 2]:
                start = perf_counter()
                result = allocate(queries, callback, budget=budget, strategy=strategy,
                                  steps=p["portfolio"]["bisection_steps"])
                seconds = perf_counter() - start
                verify_allocation(queries, result)
                intervals = [tuple(map(F, value["posterior"])) for value in result["final"]]
                require(all(lo <= truth <= hi for (lo, hi), truth in zip(intervals, exact)),
                        "portfolio certificate excludes exact finite posterior")
                require(result["logical_units_spent"] == budget, "portfolio logical budgets do not match")
                errors = [abs((lo + hi) / 2 - truth) for (lo, hi), truth in zip(intervals, exact)]
                rows.append(dict(seed=seed, budget=budget, strategy=strategy, seconds=seconds,
                                 weighted_width=result["weighted_width"], status=result["status"],
                                 callback_attempts=result["callback_attempts"],
                                 logical_units_spent=result["logical_units_spent"], cache_delta=result["cache_delta"],
                                 interval_contains_exact=True, maximum_midpoint_error=str(max(errors)),
                                 query_sha256=result["query_sha256"], target_sha256=result["target_sha256"],
                                 certificate_sha256=digest(result), certificate=result,
                                 exact_posteriors=[str(v) for v in exact]))
    comparisons = []
    for seed in p["evaluation_seeds"]:
        for budget in p["portfolio"]["evaluation_budgets"]:
            pair = {r["strategy"]: r for r in rows if r["seed"] == seed and r["budget"] == budget}
            before, after = (F(pair[s]["weighted_width"]) for s in ("round_robin", "width_per_cost"))
            comparisons.append(dict(seed=seed, budget=budget, fixed_width=str(before), adaptive_width=str(after),
                                    reduction=str(before - after),
                                    relation="narrower" if after < before else "wider" if after > before else "equal"))
    return dict(trials=rows, comparisons=comparisons,
                outcomes=dict(Counter(r["relation"] for r in comparisons)),
                latency_by_strategy={s: stats([r["seconds"] for r in rows if r["strategy"] == s])
                                     for s in p["portfolio"]["strategies"]},
                ground_truth_used_for_routing=False, pilot_training_required=False)


def cache_fixture(n):
    masses = [(F(1, n), F(1, n))] * n
    likelihoods = [(F(1 + i % 5, 8), F(1 + i % 5, 8) + F(1 + i % 7, 4)) for i in range(n)]
    observables = [(F(i % 3 - 1), F(i % 5 + 2)) for i in range(n)]
    return masses, likelihoods, observables


def profile_rows(profiler, limit=15):
    information = pstats.Stats(profiler)
    rows = []
    for (filename, line, function), (primitive, calls, own_seconds, cumulative, _) in information.stats.items():
        rows.append(dict(file=Path(filename).name, line=line, function=function,
                         primitive_calls=primitive, calls=calls, own_seconds=own_seconds,
                         cumulative_seconds=cumulative))
    return sorted(rows, key=lambda x: (-x["cumulative_seconds"], x["file"], x["line"]))[:limit]


def run_cache(p):
    from ffbbp.dev59_budget import PartitionBoundsCache
    from ffbbp.dev58_certified_inference import partition_bounds
    spec, rows = p["cache"], []
    for n in spec["cell_counts"]:
        args = cache_fixture(n)
        cache = PartitionBoundsCache(max_entries=spec["entry_limit"], max_serialized_bytes=spec["byte_limit"])
        direct, cached = [], []
        expected = None
        for repetition in range(spec["repetitions"]):
            for label in (("direct", "cached") if repetition % 2 == 0 else ("cached", "direct")):
                start = perf_counter()
                result = (partition_bounds(*args, steps=spec["bisection_steps"]) if label == "direct" else
                          cache.compute(*args, steps=spec["bisection_steps"]))
                seconds = perf_counter() - start
                value = {k: [str(x) for x in v] for k, v in result.items()}
                if expected is None:
                    expected = value
                require(value == expected, "cache changes exact posterior or evidence interval")
                (direct if label == "direct" else cached).append(seconds)
        profiler = cProfile.Profile()
        profiler.enable()
        partition_bounds(*args, steps=spec["bisection_steps"])
        profiler.disable()
        rows.append(dict(cells=n, input_sha256=digest([[[str(v) for v in pair] for pair in box] for box in args]),
                         result_sha256=digest(expected), exact_output_identical=True,
                         direct_seconds=direct, cached_seconds=cached, cold_cached_seconds=cached[0],
                         direct_summary=stats(direct), warm_cached_summary=stats(cached[1:]),
                         complete_batch_speed_ratio=sum(direct) / sum(cached),
                         cache=cache.stats(), cold_solver_profile=profile_rows(profiler)))
    return dict(rows=rows, optimization="instance-local exact-input LRU; repeated immutable queries only",
                distinct_query_speedup_claimed=False, serialized_bytes_are_not_process_memory=True)


def poly_product(a, b):
    result = [F(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            result[i + j] += F(x) * F(y)
    return result


def poly_exact(case):
    # A separate direct coefficient-integral calculation, without Bernstein
    # cells, adaptive decisions, rounding code or the production integrator.
    likelihood = poly_product(case["density"], case["likelihood"])
    numerator = poly_product(likelihood, case["observable"])
    return sum(c / (i + 1) for i, c in enumerate(numerator)) / sum(c / (i + 1) for i, c in enumerate(likelihood))


def polynomial_payload(case, budget, strategy, p):
    spec = p["polynomial"]
    return dict(schema="FFBBP_DEV59_ADAPTIVE_POLYNOMIAL_V1", target=dict(model="DEV59-" + case["name"],
                  observation="frozen-synthetic-polynomial"), domain=["0", "1"], density=case["density"],
                likelihood=case["likelihood"], observables=[dict(name="expectation", coefficients=case["observable"])],
                budget=dict(max_cells=(budget + 1) // 2, max_evaluations=budget, max_depth=spec["max_depth"],
                            initial_precision_bits=spec["initial_precision_bits"],
                            max_precision_bits=spec["max_precision_bits"], bisection_steps=spec["bisection_steps"],
                            tolerance=spec["tolerance"]), strategy=strategy)


def run_polynomial(p):
    from ffbbp.dev59_certified_inference import adaptive_polynomial_inference
    from dev59_numerical import verify_adaptive
    rows = []
    for case in p["polynomial"]["cases"]:
        exact = poly_exact(case)
        for budget in p["polynomial"]["evaluation_budgets"]:
            for strategy in p["polynomial"]["strategies"]:
                request = polynomial_payload(case, budget, strategy, p)
                times, witness = [], None
                for _ in p["evaluation_seeds"]:
                    start = perf_counter()
                    result = adaptive_polynomial_inference(request)
                    times.append(perf_counter() - start)
                    if witness is None:
                        witness = result
                    require(witness == result, "deterministic polynomial replay differs")
                counts = result["accounting"]
                verify_adaptive(request, result)
                require(counts["physical_cell_evaluations"] <= budget and
                        counts["logical_cell_requests"] == counts["physical_cell_evaluations"] + counts["cache_hits"],
                        "polynomial evaluation accounting changed")
                if result["certificate_valid"]:
                    lo, hi = map(F, result["results"][0]["posterior"])
                    require(lo <= exact <= hi, "polynomial certificate excludes independent exact integral")
                    width, error, contains = str(hi - lo), str(abs((lo + hi) / 2 - exact)), True
                else:
                    width = error = contains = None
                rows.append(dict(case=case["name"], budget=budget, strategy=strategy,
                                 input_sha256=result["input_sha256"], certificate_sha256=digest(result),
                                 seconds=times, latency=stats(times), status=result["status"],
                                 exact_posterior=str(exact), interval_contains_exact=contains,
                                 width=width, midpoint_error=error, accounting=counts, certificate=result))
    pairs = []
    for case in p["polynomial"]["cases"]:
        for budget in p["polynomial"]["evaluation_budgets"]:
            pair = {r["strategy"]: r for r in rows if r["case"] == case["name"] and r["budget"] == budget}
            a, b = pair["uniform"]["width"], pair["uncertainty"]["width"]
            relation = ("unresolved" if a is None or b is None else
                        "narrower" if F(b) < F(a) else "wider" if F(b) > F(a) else "equal")
            pairs.append(dict(case=case["name"], budget=budget, uniform_width=a, adaptive_width=b, relation=relation))
    return dict(trials=rows, comparisons=pairs, outcomes=dict(Counter(r["relation"] for r in pairs)),
                exact_oracle_used_for_refinement=False)


def _dynamic_configuration(label, particles):
    if label == "graph":
        return dict(method="TEMPORAL_GRAPH", particles=particles, candidates=3, move=True)
    require(label == "bootstrap", "unknown dynamic comparator")
    return dict(method="UNIFORM", particles=particles, candidates=1, move=False)


def _dynamic_worker(connection, request):
    """One fresh process; results are sent before independent oracle scoring."""
    begin = perf_counter()
    try:
        for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ[key] = "1"
        from ffbbp.advance_dynamic import demo_model, infer, synthetic_epoch
        from scripts.advance_dynamic_benchmark import fixtures
        model = demo_model(continuous=False)
        epochs = ((synthetic_epoch(0), synthetic_epoch(1, marks=(0,), count=0, reading=-.25))
                  if request["case"] == "pilot" else fixtures()[request["case"]])
        config = _dynamic_configuration(request["algorithm"], request["particles"])
        warm_start = perf_counter()
        infer(model, epochs, seed=request["warmup_seed"], **config)
        warmup_seconds = perf_counter() - warm_start
        connection.send(dict(event="ready", setup_seconds=perf_counter() - begin, warmup_seconds=warmup_seconds))
        require(connection.recv() == "go", "missing supervisor start")
        start = perf_counter()
        result = infer(model, epochs, seed=request["seed"], **config)
        seconds = perf_counter() - start
        connection.send(dict(event="solved", solver_seconds=seconds))
        connection.send(dict(event="result", result=result))
    except Exception as exc:
        try:
            connection.send(dict(event="error", exception=type(exc).__name__, reason=str(exc)[:800]))
        except (BrokenPipeError, OSError):
            pass
    finally:
        connection.close()


def supervised_dynamic(request, *, wall_seconds=None, rss_bytes=None, setup_limit=45.):
    """Observe deadlines and full-process RSS, preserving every nonpass outcome.

    Polling supplies observed resource enforcement, not a hard memory reserve.
    The deadline begins after explicit ready/go; startup and warmup stay visible.
    """
    import psutil
    require(wall_seconds is None or (type(wall_seconds) in (int, float) and wall_seconds > 0), "invalid time cap")
    require(rss_bytes is None or (type(rss_bytes) is int and rss_bytes > 0), "invalid memory cap")
    context = mp.get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=_dynamic_worker, args=(child, request))
    begin = perf_counter()
    process.start()
    child.close()
    monitor = psutil.Process(process.pid)
    peak, samples, initial, ready, solved, result, failure = 0, 0, None, None, None, None, None
    go_time = None
    while True:
        now = perf_counter()
        try:
            rss = monitor.memory_info().rss
            peak = max(peak, rss)
            samples += 1
        except psutil.NoSuchProcess:
            rss = 0
        if rss_bytes is not None and peak > rss_bytes:
            failure = dict(status="MEMORY_LIMIT", phase="startup" if go_time is None else "solve",
                           reason="observed worker RSS exceeded the shared ceiling")
            break
        while parent.poll():
            try:
                message = parent.recv()
            except EOFError:
                break
            event = message.get("event")
            if event == "ready":
                ready, initial = message, rss
                parent.send("go")
                go_time = perf_counter()
            elif event == "solved":
                solved = message
                if wall_seconds is not None and solved["solver_seconds"] > wall_seconds:
                    failure = dict(status="TIME_LIMIT", phase="solve", reason="measured solver call exceeded shared ceiling")
                    break
            elif event == "result":
                result = message["result"]
            elif event == "error":
                failure = dict(status="REFUSED" if message["exception"] in
                               ("Refusal", "BudgetExceeded", "NumericInconclusive") else "ERROR",
                               phase="startup" if go_time is None else "solve", **{k: v for k, v in message.items() if k != "event"})
                break
            else:
                failure = dict(status="ERROR", phase="protocol", reason="unknown worker event")
                break
        if failure is not None or result is not None:
            break
        if go_time is None and now - begin > setup_limit:
            failure = dict(status="SETUP_TIMEOUT", phase="startup", reason="setup deadline exceeded")
            break
        if go_time is not None and solved is None and now - go_time > (wall_seconds if wall_seconds is not None else 45.):
            failure = dict(status="TIME_LIMIT", phase="solve", reason="supervisor deadline exceeded")
            break
        if solved is not None and now - go_time > 50.:
            failure = dict(status="INCOMPLETE", phase="result", reason="result payload deadline exceeded")
            break
        if not process.is_alive() and not parent.poll():
            failure = dict(status="INCOMPLETE", phase="result", reason="worker exited without complete result")
            break
        sleep(.002)
    if process.is_alive() and failure is not None:
        process.terminate()
    process.join(timeout=5.)
    if process.is_alive():
        process.kill()
        process.join(timeout=5.)
    parent.close()
    info = dict(status="OK" if failure is None else failure["status"],
                end_to_end_seconds=perf_counter() - begin,
                setup_seconds=None if ready is None else ready["setup_seconds"],
                warmup_seconds=None if ready is None else ready["warmup_seconds"],
                solver_seconds=None if solved is None else solved["solver_seconds"],
                initial_rss_bytes=initial, peak_observed_rss_bytes=peak, rss_samples=samples,
                wall_seconds_limit=wall_seconds, rss_bytes_limit=rss_bytes,
                worker_exitcode=process.exitcode, failure=failure, request=request)
    if result is not None and failure is None:
        info["result"] = result
    return info


def run_dynamic(p):
    from ffbbp.advance_dynamic import demo_model
    from ffbbp_research_reference.advance_dynamic_oracle import batch_reference, differences
    from scripts.advance_dynamic_benchmark import fixtures
    spec = p["dynamic"]
    pilots = []
    for seed in p["pilot_seeds"]:
        labels = spec["algorithms"]
        for label in labels[seed % 2:] + labels[:seed % 2]:
            factor = 8 if label == "graph" else 2
            request = dict(case="pilot", algorithm=label, particles=spec["pilot_evaluation_budget"] // factor,
                           seed=seed, warmup_seed=spec["initial_warmup_seed"])
            row = supervised_dynamic(request)
            require(row["status"] == "OK", "pilot failed; no replacement seeds or hidden calibration")
            row.pop("result")
            pilots.append(row)
    time_particles = {}
    for label in spec["algorithms"]:
        values = [r["solver_seconds"] for r in pilots if r["request"]["algorithm"] == label]
        base_particles = spec["pilot_evaluation_budget"] // (8 if label == "graph" else 2)
        time_particles[label] = max(8, min(spec["maximum_particles"], math.floor(base_particles * spec["wall_seconds"] / median(values))))
    rows, oracle_evidence = [], {}
    for case, epochs in fixtures().items():
        require(case in spec["cases"], "unfrozen dynamic fixture")
        begin = perf_counter()
        oracle = batch_reference(demo_model(continuous=False), epochs)
        oracle_evidence[case] = dict(seconds=perf_counter() - begin, paths=oracle["paths"],
                                     sha256=digest(oracle), shares_transition_enumerator=True,
                                     uses_separate_batch_gaussian_and_origin_likelihoods=True)
        contracts = [("evaluations", budget) for budget in spec["evaluation_budgets"]]
        contracts += [("wall_time", spec["wall_seconds"]), ("memory", spec["memory_bytes"])]
        for axis, ceiling in contracts:
            for seed in p["evaluation_seeds"]:
                labels = spec["algorithms"]
                for label in labels[seed % 2:] + labels[:seed % 2]:
                    factor = 8 if label == "graph" else 2
                    particles = (int(ceiling) // factor if axis == "evaluations" else
                                 time_particles[label] if axis == "wall_time" else spec["memory_evaluation_ceiling"] // factor)
                    request = dict(case=case, algorithm=label, particles=particles, seed=seed,
                                   warmup_seed=spec["initial_warmup_seed"])
                    row = supervised_dynamic(request, wall_seconds=ceiling if axis == "wall_time" else None,
                                             rss_bytes=ceiling if axis == "memory" else None)
                    row.update(axis=axis, ceiling=ceiling, case=case, seed=seed, algorithm=label)
                    if row["status"] == "OK":
                        result = row.pop("result")
                        row.update(work=result["work"], posterior_sha256=result["posterior_sha256"],
                                   input_sha256=result["observations_sha256"], model_sha256=result["model_sha256"])
                        score_start = perf_counter()
                        row["errors"] = differences(result, oracle)
                        row["independent_scoring_seconds"] = perf_counter() - score_start
                        if axis == "evaluations":
                            require(result["work"]["target_evaluations"] == ceiling, "unequal logical dynamic work")
                        require(result["work"]["physical_target_evaluations"] + result["work"]["target_cache_hits"]
                                == result["work"]["target_evaluations"], "dynamic physical/cache accounting mismatch")
                    rows.append(row)
            print(f"dynamic {case} {axis} {ceiling}: completed {len(rows)} recorded trials", flush=True)
    summary = dynamic_summary(rows, p)
    return dict(pilot_trials=pilots, pilot_selected_time_particles=time_particles, oracle_evidence=oracle_evidence,
                trials=rows, summary=summary, status_counts=dict(Counter(r["status"] for r in rows)),
                complete_outcome_accounting=True, successful_rows_only_not_used_as_failure_denominator=True,
                actual_wall_time_equality_claimed=False, hard_memory_reservation_claimed=False,
                matched_axes=["logical_target_evaluation_ceiling", "solver_wall_deadline", "observed_whole_process_rss_ceiling"])


def dynamic_summary(rows, p):
    spec, summary = p["dynamic"], []
    for case in spec["cases"]:
        for axis in ("evaluations", "wall_time", "memory"):
            limits = sorted({r["ceiling"] for r in rows if r["axis"] == axis})
            for ceiling in limits:
                for label in spec["algorithms"]:
                    selected = [r for r in rows if (r["case"], r["axis"], r["ceiling"], r["algorithm"])
                                == (case, axis, ceiling, label)]
                    passed = [r for r in selected if r["status"] == "OK"]
                    summary.append(dict(case=case, axis=axis, ceiling=ceiling, algorithm=label,
                                        statuses=dict(Counter(r["status"] for r in selected)),
                                        solver_latency_successful=stats([r["solver_seconds"] for r in passed]),
                                        cold_setup_latency_all=stats([r["setup_seconds"] for r in selected if r["setup_seconds"] is not None]),
                                        peak_rss_all=stats([r["peak_observed_rss_bytes"] for r in selected]),
                                        logical_work_successful=stats([r["work"]["target_evaluations"] for r in passed]),
                                        physical_calls_successful=stats([r["work"]["physical_target_evaluations"] for r in passed]),
                                        errors_successful={key: stats([r["errors"][key] for r in passed])
                                                           for key in (passed[0]["errors"] if passed else [])}))
    return summary


def source_bindings():
    paths = ["runtime/source/ffbbp/dev59_budget.py", "runtime/source/ffbbp/dev59_certified_inference.py",
             "runtime/source/ffbbp/dev58_certified_inference.py", "runtime/source/ffbbp/dev54_finite_bounds.py",
             "runtime/source/ffbbp/advance_dynamic.py", "runtime/source/ffbbp_research_reference/advance_dynamic_oracle.py",
             "runtime/source/scripts/advance_dynamic_benchmark.py", "verification/diagnostics/dev59_benchmark.py"]
    return {path: sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}


def run(sections):
    p = protocol()
    before = source_bindings()
    begin = perf_counter()
    result = dict(schema=SCHEMA, protocol_sha256=PROTOCOL_SHA256, source_sha256=before,
                  python=platform.python_version(), machine=platform.machine(), platform=platform.system(),
                  sections={}, requested_sections=sections,
                  measurement_environment=dict(dedicated_idle_host=False, resource_isolation=False,
                      other_workloads_excluded=False, cpu_count=os.cpu_count(),
                      load_average_start=list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
                      stable_deployment_performance_claimed=False),
                  limits=dict(synthetic_only=True, independent_study=False, scientific_qualification=False,
                              release_authorized=False, optimal_allocation_proved=False))
    functions = dict(cache=run_cache, portfolio=run_portfolio, polynomial=run_polynomial, dynamic=run_dynamic)
    for name in sections:
        print("running " + name, flush=True)
        result["sections"][name] = functions[name](p)
    require(before == source_bindings(), "benchmark inputs or implementation changed during execution")
    result["elapsed_seconds"] = perf_counter() - begin
    result["measurement_environment"]["load_average_end"] = list(os.getloadavg()) if hasattr(os, "getloadavg") else None
    result["all_planned_sections_executed"] = set(sections) == set(functions)
    return result


def check(report):
    require(report["schema"] == SCHEMA and report["protocol_sha256"] == PROTOCOL_SHA256,
            "wrong benchmark schema/protocol")
    require(report["source_sha256"] == source_bindings(), "benchmark source differs from receipt")
    require(all(report["measurement_environment"][k] is False for k in
                ("dedicated_idle_host", "resource_isolation", "other_workloads_excluded", "stable_deployment_performance_claimed")),
            "shared-host measurements promoted to isolated performance")
    p = protocol()
    require(set(report["sections"]) == set(report["requested_sections"]), "missing requested benchmark section")
    require(report["all_planned_sections_executed"] is
            (set(report["sections"]) == {"cache", "portfolio", "polynomial", "dynamic"}),
            "incorrect full-campaign claim")
    if "cache" in report["sections"]:
        from ffbbp.dev58_certified_inference import partition_bounds
        rows = report["sections"]["cache"]["rows"]
        require([r["cells"] for r in rows] == p["cache"]["cell_counts"], "incomplete cache scale curve")
        for row in rows:
            value = partition_bounds(*cache_fixture(row["cells"]), steps=p["cache"]["bisection_steps"])
            value = {k: [str(x) for x in v] for k, v in value.items()}
            require(row["result_sha256"] == digest(value) and row["exact_output_identical"] is True,
                    "cache exact result differs")
            n = p["cache"]["repetitions"]
            require(len(row["direct_seconds"]) == len(row["cached_seconds"]) == n and
                    row["cache"]["logical_requests"] == n and row["cache"]["physical_solver_calls"] == 1
                    and row["cache"]["hits"] == n - 1, "cache logical/physical work differs")
            require(row["direct_summary"] == stats(row["direct_seconds"])
                    and row["warm_cached_summary"] == stats(row["cached_seconds"][1:])
                    and row["cold_cached_seconds"] == row["cached_seconds"][0]
                    and row["complete_batch_speed_ratio"] == sum(row["direct_seconds"]) / sum(row["cached_seconds"]),
                    "cache descriptive reduction differs from timing samples")
    if "polynomial" in report["sections"]:
        from dev59_numerical import verify_adaptive
        rows = report["sections"]["polynomial"]["trials"]
        expected = {(c["name"], b, s) for c in p["polynomial"]["cases"]
                    for b in p["polynomial"]["evaluation_budgets"] for s in p["polynomial"]["strategies"]}
        require(len(rows) == len(expected) and {(r["case"], r["budget"], r["strategy"]) for r in rows} == expected,
                "incomplete polynomial trial identities")
        cases = {c["name"]: c for c in p["polynomial"]["cases"]}
        for row in rows:
            case = cases[row["case"]]
            payload = polynomial_payload(case, row["budget"], row["strategy"], p)
            verify_adaptive(payload, row["certificate"])
            require(digest(row["certificate"]) == row["certificate_sha256"]
                    and row["exact_posterior"] == str(poly_exact(case)), "polynomial certificate or oracle digest differs")
            require(len(row["seconds"]) == len(p["evaluation_seeds"]) and row["latency"] == stats(row["seconds"]),
                    "polynomial latency accounting differs")
            certificate = row["certificate"]
            require(row["input_sha256"] == certificate["input_sha256"] and row["status"] == certificate["status"]
                    and row["accounting"] == certificate["accounting"], "polynomial summary differs from certificate")
            if certificate["certificate_valid"]:
                lo, hi = map(F, certificate["results"][0]["posterior"])
                exact = poly_exact(case)
                require(lo <= exact <= hi and row["width"] == str(hi - lo)
                        and row["midpoint_error"] == str(abs((lo + hi) / 2 - exact))
                        and row["interval_contains_exact"] is True, "polynomial quality reduction differs")
            else:
                require(row["width"] is row["midpoint_error"] is row["interval_contains_exact"] is None,
                        "unresolved polynomial promoted to certified")
        comparisons = []
        for case in p["polynomial"]["cases"]:
            for budget in p["polynomial"]["evaluation_budgets"]:
                pair = {r["strategy"]: r for r in rows if r["case"] == case["name"] and r["budget"] == budget}
                a, b = pair["uniform"]["width"], pair["uncertainty"]["width"]
                relation = ("unresolved" if a is None or b is None else
                            "narrower" if F(b) < F(a) else "wider" if F(b) > F(a) else "equal")
                comparisons.append(dict(case=case["name"], budget=budget, uniform_width=a, adaptive_width=b, relation=relation))
        require(report["sections"]["polynomial"]["comparisons"] == comparisons
                and report["sections"]["polynomial"]["outcomes"] == dict(Counter(r["relation"] for r in comparisons)),
                "polynomial comparison denominator differs")
    if "portfolio" in report["sections"]:
        from ffbbp.dev59_budget import verify_allocation
        rows = report["sections"]["portfolio"]["trials"]
        require(len(rows) == len(p["evaluation_seeds"]) * len(p["portfolio"]["evaluation_budgets"]) * 2,
                "incomplete portfolio accounting")
        identities = set()
        for row in rows:
            key = row["seed"], row["budget"], row["strategy"]
            require(key not in identities, "duplicate portfolio trial")
            identities.add(key)
            queries, _, exact = portfolio_fixture(row["seed"], p["portfolio"])
            verify_allocation(queries, row["certificate"])
            require(digest(row["certificate"]) == row["certificate_sha256"], "portfolio certificate digest")
            require(row["exact_posteriors"] == [str(v) for v in exact], "exact finite oracle changed")
            require(row["weighted_width"] == row["certificate"]["weighted_width"]
                    and row["logical_units_spent"] == row["certificate"]["logical_units_spent"] == row["budget"]
                    and row["callback_attempts"] == row["certificate"]["callback_attempts"]
                    and row["status"] == row["certificate"]["status"]
                    and row["cache_delta"] == row["certificate"]["cache_delta"], "portfolio summary differs from transcript")
            intervals = [tuple(map(F, value["posterior"])) for value in row["certificate"]["final"]]
            error = max(abs((lo + hi) / 2 - truth) for (lo, hi), truth in zip(intervals, exact))
            require(all(lo <= truth <= hi for (lo, hi), truth in zip(intervals, exact))
                    and row["interval_contains_exact"] is True and row["maximum_midpoint_error"] == str(error),
                    "portfolio reference error or containment differs")
        require(identities == {(s, b, strategy) for s in p["evaluation_seeds"]
                               for b in p["portfolio"]["evaluation_budgets"]
                               for strategy in p["portfolio"]["strategies"]}, "unfrozen portfolio trial identity")
        comparisons = []
        for seed in p["evaluation_seeds"]:
            for budget in p["portfolio"]["evaluation_budgets"]:
                pair = {r["strategy"]: r for r in rows if r["seed"] == seed and r["budget"] == budget}
                before, after = (F(pair[s]["weighted_width"]) for s in ("round_robin", "width_per_cost"))
                comparisons.append(dict(seed=seed, budget=budget, fixed_width=str(before), adaptive_width=str(after),
                                        reduction=str(before - after),
                                        relation="narrower" if after < before else "wider" if after > before else "equal"))
        require(report["sections"]["portfolio"]["comparisons"] == comparisons
                and report["sections"]["portfolio"]["outcomes"] == dict(Counter(r["relation"] for r in comparisons)),
                "portfolio comparison denominator differs")
        require(report["sections"]["portfolio"]["latency_by_strategy"] ==
                {s: stats([r["seconds"] for r in rows if r["strategy"] == s]) for s in p["portfolio"]["strategies"]},
                "portfolio latency reduction differs")
    if "dynamic" in report["sections"]:
        rows = report["sections"]["dynamic"]["trials"]
        wanted = len(p["dynamic"]["cases"]) * (len(p["dynamic"]["evaluation_budgets"]) + 2) * len(p["evaluation_seeds"]) * 2
        require(len(rows) == wanted, "incomplete dynamic outcome accounting")
        seen = set()
        for row in rows:
            key = row["case"], row["axis"], row["ceiling"], row["seed"], row["algorithm"]
            require(key not in seen, "duplicate dynamic outcome")
            seen.add(key)
            require(row["status"] in {"OK", "REFUSED", "ERROR", "TIME_LIMIT", "MEMORY_LIMIT", "INCOMPLETE", "SETUP_TIMEOUT"},
                    "unknown dynamic outcome")
            if row["status"] == "OK":
                require(row["work"]["target_evaluations"] == row["work"]["physical_target_evaluations"] + row["work"]["target_cache_hits"],
                        "dynamic work ledger differs")
                if row["axis"] == "evaluations":
                    require(row["work"]["target_evaluations"] == row["ceiling"], "unequal evaluation budget")
                if row["axis"] == "wall_time":
                    require(row["solver_seconds"] <= row["ceiling"], "time excess promoted to pass")
                if row["axis"] == "memory":
                    require(row["peak_observed_rss_bytes"] <= row["ceiling"], "RSS excess promoted to pass")
        contracts = [("evaluations", b) for b in p["dynamic"]["evaluation_budgets"]]
        contracts += [("wall_time", p["dynamic"]["wall_seconds"]), ("memory", p["dynamic"]["memory_bytes"])]
        require(seen == {(case, axis, ceiling, seed, label) for case in p["dynamic"]["cases"]
                          for axis, ceiling in contracts for seed in p["evaluation_seeds"]
                          for label in p["dynamic"]["algorithms"]}, "unfrozen dynamic trial identity")
        require(report["sections"]["dynamic"]["status_counts"] == dict(Counter(r["status"] for r in rows)),
                "dynamic failure denominator changed")
        require(report["sections"]["dynamic"]["summary"] == dynamic_summary(rows, p),
                "dynamic descriptive reduction differs from observed samples")
    require(report["limits"] == dict(synthetic_only=True, independent_study=False, scientific_qualification=False,
                                    release_authorized=False, optimal_allocation_proved=False), "benchmark scope promotion")
    return dict(valid=True, sections=sorted(report["sections"]), source_bound=True,
                measurements_reexecuted_in_check=False, independent_acceptance=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sections", nargs="+", choices=("cache", "portfolio", "polynomial", "dynamic"),
                        default=["cache", "portfolio", "polynomial", "dynamic"])
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    if args.check is not None:
        print(json.dumps(check(json.loads(args.check.read_bytes())), sort_keys=True))
        return
    require(args.output is not None and not args.output.exists(), "a new output path is required")
    require(len(args.sections) == len(set(args.sections)), "duplicate campaign section")
    result = run(args.sections)
    check(result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(result, indent=2, sort_keys=True, allow_nan=False).encode() + b"\n")
    print(json.dumps(dict(output=str(args.output), sha256=sha256(args.output.read_bytes()).hexdigest(),
                          all_planned_sections_executed=result["all_planned_sections_executed"]), sort_keys=True))


if __name__ == "__main__":
    main()
