"""Finite likelihood and smoothing bounds with latent acquisition times and origins.

Each physical state supplies a Bernoulli emission law per object and an
independent clutter count and mark law. A single discrete clock hypothesis
locates every scan. Origin labels refer to the observed list in its given order.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
from heapq import nsmallest
from math import factorial
from pathlib import Path

from . import dev60_joint as joint

ref = joint.ref
CertificationRefusal = joint.CertificationRefusal
SCHEMA = "FFBBP_DEV61_ASSOCIATION_HISTORY_V1"
REPORT = "FFBBP_DEV61_ASSOCIATION_BOUNDS_V1"
MAX_WORK = 500_000
MAX_FRONTIER = 16_384


@dataclass(frozen=True, slots=True)
class _Mass:
    lo: F
    q: F
    hi: F

    def __add__(self, other):
        return _Mass(ref._checked(self.lo + other.lo), ref._checked(self.q + other.q),
                     ref._checked(self.hi + other.hi))

    def __mul__(self, other):
        return _Mass(ref._checked(self.lo * other.lo), ref._checked(self.q * other.q),
                     ref._checked(self.hi * other.hi))


_ZERO = _Mass(F(0), F(0), F(0))
_ONE = _Mass(F(1), F(1), F(1))


@dataclass
class _Budget:
    limit: int
    used: int = 0

    def spend(self, n=1):
        self.used += n
        if self.used > self.limit:
            raise CertificationRefusal("association work budget exceeded")


def _prob(value):
    if type(value) is dict:
        keys = ("lower", "nominal", "upper")
        ref._fields(value, keys, "probability")
        p = _Mass(*(ref._rational(value[k]) for k in keys))
    else:
        v = ref._rational(value)
        p = _Mass(v, v, v)
    if not 0 <= p.lo <= p.q <= p.hi <= 1:
        raise CertificationRefusal("need 0 <= lower <= nominal <= upper <= 1")
    return p


def _law(values, length=None):
    if type(values) is not list or not 1 <= len(values) <= ref.MAX_CELLS:
        raise CertificationRefusal("expected 1..128 probabilities")
    if length is not None and len(values) != length:
        raise CertificationRefusal("mark alphabet mismatch")
    masses = tuple(map(_prob, values))
    if ref._sum(p.q for p in masses) != 1:
        raise CertificationRefusal("nominal probabilities must sum to one")
    return masses


def _names(items, key, limit, label):
    if type(items) is not list or len(items) > limit or any(type(x) is not dict for x in items):
        raise CertificationRefusal("invalid " + label)
    names = [ref._name(item.get(key)) for item in items]
    if len(set(names)) != len(names):
        raise CertificationRefusal("duplicate " + label)
    return names


def _rank(values, width):
    # A key contains a prefix of indices. Same destination implies identical
    # suffix options, so at least width chosen prefixes rank as high as each cut.
    return nsmallest(width, values, key=lambda x: (-x[1].q, x[0]))


def _clutter(spec, m, budget):
    """Only counts up to m can produce the observed list of m marks."""
    if type(spec) is not dict:
        return _law(spec)
    ref._fields(spec, ("poisson_rate",), "clutter count law")
    rate = ref._rational(spec["poisson_rate"])
    if not 0 <= rate <= 32:
        raise CertificationRefusal("Poisson rate must be in [0,32]")
    # For N=2^128, (1-x/N)^N <= exp(-x) <= (1+x/N)^(-N).
    # All arguments of squaring are nonnegative. Round out at each step.
    budget.spend(128 + m)
    step = rate / (1 << 128)
    lo, hi = ref._down(1-step, 320), ref._up(1/(1+step), 320)
    for _ in range(128):
        lo, hi = ref._down(lo*lo, 320), ref._up(hi*hi, 320)
    lo, hi = ref._down(lo, 160), ref._up(hi, 160)
    # The nominal law uses the lower probabilities for counts 0..24 and
    # puts the remaining mass at 25. No term beyond m enters this scan.
    if not 0 < lo <= hi <= 1:
        raise CertificationRefusal("unresolved Poisson void probability")
    count = [_Mass(lo, lo, hi)]
    for i in range(1, m+1):
        ratio = ref._checked(rate / i)
        count.append(count[-1] * _Mass(ratio, ratio, ratio))
    return count


def _scan_law(model, cardinality, marks, alphabet, width, budget):
    """Sum all origins by occupied-object mask. Keep K concrete witnesses."""
    ref._fields(model, ("objects", "clutter_count", "clutter_mark"), "scan law")
    objects = model["objects"]
    names = _names(objects, "id", 12, "object")
    if len(names) != cardinality:
        raise CertificationRefusal("emitter count differs from state cardinality")
    count = _clutter(model["clutter_count"], len(marks), budget)
    emissions = [_law(model["clutter_mark"], alphabet)]
    misses = []
    for obj in objects:
        ref._fields(obj, ("id", "detection", "mark"), "emitter")
        p = _prob(obj["detection"])
        misses.append(_Mass(1-p.hi, 1-p.q, 1-p.lo))
        emissions.append([p * m for m in _law(obj["mark"], alphabet)])

    # A zero nominal probability may still have a positive upper endpoint.
    # Such branches must remain in the full endpoint sums.
    active = {0: (_ONE, [((), _ONE)])}
    for y in marks:
        following = {}
        for mask, (total, retained) in active.items():
            for i, row in enumerate(emissions):
                bit = (1 << (i-1)) if i else 0  # clutter can repeat
                if mask & bit or not row[y].hi:
                    continue
                budget.spend(1 + len(retained))
                new = mask | bit
                previous, kept = following.get(new, (_ZERO, []))
                if row[y].q:
                    if (len(following) + int(new not in following)) * width > MAX_FRONTIER:
                        raise CertificationRefusal("association frontier budget exceeded")
                    kept = _rank(kept + [(a + (i,), w * row[y]) for a, w in retained], width)
                following[new] = (previous + total * row[y], kept)
        active = following

    # Uniformly permuting all marks gives c! / m! for a prescribed placement
    # of the labelled objects, including when some of the marks coincide.
    full, choices = _ZERO, []
    for mask, (total, retained) in active.items():
        c = len(marks) - mask.bit_count()
        if c >= len(count):
            continue
        budget.spend(1 + len(retained))
        scale = F(factorial(c), factorial(len(marks)))
        factor = count[c] * _Mass(scale, scale, scale)
        for i, miss in enumerate(misses):
            if not (mask & (1 << i)):
                factor = factor * miss
        full = full + total * factor
        if factor.q:
            choices.extend((a, w * factor) for a, w in retained)
    selected = _rank(choices, width)
    return full, sum((w for _, w in selected), _ZERO), selected, [None, *names]


def _schedule(request, epochs, budget, width):
    """Compile each (scan, acquisition epoch, state) once across clock hypotheses."""
    scans, clocks = request["scans"], request["clocks"]
    ids = _names(scans, "id", ref.MAX_EPOCHS, "scan")
    _names(clocks, "name", 16, "clock")
    for clock in clocks:
        ref._fields(clock, ("name", "probability", "acquisitions"), "clock")
        ref._fields(clock["acquisitions"], ids, "acquisitions")
    weights = _law([c["probability"] for c in clocks])
    scenarios = [dict() for _ in clocks]
    times = {name: i for i, name in enumerate(epochs, 1)}
    for scan in sorted(scans, key=lambda s: s["id"]):
        ref._fields(scan, ("id", "sensor", "arrival", "alphabet", "marks", "models"), "scan")
        sensor, sid = ref._name(scan["sensor"]), scan["id"]
        arrival = ref._integer(scan["arrival"], 1, 2 * ref.MAX_EPOCHS, "arrival")
        alphabet = ref._integer(scan["alphabet"], 1, ref.MAX_CELLS, "alphabet")
        if type(scan["marks"]) is not list or len(scan["marks"]) > 24:
            raise CertificationRefusal("expected at most 24 ordered marks")
        marks = [ref._integer(y, 0, alphabet - 1, "mark") for y in scan["marks"]]
        names = [ref._name(c["acquisitions"][sid]) for c in clocks]
        ref._fields(scan["models"], set(names), "epoch scan laws")
        compiled = {}
        for name in sorted(set(names)):
            if name not in times or times[name] > arrival:
                raise CertificationRefusal("unknown or future acquisition")
            states, table = epochs[name], scan["models"][name]
            ref._fields(table, [s["label"] for s in states], "state scan laws")
            compiled[name] = [_scan_law(table[s["label"]], s["cardinality"], marks,
                                        alphabet, width, budget) for s in states]
        for name, schedule in zip(names, scenarios):
            group = schedule.setdefault(name, {})
            if sensor in group:
                raise CertificationRefusal("duplicate sensor at one acquisition")
            group[sensor] = (sid, compiled[name])
    return zip(clocks, weights, scenarios)


def _incoming(states, rows):
    incoming = [[] for _ in states]
    for i, row in enumerate(rows):
        for j, a, b, q in row:
            incoming[j].append((i, _Mass(a, q, b)))
    return incoming


def _scenario(prior, graph, schedule, width, budget):
    """Full and association-restricted messages plus best labelled paths."""
    alpha, restricted = [prior], prior
    emissions = []
    best = [[(((i,), ()), p)] if p.q else [] for i, p in enumerate(prior)]
    for incoming, mask, epoch in graph:
        if len(incoming) * width > MAX_FRONTIER:
            raise CertificationRefusal("trajectory frontier budget exceeded")
        scans = list(schedule.get(epoch, {}).values())
        dest, selected, new, factors = [], [], [], []
        for j, edges in enumerate(incoming):
            budget.spend(len(edges) + sum(len(best[i]) for i, _ in edges))
            mass = sum((alpha[-1][i] * w for i, w in edges), _ZERO)
            subset = sum((restricted[i] * w for i, w in edges), _ZERO)
            beam = _rank((((path + (j,), origins), p * w)
                          for i, w in edges if w.q
                          for (path, origins), p in best[i]), width) if mask[j] else []
            factor = _ONE
            for sid, laws in scans:
                full, kept, choices, _ = laws[j]
                budget.spend(1 + len(beam) * len(choices))
                factor = factor * full
                subset = subset * kept
                beam = _rank((((path, origins + ((sid, a),)), p * w)
                              for (path, origins), p in beam for a, w in choices), width)
            dest.append(mass * factor)
            selected.append(subset)
            new.append(beam)
            factors.append(factor)
        alpha.append(dest)
        restricted, best = selected, new
        emissions.append(factors)

    total = sum(alpha[-1], _ZERO)
    beta = [_ONE] * len(alpha[-1])
    for t in range(len(graph), -1, -1):
        alpha[t] = [a * b for a, b in zip(alpha[t], beta)]
        if sum(alpha[t], _ZERO) != total:
            raise CertificationRefusal("forward/backward discrepancy")
        if t:
            previous = [_ZERO] * len(alpha[t-1])
            for j, edges in enumerate(graph[t-1][0]):
                suffix = beta[j] * emissions[t-1][j]
                for i, w in edges:
                    previous[i] = previous[i] + w * suffix
            beta = previous
    return total, sum(restricted, _ZERO), alpha, _rank((v for row in best for v in row), width)


def association_smoothing(request, *, association_width=16, beam_width=64, max_work=MAX_WORK):
    """Recompute a finite smoothing certificate from the complete observation set.

    For a late report, include it in scans and update the joint clock law, then
    call again. All acquisitions are applied at physical time, before smoothing.
    """
    raw = ref._json(request)
    ref._fields(request, ("schema", "history", "scans", "clocks"), "association request")
    if request["schema"] != SCHEMA:
        raise CertificationRefusal("unsupported association schema")
    k = ref._integer(association_width, 1, 256, "association_width")
    b = ref._integer(beam_width, 1, joint.MAX_BEAM, "beam_width")
    budget = _Budget(ref._integer(max_work, 1, MAX_WORK, "max_work"))
    history = request["history"]
    _, lo, hi, q, stages = joint._specification(history)
    if max(hi) > 1 or ref._sum(lo) > 1 or ref._sum(hi) < 1:
        raise CertificationRefusal("prior bounds exclude a probability law")
    epochs = {}
    graph = []
    for states, rows, keep, epoch in stages:
        if epoch["observation"]["kind"] != "missing":
            raise CertificationRefusal("all observations must be supplied through scans")
        name = epoch["name"]
        epochs[name] = states
        graph.append((_incoming(states, rows), keep, name))
    alphabet = [history["states"], *epochs.values()]
    plans = _schedule(request, epochs, budget, k)
    coords = len(alphabet) + sum(1 + len(s["marks"]) for s in request["scans"])
    if b * coords > joint.MAX_COORDINATES:
        raise CertificationRefusal("trajectory coordinate budget exceeded")
    totals, schedules, winners = {}, {}, []
    full, subset = _ZERO, _ZERO
    smooth = [[_ZERO] * len(states) for states in alphabet]
    for clock, p, schedule in plans:
        name = clock["name"]
        prior = [_Mass(a, r, h) * p for a, r, h in zip(lo, q, hi)]
        z, za, marginals, paths = _scenario(prior, graph, schedule, b, budget)
        full, subset = full + z, subset + za
        totals[name], schedules[name] = z, schedule
        winners += [((name, path, origins), mass) for (path, origins), mass in paths]
        for i, row in enumerate(marginals):
            smooth[i] = [a + m for a, m in zip(smooth[i], row)]
    kept = _rank(winners, b)
    retained = sum((mass for _, mass in kept), _ZERO)
    if not full.lo or not retained.q:
        raise CertificationRefusal("no positive evidence floor or retained nominal mass")

    def interval(mass):
        return joint._event(mass.lo, mass.hi, full.lo, full.hi)

    def omission(mass):
        return joint._event(full.lo - mass.lo, full.hi - mass.hi, full.lo, full.hi)

    # Common denominators avoid summing many unrelated singleton fractions.
    variation = ref._sum(max(F(0), ref._checked(m.q * full.hi - m.lo * retained.q))
                         for _, m in kept)
    tv = ref._checked(variation / ref._checked(retained.q * full.hi))
    if not 0 <= omission(subset)[0] <= omission(retained)[0] <= tv <= 1:
        raise CertificationRefusal("inconsistent path or association mass")
    q_state = [[F(0)] * len(states) for states in alphabet]
    q_clock = dict.fromkeys(totals, F(0))
    paths = []
    for (name, indices, origins), mass in kept:
        probability = ref._checked(mass.q / retained.q)
        q_clock[name] = ref._checked(q_clock[name] + probability)
        codes, decoded = dict(origins), {}
        for t, j in enumerate(indices):
            q_state[t][j] = ref._checked(q_state[t][j] + probability)
            if t:
                for sid, laws in schedules[name].get(graph[t-1][2], {}).values():
                    decoded[sid] = [laws[j][3][a] for a in codes[sid]]
        paths.append({"labels": [s[j]["label"] for s, j in zip(alphabet, indices)],
                      "clock": name, "origins": decoded, "approximate_probability": probability,
                      "target_probability_interval": interval(mass)})
    smoothing = []
    for t, states in enumerate(alphabet):
        if ref._sum(q_state[t]) != 1 or sum(smooth[t], _ZERO) != full:
            raise CertificationRefusal("inconsistent smoothing mass")
        epoch = stages[t-1][3] if t else None
        events = ref._events(epoch["events"], states, q_state[t], tv) if t else []
        for event in events:
            group = sum((m for state, m in zip(states, smooth[t])
                         if state["label"] in event["members"]), _ZERO)
            event["tv_interval"] = event.pop("target_probability_interval")
            event["target_probability_interval"] = interval(group)
        smoothing.append({"epoch": epoch["name"] if t else None, "states": states,
                          "approximate_law": q_state[t], "events": events,
                          "target_intervals": [interval(m) for m in smooth[t]]})
    return ref._strings({
        "schema": REPORT, "input_sha256": sha256(raw).hexdigest(),
        "implementation_sha256": {**ref._implementation(),
                                   "joint_sha256": sha256(Path(joint.__file__).read_bytes()).hexdigest(),
                                   "bounds_sha256": sha256(Path(__file__).read_bytes()).hexdigest()},
        "target": history["target"], "association_width": k, "beam_width": b,
        "max_work": budget.limit, "work": budget.used, "paths": paths, "smoothing": smoothing,
        "clocks": [{"name": c["name"], "acquisitions": c["acquisitions"],
                    "approximate_probability": q_clock[c["name"]],
                    "target_probability_interval": interval(totals[c["name"]])}
                   for c in request["clocks"]],
        "evidence_interval": [full.lo, full.hi], "nominal_evidence": full.q,
        "retained_nominal_mass": retained.q,
        "omitted_association_probability_interval": omission(subset),
        "omitted_target_probability_interval": omission(retained), "joint_tv_upper": tv,
        "scope": "FINITE_ORDERED_MARKS_BERNOULLI_EMITTERS_AND_JOINT_CLOCK",
        "arithmetic": "EXACT_RATIONAL", "joint_path_law_certified": True,
        "upstream_enclosure_provenance_verified": False, **ref._scope(),
    })
