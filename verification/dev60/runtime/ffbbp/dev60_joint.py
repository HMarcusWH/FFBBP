"""Finite joint smoothing with exact rational path envelopes and sparse Q.

Every target path contributes to the messages even when no descendant of
that path is retained by Q. State labels must encode all distinctions on
which the model conditions. No undocumented origin law is reconstructed.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from . import dev59_certified_inference as ref

INTERVAL_SCHEMA = "FFBBP_DEV60_INTERVAL_HISTORY_V1"
REPORT_SCHEMA = "FFBBP_DEV60_JOINT_HISTORY_REPORT_V1"
MAX_BEAM = 1024
MAX_EXPANSIONS = 500_000
MAX_COORDINATES = 65_536
CertificationRefusal = ref.CertificationRefusal
_checked, _sum = ref._checked, ref._sum


def _bounds(block, n, *, probability=False):
    lo, hi = (ref._vector(block[k], n) for k in ("target_lower", "target_upper"))
    if any(l > u for l, u in zip(lo, hi)):
        raise CertificationRefusal("reversed target interval")
    if probability and (max(hi) > 1 or _sum(lo) > 1 or _sum(hi) < 1):
        raise CertificationRefusal("no stochastic kernel row in the supplied box")
    return lo, hi


def _edges(transition, states, intervals):
    """Rows of nonzero union-support edges (destination, lower, upper, Q)."""
    if transition is None:
        return states, [((i, F(1), F(1), F(1)),) for i in range(len(states))]
    keys = ("target_lower", "target_upper") if intervals else ("target_kernel",)
    ref._fields(transition, ("states", "approximate_kernel", *keys), "transition")
    following = ref._states(transition["states"])
    m, n = len(states), len(following)
    q = ref._kernel(transition["approximate_kernel"], m, n)
    if intervals:
        if any(type(transition[k]) is not list or len(transition[k]) != m for k in keys):
            raise CertificationRefusal("interval kernel needs one row per source state")
        boxes = [_bounds({k: transition[k][i] for k in keys}, n, probability=True)
                 for i in range(m)]
    else:
        boxes = [(row, row) for row in ref._kernel(transition["target_kernel"], m, n)]
    return following, [tuple((j, lo[j], hi[j], row[j]) for j in range(n) if hi[j] or row[j])
                       for (lo, hi), row in zip(boxes, q)]


def _specification(payload):
    ref._fields(payload, ("schema", "target", "states", "initial", "epochs", "precision_bits"), "history")
    raw = ref._json(payload)
    if payload["schema"] not in (ref.HISTORY_SCHEMA, INTERVAL_SCHEMA):
        raise CertificationRefusal("unsupported finite history schema")
    ref._fields(payload["target"], ("model", "history"), "history target")
    for value in payload["target"].values():
        ref._name(value)
    ref._integer(payload["precision_bits"], 16, 256, "precision_bits")
    states = ref._states(payload["states"])
    initial = payload["initial"]
    ref._fields(initial, ("target_lower", "target_upper", "approximate_weights"), "initial")
    lo, hi = _bounds(initial, len(states))
    q = ref._normalize(ref._vector(initial["approximate_weights"], len(states)))
    if not _sum(lo):
        raise CertificationRefusal("initial weights lack a positive common floor")
    if type(payload["epochs"]) is not list or len(payload["epochs"]) > ref.MAX_EPOCHS:
        raise CertificationRefusal("expected at most 128 epochs")
    stages, names = [], set()
    for epoch in payload["epochs"]:
        ref._fields(epoch, ("name", "transition", "observation", "prune", "events"), "epoch")
        name = ref._name(epoch["name"])
        if name in names:
            raise CertificationRefusal("duplicate epoch")
        names.add(name)
        states, rows = _edges(epoch["transition"], states, payload["schema"] == INTERVAL_SCHEMA)
        n = len(states)
        obs = epoch["observation"]
        if type(obs) is not dict or obs.get("kind") not in ("missing", "likelihood"):
            raise CertificationRefusal("unsupported observation")
        if obs["kind"] == "missing":
            ref._fields(obs, ("kind",), "missing observation")
            l = u = g = (F(1),) * n
        else:
            ref._fields(obs, ("kind", "target_lower", "target_upper", "approximate"), "likelihood")
            l, u = _bounds(obs, n)
            g = ref._vector(obs["approximate"], n)
        keep = epoch["prune"]
        if keep is None:
            keep = [True] * n
        if type(keep) is not list or len(keep) != n or any(type(b) is not bool for b in keep):
            raise CertificationRefusal("pruning needs one Boolean per destination")
        edges = [tuple((j, _checked(a*l[j]), _checked(b*u[j]), _checked(r*g[j]))
                       for j, a, b, r in row) for row in rows]
        stages.append((states, edges, keep, epoch))
    return raw, lo, hi, q, stages


def _messages(initial, stages, index):
    # Evaluate the unnormalized sum-product model at one endpoint. An
    # endpoint matrix need not itself be stochastic. Never normalize it.
    forward = [initial]
    for states, edges, _, _ in stages:
        out = [F(0)] * len(states)
        for a, row in zip(forward[-1], edges):
            for edge in row:
                j = edge[0]
                out[j] = _checked(out[j] + _checked(a * edge[index]))
        forward.append(out)
    total = _sum(forward[-1])
    if not total:
        raise CertificationRefusal("target histories lack a positive common evidence floor")
    # At t, alpha_t already includes observation t. beta_t starts at t+1.
    suffix = [F(1)] * len(forward[-1])
    for t in range(len(stages), -1, -1):
        forward[t] = tuple(_checked(a*b) for a, b in zip(forward[t], suffix))
        if _sum(forward[t]) != total:
            raise CertificationRefusal("inconsistent forward and backward path totals")
        if t:
            suffix = [_sum(_checked(edge[index] * suffix[edge[0]]) for edge in row)
                      for row in stages[t-1][1]]
    return total, forward


def _event(mass_lo, mass_hi, total_lo, total_hi):
    # Subtract at matching endpoints. This computes a separate path-sum
    # envelope for the complement, not interval subtraction of two estimates.
    other_lo = _checked(total_lo - mass_lo)
    other_hi = _checked(total_hi - mass_hi)
    if not (0 <= mass_lo <= mass_hi and 0 <= other_lo <= other_hi):
        raise CertificationRefusal("path partition is inconsistent")
    return (_checked(mass_lo / _checked(mass_lo + other_hi)),
            _checked(mass_hi / _checked(mass_hi + other_lo)))


def _beam(lo, hi, q, stages, width):
    paths = [((i,), a, b, r) for i, (a, b, r) in enumerate(zip(lo, hi, q)) if r]
    trace, expansions = [], 0
    for _, edges, keep, epoch in stages:
        new = []
        masked = F(0)
        expansions += sum(len(edges[path[-1]]) for path, *_ in paths)
        if expansions > MAX_EXPANSIONS:
            raise CertificationRefusal("path expansion budget exceeded")
        for path, a, b, r in paths:
            for j, el, eu, eq in edges[path[-1]]:
                if not eq:
                    continue
                w = _checked(r*eq)
                if not keep[j]:
                    masked = _checked(masked+w)
                    continue
                new.append((path+(j,), _checked(a*el), _checked(b*eu), w))
        new.sort(key=lambda z: (-z[3], z[0]))
        selected = new[:width]
        if not selected:
            raise CertificationRefusal("approximate update or pruning leaves no positive path")
        mass = _sum(z[3] for z in selected)
        cutoff = _sum(z[3] for z in new[width:])
        denom = _sum((mass, cutoff, masked))
        trace.append({"epoch": epoch["name"], "retained": len(selected),
                      "mask_loss_under_q": _checked(masked/denom),
                      "beam_loss_under_q": _checked(cutoff/denom)})
        paths = [(p, a, b, _checked(w/mass)) for p, a, b, w in selected]
    # Include the initial-only case. For nonempty histories the first
    # selection is after observing the first epoch, never before.
    if not stages:
        paths.sort(key=lambda z: (-z[3], z[0]))
        selected = paths[:width]
        mass = _sum(z[3] for z in selected)
        paths = [(p, a, b, _checked(w/mass)) for p, a, b, w in selected]
    return paths, trace, expansions


def joint_history_inference(payload, *, beam_width=64):
    """Return rigorous finite-history TV, path, omission and smoothing bounds.

    Accept DEV59 finite histories or INTERVAL_SCHEMA (each target_kernel
    becomes a pair of entrywise target_lower/target_upper matrices).
    precision_bits remains an input compatibility field. All calculations
    here use exact rational numbers, without outward rounding.
    """
    width = ref._integer(beam_width, 1, MAX_BEAM, "beam_width")
    raw, lo, hi, q, stages = _specification(payload)
    if (len(stages)+1)*width > MAX_COORDINATES:
        raise CertificationRefusal("requested path coordinate budget exceeded")
    zlo, lower = _messages(lo, stages, 1)
    zhi, upper = _messages(hi, stages, 2)
    kept, trace, expansions = _beam(lo, hi, q, stages, width)
    alphabet = [payload["states"]] + [s[0] for s in stages]
    marginals = [[F(0)] * len(states) for states in alphabet]
    paths, tv = [], F(0)
    for indices, a, b, weight in kept:
        bounds = _event(a, b, zlo, zhi)
        tv = _checked(tv + max(F(0), _checked(weight-bounds[0])))
        for t, i in enumerate(indices):
            marginals[t][i] = _checked(marginals[t][i]+weight)
        paths.append({"labels": [states[i]["label"] for states, i in zip(alphabet, indices)],
                      "approximate_probability": weight, "target_probability_interval": bounds})
    # Q vanishes off the beam. The sum of positive (Q-P) parts therefore
    # needs lower bounds only on retained coordinates. This is exact for a
    # point target, even when the beam discards most complete histories.
    omitted = _event(_checked(zlo-_sum(z[1] for z in kept)),
                     _checked(zhi-_sum(z[2] for z in kept)), zlo, zhi)
    if not omitted[0] <= tv <= 1:
        raise CertificationRefusal("inconsistent posterior omission accounting")
    smoothing = []
    for t, (states, approx, a, b) in enumerate(zip(alphabet, marginals, lower, upper)):
        if _sum(approx) != 1:
            raise CertificationRefusal("approximate smoothing mass is not one")
        epoch = stages[t-1][3] if t else None
        events = ref._events(epoch["events"], states, approx, tv) if t else []
        for record in events:
            idx = [j for j, state in enumerate(states) if state["label"] in record["members"]]
            record["tv_interval"] = record.pop("target_probability_interval")
            record["target_probability_interval"] = _event(_sum(a[j] for j in idx),
                                                            _sum(b[j] for j in idx), zlo, zhi)
        smoothing.append({"epoch": epoch["name"] if t else None, "states": states,
                          "approximate_law": approx, "events": events,
                          "target_intervals": [_event(x, y, zlo, zhi) for x, y in zip(a, b)]})
    return ref._strings({
        "schema": REPORT_SCHEMA, "input_sha256": sha256(raw).hexdigest(),
        "implementation_sha256": {**ref._implementation(),
                                   "joint_sha256": sha256(Path(__file__).read_bytes()).hexdigest()},
        "target": payload["target"], "beam_width": width, "path_expansions": expansions,
        "trace": trace, "paths": paths, "smoothing": smoothing, "joint_tv_upper": tv,
        "unnormalized_path_mass_interval": (zlo, zhi),
        "omitted_target_probability_interval": omitted,
        "scope": "FINITE_LABELLED_PATHS_GIVEN_DECLARED_MARKOV_FACTORS",
        "selection_rule": "POST_OBSERVATION_MASK_THEN_TOP_WEIGHT_THEN_INPUT_INDEX_PATH",
        "joint_path_law_certified": True, "upstream_enclosure_provenance_verified": False,
        "arithmetic": "EXACT_RATIONAL", **ref._scope(),
    })
