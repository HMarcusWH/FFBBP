"""Exact finite error budgets, with explicit normalization and input boundaries.

All arithmetic is rational. Floats denote their exact binary64 values; strings
denote exact rational numbers. The functions prove statements about the supplied
finite laws or interval families. They do not authenticate an upstream enclosure,
identify a continuous law with an atomic approximation, or authorize a release.

See verification/DEV54_MATHEMATICS.md for the derivations. This module is separate
from every historical journal owner and does not change any frozen certificate.
"""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path

INPUT_SCHEMA = "FFBBP_DEV54_FINITE_BUDGET_INPUT_V1"
REPORT_SCHEMA = "FFBBP_DEV54_FINITE_BUDGET_REPORT_V1"
MAX_STATES = 128
MAX_STEPS = 256
EXACT_BOX_TV_STATES = 12
MAX_RATIONAL_BITS = 4096


class FiniteBoundRefusal(ValueError):
    """The supplied finite calculation is outside the checked input contract."""


class UnresolvedEvidence(ArithmeticError):
    """The supplied premises do not prove a positive normalizing constant."""


def rational(value) -> Fraction:
    """Interpret a supported scalar exactly, without decimalizing floats."""
    if type(value) is bool:
        raise FiniteBoundRefusal("boolean is not a rational quantity")
    try:
        if type(value) is float:
            if not math.isfinite(value):
                raise FiniteBoundRefusal("nonfinite rational input")
            result = Fraction.from_float(value)
        elif type(value) in (int, str, Fraction):
            if type(value) is str and len(value) > 2500:
                raise FiniteBoundRefusal("rational input is too long")
            if type(value) is str and "e" in value.lower():
                # Fraction expands decimal exponents into integers. Check the
                # exponent before expansion, rather than only the result size.
                exponent = int(value.lower().rsplit("e", 1)[1])
                if abs(exponent) > MAX_RATIONAL_BITS:
                    raise FiniteBoundRefusal("decimal exponent exceeds the arithmetic input limit")
            result = Fraction(value)
        else:
            raise FiniteBoundRefusal("unsupported rational input type")
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise FiniteBoundRefusal("invalid rational input") from exc
    if max(result.numerator.bit_length(), result.denominator.bit_length()) > MAX_RATIONAL_BITS:
        raise FiniteBoundRefusal("rational input exceeds the arithmetic input limit")
    return result


def _vector(values, *, length=None, nonnegative=True) -> tuple[Fraction, ...]:
    if type(values) not in (list, tuple) or not 1 <= len(values) <= MAX_STATES:
        raise FiniteBoundRefusal("finite vector must have between 1 and 128 entries")
    if length is not None and len(values) != length:
        raise FiniteBoundRefusal("finite vector dimensions disagree")
    result = tuple(rational(x) for x in values)
    if nonnegative and any(x < 0 for x in result):
        raise FiniteBoundRefusal("negative finite weight")
    return result


def normalize(weights) -> tuple[Fraction, ...]:
    """Normalize a complete finite nonnegative vector using exact arithmetic."""
    weights = _vector(weights)
    total = sum(weights)
    if total <= 0:
        raise UnresolvedEvidence("finite weights have no positive total")
    return tuple(x / total for x in weights)


def _law(values, *, length=None) -> tuple[Fraction, ...]:
    values = _vector(values, length=length)
    if sum(values) != 1:
        raise FiniteBoundRefusal("law must sum to exactly one; normalize weights explicitly")
    return values


def total_variation(first, second) -> Fraction:
    first = _law(first)
    second = _law(second, length=len(first))
    return sum(abs(x - y) for x, y in zip(first, second)) / 2


def _mask(keep, length) -> tuple[bool, ...]:
    if type(keep) not in (list, tuple) or len(keep) != length or any(type(x) is not bool for x in keep):
        raise FiniteBoundRefusal("event mask must contain one Boolean per state")
    return tuple(keep)


def _intervals(lower, upper):
    lower = _vector(lower)
    upper = _vector(upper, length=len(lower))
    if any(x > y for x, y in zip(lower, upper)):
        raise FiniteBoundRefusal("reversed weight interval")
    if sum(lower) <= 0:
        raise UnresolvedEvidence("weight box has no strictly positive common evidence floor")
    return lower, upper


