"""DEV61 finite bounds compared with an independent generative enumerator."""
from collections import defaultdict
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import permutations, product
from math import factorial, prod
import json
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, os.environ["FFBBP_DEV61_SOURCE"])
from ffbbp import dev61_bounds as api

solve = api.association_smoothing


def state(label, n):
    return {"label": label, "cardinality": n}


def epoch(name, states, kernel):
    return {"name": name, "transition": {"states": states, "target_kernel": kernel,
                                          "approximate_kernel": deepcopy(kernel)},
            "observation": {"kind": "missing"}, "prune": None,
            "events": [{"name": "first", "members": [states[0]["label"]]}]}


def model(n):
    return {"clutter_count": ["1/2", "1/3", "1/6"], "clutter_mark": ["2/5", "3/5"],
            "objects": [{"id": str(i), "detection": "1/2" if i else "2/3",
                         "mark": ["1/4", "3/4"] if i else ["2/3", "1/3"]} for i in range(n)]}


def case():
    # Physical populations can disappear, remain, split and merge.
    timeline = [
        epoch("a", [state("void", 0), state("one", 1)], [["2/5", "3/5"]]),
        epoch("b", [state("one", 1), state("pair", 2), state("void", 0)],
              [["1/5", 0, "4/5"], ["1/3", "1/2", "1/6"]]),
        epoch("c", [state("pair", 2), state("one", 1)],
              [["1/3", "2/3"], ["1/2", "1/2"], [0, 1]])]
    tables = {t["name"]: {s["label"]: model(s["cardinality"])
                          for s in t["transition"]["states"]} for t in timeline}
    clocks = [{"name": "early", "probability": "1/3", "acquisitions": {"x": "a", "y": "b", "z": "b"}},
              {"name": "late", "probability": "2/3", "acquisitions": {"x": "b", "y": "c", "z": "b"}}]
    scans = [{"id": sid, "sensor": src, "marks": marks, "alphabet": 2, "arrival": arrival,
              "models": {t: deepcopy(tables[t]) for t in epochs}}
             for sid, src, marks, epochs, arrival in
             [("x", "A", [1, 1], "ab", 4), ("z", "B", [], "b", 2), ("y", "A", [0], "bc", 3)]]
    return {"schema": api.SCHEMA, "scans": scans, "clocks": clocks, "history": {
        "schema": api.ref.HISTORY_SCHEMA, "states": [state("start", 0)], "epochs": timeline,
        "precision_bits": 80, "target": {"model": "ordered-binary", "history": "common-clock"},
        "initial": {"target_lower": [1], "target_upper": [1], "approximate_weights": [1]}}}


@lru_cache(maxsize=32)
def generate(serialized):
    """Emit first. Then enumerate all permutations, including repeated marks."""
    law = json.loads(serialized)
    choices = []
    for x in law["objects"]:
        p = F(x["detection"])
        choices.append([(None, 1-p)] + [((y, x["id"]), p * F(m)) for y, m in enumerate(x["mark"])])
    distribution = defaultdict(lambda: defaultdict(F))
    for n, count in enumerate(law["clutter_count"]):
        clutter = [[((y, None), F(m)) for y, m in enumerate(law["clutter_mark"])]] * n
        for draws in product(*(choices + clutter)):
            marks = [item for item, _ in draws if item is not None]
            mass = F(count) * prod(p for _, p in draws) / factorial(len(marks))
            for ordered in permutations(marks):
                distribution[tuple(y for y, _ in ordered)][tuple(i for _, i in ordered)] += mass
    if sum(sum(v.values()) for v in distribution.values()) != 1:
        raise AssertionError("emission mass")
    return distribution


def oracle(payload):
    result = {}
    stages = payload["history"]["epochs"]
    for clock in payload["clocks"]:
        for states in product(*(range(len(t["transition"]["states"])) for t in stages)):
            prev, labels, weight = 0, {"init": "start"}, F(clock["probability"])
            for index, t in zip(states, stages):
                move = t["transition"]
                labels[t["name"]] = move["states"][index]["label"]
                weight *= F(move["target_kernel"][prev][index])
                prev = index
            if weight == 0:
                continue
            alternatives = []
            for scan in sorted(payload["scans"], key=lambda s: s["id"]):
                name = clock["acquisitions"][scan["id"]]
                table = scan["models"][name][labels[name]]
                distribution = generate(json.dumps(table, sort_keys=True))
                alternatives.append(distribution[tuple(scan["marks"])].items())
            for choices in product(*alternatives):
                key = (clock["name"], tuple(labels.values()), tuple(a for a, _ in choices))
                result[key] = weight * prod(p for _, p in choices)
    return result


def path_key(path):
    return (path["clock"], tuple(path["labels"]),
            tuple(tuple(path["origins"][sid]) for sid in sorted(path["origins"])))


def uncertain(lo, q, hi):
    return {"lower": lo, "nominal": q, "upper": hi}


