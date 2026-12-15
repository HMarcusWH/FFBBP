"""Finite development controls for B055 and B056. All inputs are synthetic."""

from collections import defaultdict
from fractions import Fraction as Q
import hashlib
from itertools import product
import json

# Digests were obtained from the historical mass tables, before reimplementation.
# Key order, reduced Fraction text and separators are part of this comparison.
R33 = "3f6e5757991df32e9903d805bcc789297d8aaa68033120cb951f1411f1b11de2"
R34 = "7a8fb1902f15fca1a4707af63ec708e57a7a686bd0c394b80e168e59c6b38820"
HALF = Q(1, 2)
BITS = (0, 1)
UNAVAILABLE = "UNAVAILABLE"


def table_digest(table):
    encoded = json.dumps(table, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode()).hexdigest()


def count_operator_probe(delta, confounding, accuracy):
    """Enumerate the complete schedule first. Marginalize it for each reduced interface."""
    if any(type(x) is not Q for x in (delta, confounding, accuracy)):
        raise ValueError("use exact fractions")
    if not (0 <= delta <= Q(1, 10) and 0 <= confounding <= 1 and HALF <= accuracy <= 1):
        raise ValueError("parameter outside the synthetic law")
    out = {}
    for model in ("FIELD", "NUISANCE", "INDEPENDENT_NULL"):
        # A joint draw of the count driver, operator driver and the bit observed
        # by the probe. A confounded probe shares the nuisance driver.
        drivers = defaultdict(Q)
        for c, o, p in product(BITS, repeat=3):
            if model == "FIELD":
                drivers[c, c, c] += Q(1, 8)
            elif model == "NUISANCE":
                drivers[c, c, c] += confounding / 8
                drivers[c, c, p] += (1 - confounding) / 8
            else:
                drivers[c, o, p] += Q(1, 8)

        full = defaultdict(Q)
        for (c, o, p), weight in drivers.items():
            shift = delta if model == "NUISANCE" and not c else Q(0)
            zero = (Q(3, 5), Q(1, 5))[c] + shift
            count = {"ZERO": zero, "ONE": Q(3, 10), "TWO_PLUS": Q(7, 10) - zero}
            miss = (Q(1, 10), Q(3, 5))[o]
            high = (1 - miss) * (Q(1, 4), Q(3, 4))[o]
            operator = {"MISSING": miss, "READ0": 1 - miss - high, "READ1": high}
            probe = {f"P{p}": accuracy, f"P{1-p}": 1 - accuracy}
            for a, b, d in product(count, operator, probe):
                full[a, b, d] += weight * count[a] * operator[b] * probe[d]

        for obs, aux in product(("OFF", "ON"), repeat=2):
            rows = defaultdict(Q)
            for (a, b, d), weight in full.items():
                atom = (a, b if obs == "ON" else UNAVAILABLE, d if aux == "ON" else UNAVAILABLE)
                rows["|".join(atom)] += weight
            if min(rows.values()) < 0 or sum(rows.values()) != 1:
                raise ArithmeticError("invalid probability law")
            out.setdefault(f"O_{obs}__P_{aux}", {})[model] = dict(rows)
    return out


def variation(rows, draws=1):
    """Two equal-prior mechanisms. Repeats share a mechanism, with fresh latent bits."""
    if draws not in (1, 2):
        raise ValueError("one or two replicates supported")
    pairs = list(zip_for_law(rows))
    if draws == 2:
        pairs = [(a * c, b * d) for (a, b), (c, d) in product(pairs, repeat=2)]
    return sum(abs(a - b) for a, b in pairs) / 2


def zip_for_law(rows):
    field, nuisance = rows["FIELD"], rows["NUISANCE"]
    if field.keys() != nuisance.keys():
        raise ValueError("different observation alphabets")
    return ((field[k], nuisance[k]) for k in sorted(field))


