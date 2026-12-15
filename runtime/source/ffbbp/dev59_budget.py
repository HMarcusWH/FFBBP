"""Bounded resource allocation for conditional finite-query certificates.

This opt-in research module has no worker admission or production authority.
It reuses the DEV58 partition solver and its separate pivot checker. A callback
may reveal one cell's likelihood and observable only after that cell is chosen.
The original target, normalized masses and enclosure premises stay fixed.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
import json
import re

from . import dev58_certified_inference as partition

QUERY_SCHEMA = "FFBBP_DEV59_FINITE_QUERY_V1"
REPORT_SCHEMA = "FFBBP_DEV59_PORTFOLIO_V1"
CACHE_SCHEMA = "FFBBP_DEV59_PARTITION_CACHE_V1"
MAX_QUERIES = 16
MAX_BUDGET = 1048576
MAX_CALLBACKS = 2048


class AllocationRefusal(ValueError):
    """The request is outside the declared finite allocation contract."""


def _require(value, reason):
    if not value:
        raise AllocationRefusal(reason)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _q(value):
    try:
        return partition._rational(value)
    except partition.PartitionRefusal as exc:
        raise AllocationRefusal(str(exc)) from exc


def _hash(value):
    return sha256(_canonical(value)).hexdigest()


def _digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _pairs(value):
    try:
        return tuple(partition._boxes(value))
    except partition.PartitionRefusal as exc:
        raise AllocationRefusal(str(exc)) from exc


@dataclass(frozen=True)
class FiniteQuery:
    """A finite conditional target with pre-existing, asserted cell envelopes.

    ``target_sha256`` identifies the caller's frozen target. It is an identity
    binding, not authentication of the upstream mathematical premises. Costs
    are explicit logical units per callback; they are not wall-clock estimates.
    """

    name: str
    target_sha256: str
    masses: tuple
    likelihoods: tuple
    observables: tuple
    costs: tuple
    weight: F = F(1)

    def __post_init__(self):
        _require(type(self.name) is str and 0 < len(self.name) <= 128,
                 "query requires a bounded nonempty name")
        _require(_digest(self.target_sha256), "target requires a lowercase SHA256")
        _require(type(self.masses) in (tuple, list), "masses must be an explicit sequence")
        _require(1 <= len(self.masses) <= partition.MAX_CELLS, "one to 128 cells required")
        p = tuple(_q(v) for v in self.masses)
        f, g = _pairs(self.likelihoods), _pairs(self.observables)
        _require(len(p) == len(f) == len(g), "cell dimensions disagree")
        _require(all(v >= 0 for v in p) and sum(p) == 1, "cell masses must normalize exactly")
        _require(all(lo >= 0 for lo, _ in f), "negative likelihood enclosure")
        _require(sum(w * lo for w, (lo, _) in zip(p, f)) > 0,
                 "positive common evidence floor required")
        _require(type(self.costs) in (tuple, list) and len(self.costs) == len(p)
                 and all(type(v) is int and 1 <= v <= MAX_BUDGET for v in self.costs),
                 "positive integer cost per cell required")
        weight = _q(self.weight)
        _require(weight > 0, "positive objective weight required")
        object.__setattr__(self, "masses", p)
        object.__setattr__(self, "likelihoods", f)
        object.__setattr__(self, "observables", g)
        object.__setattr__(self, "costs", tuple(self.costs))
        object.__setattr__(self, "weight", weight)

    def document(self):
        return dict(schema=QUERY_SCHEMA, name=self.name, target_sha256=self.target_sha256,
                    masses=[str(v) for v in self.masses],
                    likelihoods=[[str(a), str(b)] for a, b in self.likelihoods],
                    observables=[[str(a), str(b)] for a, b in self.observables],
                    costs=list(self.costs), weight=str(self.weight))

    @property
    def binding(self):
        return _hash(self.document())


@dataclass(frozen=True)
class CellObservation:
    """A selected cell value; the checker checks identity and enclosure inclusion."""

    query_sha256: str
    target_sha256: str
    cell: int
    likelihood: F
    observable: F


class PartitionBoundsCache:
    """An instance-local LRU for pure partition calculations.

    Canonical keys contain every scalar and precision setting. Entries are
    immutable tuples and returned containers are fresh. The byte limit counts
    canonical serialized keys and results, not total Python or native memory.
    Refused calculations are never cached; successful misses still run the
    independent DEV58 pivot checker before insertion.
    """

    def __init__(self, *, max_entries=16, max_serialized_bytes=1048576):
        _require(type(max_entries) is int and 0 <= max_entries <= 256, "cache entry cap outside 0..256")
        _require(type(max_serialized_bytes) is int and 0 <= max_serialized_bytes <= 16777216,
                 "cache serialized byte cap outside 0..16777216")
        self.max_entries = max_entries
        self.max_serialized_bytes = max_serialized_bytes
        self._data = OrderedDict()
        self._bytes = 0
        self.logical_requests = self.physical_solver_calls = self.hits = self.evictions = 0

    def compute(self, masses, likelihoods, observables, *, steps=48):
        _require(type(steps) is int and 1 <= steps <= 128, "bisection steps outside 1..128")
        # Validate even hits: a numerically equal but forbidden input type must
        # never inherit admission from an earlier, properly typed request.
        p, f, g = partition._inputs(masses, likelihoods, observables)
        key = _canonical(dict(schema=CACHE_SCHEMA, steps=steps,
                              boxes=[[[str(a), str(b)] for a, b in box] for box in (p, f, g)]))
        self.logical_requests += 1
        if key in self._data:
            self.hits += 1
            value, size = self._data.pop(key)
            self._data[key] = (value, size)
        else:
            self.physical_solver_calls += 1
            result = partition.partition_bounds(p, f, g, steps=steps)
            value = (tuple(result["evidence"]), tuple(result["posterior"]))
            size = len(key) + len(_canonical([[str(x) for x in pair] for pair in value]))
            if self.max_entries and size <= self.max_serialized_bytes:
                while self._data and (len(self._data) >= self.max_entries
                                      or self._bytes + size > self.max_serialized_bytes):
                    _, (_, old_size) = self._data.popitem(last=False)
                    self._bytes -= old_size
                    self.evictions += 1
                self._data[key] = (value, size)
                self._bytes += size
        return {"evidence": tuple(value[0]), "posterior": tuple(value[1])}

    def stats(self):
        return dict(logical_requests=self.logical_requests, physical_solver_calls=self.physical_solver_calls,
                    hits=self.hits, evictions=self.evictions, entries=len(self._data),
                    serialized_bytes=self._bytes, max_entries=self.max_entries,
                    max_serialized_bytes=self.max_serialized_bytes)


def _inputs(queries, budget, strategy, steps):
    _require(type(queries) in (tuple, list) and 1 <= len(queries) <= MAX_QUERIES,
             "one to 16 finite queries required")
    _require(all(type(q) is FiniteQuery for q in queries), "unsupported query family")
    _require(len({q.name for q in queries}) == len(queries), "duplicate query names")
    _require(type(budget) is int and 0 <= budget <= MAX_BUDGET, "integer logical budget outside contract")
    _require(strategy in ("round_robin", "width_per_cost"), "unsupported routing policy")
    _require(type(steps) is int and 1 <= steps <= 128, "bisection steps outside 1..128")


def _serial_bounds(value):
    return {k: [str(x) for x in value[k]] for k in ("evidence", "posterior")}


def _read_bounds(value):
    _require(type(value) is dict and set(value) == {"evidence", "posterior"}, "invalid bounds fields")
    result = {}
    for k in value:
        _require(type(value[k]) is list and len(value[k]) == 2
                 and all(type(v) is str and len(v) <= 2600 and
                         re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?", v)
                         for v in value[k]), "invalid result pair")
        try:
            pair = tuple(F(v) for v in value[k])
        except (ValueError, ZeroDivisionError, OverflowError) as exc:
            raise AllocationRefusal("invalid result rational") from exc
        _require(all(max(v.numerator.bit_length(), v.denominator.bit_length()) <= 4096 for v in pair)
                 and pair[0] <= pair[1], "result rational outside contract")
        _require([str(v) for v in pair] == value[k], "result rational must use canonical integer/fraction notation")
        result[k] = pair
    return result


def _bounds(query, likelihoods, observables, seen, cache, steps, previous=None):
    masses = [(p, p) for p in query.masses]
    if len(seen) == len(query.masses):
        z = sum(p * f[0] for p, f in zip(query.masses, likelihoods))
        y = sum(p * f[0] * g[0] for p, f, g in zip(query.masses, likelihoods, observables)) / z
        result = {"evidence": (z, z), "posterior": (y, y)}
        partition.verify_partition_result(masses, likelihoods, observables, result)
    else:
        result = cache.compute(masses, likelihoods, observables, steps=steps)
        if previous is not None:
            lo = max(result["posterior"][0], previous["posterior"][0])
            hi = min(result["posterior"][1], previous["posterior"][1])
            _require(lo <= hi, "inconsistent nested enclosures")
            result["posterior"] = (lo, hi)
            partition.verify_partition_result(masses, likelihoods, observables, result)
    return result


def _next_cell(query, seen, remaining):
    eligible = [i for i in range(len(query.masses)) if i not in seen and query.costs[i] <= remaining]
    if not eligible:
        return None
    span = max(b for _, b in query.observables) - min(a for a, _ in query.observables)
    # This pre-evaluation priority uses only certified prior envelopes. It is a
    # scheduling heuristic; no theorem says it maximizes actual error reduction.
    def score(i):
        f0, f1 = query.likelihoods[i]
        g0, g1 = query.observables[i]
        return query.masses[i] * ((f1 - f0) * span + f1 * (g1 - g0)) / query.costs[i]
    return max(eligible, key=lambda i: (score(i), -i))


def _observation(query, selected, observation):
    _require(type(observation) is CellObservation, "callback requires a typed cell observation")
    _require(observation.query_sha256 == query.binding and observation.target_sha256 == query.target_sha256,
             "callback changed target or query binding")
    _require(type(observation.cell) is int and observation.cell == selected, "callback changed selected cell")
    f, g = _q(observation.likelihood), _q(observation.observable)
    _require(query.likelihoods[selected][0] <= f <= query.likelihoods[selected][1]
             and query.observables[selected][0] <= g <= query.observables[selected][1],
             "callback value outside the declared enclosure")
    return f, g


def allocate(queries, evaluate, *, budget, strategy="width_per_cost", steps=32, cache=None):
    """Allocate explicit evaluation units and return conditional certificates.

    ``evaluate(query, selected_cell)`` must return ``CellObservation``. The
    callback sees the chosen cell only; the routing policy receives no unknown
    values, ground truth or downstream score. A failed callback spends its
    declared cost and terminates with ``REFUSED``. Already established bounds
    remain individually checkable and no failed result replaces a certificate.
    """
    _inputs(queries, budget, strategy, steps)
    _require(callable(evaluate), "a callable cell evaluator is required")
    cache = PartitionBoundsCache() if cache is None else cache
    _require(type(cache) is PartitionBoundsCache, "unsupported cache")
    before_cache = cache.stats()
    f = [list(q.likelihoods) for q in queries]
    g = [list(q.observables) for q in queries]
    seen = [set() for _ in queries]
    bounds = [_bounds(q, ff, gg, s, cache, steps) for q, ff, gg, s in zip(queries, f, g, seen)]
    initial = [_serial_bounds(v) for v in bounds]
    transcript, spent, cursor = [], 0, 0
    refusal = None
    attempted = 0
    while attempted < MAX_CALLBACKS:
        choices = [(j, _next_cell(q, seen[j], budget - spent)) for j, q in enumerate(queries)]
        choices = [(j, i) for j, i in choices if i is not None]
        if not choices:
            break
        if strategy == "round_robin":
            j, i = min(choices, key=lambda row: ((row[0] - cursor) % len(queries), row[0]))
            cursor = (j + 1) % len(queries)
        else:
            def value(row):
                k, cell = row
                lo, hi = bounds[k]["posterior"]
                return (queries[k].weight * (hi - lo) / queries[k].costs[cell], -k)
            j, i = max(choices, key=value)
        q = queries[j]
        spent += q.costs[i]
        attempted += 1
        try:
            ff, gg = _observation(q, i, evaluate(q, i))
        except (AllocationRefusal, ValueError, TypeError, ArithmeticError, RuntimeError) as exc:
            refusal = dict(query=j, cell=i, cost=q.costs[i], exception=type(exc).__name__,
                           reason=str(exc)[:512])
            break
        f[j][i], g[j][i] = (ff, ff), (gg, gg)
        seen[j].add(i)
        old_width = bounds[j]["posterior"][1] - bounds[j]["posterior"][0]
        bounds[j] = _bounds(q, f[j], g[j], seen[j], cache, steps, bounds[j])
        new_width = bounds[j]["posterior"][1] - bounds[j]["posterior"][0]
        transcript.append(dict(query=j, cell=i, cost=q.costs[i], query_sha256=q.binding,
                               target_sha256=q.target_sha256, likelihood=str(ff), observable=str(gg),
                               width_before=str(old_width), width_after=str(new_width),
                               certified_width_reduction=str(old_width - new_width),
                               result=_serial_bounds(bounds[j])))
    complete = all(len(s) == len(q.masses) for q, s in zip(queries, seen))
    after_cache = cache.stats()
    report = dict(schema=REPORT_SCHEMA, strategy=strategy, steps=steps, logical_budget=budget,
                  logical_units_spent=spent, callback_attempts=attempted,
                  successful_callback_calls=len(transcript), physical_callback_calls=attempted,
                  query_sha256=[q.binding for q in queries], target_sha256=[q.target_sha256 for q in queries],
                  initial=initial, final=[_serial_bounds(v) for v in bounds], transcript=transcript,
                  evaluated_cells=[sorted(s) for s in seen],
                  weighted_width=str(sum(q.weight * (v["posterior"][1] - v["posterior"][0])
                                         for q, v in zip(queries, bounds))),
                  status="REFUSED" if refusal else ("COMPLETE" if complete else "BUDGET_EXHAUSTED"),
                  refusal=refusal, exact_finite_evaluation_complete=complete,
                  cache_delta={k: after_cache[k] - before_cache[k] for k in
                               ("logical_requests", "physical_solver_calls", "hits", "evictions")},
                  limits=dict(conditional_on_supplied_enclosures=True, synthetic_research_only=True,
                              full_trajectory_tv=False, optimal_allocation_proved=False,
                              independent_acceptance=False, release_authorized=False))
    verify_allocation(queries, report)
    return report


def verify_allocation(queries, report):
    """Check the finite transcript, budgets and every interval independently.

    This checker does not invoke the cache or the allocator. The DEV58 pivot
    witness checks each interval on its updated box, and exact final sums are
    computed independently after all cells have been revealed. The callback's
    factual provenance and original enclosure premises remain caller supplied.
    """
    _require(type(report) is dict and report.get("schema") == REPORT_SCHEMA, "wrong allocation schema")
    expected = {"schema", "strategy", "steps", "logical_budget", "logical_units_spent", "callback_attempts",
                "successful_callback_calls", "physical_callback_calls", "query_sha256", "target_sha256",
                "initial", "final", "transcript", "evaluated_cells", "weighted_width", "status", "refusal",
                "exact_finite_evaluation_complete", "cache_delta", "limits"}
    _require(set(report) == expected, "wrong allocation fields")
    _inputs(queries, report["logical_budget"], report["strategy"], report["steps"])
    _require(report["query_sha256"] == [q.binding for q in queries]
             and report["target_sha256"] == [q.target_sha256 for q in queries], "changed allocation target")
    _require(all(type(report[k]) is int and report[k] >= 0 for k in
                 ("logical_units_spent", "callback_attempts", "successful_callback_calls", "physical_callback_calls")),
             "invalid work accounting")
    _require(type(report["transcript"]) is list and len(report["transcript"]) <= MAX_CALLBACKS,
             "transcript outside finite cap")
    _require(type(report["initial"]) is list and type(report["final"]) is list
             and len(report["initial"]) == len(report["final"]) == len(queries), "missing query certificate")
    f = [list(q.likelihoods) for q in queries]
    g = [list(q.observables) for q in queries]
    seen = [set() for _ in queries]
    bounds = [_read_bounds(v) for v in report["initial"]]
    for q, ff, gg, value in zip(queries, f, g, bounds):
        partition.verify_partition_result([(p, p) for p in q.masses], ff, gg, value)
    spent, cursor = 0, 0
    for row in report["transcript"]:
        _require(type(row) is dict and set(row) == {"query", "cell", "cost", "query_sha256", "target_sha256",
                 "likelihood", "observable", "width_before", "width_after", "certified_width_reduction", "result"},
                 "wrong transcript row fields")
        j, i = row["query"], row["cell"]
        _require(type(j) is int and 0 <= j < len(queries), "invalid query index")
        q = queries[j]
        _require(type(i) is int and 0 <= i < len(q.masses) and i not in seen[j], "repeated or invalid cell")
        eligible = [(k, _next_cell(qq, seen[k], report["logical_budget"] - spent))
                    for k, qq in enumerate(queries)]
        eligible = [(k, cell) for k, cell in eligible if cell is not None]
        _require(bool(eligible), "transcript continues after its budget")
        if report["strategy"] == "round_robin":
            expected_choice = min(eligible, key=lambda x: ((x[0] - cursor) % len(queries), x[0]))
            cursor = (expected_choice[0] + 1) % len(queries)
        else:
            expected_choice = max(eligible, key=lambda x: (
                queries[x[0]].weight * (bounds[x[0]]["posterior"][1] - bounds[x[0]]["posterior"][0])
                / queries[x[0]].costs[x[1]], -x[0]))
        _require((j, i) == expected_choice, "transcript does not follow its declared policy")
        _require(type(row["cost"]) is int and row["cost"] == q.costs[i], "changed declared cost")
        ff, gg = _observation(q, i, CellObservation(row["query_sha256"], row["target_sha256"], i,
                                                    row["likelihood"], row["observable"]))
        spent += row["cost"]
        _require(spent <= report["logical_budget"], "evaluation budget overrun")
        f[j][i], g[j][i] = (ff, ff), (gg, gg)
        seen[j].add(i)
        value = _read_bounds(row["result"])
        partition.verify_partition_result([(p, p) for p in q.masses], f[j], g[j], value)
        old, new = bounds[j]["posterior"], value["posterior"]
        _require(old[0] <= new[0] <= new[1] <= old[1], "non-nested posterior intervals")
        _require(row["width_before"] == str(old[1] - old[0]) and row["width_after"] == str(new[1] - new[0])
                 and row["certified_width_reduction"] == str((old[1] - old[0]) - (new[1] - new[0])),
                 "incorrect width reduction")
        bounds[j] = value
    refusal = report["refusal"]
    if refusal is not None:
        _require(type(refusal) is dict and set(refusal) == {"query", "cell", "cost", "exception", "reason"},
                 "invalid callback refusal")
        j, i = refusal["query"], refusal["cell"]
        _require(type(j) is int and 0 <= j < len(queries) and type(i) is int
                 and 0 <= i < len(queries[j].masses) and i not in seen[j], "invalid refused callback")
        _require(type(refusal["cost"]) is int and refusal["cost"] == queries[j].costs[i]
                 and type(refusal["exception"]) is str and type(refusal["reason"]) is str
                 and len(refusal["reason"]) <= 512, "invalid refusal fields")
        eligible = [(k, _next_cell(qq, seen[k], report["logical_budget"] - spent))
                    for k, qq in enumerate(queries)]
        eligible = [(k, cell) for k, cell in eligible if cell is not None]
        _require(bool(eligible), "refused callback exceeded its remaining budget")
        if report["strategy"] == "round_robin":
            expected_choice = min(eligible, key=lambda x: ((x[0] - cursor) % len(queries), x[0]))
        else:
            expected_choice = max(eligible, key=lambda x: (
                queries[x[0]].weight * (bounds[x[0]]["posterior"][1] - bounds[x[0]]["posterior"][0])
                / queries[x[0]].costs[x[1]], -x[0]))
        _require((j, i) == expected_choice, "refused callback does not follow its declared policy")
        spent += refusal["cost"]
    _require(spent == report["logical_units_spent"] <= report["logical_budget"], "incorrect total work")
    _require(report["successful_callback_calls"] == len(report["transcript"])
             and report["callback_attempts"] == report["physical_callback_calls"]
             == len(report["transcript"]) + int(refusal is not None), "incorrect callback count")
    complete = all(len(s) == len(q.masses) for q, s in zip(queries, seen))
    if refusal is None and not complete:
        _require(report["callback_attempts"] == MAX_CALLBACKS or
                 all(_next_cell(q, seen[j], report["logical_budget"] - spent) is None
                     for j, q in enumerate(queries)), "unfinished affordable evaluation")
    status = "REFUSED" if refusal else ("COMPLETE" if complete else "BUDGET_EXHAUSTED")
    _require(report["status"] == status and report["exact_finite_evaluation_complete"] is complete,
             "incorrect completion status")
    _require(report["evaluated_cells"] == [sorted(s) for s in seen], "incorrect support accounting")
    _require(report["final"] == [_serial_bounds(v) for v in bounds], "final certificate differs from transcript")
    _require(report["weighted_width"] == str(sum(q.weight * (v["posterior"][1] - v["posterior"][0])
                                                for q, v in zip(queries, bounds))), "incorrect objective")
    for j, q in enumerate(queries):
        if len(seen[j]) == len(q.masses):
            z = sum(q.masses[i] * f[j][i][0] for i in range(len(q.masses)))
            y = sum(q.masses[i] * f[j][i][0] * g[j][i][0] for i in range(len(q.masses))) / z
            _require(bounds[j]["evidence"] == (z, z) and bounds[j]["posterior"] == (y, y),
                     "complete finite posterior is not exact")
    _require(report["limits"] == dict(conditional_on_supplied_enclosures=True, synthetic_research_only=True,
              full_trajectory_tv=False, optimal_allocation_proved=False,
              independent_acceptance=False, release_authorized=False), "scope promotion")
    delta = report["cache_delta"]
    _require(type(delta) is dict and set(delta) == {"logical_requests", "physical_solver_calls", "hits", "evictions"}
             and all(type(v) is int and v >= 0 for v in delta.values())
             and delta["logical_requests"] == delta["physical_solver_calls"] + delta["hits"],
             "invalid partition cache accounting")
    expected_requests = len(queries) + len(report["transcript"]) - sum(
        len(s) == len(q.masses) for q, s in zip(queries, seen))
    _require(delta["logical_requests"] == expected_requests, "wrong number of partition requests")
    return True