def normalized_event_interval(lower, upper, event) -> tuple[Fraction, Fraction]:
    """Sharp range of one event over the entire supplied weight rectangle."""
    lower, upper = _intervals(lower, upper)
    event = _mask(event, len(lower))
    event_lower = sum(x for x, keep in zip(lower, event) if keep)
    event_upper = sum(x for x, keep in zip(upper, event) if keep)
    rest_lower = sum(x for x, keep in zip(lower, event) if not keep)
    rest_upper = sum(x for x, keep in zip(upper, event) if not keep)
    return event_lower / (event_lower + rest_upper), event_upper / (event_upper + rest_lower)


def posterior_box(lower, upper, reference=None) -> dict:
    """Rational posterior intervals and a TV bound against a finite reference.

    For at most twelve states, enumerate all events to obtain
    the exact worst-case TV over the rectangle and an attaining weight vector.
    Larger rectangles use a valid componentwise upper bound, explicitly marked
    as potentially loose. The rectangle must have a positive evidence floor.
    """
    lower, upper = _intervals(lower, upper)
    count = len(lower)
    lo_total, hi_total = sum(lower), sum(upper)
    component_lower = tuple(lower[i] / (lower[i] + hi_total - upper[i]) for i in range(count))
    component_upper = tuple(upper[i] / (upper[i] + lo_total - lower[i]) for i in range(count))
    result = {
        "evidence_lower": lo_total,
        "evidence_upper": hi_total,
        "lower": component_lower,
        "upper": component_upper,
    }
    if reference is None:
        return result
    reference = _law(reference, length=count)
    if lower == upper:
        witness = normalize(lower)
        result.update(tv_upper=total_variation(witness, reference),
                      tv_method="EXACT_POINT_LAW", witness_weights=lower)
    elif count <= EXACT_BOX_TV_STATES:
        maximum, winner = Fraction(0), tuple(False for _ in lower)
        # TV(P,Q) = max_A(P(A)-Q(A)); the finite maxima can be interchanged.
        # For a fixed A, upper weights inside and lower outside attain its max.
        for bits in range(1 << count):
            event = tuple(bool(bits & (1 << i)) for i in range(count))
            a = sum(upper[i] for i in range(count) if event[i])
            b = sum(lower[i] for i in range(count) if not event[i])
            event_reference = sum(reference[i] for i in range(count) if event[i])
            difference = a / (a + b) - event_reference
            if difference > maximum:
                maximum, winner = difference, event
        witness = tuple(upper[i] if winner[i] else lower[i] for i in range(count))
        result.update(tv_upper=maximum, tv_method="EXACT_EVENT_ENUMERATION",
                      witness_weights=witness, witness_event=winner)
    else:
        bound = sum(max(abs(reference[i] - component_lower[i]),
                        abs(reference[i] - component_upper[i])) for i in range(count)) / 2
        result.update(tv_upper=min(Fraction(1), bound), tv_method="COMPONENT_BOX_UPPER_BOUND")
    return result


def _tv_bound(value):
    value = rational(value)
    if not 0 <= value <= 1:
        raise FiniteBoundRefusal("TV upper bound must lie in [0,1]")
    return value


def _kernel(rows, count):
    if type(rows) not in (list, tuple) or len(rows) != count:
        raise FiniteBoundRefusal("kernel must have one row per state")
    return tuple(_law(row, length=count) for row in rows)


def _apply_kernel(law, kernel):
    return tuple(sum(law[i] * kernel[i][j] for i in range(len(law))) for j in range(len(law)))


def transition_bound(prior_tv_upper, approximate_law, target_kernel, approximate_kernel) -> dict:
    """Bound TV(PK,QL) from TV(P,Q), complete K/L and the actual finite Q."""
    prior = _tv_bound(prior_tv_upper)
    approximate = _law(approximate_law)
    count = len(approximate)
    target_kernel = _kernel(target_kernel, count)
    approximate_kernel = _kernel(approximate_kernel, count)
    contraction = max(total_variation(a, b) for a in target_kernel for b in target_kernel)
    row_errors = tuple(total_variation(a, b) for a, b in zip(target_kernel, approximate_kernel))
    perturbation = sum(q * error for q, error in zip(approximate, row_errors))
    return {
        "approximate_law": _apply_kernel(approximate, approximate_kernel),
        "tv_upper": min(Fraction(1), contraction * prior + perturbation),
        "target_contraction": contraction,
        "weighted_kernel_error": perturbation,
        "uniform_kernel_error": max(row_errors),
    }


