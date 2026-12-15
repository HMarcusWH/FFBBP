"""Path-space controls, including recovered exact association oracles."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import unittest

D60 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(D60.parents[1] / "runtime/source"), str(D60.parent / "diagnostics"), str(D60 / "p2")]
import ffbbp
ffbbp.__path__.insert(0, str(D60 / "runtime/ffbbp"))
from ffbbp.dev60_joint import CertificationRefusal, INTERVAL_SCHEMA, joint_history_inference as joint
from ffbbp.dev59_certified_inference import HISTORY_SCHEMA
from dev59_numerical import history_fixture, integral, multiply, reset_chain_fixture
from ffbbp_r4.model import Opportunity, ABSENT
from ffbbp_r4.fixtures import build_world, sample_episodes
from ffbbp_r4.origin_joint_a import scan_origin_coefficients_a, history_joint_posterior_a
from ffbbp_r4.origin_joint_b import history_joint_posterior_b
from ffbbp_r4.reference_a import observation_factor, solve_a
from ffbbp_r4.reference_b import solve_b


def label(i, n):
    return {"label": str(i), "cardinality": n}


def spec(states, prior):
    return {"schema": HISTORY_SCHEMA, "states": states, "precision_bits": 32, "epochs": [],
            "target": {"model": "tiny-synthetic", "history": "test"},
            "initial": {"target_lower": prior, "target_upper": prior, "approximate_weights": prior}}


def epoch(name, states, kernel, likelihood):
    return {"name": name, "prune": None, "events": [],
            "transition": None if kernel is None else {
                "states": states, "target_kernel": kernel, "approximate_kernel": kernel},
            "observation": {"kind": "missing"} if likelihood is None else {
                "kind": "likelihood", "target_lower": likelihood, "target_upper": likelihood,
                "approximate": likelihood}}


def target_endpoints(payload):
    """Expand all prior and emission vertices by direct trajectory products."""
    def vertices(block):
        return list(product(*zip(map(F, block["target_lower"]), map(F, block["target_upper"]))))
    paths = [payload["states"]] + [e["transition"]["states"] for e in payload["epochs"]]
    choices = [vertices(payload["initial"])]
    for e in payload["epochs"]:
        obs = e["observation"]
        choices.append([None] if obs["kind"] == "missing" else vertices(obs))
    for factors in product(*choices):
        weights = {}
        for indices in product(*(range(len(g)) for g in paths)):
            w = factors[0][indices[0]]
            for t, e in enumerate(payload["epochs"], start=1):
                w *= F(e["transition"]["target_kernel"][indices[t-1]][indices[t]])
                if factors[t] is not None:
                    w *= factors[t][indices[t]]
            weights[tuple(g[j]["label"] for g, j in zip(paths, indices))] = w
        yield weights


def physical_request(world, observations):
    states = world.states()
    labels = [label(i, sum(x != ABSENT for x in s[1])) for i, s in enumerate(states)]
    request = spec(labels, [str(world.initial_probability(s)) for s in states])
    kernel = [[str(world.transition_probability(x, y)) for y in states] for x in states]
    for t, obs in enumerate(observations):
        f = [str(observation_factor(world, obs, s)) for s in states]
        request["epochs"].append(epoch(str(t), labels, kernel if t else None, f))
    return request, states


def joint_request(world, observations):
    # Re-factor each physical transition and origin term as K/n and n*f.
    # This is a finite sum identity for the observed synthetic case. The
    # n-way split is computational and has no separate generative meaning.
    request = spec([label("start", 0)], [1])
    stages, previous = [], [(None, None)]
    for t, obs in enumerate(observations):
        dest, likelihood, multiplicities = [], [], []
        for state in world.states():
            terms = scan_origin_coefficients_a(world, obs, state)
            if not terms:
                raise ValueError("fixture requires positive scan support per physical state")
            for key, v in terms.items():
                dest.append((state, key))
                likelihood.append(str(len(terms)*v))
                multiplicities.append(len(terms))
        kernel = [[str((world.transition_probability(x, y) if t else world.initial_probability(y))/n)
                   for (y, _), n in zip(dest, multiplicities)] for x, _ in previous]
        labels = [label(i, sum(x != ABSENT for x in s[1])) for i, (s, _) in enumerate(dest)]
        request["epochs"].append(epoch(str(t), labels, kernel, likelihood))
        stages.append(dest)
        previous = dest
    return request, stages


class JointTests(unittest.TestCase):
    def contains(self, bounds, value, point=False):
        lo, hi = map(F, bounds)
        self.assertTrue(0 <= lo <= value <= hi <= 1, (lo, value, hi))
        if point:
            self.assertEqual(lo, hi)

    def verify(self, report, weights, point=False):
        z = sum(weights.values())
        target = {p: w/z for p, w in weights.items()}
        q = {tuple(p["labels"]): F(p["approximate_probability"]) for p in report["paths"]}
        self.assertEqual(len(q), len(report["paths"]))
        self.assertEqual(sum(q.values()), 1)
        for p in report["paths"]:
            self.contains(p["target_probability_interval"], target.get(tuple(p["labels"]), 0), point)
        tv = sum(abs(q.get(k, 0) - target.get(k, 0)) for k in q.keys() | target.keys()) / 2
        self.assertLessEqual(tv, F(report["joint_tv_upper"]))
        if point:
            self.assertEqual(tv, F(report["joint_tv_upper"]))
        self.contains(report["omitted_target_probability_interval"],
                      sum(v for k, v in target.items() if k not in q), point)
        for t, marginal in enumerate(report["smoothing"]):
            for state, pr, bounds in zip(marginal["states"], marginal["approximate_law"],
                                         marginal["target_intervals"]):
                name = state["label"]
                self.assertEqual(F(pr), sum(v for k, v in q.items() if k[t] == name))
                self.contains(bounds, sum(v for k, v in target.items() if k[t] == name), point)
            for e in marginal["events"]:
                v = sum(v for k, v in target.items() if k[t] in e["members"])
                self.contains(e["target_probability_interval"], v, point)
                self.contains(e["tv_interval"], v)

    def test_all_dev59_vertices(self):
        req = history_fixture()
        reports = [joint(req, beam_width=w) for w in (1, 4, 64)]
        vertices = list(target_endpoints(req))
        self.assertEqual(len(vertices), 128)
        for weights in vertices:
            for r in reports:
                self.verify(r, weights)

    def test_recovered_physical_path_oracles(self):
        world = build_world()
        for name, obs in sample_episodes().items():
            with self.subTest(case=name):
                req, states = physical_request(world, obs)
                a, b = solve_a(world, obs), solve_b(world, obs)
                self.assertEqual(a["paths"], b["paths"])
                weights = {(str(states.index(path[0])),) + tuple(str(states.index(s)) for s in path): w
                           for path, w in b["paths"].items()}
                for width in (2, 512):
                    r = joint(req, beam_width=width)
                    self.verify(r, weights, point=True)
                    self.assertEqual(F(r["unnormalized_path_mass_interval"][0]), b["evidence_poly"])
                    if width == 512:
                        self.assertEqual(r["joint_tv_upper"], "0")

    def test_recovered_origin_and_shared_nuisance_oracles(self):
        world = build_world(labels=("A",), sensors=("s1", "s2"), fields=("quiet",))
        for marks in ((), ("x",), ("x", "x")):
            obs = ((Opportunity("s1", "observed", marks), Opportunity("s2", "observed", ("y",))),
                   (Opportunity("s1", "observed", ("x",)), Opportunity("s2", "scheduled_missing")))
            req, stages = joint_request(world, obs)
            a, b = history_joint_posterior_a(world, obs), history_joint_posterior_b(world, obs)
            self.assertEqual(a, b)
            weights = {("start",) + tuple(str(g.index((s, z))) for g, s, z in zip(stages, path, origins)): w
                       for (path, origins), w in b.items()}
            self.assertEqual(len(b), len(weights))
            for width in (1, 8, 1024):
                r = joint(req, beam_width=width)
                self.verify(r, weights, point=True)
                self.assertEqual(F(r["joint_tv_upper"]), F(r["omitted_target_probability_interval"][0]))
                if width == 1024:
                    self.assertEqual(r["joint_tv_upper"], "0")

    def test_continuous_cell_path_integrals(self):
        req, model = reset_chain_fixture()
        parts = [list(map(F, p)) for p in [model["initial_partition"]] + [e["partition"] for e in model["epochs"]]]
        exact = {}
        for path in product(*(range(len(p)-1) for p in parts)):
            density = multiply(model["prior_density"], model["initial_likelihood"])
            w = integral(density, *parts[0][path[0]:path[0]+2])
            for t, source in enumerate(model["epochs"], start=1):
                density = multiply(source["reset_densities"][path[t-1]], source["likelihood"] or [1])
                w *= integral(density, *parts[t][path[t]:path[t]+2])
            exact[tuple(f"cell-{j}" for j in path)] = w
        self.assertEqual(len(exact), 36)
        for width in (1, 64):
            r = joint(req, beam_width=width)
            self.verify(r, exact)
            self.assertFalse(r["continuous_to_atomic_tv_certified"])

    def test_interval_kernel_and_vertex_interior(self):
        states = [label(0, 0), label(1, 1)]
        req = spec(states, [2, 1])
        req["schema"] = INTERVAL_SCHEMA
        e = epoch("x", states, [[1, 0], [0, 1]], [1, 3])
        tr = e["transition"]
        del tr["target_kernel"]
        tr.update(target_lower=[["1/4", "1/4"], ["1/4", "1/4"]],
                  target_upper=[["3/4", "3/4"], ["3/4", "3/4"]])
        req["epochs"].append(e)
        r = joint(req)
        for a, b in product((F(1, 4), F(1, 2), F(3, 4)), repeat=2):
            self.verify(r, {("0", "0"): 2*a, ("0", "1"): 6*(1-a),
                            ("1", "0"): b, ("1", "1"): 3*(1-b)})
        for bad in ([0, 0], [1, 0], [2, 3]):
            tr["target_upper"][0] = bad
            with self.assertRaises(CertificationRefusal):
                joint(req)

    def test_future_observation_reverses_pruning(self):
        states = [label(0, 0), label(1, 1)]
        req = spec(states, [99, 1])
        req["epochs"] = [epoch("miss", states, None, None), epoch("later", states, None, [1, 9900])]
        r = joint(req, beam_width=1)
        self.assertEqual(r["trace"][0]["beam_loss_under_q"], "1/100")
        self.assertEqual(r["joint_tv_upper"], "100/101")
        self.assertEqual(r["smoothing"][0]["target_intervals"][1], ["100/101", "100/101"])

    def test_identical_marginals_disjoint_paths(self):
        states = [label(0, 0), label(1, 1)]
        req = spec(states, [1, 1])
        e = epoch("x", states, [[1, 0], [0, 1]], None)
        e["transition"]["approximate_kernel"] = [[0, 1], [1, 0]]
        req["epochs"].append(e)
        r = joint(req)
        self.assertEqual(r["joint_tv_upper"], "1")
        self.verify(r, {("0", "0"): F(1, 2), ("1", "1"): F(1, 2)}, point=True)

    def test_initial_only(self):
        r = joint(spec([label(0, 0), label(1, 1)], [1, 1]), beam_width=1)
        self.assertEqual(r["paths"][0]["labels"], ["0"])
        self.assertEqual(r["joint_tv_upper"], "1/2")

    def test_refusals(self):
        for width in (True, 0, 1025):
            with self.assertRaises(CertificationRefusal):
                joint(history_fixture(), beam_width=width)
        for path, value in [
            (["epochs", 0, "transition", "target_kernel", 0], [0, 1, 1]),
            (["epochs", 0, "events", 0, "members"], ["one", "one"]),
            (["epochs", 0, "prune"], [False]*3),
            (["epochs", 0, "observation", "target_lower"], [0, 0, 0]),
            (["epochs", 0, "observation", "approximate"], [0, 0, 0]),
            (["epochs", 0, "observation", "target_upper"], [1, 1, 1]),
            (["epochs", 1, "name"], "birth-update-prune"),
            (["initial", "target_lower", 0], 0.1),
            (["initial", "target_lower", 0], "1e9"),
            (["initial", "target_lower", 0], False),
            (["initial", "target_lower", 0], 1 << 512),
            (["target", "claim"], "TRUSTED"),
        ]:
            req = history_fixture()
            obj = req
            for key in path[:-1]:
                obj = obj[key]
            obj[path[-1]] = value
            with self.subTest(path=path, value=value), self.assertRaises(CertificationRefusal):
                joint(req)

    def test_refuse_arithmetic_and_work_overflow(self):
        states = [label(0, 0)]
        req = spec(states, [1])
        req["epochs"] = [epoch(str(t), states, None, [1 << 500]) for t in range(10)]
        with self.assertRaises(CertificationRefusal):
            joint(req)
        req["epochs"] = [epoch(str(t), states, None, None) for t in range(64)]
        with self.assertRaises(CertificationRefusal):
            joint(req, beam_width=1024)
        self.assertEqual(joint(req)["joint_tv_upper"], "0")


if __name__ == "__main__":
    unittest.main()