class Bounds(unittest.TestCase):
    def encloses(self, interval, actual, point=False):
        a, b = map(F, interval)
        self.assertLessEqual(a, actual)
        self.assertLessEqual(actual, b)
        if point:
            self.assertEqual(a, b)

    def verify(self, report, masses, point=False):
        evidence = sum(masses.values())
        self.encloses(report["evidence_interval"], evidence, point)
        law = {x: w / evidence for x, w in masses.items()}
        q = {path_key(p): F(p["approximate_probability"]) for p in report["paths"]}
        self.assertEqual(len(q), len(report["paths"]))
        self.assertEqual(sum(q.values()), 1)
        for path in report["paths"]:
            self.encloses(path["target_probability_interval"], law.get(path_key(path), 0), point)
        omitted = sum(v for k, v in law.items() if k not in q)
        self.encloses(report["omitted_target_probability_interval"], omitted, point)
        tv = sum(abs(law.get(x, 0) - q.get(x, 0)) for x in law.keys() | q.keys()) / 2
        self.assertLessEqual(tv, F(report["joint_tv_upper"]))
        if point:
            self.assertEqual(tv, F(report["joint_tv_upper"]))
            self.assertEqual(omitted, tv)
        for clock in report["clocks"]:
            v = sum(w for x, w in law.items() if x[0] == clock["name"])
            self.encloses(clock["target_probability_interval"], v, point)
            self.assertEqual(F(clock["approximate_probability"]),
                             sum(p for x, p in q.items() if x[0] == clock["name"]))
        for t, row in enumerate(report["smoothing"]):
            for i, s in enumerate(row["states"]):
                v = sum(w for x, w in law.items() if x[1][t] == s["label"])
                self.encloses(row["target_intervals"][i], v, point)
                self.assertEqual(F(row["approximate_law"][i]),
                                 sum(p for x, p in q.items() if x[1][t] == s["label"]))
                if t and not i:
                    self.encloses(row["events"][0]["target_probability_interval"], v, point)
                    self.encloses(row["events"][0]["tv_interval"], v)

    def test_exact_emission_normalization_repeated_marks_and_top_k(self):
        for n in range(3):
            law = model(n)
            generated = generate(json.dumps(law))
            for marks, table in generated.items():
                for width in (1, 2, 32):
                    total, kept, _, _ = api._scan_law(law, n, marks, 2, width, api._Budget(10000))
                    self.assertEqual(total.q, sum(table.values()))
                    self.assertEqual(kept.q, sum(sorted(table.values(), reverse=True)[:width]))

    def test_joint_clock_smoothing_and_separate_losses(self):
        request = case()
        exact = oracle(request)
        for k in (1, 2, 16):
            wide = solve(request, beam_width=1024, association_width=k)
            self.verify(wide, exact, True)
            self.assertEqual(wide["omitted_association_probability_interval"],
                             wide["omitted_target_probability_interval"])
            for b in (1, 5):
                limited = solve(request, beam_width=b, association_width=k)
                self.verify(limited, exact, True)
                self.assertEqual(limited["omitted_association_probability_interval"],
                                 wide["omitted_association_probability_interval"])
                self.assertEqual(limited["paths"][0]["labels"], wide["paths"][0]["labels"])
                self.assertEqual(F(limited["retained_nominal_mass"]),
                                 sum(sorted((exact[path_key(p)] for p in wide["paths"]), reverse=True)[:b]))
        self.assertEqual(len(exact), len(wide["paths"]))
        self.assertEqual(wide["joint_tv_upper"], "0")
        self.assertNotEqual(wide["clocks"][0]["approximate_probability"], "1/3")

    def test_intervals_cover_correlated_clock_detection_mark_and_kernel_choices(self):
        req = case()
        h = req["history"]
        h["schema"] = api.joint.INTERVAL_SCHEMA
        for e in h["epochs"]:
            m = e["transition"]
            m["target_lower"] = m["target_upper"] = m.pop("target_kernel")
        t = h["epochs"][0]["transition"]
        t["target_lower"], t["target_upper"] = [["1/5", "2/5"]], [["3/5", "4/5"]]
        for c in req["clocks"]:
            c["probability"] = uncertain("1/4", c["probability"], "3/4")
        obj = req["scans"][0]["models"]["b"]["pair"]["objects"][1]
        obj["detection"] = uncertain(0, "1/2", 1)
        obj["mark"] = [uncertain(0, "1/4", "1/2"), uncertain("1/2", "3/4", 1)]
        report = solve(req, beam_width=4, association_width=2)
        for a, b, d, m in product(("1/5", "3/5"), ("1/4", "3/4"), (0, 1), (0, "1/2")):
            req = case()
            req["history"]["epochs"][0]["transition"]["target_kernel"] = [[a, str(1-F(a))]]
            req["clocks"][0]["probability"], req["clocks"][1]["probability"] = b, str(1-F(b))
            obj = req["scans"][0]["models"]["b"]["pair"]["objects"][1]
            obj["detection"], obj["mark"] = d, [m, str(1-F(m))]
            self.verify(report, oracle(req))
        self.assertFalse(report["continuous_to_atomic_tv_certified"])
        self.assertFalse(report["upstream_enclosure_provenance_verified"])

    def test_arrival_order_mask_and_empty_scan(self):
        req = case()
        req["history"]["epochs"][1]["prune"] = [True, False, True]
        before = solve(req)
        self.verify(before, oracle(req), True)
        self.assertTrue(all(p["labels"][2] != "pair" for p in before["paths"]))
        self.assertEqual(before["omitted_association_probability_interval"], ["0", "0"])
        req["scans"].reverse()
        req["scans"][2]["arrival"] = 2
        after = solve(req)
        self.assertNotEqual(before.pop("input_sha256"), after.pop("input_sha256"))
        self.assertEqual(before, after)
        req["scans"].pop(1)
        for c in req["clocks"]:
            del c["acquisitions"]["z"]
        missing = solve(req)
        self.assertNotEqual(before["nominal_evidence"], missing["nominal_evidence"])

    def test_long_history_and_digest(self):
        req = case()
        req["scans"] = []
        req["clocks"] = [{"name": "fixed", "probability": 1, "acquisitions": {}}]
        states = [state("a", 0), state("b", 1)]
        req["history"]["epochs"] = [
            epoch(str(t), states, [["1/2", "1/2"]] * (2 if t else 1)) for t in range(128)]
        report = solve(req, beam_width=8)
        self.assertEqual(F(report["joint_tv_upper"]), 1-F(8, 2**128))
        self.assertEqual(report["smoothing"][1]["target_intervals"], [["1/2", "1/2"]] * 2)
        self.assertEqual(report["implementation_sha256"]["bounds_sha256"],
                         sha256(Path(api.__file__).read_bytes()).hexdigest())

    def test_poisson_upstream_enclosures(self):
        with localcontext() as ctx:
            ctx.prec = 100
            for raw in ("0", "0.0000000000000001", "0.125", "1.5", "32"):
                rate = Decimal(raw)
                table = api._clutter({"poisson_rate": raw}, 24, api._Budget(1000))
                exact = (-rate).exp()
                for j, p in enumerate(table):
                    if j:
                        exact *= rate / j
                    self.encloses((p.lo, p.hi), F(exact))
                    self.assertLessEqual(p.hi - p.lo, p.lo / (1 << 110))
                self.assertLessEqual(sum(p.q for p in table), 1)
            req = case()
            for scan in req["scans"]:
                for table in scan["models"].values():
                    for row in table.values():
                        row["clutter_count"] = {"poisson_rate": "3/2"}
            reference = deepcopy(req)
            probabilities = [(-Decimal("1.5")).exp()]
            for j in (1, 2):
                probabilities.append(probabilities[-1] * Decimal("1.5") / j)
            probabilities = list(map(F, probabilities))
            for scan in reference["scans"]:
                for table in scan["models"].values():
                    for row in table.values():
                        row["clutter_count"] = list(map(str, probabilities + [1-sum(probabilities)]))
            self.verify(solve(req, association_width=2), oracle(reference))

    def test_nominal_zero_branch_still_in_upper_mass(self):
        req = case()
        first = req["scans"][0]["models"]["a"]["one"]["objects"][0]
        first["detection"] = uncertain(0, 0, "2/3")
        report = solve(req)
        first["detection"] = "2/3"
        self.verify(report, oracle(req))
        self.assertGreater(F(report["omitted_association_probability_interval"][1]), 0)

    def test_refusals(self):
        for reason, updates in [
            ("duplicate sensor", [("scans", 1, "sensor", "A")]),
            ("duplicate scan", [("scans", 1, "id", "x")]),
            ("probabilities must sum", [("clocks", 0, "probability", "1/5")]),
            ("future acquisition", [("scans", 0, "arrival", 1)]),
            ("emitter count", [("scans", 0, "models", "b", "one", "objects", [])]),
            ("mark alphabet", [("scans", 0, "alphabet", 3)]),
            ("Poisson rate", [("scans", 0, "models", "a", "void", "clutter_count", {"poisson_rate": 33})]),
            ("nominal", [("clocks", 0, "probability", uncertain(0, "1/2", "1/3"))]),
            ("explicit rationals", [("clocks", 0, "probability", 0.1)]),
            ("positive evidence", [("scans", 0, "marks", [0]*5)]),
            ("retained nominal", [("history", "epochs", 0, "prune", [False, False])]),
            ("through scans", [("history", "epochs", 1, "observation",
                                 {"kind": "likelihood", "target_lower": [1]*3,
                                  "target_upper": [1]*3, "approximate": [1]*3})]),
        ]:
            req = case()
            for *parts, k, v in updates:
                node = req
                for part in parts:
                    node = node[part]
                node[k] = v
            with self.subTest(reason=reason), self.assertRaisesRegex(api.CertificationRefusal, reason):
                solve(req)
        for params in ({"max_work": 2}, {"association_width": False}, {"beam_width": 0}):
            with self.assertRaises(api.CertificationRefusal):
                solve(case(), **params)


if __name__ == "__main__":
    unittest.main()