def likelihood_bound(prior_tv_upper, approximate_law, target_lower,
                     target_upper, approximate_likelihood) -> dict:
    """Bound a normalized likelihood update, including likelihood perturbations.

    The unknown target prior P must satisfy TV(P,Q)<=prior_tv_upper and each
    target likelihood must lie in its supplied interval. A strictly positive
    evidence floor is proved from these premises or the function refuses.
    """
    prior = _tv_bound(prior_tv_upper)
    approximate = _law(approximate_law)
    count = len(approximate)
    lower = _vector(target_lower, length=count)
    upper = _vector(target_upper, length=count)
    if any(x > y for x, y in zip(lower, upper)):
        raise FiniteBoundRefusal("reversed likelihood interval")
    likelihood = _vector(approximate_likelihood, length=count)
    approximate_weights = tuple(q * g for q, g in zip(approximate, likelihood))
    approximate_evidence = sum(approximate_weights)
    if approximate_evidence <= 0:
        raise UnresolvedEvidence("approximate likelihood has zero evidence")
    floor = max(min(lower), sum(q * x for q, x in zip(approximate, lower))
                - (max(lower) - min(lower)) * prior)
    ceiling = min(max(upper), sum(q * x for q, x in zip(approximate, upper))
                  + (max(upper) - min(upper)) * prior)
    if floor <= 0:
        raise UnresolvedEvidence("target likelihood evidence is not separated from zero")
    gain = sum(q * max(Fraction(0), high - g)
               for q, high, g in zip(approximate, upper, likelihood))
    loss = sum(q * max(Fraction(0), g - low)
               for q, low, g in zip(approximate, lower, likelihood))
    # For unnormalized masses mu,nu, normalization costs at most
    # max(sum((mu-nu)+),sum((nu-mu)+)) / max(sum(mu),sum(nu)).
    # Each signed prior surplus has mass <= prior; multiply by max(upper).
    numerator = max(upper) * prior + max(gain, loss)
    bound = min(Fraction(1), numerator / max(floor, approximate_evidence))
    return {
        "approximate_law": normalize(approximate_weights),
        "tv_upper": bound,
        "target_evidence_lower": floor,
        "target_evidence_upper": ceiling,
        "approximate_evidence": approximate_evidence,
        "likelihood_gain_upper": gain,
        "likelihood_loss_upper": loss,
        "normalization_numerator_upper": numerator,
    }


def pruning_bound(prior_tv_upper, approximate_law, keep) -> dict:
    """Prune Q alone on the same alphabet; the target P is unchanged."""
    prior = _tv_bound(prior_tv_upper)
    approximate = _law(approximate_law)
    keep = _mask(keep, len(approximate))
    retained = tuple(q if flag else Fraction(0) for q, flag in zip(approximate, keep))
    remaining = sum(retained)
    if remaining <= 0:
        raise UnresolvedEvidence("pruning discards all approximate mass")
    lost = 1 - remaining
    return {"approximate_law": normalize(retained), "discarded_mass": lost,
            "tv_upper": min(Fraction(1), prior + lost)}


def _fields(value, fields, label):
    if type(value) is not dict or set(value) != set(fields):
        raise FiniteBoundRefusal("incorrect " + label + " fields")


def _exact_strings(value):
    if type(value) is Fraction:
        # Valid input scalars can acquire large coprime denominators during
        # composition. Refuse an oversized calculated quantity before Python's
        # integer-to-decimal guard can raise an unstructured serialization
        # error. Keep that process-wide guard enabled.
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_RATIONAL_BITS:
            raise FiniteBoundRefusal("calculated rational exceeds the arithmetic result limit")
        return str(value)
    if type(value) in (tuple, list):
        return [_exact_strings(x) for x in value]
    if type(value) is dict:
        return {key: _exact_strings(item) for key, item in value.items()}
    return value


def _canonical_json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True, allow_nan=False).encode("ascii")
    except (TypeError, ValueError, OverflowError) as exc:
        raise FiniteBoundRefusal("budget input must be finite JSON data") from exc


