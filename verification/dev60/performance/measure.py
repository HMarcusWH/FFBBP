"""Measure both solver routes on the original 180 DEV59 requests.

The reference and successor use fresh workers under the original supervisor.
Pilot counts come from the historical receipt, never from evaluation timings.
The output includes complete, unrounded solver results for private replay.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "verification/diagnostics"))
import dev59_benchmark as benchmark
import ffbbp

ffbbp.__path__.append(str(HERE.parent / "runtime/ffbbp"))
BENCHMARK = ROOT / "verification/evidence/DEV59_BENCHMARK.json"
NUMERICAL = ROOT / "verification/evidence/DEV59_NUMERICAL.json"
RUNTIME = HERE.parent / "runtime/ffbbp/dev60_performance.py"
ORIGINAL = "dae76dcf03991e51b24346176f05c77e58a9b51bf9daec38f58dfc74b84eb1df"
NUMERIC = "f38076fc70723923c2e948e450080ecb8fb859a163018f5d8772a4fa70aefb62"
require = benchmark.require


def bindings():
    original = benchmark.source_bindings()
    paths = [Path(__file__), BENCHMARK, NUMERICAL, RUNTIME, benchmark.PROTOCOL,
             ROOT / "verification/diagnostics/dev59_numerical.py"]
    paths += [ROOT / "runtime/source/ffbbp" / (name + ".py") for name in
              ("variable_group", "variable_group_smc", "u05_joint", "u05_joint_smc")]
    original.update({path.relative_to(ROOT).as_posix(): benchmark.sha256(path.read_bytes()).hexdigest()
                     for path in paths})
    return original


def historical():
    require(benchmark.sha256(BENCHMARK.read_bytes()).hexdigest() == ORIGINAL,
            "historical benchmark was replaced")
    require(benchmark.sha256(NUMERICAL.read_bytes()).hexdigest() == NUMERIC,
            "historical numerical campaign was replaced")
    benchmark.protocol()
    report = json.loads(BENCHMARK.read_bytes())
    require(report["source_sha256"] == benchmark.source_bindings(), "historical source drift")
    return report["sections"]["dynamic"]


def cached_worker(connection, request):
    """Match the original ready/go handshake and warm up in this process only."""
    begin = perf_counter()
    try:
        for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ[key] = "1"
        from ffbbp.advance_dynamic import demo_model
        from ffbbp.dev60_performance import infer_cached
        from scripts.advance_dynamic_benchmark import fixtures
        model, epochs = demo_model(continuous=False), fixtures()[request["case"]]
        config = benchmark._dynamic_configuration(request["algorithm"], request["particles"])
        warm = perf_counter()
        infer_cached(model, epochs, seed=request["warmup_seed"], **config)
        warmup = perf_counter() - warm
        connection.send(dict(event="ready", setup_seconds=perf_counter() - begin, warmup_seconds=warmup))
        require(connection.recv() == "go", "missing supervisor start")
        start = perf_counter()
        result, cache = infer_cached(model, epochs, seed=request["seed"], **config)
        seconds = perf_counter() - start
        connection.send(dict(event="solved", solver_seconds=seconds))
        connection.send(dict(event="result", result=dict(solver=result, cache=cache)))
    except Exception as exc:
        try:
            connection.send(dict(event="error", exception=type(exc).__name__, reason=str(exc)[:800]))
        except (BrokenPipeError, OSError):
            pass
    finally:
        connection.close()


def paired(path):
    """Single-threaded benchmark driver. Each route is a separate spawned worker."""
    before, original = bindings(), historical()
    import numpy
    import psutil
    start = perf_counter()
    with path.open("x", encoding="utf-8") as out:
        def emit(data):
            out.write(benchmark.canonical(data).decode("ascii") + "\n")
            out.flush()

        emit(dict(schema="FFBBP_DEV60_FIXED_REQUESTS_V1", sources=before,
                  python=platform.python_version(), machine=platform.machine(),
                  platform=platform.system(), numpy=numpy.__version__, psutil=psutil.__version__,
                  cpu_count=os.cpu_count(), isolated=False,
                  load_start=list(os.getloadavg()) if hasattr(os, "getloadavg") else None))
        worker = benchmark._dynamic_worker
        for i, t in enumerate(original["trials"]):
            # Keep each historical fixture, seed and particle count. Rotate
            # route order within each algorithm to avoid a fixed second mover.
            routes = ("direct", "cached")
            if (i // 2) % 2:
                routes = routes[::-1]
            pair = {}
            for route in routes:
                try:
                    # Only the single-threaded supervisor's spawn target varies.
                    benchmark._dynamic_worker = cached_worker if route == "cached" else worker
                    row = benchmark.supervised_dynamic(t["request"], wall_seconds=t["wall_seconds_limit"],
                                                       rss_bytes=t["rss_bytes_limit"])
                finally:
                    benchmark._dynamic_worker = worker
                if route == "cached" and row["status"] == "OK":
                    both = row.pop("result")
                    row.update(result=both["solver"], cache=both["cache"])
                pair[route] = row
            emit(dict(index=i, order=routes, **pair))
            if (i + 1) % 12 == 0:
                print("trial pairs recorded", i + 1, flush=True)
        require(before == bindings(), "sources changed during execution")
        emit(dict(load_end=list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
                  elapsed_seconds=perf_counter()-start))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    paired(parser.parse_args().out)