def brier_excess(actual, assumed):
    """Excess over the correct equal-prior Bayes risk under the actual law."""
    if actual["FIELD"].keys() != assumed["FIELD"].keys():
        raise ValueError("different observation alphabets")
    loss = optimum = squared_error = Q(0)
    for (a, b), (c, d) in zip(zip_for_law(actual), zip_for_law(assumed), strict=True):
        if not a + b:
            continue
        oracle, prediction = a / (a + b), c / (c + d)
        loss += (a * (1 - prediction) ** 2 + b * prediction ** 2) / 2
        optimum += (a * (1 - oracle) ** 2 + b * oracle ** 2) / 2
        squared_error += (a + b) * (prediction - oracle) ** 2 / 2
    if squared_error != loss - optimum:
        raise ArithmeticError("Brier decomposition failed")
    return squared_error


def scheduled_gap():
    """R82. Two abstract object slots and two clutter slots, active/off/active."""
    emission = []
    for state in BITS:
        detected = [(Q(1, 8), Q(3, 4)), (Q(1, 3), Q(7, 8))] + [(Q(1, 8), Q(1, 4))] * 2
        high = [(HALF, Q(3, 4)), (Q(2, 3), Q(4, 5))] + [(Q(1, 4), HALF)] * 2
        pmf = {(0, 0): Q(1)}
        for prob, mark in zip(detected, high, strict=True):
            d, m = prob[state], mark[state]
            step = defaultdict(Q)
            for (h, l), mass in pmf.items():
                step[h, l] += mass * (1 - d)
                step[h + 1, l] += mass * d * m
                step[h, l + 1] += mass * d * (1 - m)
            pmf = step
        emission.append(pmf)
    joint, censored = defaultdict(Q), defaultdict(Q)
    # Symmetric chain, one-step retention 7/8. The middle epoch has
    # likelihood one, so integrate it out via the two-step kernel.
    for a, b in product(BITS, repeat=2):
        weight = HALF * (Q(25, 32) if a == b else Q(7, 32))
        for (left, p), (right, q) in product(emission[a].items(), emission[b].items()):
            joint[left, right] += weight * p * q
            censored[left[0], right[0]] += weight * p * q
    if sum(joint.values()) != 1 or sum(censored.values()) != 1:
        raise ArithmeticError("non-normalized opportunity law")
    empty = [law[0, 0] for law in emission]
    return {
        "full_outcomes": len(joint),
        "high_only_outcomes": len(censored),
        "full_both_empty": joint[(0, 0), (0, 0)],
        "both_high_counts_zero": censored[0, 0],
        "state_1_after_initial_empty": empty[1] / sum(empty),
        "state_1_after_initial_unavailable": HALF,
    }


def replay():
    grid = {}
    for params in product((Q(0), Q(1, 1000), Q(1, 100), Q(1, 20)),
                          (Q(0), Q(1, 4), Q(3, 4), Q(1)),
                          (HALF, Q(3, 5), Q(3, 4), Q(9, 10))):
        grid["|".join(map(str, params))] = count_operator_probe(*params)
    baseline = grid["0|0|9/10"]
    if table_digest(baseline) != R33 or table_digest(grid) != R34:
        raise ArithmeticError("archive mass comparison failed")
    assumed = baseline["O_ON__P_ON"]
    confounded = grid["0|1|9/10"]["O_ON__P_ON"]
    near = grid["1/1000|1|9/10"]["O_ON__P_ON"]
    return {
        "scope": "synthetic development only",
        "r33_mass_sha256": R33,
        "r34_mass_sha256": R34,
        "r34_mass_entries": sum(len(row) for c in grid.values()
                                for r in c.values() for row in r.values()),
        "passive_tv": variation(baseline["O_ON__P_OFF"]),
        "assumed_calibrated_tv": variation(assumed),
        "confounded_tv": variation(confounded),
        "confounded_excess_brier": brier_excess(confounded, assumed),
        "small_shift_tv": variation(near),
        "small_shift_two_draw_tv": variation(near, draws=2),
        "r82": scheduled_gap(),
        "scientific_acceptance": False,
    }


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2, default=str))