def compose_finite_budget(payload: dict) -> dict:
    """Replay a finite budget and bind every input and this implementation.

    The input schema accepts exact finite kernels and interval families of
    weights/likelihoods. No trusted external certificate or acceptance flag is
    accepted. The resulting hash identifies data; it is not an attestation that
    a supplied interval encloses a physical or separately computed quantity.
    """
    _fields(payload, ("schema", "labels", "initial", "steps", "events"), "budget")
    if payload["schema"] != INPUT_SCHEMA:
        raise FiniteBoundRefusal("incorrect finite budget schema")
    labels = payload["labels"]
    if (type(labels) is not list or not 1 <= len(labels) <= MAX_STATES
            or any(type(x) is not str or not x or len(x) > 256 for x in labels)
            or len(set(labels)) != len(labels)):
        raise FiniteBoundRefusal("distinct finite state labels required")
    initial = payload["initial"]
    _fields(initial, ("target_lower", "target_upper", "approximate_weights"), "initial")
    approximate = normalize(_vector(initial["approximate_weights"], length=len(labels)))
    initial_box = posterior_box(_vector(initial["target_lower"], length=len(labels)),
                                _vector(initial["target_upper"], length=len(labels)), approximate)
    conditional = any(rational(a) != rational(b) for a, b in
                      zip(initial["target_lower"], initial["target_upper"]))
    bound = initial_box["tv_upper"]
    steps = payload["steps"]
    if type(steps) is not list or len(steps) > MAX_STEPS:
        raise FiniteBoundRefusal("finite budget requires at most 256 steps")
    ledger = []
    for index, step in enumerate(steps):
        if type(step) is not dict:
            raise FiniteBoundRefusal("budget step must be an object")
        kind = step.get("kind")
        if kind == "transition":
            _fields(step, ("kind", "target_kernel", "approximate_kernel"), "transition")
            result = transition_bound(bound, approximate, step["target_kernel"], step["approximate_kernel"])
        elif kind == "likelihood":
            _fields(step, ("kind", "target_lower", "target_upper", "approximate"), "likelihood")
            result = likelihood_bound(bound, approximate, step["target_lower"],
                                      step["target_upper"], step["approximate"])
            conditional |= any(rational(a) != rational(b) for a, b in
                               zip(step["target_lower"], step["target_upper"]))
        elif kind == "prune":
            _fields(step, ("kind", "keep"), "prune")
            result = pruning_bound(bound, approximate, step["keep"])
        else:
            raise FiniteBoundRefusal("unsupported finite budget step")
        approximate, bound = result["approximate_law"], result["tv_upper"]
        ledger.append({"index": index, "kind": kind, **result})
    events = payload["events"]
    if type(events) is not list or len(events) > MAX_STATES:
        raise FiniteBoundRefusal("finite budget requires at most 128 events")
    event_results, names = [], set()
    for event in events:
        _fields(event, ("name", "members"), "event")
        name, members = event["name"], event["members"]
        if type(name) is not str or not name or len(name) > 256 or name in names:
            raise FiniteBoundRefusal("distinct event names required")
        names.add(name)
        if (type(members) is not list or any(type(x) is not str or x not in labels for x in members)
                or len(members) != len(set(members))):
            raise FiniteBoundRefusal("event members must be distinct known state labels")
        probability = sum(q for q, label in zip(approximate, labels) if label in members)
        # The empty and complete events are known exactly under every law.
        interval = ((Fraction(0), Fraction(0)) if not members else
                    (Fraction(1), Fraction(1)) if len(members) == len(labels) else
                    (max(Fraction(0), probability - bound), min(Fraction(1), probability + bound)))
        event_results.append({"name": name, "members": members,
                              "approximate_probability": probability,
                              "target_probability_interval": interval})
    return _exact_strings({
        "schema": REPORT_SCHEMA,
        "input_sha256": sha256(_canonical_json(payload)).hexdigest(),
        "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "arithmetic": "EXACT_RATIONAL",
        "scope": "SUPPLIED_FINITE_INTERVAL_FAMILIES" if conditional else "SUPPLIED_EXACT_FINITE_LAWS",
        "labels": labels,
        "initial": initial_box,
        "steps": ledger,
        "final_approximate_law": approximate,
        "final_tv_upper": bound,
        "events": event_results,
        "upstream_enclosure_provenance_verified": False,
        "continuous_to_atomic_tv_certified": False,
        "scientific_qualification": False,
        "programme_release": "DENY_FULL_RELEASE",
    })
