"""Independent floating-point check of the four DEV56 one-newborn comparisons."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = "runtime/source/evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json"
PROTOCOL_SHA = "fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0"
RECEIPT_SHA = "c555630edd1c27eb0f40d4a5e82dc7a11b5d6d91197f5bbe0bca9a8c7d7ade16"
CASES = ("C06_B1_unavailable_unscheduled", "C08_B1_shift_minus025")


def read(path, expected):
    data = (ROOT / path).read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"changed input {path}")
    return json.loads(data)


def gaussian(x, mean, variance):
    return np.exp(-(x - mean)**2 / (2 * variance)) / np.sqrt(2 * np.pi * variance)


def likelihood(case, field, x, y):
    """Evaluate epoch 1 directly from the frozen protocol, summing over latent states."""
    model, profile = case["model"], case["profile"]
    base, obs = model["group"]["base"], model["observation"]
    fx, fy = base["field_values"][field]
    response = fx * x + fy * y
    p0, p1 = base["birth_site"]
    right = 1 / (1 + p0 / p1 * np.exp(-2 * base["field_motion_gain"] * response))
    rate_factor = np.exp(model["field_return_gain"] * response)
    rho = profile["shared_state_probability"]
    total = 0
    for site, prob in enumerate((1 - right, right)):
        for extent, weight in enumerate(model["extent_initial_by_site"][site]):
            for sign, prior in ((0, 1 - rho), (-1, rho / 2), (1, rho / 2)):
                term = prob * weight * prior
                for op in case["epochs"][1]["epoch"]["opportunities"]:
                    if op["status"] == "UNAVAILABLE":
                        continue
                    key = op["sensor_id"]
                    sensor, rule = obs["sensors"][key], profile["sensors"][key]
                    gain = 1 + sign * rule["relative_count_gain"]
                    clutter = gain * sensor["clutter_rate"]
                    rate = gain * sensor["return_rates"][site][extent] * rate_factor
                    term *= np.exp(-clutter - rate)
                    if not op["marks"]:
                        term *= rule["report_empty"]
                        continue
                    mark = op["marks"][0][0] - sign * rule["mark_bias"][0]
                    mean = obs["site_centers"][site][0] + sensor["mark_offsets"][site][extent][0]
                    var = obs["extent_covariances"][extent][0][0] + sensor["measurement_covariance"][0][0]
                    noise = gaussian(mark, sensor["clutter_mean"][0], sensor["clutter_covariance"][0][0])
                    term *= rule["report_nonempty"] * (clutter * noise + rate * gaussian(mark, mean, var))
                total += term
    return total


def integrate(case, field, order):
    nodes, weights = np.polynomial.legendre.leggauss(order)
    u, w = (1 + nodes) / 2, weights / 2
    x = u[:, None]
    wx = w[:, None] * 6 * x * (1 - x)

    def part(a, b):
        # Y = t² transforms the Beta(5/2, 2) density into 17.5 t⁴ (1 - t²).
        t = a + (b - a) * u
        wt = w * (b - a) * 17.5 * t**4 * (1 - t**2)
        return np.sum(wx * wt * likelihood(case, field, x, t**2))

    lower, upper = part(0, np.sqrt(0.5)), part(np.sqrt(0.5), 1)
    return lower + upper, upper / (lower + upper)


def quantiles(cdf):
    u = (1 + np.array([-1, 1]) / np.sqrt(3)) / 2
    a, b = np.zeros(2), np.ones(2)
    for _ in range(56):
        mid = (a + b) / 2
        left = cdf(mid) < u
        a, b = np.where(left, mid, a), np.where(left, b, mid)
    return (a + b) / 2


def check(value, interval, label):
    lo, hi = map(Fraction, interval)
    if not lo <= Fraction(float(value)) <= hi:
        raise ValueError(f"{label} outside recorded interval")


def verify(case, row):
    field = row["field"]
    values = [integrate(case, field, n) for n in (12, 24, 48)]
    if not np.max(np.ptp(values, axis=0)) < 1e-13:
        raise ValueError("quadrature orders disagree")
    for level in row["continuous"]:
        for evidence, posterior in values:
            check(evidence, level["evidence"], "evidence")
            check(posterior, level["posterior"], "posterior")

    x = quantiles(lambda v: v**2 * (3 - 2 * v))
    y = quantiles(lambda v: v**2.5 * (7 - 5 * v) / 2)
    lo, hi = likelihood(case, field, x[:, None], y).sum(axis=0)
    for key, below in (("Q2", 0.5), ("half_cell", 9 / (16 * np.sqrt(2)))):
        estimate = (1 - below) * hi / (below * lo + (1 - below) * hi)
        rule = row["rules"][key]
        check(estimate, rule["posterior"], key)
        for _, posterior in values:
            check(abs(estimate - posterior), rule["absolute_error"], key + " error")
        if rule["native_display"] != dict.fromkeys(("A", "B"), f"{estimate:.10f}"):
            raise ValueError(f"{key} display mismatch")
    return values[-1]


if __name__ == "__main__":
    protocol = read(PROTOCOL, PROTOCOL_SHA)
    receipt = read("verification/evidence/DEV56_BOUNDS.json", RECEIPT_SHA)
    rows = receipt["results"]
    if [(r["case"], r["field"]) for r in rows] != [(c, f) for c in CASES for f in (0, 1)]:
        raise ValueError("unexpected case inventory")
    for row in rows:
        case, = (c for c in protocol["cases"] if c["id"] == row["case"])
        evidence, posterior = verify(case, row)
        print(f"{case['id']} field {row['field']} evidence {evidence:.12f} posterior {posterior:.12f}")
