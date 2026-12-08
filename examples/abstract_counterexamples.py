"""Fixed textbook-style counterexamples accompanying mathematics/FOUNDATIONS.md.

Run: python examples/abstract_counterexamples.py
These exact arithmetic checks concern only the stated toy experiments.
They are not a general proof, inference implementation, or empirical evaluation.
"""

from collections import Counter
from fractions import Fraction as F
import unittest


class AbstractCounterexamples(unittest.TestCase):
    def test_m02_finite_horizon_agreement(self):
        word = (0, 0, 1, 1)
        pairs = Counter((word[i], word[(i + 1) % 4]) for i in range(4))
        triples = Counter(
            (word[i], word[(i + 1) % 4], word[(i + 2) % 4])
            for i in range(4)
        )
        self.assertEqual(Counter(word), {0: 2, 1: 2})
        self.assertEqual(pairs, {(0, 0): 1, (0, 1): 1, (1, 0): 1, (1, 1): 1})
        self.assertEqual(F(triples[(0, 0, 0)], 4), 0)
        self.assertEqual(F(1, 2) ** 3, F(1, 8))

    def test_m04_present_statistic_is_not_future_law(self):
        reduced = {"A": 0, "B": 0, "C": 1}
        successor = {"A": "A", "B": "C", "C": "C"}
        self.assertEqual(reduced["A"], reduced["B"])
        self.assertNotEqual(reduced[successor["A"]], reduced[successor["B"]])

    def test_m05_equal_means_do_not_imply_equal_laws(self):
        p = (F(0), F(1), F(0))
        q = (F(1, 2), F(0), F(1, 2))
        self.assertEqual(sum(p), 1)
        self.assertEqual(sum(q), 1)
        self.assertEqual(sum(i * v for i, v in enumerate(p)), 1)
        self.assertEqual(sum(i * v for i, v in enumerate(q)), 1)
        self.assertEqual(sum(abs(a - b) for a, b in zip(p, q)) / 2, 1)

    def test_m08_overlapping_events(self):
        a, b = {2, 4, 6}, {4, 5, 6}
        self.assertEqual(F(len(a), 6), F(1, 2))
        self.assertEqual(F(len(b), 6), F(1, 2))
        self.assertEqual(F(len(a & b), 6), F(1, 3))
        self.assertEqual(F(len(a | b), 6), F(2, 3))
        self.assertEqual(F(len({1, 2, 3, 4, 5, 6} - (a | b)), 6), F(1, 3))

    def test_m14_parity_erases_distinguishability(self):
        p = (F(1, 2), F(1, 2), F(0), F(0), F(0), F(0))
        q = (F(0), F(0), F(1, 2), F(1, 2), F(0), F(0))
        self.assertEqual(sum(p), 1)
        self.assertEqual(sum(q), 1)
        self.assertEqual(sum(abs(a - b) for a, b in zip(p, q)) / 2, 1)
        self.assertEqual((sum(p[::2]), sum(p[1::2])), (F(1, 2), F(1, 2)))
        self.assertEqual((sum(q[::2]), sum(q[1::2])), (F(1, 2), F(1, 2)))

    def test_m16_equal_aggregate_distinct_components(self):
        a = [(F(1, 2), F(1, 2))]
        b = [(F(1), F(0)), (F(0), F(1))]
        for points in (a, b):
            self.assertTrue(all(u + v == 1 for u, v in points))
            self.assertEqual(sum(u for u, v in points) / len(points), F(1, 2))
            self.assertEqual(sum(v for u, v in points) / len(points), F(1, 2))
        self.assertEqual(sum((u - F(1, 2)) ** 2 for u, v in a), 0)
        self.assertEqual(sum((u - F(1, 2)) ** 2 for u, v in b) / 2, F(1, 4))
        self.assertEqual(sum((u - F(1, 2)) * (v - F(1, 2)) for u, v in a), 0)
        self.assertEqual(sum((u - F(1, 2)) * (v - F(1, 2)) for u, v in b) / 2, -F(1, 4))
        self.assertTrue(all(u == v for u, v in a))
        self.assertTrue(all(u != v for u, v in b))


    def test_m09_observational_agreement(self):
        world_a = {False: False, True: False}
        world_b = {False: False, True: True}
        self.assertEqual(world_a[False], world_b[False])
        self.assertNotEqual(world_a[True], world_b[True])

    def test_m09_worst_case_error(self):
        for d in range(1, 17):
            for r in range(d + 1):
                with self.subTest(d=d, r=r):
                    p = F(r, d)
                    self.assertEqual(p + (1 - p), 1)
                    self.assertGreaterEqual(max(p, 1 - p), F(1, 2))

    def test_m05_conditioning_amplification(self):
        for d in range(2, 17):
            for e in range(1, d):
                with self.subTest(d=d, e=e):
                    eps = F(e, d)
                    p = (1 - eps, eps, F(0))
                    q = (1 - eps, F(0), eps)
                    self.assertEqual(sum(p), 1)
                    self.assertEqual(sum(q), 1)
                    self.assertEqual(sum(abs(a - b) for a, b in zip(p, q)) / 2, eps)
                    p_event, q_event = sum(p[1:]), sum(q[1:])
                    self.assertEqual((p_event, q_event), (eps, eps))
                    p_cond = tuple(a / p_event for a in p[1:])
                    q_cond = tuple(b / q_event for b in q[1:])
                    self.assertEqual((p_cond, q_cond), ((1, 0), (0, 1)))
                    self.assertEqual(sum(abs(a - b) for a, b in zip(p_cond, q_cond)) / 2, 1)

    def test_m11_bernoulli_separation(self):
        for m in range(2, 33):
            for t in range(1, m // 2 + 1):
                with self.subTest(m=m, t=t):
                    delta = F(t, 2 * m)
                    p = (F(1, 2) + delta, F(1, 2) - delta)
                    q = (F(1, 2) - delta, F(1, 2) + delta)
                    self.assertEqual(sum(p), 1)
                    self.assertEqual(sum(q), 1)
                    self.assertLess(q[0], F(1, 2))
                    self.assertGreater(p[0], F(1, 2))
                    self.assertNotEqual(p, q)
                    self.assertEqual(sum(abs(a - b) for a, b in zip(p, q)) / 2, 2 * delta)


    def test_m05_horizon_gap(self):
        from itertools import product
        for d in range(2, 7):
            for e in range(1, d):
                eps = F(e, d)
                for h in range(7):
                    words = list(product((0, 1), repeat=h))
                    zero = (0,) * h
                    p = [F(word == zero) for word in words]
                    q = [eps ** sum(word) * (1 - eps) ** (h - sum(word))
                         for word in words]
                    self.assertEqual(sum(q), 1)
                    self.assertEqual(sum(abs(a - b) for a, b in zip(p, q)) / 2,
                                     1 - (1 - eps) ** h)

    def test_m07_balanced_likelihood(self):
        previous = F(0)
        for k in range(21):
            a = F(3, 5) ** k * F(2, 5) ** k
            b = F(4, 5) ** k * F(1, 5) ** k
            self.assertGreater(b, 0)
            self.assertEqual(a / b, F(3, 2) ** k)
            posterior = a / (a + b)
            self.assertGreater(posterior, previous)
            previous = posterior
        self.assertEqual(abs(F(3, 5) - F(1, 2)), F(1, 10))

    def test_m13_parity_identified_grid(self):
        # Enumerate all even-face count compositions for each denominator.
        for m in range(1, 17):
            compatible = set()
            for two in range(m + 1):
                for four in range(m - two + 1):
                    six = m - two - four
                    p = tuple(F(x, 2 * m) for x in (m, two, 0, four, 0, six))
                    self.assertEqual(sum(p), 1)
                    self.assertEqual(sum(p[1::2]), F(1, 2))
                    compatible.add(p[1])
            self.assertEqual(compatible, {F(u, 2 * m) for u in range(m + 1)})

    def test_m13_endpoint_identified_set(self):
        for m in range(2, 17):
            laws = [(m, 0, 0, m, 0, 0), (m, m, 0, 0, 0, 0)]
            p = [tuple(F(x, 2 * m) for x in law) for law in laws]
            self.assertTrue(all(sum(v) == 1 and sum(v[1::2]) == F(1, 2) for v in p))
            self.assertEqual({v[1] for v in p}, {F(0), F(1, 2)})
            self.assertNotIn(F(1, 2 * m), {v[1] for v in p})

    def test_m15_sampling_variance(self):
        from itertools import product
        for p in (F(1, 4), F(1, 2), F(3, 4)):
            for n in range(1, 9):
                weighted = [(F(sum(word), n),
                             p ** sum(word) * (1 - p) ** (n - sum(word)))
                            for word in product((0, 1), repeat=n)]
                self.assertEqual(sum(w for _, w in weighted), 1)
                self.assertEqual(sum(x * w for x, w in weighted), p)
                self.assertEqual(sum((x - p) ** 2 * w for x, w in weighted),
                                 p * (1 - p) / n)
        self.assertEqual(F(1, 2) - F(0), F(1, 2))


    def test_m01_prior_odds(self):
        for p in range(1, 8):
            for q in range(1, 8):
                for l in range(1, 5):
                    prior = (F(p, p + q), F(q, p + q))
                    likelihood = F(l, 5)
                    updated = tuple(x * likelihood for x in prior)
                    post = tuple(x / sum(updated) for x in updated)
                    self.assertEqual(post, prior)
                    self.assertEqual(post[0] / post[1], F(p, q))

    def test_m01_squared_risk_lower_bound(self):
        from itertools import product
        for a, b in product(range(5), repeat=2):
            for x, y in product(range(7), repeat=2):
                for p in (F(1, 4), F(1, 2), F(3, 4)):
                    ra = p * (x - a) ** 2 + (1 - p) * (y - a) ** 2
                    rb = p * (x - b) ** 2 + (1 - p) * (y - b) ** 2
                    self.assertGreaterEqual(max(ra, rb), F((a - b) ** 2, 4))

    def test_m06_total_variance(self):
        groups = [
            ((F(1, 3), F(2, 3)), (F(1, 4), F(3, 4))),
            ((F(0), F(2), F(5)), (F(1, 6), F(2, 6), F(3, 6))),
            ((F(7),), (F(1),)),
        ]
        weights = (F(1, 5), F(3, 5), F(1, 5))
        means = [sum(x * p for x, p in zip(xs, ps)) for xs, ps in groups]
        grand = sum(w * m for w, m in zip(weights, means))
        total = sum(w * sum(p * (x - grand) ** 2 for x, p in zip(xs, ps))
                    for w, (xs, ps) in zip(weights, groups))
        within = sum(w * sum(p * (x - m) ** 2 for x, p in zip(xs, ps))
                     for w, m, (xs, ps) in zip(weights, means, groups))
        between = sum(w * (m - grand) ** 2 for w, m in zip(weights, means))
        self.assertEqual(total, within + between)
        raw = sum(w * sum(p * x ** 2 for x, p in zip(xs, ps))
                  for w, (xs, ps) in zip(weights, groups))
        mean_sq = sum(w * m ** 2 for w, m in zip(weights, means))
        self.assertEqual(raw - grand ** 2, (raw - mean_sq) + (mean_sq - grand ** 2))
        self.assertGreaterEqual(raw, mean_sq)
        self.assertGreaterEqual(mean_sq, grand ** 2)

    def test_m08_intersection_bounds(self):
        from itertools import product
        for both, a, b, neither in product(range(4), repeat=4):
            total = both + a + b + neither
            if not total:
                continue
            p, q, intersection = F(both + a, total), F(both + b, total), F(both, total)
            self.assertLessEqual(max(F(0), p + q - 1), intersection)
            self.assertLessEqual(intersection, min(p, q))

    def test_m10_midpoint_sharpness(self):
        from itertools import product
        for a, b in product((F(0), F(1, 3), F(1), F(7, 3)), repeat=2):
            midpoint = (a + b) / 2
            self.assertEqual((midpoint - a) ** 2, (a - b) ** 2 / 4)
            self.assertEqual((midpoint - b) ** 2, (a - b) ** 2 / 4)

    def test_m14_finite_tv_contraction(self):
        from random import Random
        rng = Random(714)
        for _ in range(150):
            n, m = rng.randint(1, 6), rng.randint(1, 5)
            p_raw = [rng.randint(1, 8) for _ in range(n)]
            q_raw = [rng.randint(1, 8) for _ in range(n)]
            p = [F(x, sum(p_raw)) for x in p_raw]
            q = [F(x, sum(q_raw)) for x in q_raw]
            k = []
            for _ in range(n):
                raw = [rng.randint(1, 8) for _ in range(m)]
                k.append([F(x, sum(raw)) for x in raw])
            pk = [sum(p[i] * k[i][j] for i in range(n)) for j in range(m)]
            qk = [sum(q[i] * k[i][j] for i in range(n)) for j in range(m)]
            self.assertEqual(sum(pk), 1)
            self.assertEqual(sum(qk), 1)
            self.assertLessEqual(sum(abs(a - b) for a, b in zip(pk, qk)),
                                 sum(abs(a - b) for a, b in zip(p, q)))
        # Include a channel with zero weights and noninjective deterministic rows.
        p, q = (F(1), F(0)), (F(0), F(1))
        k = ((F(0), F(1)), (F(0), F(1)))
        self.assertEqual(tuple(sum(p[i] * k[i][j] for i in range(2)) for j in range(2)),
                         tuple(sum(q[i] * k[i][j] for i in range(2)) for j in range(2)))


    def test_m02_prefix_marginalization(self):
        from itertools import product
        def marginal(rows, n):
            out = {}
            for word, mass in rows:
                key = word[:n]
                out[key] = out.get(key, F(0)) + mass
            return out
        for horizon in range(1, 6):
            words = list(product((0, 1), repeat=horizon))
            total = sum(range(1, len(words) + 1))
            p = [(w, F(i + 1, total)) for i, w in enumerate(words)]
            # A different enumeration with each mass split into two pieces.
            q = [(w, mass / 2) for w, mass in reversed(p) for _ in range(2)]
            self.assertEqual(marginal(p, horizon), marginal(q, horizon))
            for long in range(horizon + 1):
                lp, lq = marginal(p, long), marginal(q, long)
                self.assertEqual(lp, lq)
                for short in range(long + 1):
                    self.assertEqual(marginal(lp.items(), short), marginal(p, short))
                    self.assertEqual(marginal(lp.items(), short), marginal(lq.items(), short))
                    self.assertEqual(sum(marginal(p, short).values()), 1)

    def test_m02_conditional_law_agreement(self):
        counts = ((2, 3, 0), (0, 1, 4), (0, 0, 0))
        total = sum(sum(row) for row in counts)
        p = [[F(c, total) for c in row] for row in counts]
        q = [[F(3 * c, 3 * total) for c in row] for row in counts]
        self.assertEqual(p, q)
        positive, null = [], []
        for h, (pr, qr) in enumerate(zip(p, q)):
            pm, qm = sum(pr), sum(qr)
            self.assertEqual(pm, qm)
            if pm == 0:
                null.append(h)
                continue
            positive.append(h)
            self.assertGreater(qm, 0)
            pc, qc = [v / pm for v in pr], [v / qm for v in qr]
            self.assertEqual(pc, qc)
            self.assertEqual(sum(pc), 1)
        self.assertEqual(positive, [0, 1])
        self.assertEqual(null, [2])

    def test_m05_dirac_metric_separation(self):
        from itertools import product
        p, q = (F(0), F(1)), (F(1), F(0))
        couplings = [(a, b, c, d) for a, b, c, d in product(range(2), repeat=4)
                     if (a + b, c + d) == p and (a + c, b + d) == q]
        self.assertEqual(couplings, [(0, 0, 1, 0)])
        for n in range(1, 33):
            sites = (F(0), F(1, n))
            self.assertNotEqual(*sites)
            self.assertEqual(sum(abs(a - b) for a, b in zip(p, q)) / 2, 1)
            self.assertEqual((p[0], q[0], p[1], q[1]), (0, 1, 1, 0))
            a, b, c, d = couplings[0]
            self.assertEqual((b + c) * abs(sites[1] - sites[0]), F(1, n))
        for k in range(1, 33):
            self.assertLess(F(1, k + 1), F(1, k))


    def test_m07_misspecified_growth_counts(self):
        for k in range(11):
            for h in range(3 * k + 1):
                for t in range(2 * k, 2 * k + 5):
                    ratio = F(3, 4) ** h * 2 ** t
                    self.assertGreaterEqual(ratio, F(27, 16) ** k)
        for n in range(1, 17):
            h = t = n
            self.assertEqual(F(3, 4) ** h * 2 ** t, F(3, 2) ** n)

    def test_m11_binary_common_limit_bound(self):
        from itertools import product
        for n in range(1, 4):
            words = list(product((0, 1), repeat=n))
            for delta in (F(1, 8), F(1, 32), F(1, 128)):
                laws = []
                for p in (F(1, 2) - delta, F(1, 2) + delta):
                    laws.append([p ** sum(w) * (1 - p) ** (n - sum(w))
                                 for w in words])
                neutral = [F(1, 2) ** n] * len(words)
                eps = max(sum(abs(x - y) for x, y in zip(law, neutral)) / 2
                          for law in laws)
                for rule in product((0, 1), repeat=len(words)):
                    errors = [sum(m for a, m in zip(rule, law) if a != i)
                              for i, law in enumerate(laws)]
                    self.assertGreaterEqual(max(errors), F(1, 2) - eps)
                self.assertEqual(sum(laws[0]) / 2, F(1, 2))

    def test_m12_common_limit_score_bound(self):
        from random import Random
        rng = Random(912)
        for k in range(1, 12):
            for _ in range(30):
                raw = [rng.randrange(1, 9) for _ in range(k)]
                scores = [F(x, sum(raw)) for x in raw]
                eps = F(rng.randrange(0, 5), 20)
                perturbed = [min(F(1), s + eps) for s in scores]
                self.assertEqual(sum(scores), 1)
                self.assertGreaterEqual(max(1 - s for s in perturbed),
                                        1 - F(1, k) - eps)
                self.assertEqual(F(1, k) + F(k - 1, k), 1)

    def test_m12_three_label_bound(self):
        from itertools import product
        for n in (1, 2):
            words = list(product((0, 1), repeat=n))
            for delta in (F(1, 8), F(1, 32), F(1, 128)):
                params = [F(1, 2) - delta, F(1, 2), F(1, 2) + delta]
                self.assertLess(params[0], params[1])
                self.assertLess(params[1], params[2])
                laws = [[p ** sum(w) * (1 - p) ** (n - sum(w)) for w in words]
                        for p in params]
                eps = max(sum(abs(x - y) for x, y in zip(law, laws[1])) / 2
                          for law in laws)
                for rule in product(range(3), repeat=len(words)):
                    errors = [sum(m for a, m in zip(rule, law) if a != i)
                              for i, law in enumerate(laws)]
                    self.assertGreaterEqual(max(errors), F(2, 3) - eps)
                self.assertEqual(F(1, 3) + F(2, 3), 1)

    def test_m15_coverage_diameter_counts(self):
        from itertools import product
        for both, a, b, neither in product(range(4), repeat=4):
            d = both + a + b + neither
            if not d:
                continue
            alpha = max(a + neither, b + neither)
            if 2 * alpha >= d:
                continue
            for gap in range(5):
                # Joint-inclusion outcomes have diameter at least gap.
                moment = both * gap + a * 2 + b
                self.assertGreaterEqual(F(both, d), 1 - F(2 * alpha, d))
                self.assertGreaterEqual(F(moment, d),
                                        (1 - F(2 * alpha, d)) * gap)


    def test_b10a_normalization_and_zero_mass(self):
        def probability(rows, event):
            mass = sum(w for _, w in rows)
            if mass <= 0:
                raise ValueError("normalization requires positive mass")
            return F(sum(w for x, w in rows if event(x)), mass)
        for rows in ([], [("a", 0)], [("a", 0), ("b", 0)]):
            with self.assertRaises(ValueError):
                probability(rows, lambda _: True)
        for rows in ([("a", 3)], [("a", 0), ("b", 5), ("b", 1)],
                     [("a", 2), ("b", 3), ("a", 4), ("c", 0)]):
            self.assertEqual(probability(rows, lambda _: True), 1)
            self.assertEqual(probability(rows, lambda _: False), 0)
            by_label = Counter()
            for x, w in rows:
                by_label[x] += w
            for x in ("a", "b", "c", "absent"):
                p = probability(rows, lambda y: x == y)
                self.assertEqual(p, F(by_label[x], sum(by_label.values())))
                self.assertGreaterEqual(p, 0)
                self.assertLessEqual(p, 1)

    def test_b10a_event_algebra(self):
        from itertools import product
        labels = (0, 1, 2)
        subsets = [set(x for x, chosen in zip(labels, mask) if chosen)
                   for mask in product((False, True), repeat=len(labels))]
        for weights in product(range(3), repeat=4):
            total = sum(weights)
            if total == 0:
                continue
            rows = list(zip((0, 1, 0, 2), weights))
            def p(event):
                return F(sum(w for x, w in rows if x in event), total)
            for a in subsets:
                self.assertEqual(p(a) + p(set(labels) - a), 1)
                for b in subsets:
                    if a.isdisjoint(b):
                        self.assertEqual(p(a | b), p(a) + p(b))
                    else:
                        self.assertEqual(p(a | b) + p(a & b), p(a) + p(b))

    def test_b10a_ratio_equivalence_and_operations(self):
        from itertools import product
        def eq(a, b):
            return a[0] * b[1] == b[0] * a[1]
        def le(a, b):
            return a[0] * b[1] <= b[0] * a[1]
        def add(a, b):
            return (a[0] * b[1] + a[1] * b[0], a[1] * b[1])
        def mul(a, b):
            return (a[0] * b[0], a[1] * b[1])
        pairs = list(product(range(5), range(1, 6)))
        for a, b in product(pairs, repeat=2):
            a2 = (a[0] * 2, a[1] * 2)
            b3 = (b[0] * 3, b[1] * 3)
            self.assertTrue(eq(a, a2))
            self.assertTrue(eq(a2, a))
            self.assertEqual(eq(a, b), F(*a) == F(*b))
            self.assertEqual(le(a, b), F(*a) <= F(*b))
            self.assertEqual(le(a, b), le(a2, b3))
            self.assertTrue(eq(add(a, b), add(a2, b3)))
            self.assertTrue(eq(mul(a, b), mul(a2, b3)))
            self.assertEqual(F(*add(a, b)), F(*a) + F(*b))
            self.assertEqual(F(*mul(a, b)), F(*a) * F(*b))
            if a[1] == b[1]:
                self.assertTrue(eq(add(a, b), (a[0] + b[0], a[1])))
        for a, b, c in product(pairs, repeat=3):
            if eq(a, b) and eq(b, c):
                self.assertTrue(eq(a, c))
            if le(a, b) and le(b, c):
                self.assertTrue(le(a, c))

    def test_b10a_rescale_and_split_atoms(self):
        from itertools import product
        def p(rows, labels):
            return F(sum(w for x, w in rows if x in labels), sum(w for _, w in rows))
        for a, b, c in product(range(4), repeat=3):
            if a + b + c == 0:
                continue
            left = [("x", a + b), ("y", c), ("z", 0)]
            right = [("x", a), ("x", b), ("y", c), ("z", 0)]
            for k in (1, 2, 7):
                scaled = [(x, w * k) for x, w in right]
                self.assertEqual(sum(w for _, w in scaled), k * sum(w for _, w in left))
                for labels in (set(), {"x"}, {"y"}, {"z"}, {"x", "y", "z"}):
                    self.assertEqual(p(left, labels), p(right, labels))
                    self.assertEqual(p(right, labels), p(scaled, labels))

    def test_b10a_pushforward_and_composition(self):
        from itertools import product
        def p(rows, event):
            return F(sum(w for x, w in rows if event(x)), sum(w for _, w in rows))
        f = lambda x: x % 3
        g = lambda y: y == 0
        for weights in product(range(3), repeat=4):
            if sum(weights) == 0:
                continue
            rows = list(zip((0, 1, 3, 4), weights))
            pushed = [(f(x), w) for x, w in rows]
            twice = [(g(y), w) for y, w in pushed]
            direct = [(g(f(x)), w) for x, w in rows]
            self.assertEqual(sum(w for _, w in pushed), sum(weights))
            for label in range(4):
                self.assertEqual(p(pushed, lambda y: y == label),
                                 p(rows, lambda x: f(x) == label))
            for label in (False, True):
                self.assertEqual(p(twice, lambda y: y == label),
                                 p(direct, lambda y: y == label))
                scaled = [(f(x), w * 5) for x, w in rows]
                self.assertEqual(p(scaled, lambda y: g(y) == label),
                                 p(twice, lambda y: y == label))


    def test_b10b_product_normalization_and_marginals(self):
        from itertools import product
        for wx in product(range(3), repeat=3):
            if not sum(wx):
                continue
            xs = list(zip((0, 1, 0), wx))
            for wy in product(range(3), repeat=2):
                if not sum(wy):
                    continue
                ys = list(zip((0, 1), wy))
                rows = [((x, y), a * b) for x, a in xs for y, b in ys]
                m = sum(w for _, w in rows)
                self.assertEqual(m, sum(wx) * sum(wy))
                for a, b in product((0, 1), repeat=2):
                    px = F(sum(w for x, w in xs if x == a), sum(wx))
                    py = F(sum(w for y, w in ys if y == b), sum(wy))
                    pxy = F(sum(w for z, w in rows if z == (a, b)), m)
                    self.assertEqual(pxy, px * py)
                    self.assertEqual(F(sum(w for z, w in rows if z[0] == a), m), px)
                    self.assertEqual(F(sum(w for z, w in rows if z[1] == b), m), py)

    def test_b10b_conditional_multiplication_and_null_rejection(self):
        from itertools import product
        for weights in product(range(3), repeat=4):
            m = sum(weights)
            if not m:
                continue
            rows = list(zip((0, 1, 0, 2), weights))
            for b in (set(), {0}, {1, 2}, {0, 1, 2}, {9}):
                bm = sum(w for x, w in rows if x in b)
                restricted = [(x, w if x in b else 0) for x, w in rows]
                self.assertEqual(sum(w for _, w in restricted), bm)
                if bm == 0:
                    with self.assertRaises(ZeroDivisionError):
                        F(0, bm)
                    continue
                for a in (set(), {0, 1}, {2}, {0, 1, 2}):
                    joint = F(sum(w for x, w in rows if x in a and x in b), m)
                    conditional = F(sum(w for x, w in restricted if x in a), bm)
                    self.assertEqual(F(bm, m) * conditional, joint)
                    scaled = [(x, 7 * w) for x, w in restricted]
                    self.assertEqual(F(sum(w for x, w in scaled if x in a), 7 * bm), conditional)
                self.assertEqual(F(sum(w for x, w in restricted if x in b), bm), 1)

    def test_b10b_weighted_expectation_operations(self):
        from itertools import product
        for weights in product(range(3), repeat=3):
            m = sum(weights)
            if not m:
                continue
            xs = list(zip((0, 2, 3), weights))
            def e(rows, f):
                return F(sum(w * f(x) for x, w in rows), sum(w for _, w in rows))
            f, g = lambda x: x + 1, lambda x: x * x
            self.assertEqual(e(xs, lambda x: f(x) + g(x)), e(xs, f) + e(xs, g))
            self.assertEqual(e(xs, lambda x: 5), 5)
            self.assertEqual(e(xs, lambda x: int(x == 2)), F(weights[1], m))
            self.assertEqual(e([(x, 7*w) for x,w in xs], f), e(xs, f))
            self.assertEqual(e([(f(x), w) for x,w in xs], g), e(xs, lambda x: g(f(x))))
            ys = [(1, 2), (4, 3)]
            joint = [((x, y), a*b) for x,a in xs for y,b in ys]
            self.assertEqual(e(joint, lambda z: f(z[0])*g(z[1])), e(xs, f)*e(ys, g))

    def test_b10b_pairwise_moment_identity_and_variance(self):
        from itertools import product
        for coords in product(range(4), repeat=3):
            for weights in product(range(3), repeat=3):
                rows = list(zip(coords, weights))
                m = sum(weights)
                s = sum(w*x for x,w in rows)
                t = sum(w*x*x for x,w in rows)
                pairs = sum(weights[i]*weights[j]*(coords[i]-coords[j])**2
                            for i in range(3) for j in range(i+1,3))
                self.assertEqual(m*t, s*s + pairs)
                self.assertGreaterEqual(m*t, s*s)
                if m:
                    mean = F(s,m)
                    centered = sum(F(w,m)*(F(x)-mean)**2 for x,w in rows)
                    self.assertEqual(centered, F(m*t-s*s,m*m))
                    self.assertEqual(centered, F(pairs,m*m))
                    self.assertGreaterEqual(centered, 0)

    def test_b10b_coordinate_scales(self):
        for rows in ([(0,1),(3,2),(7,4)], [(5,2),(5,7)], [(0,0),(4,2),(9,0)]):
            m = sum(w for _,w in rows)
            s = sum(x*w for x,w in rows)
            t = sum(x*x*w for x,w in rows)
            for c in (1,2,3,7):
                mean = F(s,m*c)
                variance = F(m*t-s*s,m*m*c*c)
                self.assertEqual(mean, sum(F(w,m)*F(x,c) for x,w in rows))
                self.assertEqual(variance, sum(F(w,m)*(F(x,c)-mean)**2 for x,w in rows))
                for k in (1,2,5):
                    scaled = [(k*x,w) for x,w in rows]
                    self.assertEqual(sum(x*w for x,w in scaled), k*s)
                    self.assertEqual(sum(x*x*w for x,w in scaled), k*k*t)
                    self.assertEqual(F(sum(x*w for x,w in scaled),m*k*c), mean)


    def test_b10c_independent_sum_moments_and_variance(self):
        from itertools import product
        def moments(rows):
            m = sum(w for _, w in rows)
            s = sum(x*w for x,w in rows)
            t = sum(x*x*w for x,w in rows)
            return m,s,t,m*t-s*s
        for wa in product(range(3), repeat=3):
            if not sum(wa):
                continue
            xs = list(zip((0,2,2),wa))
            a,s,t,vl = moments(xs)
            for wb in product(range(3), repeat=2):
                if not sum(wb):
                    continue
                ys = list(zip((1,4),wb))
                b,u,v,vk = moments(ys)
                joint = [(x+y,w*z) for x,w in xs for y,z in ys]
                m,f,g,k = moments(joint)
                self.assertEqual((m,f,g),(a*b,s*b+a*u,t*b+2*s*u+a*v))
                self.assertEqual(k,b*b*vl+a*a*vk)
                self.assertEqual(F(k,m*m),F(vl,a*a)+F(vk,b*b))

    def test_b10c_word_pushforward_and_support(self):
        from itertools import product
        from math import prod
        for p,q in product(range(4), repeat=2):
            if not p+q:
                continue
            counts=[(0,1)]
            for n in range(7):
                words=[(word,prod(p if bit else q for bit in word))
                       for word in product((0,1), repeat=n)]
                oracle=Counter()
                actual=Counter()
                for word,w in words:
                    self.assertEqual(len(word),n)
                    oracle[sum(word)]+=w
                for c,w in counts:
                    self.assertTrue(0<=c<=n)
                    actual[c]+=w
                self.assertEqual(actual,oracle)
                self.assertEqual(len(counts),2**n)
                self.assertEqual(sum(w for _,w in counts),(p+q)**n)
                counts=[(c+b,w*z) for c,w in counts for b,z in ((0,q),(1,p))]

    def test_b10c_sampling_moment_recurrences(self):
        from itertools import product
        from math import comb
        for p,q in product(range(5), repeat=2):
            d=p+q
            if not d:
                continue
            old=None
            for n in range(21):
                rows=[(k,comb(n,k)*p**k*q**(n-k)) for k in range(n+1)]
                m=sum(w for _,w in rows)
                s=sum(k*w for k,w in rows)
                t=sum(k*k*w for k,w in rows)
                v=m*t-s*s
                self.assertEqual(m,d**n)
                self.assertEqual(d*s,n*p*m)
                self.assertEqual(d*d*v,n*p*q*m*m)
                if old is not None:
                    a,b,c,e=old
                    self.assertEqual((m,s,t,v),
                        (d*a,d*b+p*a,d*c+2*p*b+p*a,d*d*e+a*a*p*q))
                else:
                    self.assertEqual((m,s,t,v),(1,0,0,0))
                old=(m,s,t,v)

    def test_b10c_empirical_formula_and_boundaries(self):
        from itertools import product
        from math import comb
        for p,q in product(range(5), repeat=2):
            d=p+q
            if not d:
                continue
            theta=F(p,d)
            for n in (1,2,3,7,16):
                rows=[(k,F(comb(n,k)*p**k*q**(n-k),d**n)) for k in range(n+1)]
                mean=sum(w*F(k,n) for k,w in rows)
                var=sum(w*(F(k,n)-mean)**2 for k,w in rows)
                self.assertEqual(sum(w for _,w in rows),1)
                self.assertEqual(mean,theta)
                self.assertEqual(var,theta*(1-theta)/n)
                self.assertEqual(var,F(p*q,n*d*d))
                self.assertEqual(var,F((3*p)*(3*q),n*(3*d)**2))
                if p==q:
                    self.assertEqual(mean,F(1,2))
                    self.assertEqual(var,F(1,4*n))
                if p==0 or q==0:
                    self.assertEqual(var,0)
            with self.assertRaises(ZeroDivisionError):
                F(0,0)

    def test_b10c_dependence_scope(self):
        # Same fair marginals, but a shared bit gives positive covariance.
        independent=[(a+b,F(1,4)) for a in (0,1) for b in (0,1)]
        dependent=[(0,F(1,2)),(2,F(1,2))]
        def var(rows):
            mean=sum(x*w for x,w in rows)
            return sum(w*(x-mean)**2 for x,w in rows)
        self.assertEqual(var(independent),F(1,2))
        self.assertEqual(var(dependent),1)


    @staticmethod
    def _b10d1_group_rows(rows):
        # Mirror recursive right-to-left insertion; no normalized summaries.
        groups = []
        for (g, x), w in reversed(rows):
            for i, (key, atoms) in enumerate(groups):
                if g == key:
                    groups[i] = (key, [(x, w)] + atoms)
                    break
            else:
                groups.append((g, [(x, w)]))
        return groups

    def test_b10d1_recursive_group_partition(self):
        from itertools import product
        self.assertEqual(self._b10d1_group_rows([]), [])
        for keys in product(range(3), repeat=3):
            for weights in product(range(3), repeat=3):
                rows = [((g, x), w) for g, x, w in zip(keys, (0, 3, 0), weights)]
                groups = self._b10d1_group_rows(rows)
                self.assertEqual(len(groups), len(set(keys)))
                self.assertEqual(len({g for g, _ in groups}), len(groups))
                self.assertEqual(sum(len(atoms) for _, atoms in groups), len(rows))
                self.assertTrue(all(atoms for _, atoms in groups))
                by_key = dict(groups)
                for k in range(4):
                    self.assertEqual(by_key.get(k, []),
                                     [(x, w) for (g, x), w in rows if g == k])

    def test_b10d1_weighted_group_accounting(self):
        from itertools import product
        for keys in product(range(2), repeat=4):
            for weights in product(range(3), repeat=4):
                rows = [((g, x), w) for g, x, w in zip(keys, (0, 2, 2, 5), weights)]
                groups = self._b10d1_group_rows(rows)
                by_key = dict(groups)
                for f in (lambda x: 1, lambda x: x, lambda x: x*x, lambda x: x**3+2):
                    grand = sum(w*f(x) for (_, x), w in rows)
                    grouped = sum(w*f(x) for _, atoms in groups for x, w in atoms)
                    self.assertEqual(grouped, grand)
                    for k in range(3):
                        filtered = sum(w*f(x) for x, w in by_key.get(k, []))
                        restricted = sum((w if g == k else 0)*f(x) for (g, x), w in rows)
                        self.assertEqual(filtered, restricted)
                for k in range(3):
                    for event in (set(), {0}, {2}, {0, 2, 5}):
                        self.assertEqual(sum(w for x, w in by_key.get(k, []) if x in event),
                                         sum(w for (g, x), w in rows if g == k and x in event))

    def test_b10d1_positive_group_conditional_semantics(self):
        from itertools import product
        for weights in product(range(3), repeat=4):
            m = sum(weights)
            if not m:
                continue
            rows = list(zip(((0, 0), (1, 2), (0, 4), (2, 5)), weights))
            groups = self._b10d1_group_rows(rows)
            by_key = dict(groups)
            probabilities = []
            for k in range(4):
                atoms = by_key.get(k, [])
                mk = sum(w for _, w in atoms)
                restricted = [(x, w if g == k else 0) for (g, x), w in rows]
                self.assertEqual(mk, sum(w for _, w in restricted))
                probabilities.append(F(mk, m))
                if not mk:
                    with self.assertRaises(ZeroDivisionError):
                        F(0, mk)
                    continue
                for event in (set(), {0}, {2, 4}, {0, 2, 4, 5}):
                    observed = F(sum(w for x, w in atoms if x in event), mk)
                    expected = F(sum(w for x, w in restricted if x in event), mk)
                    self.assertEqual(observed, expected)
                    self.assertEqual(F(mk, m)*observed,
                                     F(sum(w for (g, x), w in rows if g == k and x in event), m))
                for f in (lambda x: 1, lambda x: x, lambda x: x*x, lambda x: 3*x+1):
                    self.assertEqual(F(sum(w*f(x) for x, w in atoms), mk),
                                     F(sum(w*f(x) for x, w in restricted), mk))
            self.assertEqual(sum(probabilities), 1)

    def test_b10d1_null_groups_and_zero_moments(self):
        rows = [((0, 3), 0), ((1, 7), 2), ((0, 9), 0),
                ((1, 1), 3), ((2, 4), 0)]
        groups = dict(self._b10d1_group_rows(rows))
        for atoms in (groups[0], groups[2], groups.get(99, []), []):
            self.assertTrue(all(w == 0 for _, w in atoms))
            m = sum(w for _, w in atoms)
            s = sum(x*w for x, w in atoms)
            t = sum(x*x*w for x, w in atoms)
            self.assertEqual((m, s, t, m*t-s*s), (0, 0, 0, 0))
            with self.assertRaises(ZeroDivisionError):
                F(0, m)
        positive = groups[1]
        self.assertEqual(sum(w for _, w in positive), 5)
        self.assertEqual(F(sum(x*w for x, w in positive), 5), F(17, 5))


    @staticmethod
    def _b10d2_scaled_groups(groups):
        # Recursive product of other positive mass factors, without division.
        if not groups:
            return 1, []
        group, *tail = groups
        mass = sum(w for _, w in group[1])
        factor = mass or 1
        tail_d, tail_scaled = AbstractCounterexamples._b10d2_scaled_groups(tail)
        return factor*tail_d, [(group, tail_d)] + [
            (g, factor*k) for g, k in tail_scaled
        ]

    def test_b10d2_common_scale_and_erasure(self):
        from itertools import product
        from math import prod
        for n in range(5):
            for masses in product(range(4), repeat=n):
                groups = [(i, [(i+2,m)]) for i,m in enumerate(masses)]
                d, pairs = self._b10d2_scaled_groups(groups)
                factors = [m or 1 for m in masses]
                self.assertEqual(d, prod(factors))
                self.assertGreater(d, 0)
                self.assertEqual([g for g,_ in pairs], groups)
                for i, (g,k) in enumerate(pairs):
                    self.assertGreater(k, 0)
                    self.assertEqual(k, prod(factors[:i]+factors[i+1:]))
                    self.assertEqual(k*factors[i], d)
                    if masses[i]:
                        self.assertEqual(k*masses[i], d)

    def test_b10d2_mean_atoms_and_semantic_tower(self):
        from itertools import product
        for keys in product(range(2),repeat=4):
            for weights in product(range(3),repeat=4):
                if not sum(weights):
                    continue
                rows = [((g,x),w) for g,x,w in zip(keys,(0,3,3,8),weights)]
                groups = self._b10d1_group_rows(rows)
                d,pairs = self._b10d2_scaled_groups(groups)
                m = sum(weights)
                s = sum(x*w for (_,x),w in rows)
                mean_atoms = []
                terms = []
                for (g,atoms),k in pairs:
                    mg = sum(w for _,w in atoms)
                    sg = sum(x*w for x,w in atoms)
                    u = k*sg
                    mean_atoms.append((u,mg))
                    independent = [(x,w) for (key,x),w in rows if key==g]
                    if mg:
                        mu = F(sum(x*w for x,w in independent), mg)
                        self.assertEqual(F(u,d), mu)
                        terms.append(F(mg,m)*mu)
                    else:
                        self.assertEqual(u,0)
                        terms.append(F(0))
                    self.assertEqual(mg*u,d*sg)
                self.assertEqual(sum(w for _,w in mean_atoms),m)
                self.assertEqual(sum(u*w for u,w in mean_atoms),d*s)
                self.assertEqual(sum(terms),F(s,m))
                self.assertEqual(sum(F(w,m)*F(u,d) for u,w in mean_atoms),F(s,m))

    def test_b10d2_exact_total_variance_and_normalized_folds(self):
        from itertools import product
        for weights in product(range(4),repeat=5):
            if not sum(weights):
                continue
            rows = list(zip(((0,0),(1,3),(0,6),(1,3),(2,8)),weights))
            groups = self._b10d1_group_rows(rows)
            d,pairs = self._b10d2_scaled_groups(groups)
            m = sum(weights)
            s = sum(x*w for (_,x),w in rows)
            t = sum(x*x*w for (_,x),w in rows)
            v = m*t-s*s
            mean_atoms = []
            W = 0
            within = F(0)
            for (g,atoms),k in pairs:
                mg = sum(w for _,w in atoms)
                sg = sum(x*w for x,w in atoms)
                tg = sum(x*x*w for x,w in atoms)
                vg = mg*tg-sg*sg
                u = k*sg
                mean_atoms.append((u,mg))
                addend = mg*k*k*vg
                W += addend
                self.assertEqual(d*d*tg,mg*u*u+addend)
                if mg:
                    # Independent centered-square oracle uses the joint rows.
                    direct = [(x,w) for (key,x),w in rows if key==g]
                    mu = F(sum(w*x for x,w in direct),mg)
                    variance = sum(F(w,mg)*(x-mu)**2 for x,w in direct)
                    within += F(mg,m)*variance
                    self.assertEqual(F(mg,m)*variance,F(addend,m*d*d))
                else:
                    self.assertEqual((sg,tg,vg,addend),(0,0,0,0))
            b = sum(u*w for u,w in mean_atoms)
            a = sum(u*u*w for u,w in mean_atoms)
            C = d*d*t
            E = m*a-b*b
            self.assertEqual(b,d*s)
            self.assertEqual(C,a+W)
            self.assertGreaterEqual(C,a)
            self.assertGreaterEqual(m*a,b*b)
            self.assertEqual(d*d*v,E+m*W)
            self.assertEqual(m*C-b*b,m*(C-a)+(m*a-b*b))
            overall_mu = F(s,m)
            between = sum(F(w,m)*(F(u,d)-overall_mu)**2 for u,w in mean_atoms)
            total = sum(F(w,m)*(x-overall_mu)**2 for (_,x),w in rows)
            self.assertEqual(within,F(W,m*d*d))
            self.assertEqual(between,F(E,m*m*d*d))
            self.assertEqual(total,within+between)

    def test_b10d2_common_coordinate_and_weight_scaling(self):
        def oracle(rows,c):
            m = sum(w for _,w in rows)
            mu = sum(F(w,m)*F(x,c) for (_,x),w in rows)
            total = sum(F(w,m)*(F(x,c)-mu)**2 for (_,x),w in rows)
            within = F(0)
            between = F(0)
            for g in {g for (g,_),_ in rows}:
                atoms = [(x,w) for (key,x),w in rows if key==g]
                mg = sum(w for _,w in atoms)
                if not mg:
                    continue
                mean = sum(F(w,mg)*F(x,c) for x,w in atoms)
                var = sum(F(w,mg)*(F(x,c)-mean)**2 for x,w in atoms)
                within += F(mg,m)*var
                between += F(mg,m)*(mean-mu)**2
            return mu,total,within,between
        rows = [((0,0),2),((0,4),3),((1,5),7),((2,9),0)]
        a = oracle(rows,1)
        for c in (1,2,7):
            mu,var,within,between = oracle(rows,c)
            self.assertEqual((mu,var,within,between),
                (a[0]/c,a[1]/(c*c),a[2]/(c*c),a[3]/(c*c)))
            self.assertEqual(var,within+between)
            for k in (1,3,11):
                self.assertEqual(oracle([(key,k*w) for key,w in rows],c),
                                 (mu,var,within,between))

    def test_b10d2_outer_history_intersection(self):
        from itertools import product
        for weights in product(range(3),repeat=4):
            rows = list(zip(((0,0,1),(0,1,7),(1,0,5),(1,1,9)),weights))
            for history in ({0},{1},{0,1},set()):
                mh = sum(w for (h,_,_),w in rows if h in history)
                if not mh:
                    with self.assertRaises(ZeroDivisionError):
                        F(0,mh)
                    continue
                projected = [((g,x),w if h in history else 0) for (h,g,x),w in rows]
                groups = dict(self._b10d1_group_rows(projected))
                for g in (0,1,2):
                    group = groups.get(g,[])
                    intersection = [(x,w) for (h,k,x),w in rows if h in history and g==k]
                    mg = sum(w for _,w in intersection)
                    self.assertEqual(sum(w for _,w in group),mg)
                    self.assertEqual(F(sum(w for _,w in group),mh),F(mg,mh))
                    for f in (lambda x: 1,lambda x: x,lambda x: x*x,lambda x: x**3+1):
                        self.assertEqual(sum(w*f(x) for x,w in group),
                                         sum(w*f(x) for x,w in intersection))
                    if not mg:
                        with self.assertRaises(ZeroDivisionError):
                            F(0,mg)
                        continue
                    for event in (set(),{1,5},{7,9},{1,5,7,9}):
                        self.assertEqual(F(sum(w for x,w in group if x in event),mg),
                                         F(sum(w for x,w in intersection if x in event),mg))
                d,pairs = self._b10d2_scaled_groups(list(groups.items()))
                s = sum(x*w for (_,x),w in projected)
                mu = F(s,mh)
                total = sum(F(w,mh)*(x-mu)**2 for (_,x),w in projected)
                within = F(0)
                between = F(0)
                for (_,atoms),k in pairs:
                    mg = sum(w for _,w in atoms)
                    if mg:
                        conditional_mu = F(sum(x*w for x,w in atoms),mg)
                        within += sum(F(w,mh)*(x-conditional_mu)**2 for x,w in atoms)
                        between += F(mg,mh)*(conditional_mu-mu)**2
                        self.assertEqual(F(k*sum(x*w for x,w in atoms),d),conditional_mu)
                self.assertEqual(total,within+between)

    def test_b10d2_boundary_mixture_and_nonadditive_scope(self):
        def oracle(rows):
            m = sum(w for _,w in rows)
            mu = F(sum(x*w for (_,x),w in rows),m)
            within = F(0)
            between = F(0)
            for g in {g for (g,_),_ in rows}:
                atoms = [(x,w) for (k,x),w in rows if k==g]
                mg = sum(w for _,w in atoms)
                if mg:
                    mean = F(sum(x*w for x,w in atoms),mg)
                    within += sum(F(w,m)*(x-mean)**2 for x,w in atoms)
                    between += F(mg,m)*(mean-mu)**2
            total = sum(F(w,m)*(x-mu)**2 for (_,x),w in rows)
            return within,between,total
        self.assertEqual(oracle([((0,0),1),((1,10),1)]),(0,25,25))
        self.assertEqual(oracle([((0,0),1),((0,10),1),((1,8),0)]),(25,0,25))
        self.assertEqual(oracle([((0,3),2),((0,3),4),((1,9),6),((0,99),0)]),(0,9,9))
        # Unconditioned correlated variables do not obey independent variance addition.
        self.assertNotEqual(F(1),F(1,4)+F(1,4))


    @staticmethod
    def _b11a_support(rows):
        keys = []
        for x,_ in reversed(rows):
            if x not in keys:
                keys.append(x)
        return keys

    @staticmethod
    def _b11a_counts(left,right):
        keys = AbstractCounterexamples._b11a_support(left+right)
        m = sum(w for _,w in left)
        n = sum(w for _,w in right)
        return keys,[(x,n*sum(w for y,w in left if x==y),
                          m*sum(w for y,w in right if x==y)) for x in keys],m*n

    @staticmethod
    def _b11a_tv(left,right):
        _,rows,d = AbstractCounterexamples._b11a_counts(left,right)
        return F(sum(max(p-q,0) for _,p,q in rows),d)

    def test_b11a_distinct_support_and_accounting(self):
        from itertools import product
        from collections import Counter
        self.assertEqual(self._b11a_support([]),[])
        for labels in product(range(3),repeat=3):
            for weights in product(range(3),repeat=3):
                rows=list(zip(labels,weights))
                keys=self._b11a_support(rows)
                self.assertEqual(len(keys),len(set(keys)))
                self.assertEqual(set(keys),set(labels))
                direct=Counter()
                for x,w in rows:
                    direct[x]+=w
                for f in (lambda x: 1,lambda x: x,lambda x: x*x+1):
                    self.assertEqual(sum(sum(w for y,w in rows if x==y)*f(x) for x in keys),
                                     sum(w*f(x) for x,w in rows))
                    self.assertEqual(sum(direct[x]*f(x) for x in keys),
                                     sum(w*f(x) for x,w in rows))
                self.assertEqual(sum(w for x,w in rows if x==9),0)

    def test_b11a_common_denominator_and_balanced_excess(self):
        from itertools import product
        from collections import Counter
        for wa in product(range(3),repeat=3):
            if not sum(wa):
                continue
            l=list(zip((0,0,1),wa))
            for wb in product(range(3),repeat=2):
                if not sum(wb):
                    continue
                r=list(zip((0,2),wb))
                keys,rows,d=self._b11a_counts(l,r)
                self.assertEqual(sum(p for _,p,_ in rows),d)
                self.assertEqual(sum(q for _,_,q in rows),d)
                plus=sum(max(p-q,0) for _,p,q in rows)
                minus=sum(max(q-p,0) for _,p,q in rows)
                self.assertEqual(plus,minus)
                self.assertEqual(sum(abs(p-q) for _,p,q in rows),2*plus)
                self.assertTrue(0<=plus<=d)
                a,b=Counter(),Counter()
                for x,w in l:
                    a[x]+=F(w,sum(wa))
                for x,w in r:
                    b[x]+=F(w,sum(wb))
                oracle=sum(abs(a[x]-b[x]) for x in set(a)|set(b))/2
                self.assertEqual(F(plus,d),oracle)
                self.assertEqual(self._b11a_tv(l,r),self._b11a_tv(r,l))

    def test_b11a_event_characterization_and_indicator_witness(self):
        from itertools import product
        for wa in product(range(3),repeat=3):
            if not sum(wa):
                continue
            l=list(zip((0,1,1),wa))
            for wb in product(range(3),repeat=2):
                if not sum(wb):
                    continue
                r=list(zip((0,2),wb))
                keys,rows,d=self._b11a_counts(l,r)
                tv=self._b11a_tv(l,r)
                def delta(event):
                    return (F(sum(w for x,w in l if x in event),sum(wa))-
                            F(sum(w for x,w in r if x in event),sum(wb)))
                deltas=[delta({x for x,b in zip(keys,bits) if b})
                        for bits in product((False,True),repeat=len(keys))]
                self.assertEqual(max(deltas),tv)
                self.assertEqual(max(map(abs,deltas)),tv)
                event={x for x,p,q in rows if q<=p}
                self.assertEqual(delta(event),tv)
                self.assertEqual(tv==0,all(v==0 for v in deltas))

    def test_b11a_bounded_expectations(self):
        from itertools import product
        for wa in product(range(3),repeat=3):
            if not sum(wa):
                continue
            l=list(zip((0,0,1),wa))
            for wb in product(range(3),repeat=2):
                if not sum(wb):
                    continue
                r=list(zip((1,2),wb))
                tv=self._b11a_tv(l,r)
                for c in (1,2,3):
                    for vals in product(range(c+1),repeat=3):
                        pl=F(sum(w*vals[x] for x,w in l),sum(wa)*c)
                        pr=F(sum(w*vals[x] for x,w in r),sum(wb)*c)
                        self.assertLessEqual(abs(pl-pr),tv)
                keys,rows,d=self._b11a_counts(l,r)
                f={x:int(q<=p) for x,p,q in rows}
                self.assertEqual(F(sum(w*f[x] for x,w in l),sum(wa))-
                                 F(sum(w*f[x] for x,w in r),sum(wb)),tv)

    def test_b11a_triangle_and_common_pushforward(self):
        from itertools import product
        laws=[list(zip(range(3),w)) for w in product(range(3),repeat=3) if sum(w)]
        for l in laws:
            for r in laws:
                tv=self._b11a_tv(l,r)
                for j in laws:
                    self.assertLessEqual(tv,self._b11a_tv(l,j)+self._b11a_tv(j,r))
                for f in product(range(2),repeat=3):
                    lp=[(f[x],w) for x,w in l]
                    rp=[(f[x],w) for x,w in r]
                    self.assertLessEqual(self._b11a_tv(lp,rp),tv)

    def test_b11a_representation_invariance_and_boundaries(self):
        l=[(0,1),(0,1),(1,2),(3,0)]
        r=[(0,1),(2,2)]
        tv=self._b11a_tv(l,r)
        self.assertEqual(tv,F(2,3))
        self.assertEqual(self._b11a_tv(l,[(4,3)]),1)
        self.assertEqual(self._b11a_tv(l,[(1,6),(0,6),(5,0)]),0)
        self.assertEqual(self._b11a_tv(l,l),0)
        for a,b in ((1,1),(2,7),(9,3)):
            self.assertEqual(self._b11a_tv([(x,a*w) for x,w in l],
                                          [(x,b*w) for x,w in r]),tv)
        self.assertEqual(self._b11a_tv(list(reversed(l)),list(reversed(r))),tv)
        self.assertEqual(self._b11a_tv([(9,0)]+l,[(8,0)]+r),tv)
        self.assertEqual(self._b11a_tv([(0,2),(1,2)],r),tv)


    @staticmethod
    def _b11b1_product(left,right):
        return [((x,y),w*v) for x,w in left for y,v in right]

    @staticmethod
    def _b11b1_words(law,n):
        rows=[((),1)]
        for _ in range(n):
            rows=[((x,)+word,w*v) for word,w in rows for x,v in law]
        return rows

    @staticmethod
    def _b11b1_tv_oracle(left,right):
        from collections import Counter
        a,b=Counter(),Counter()
        m=sum(w for _,w in left)
        n=sum(w for _,w in right)
        for x,w in left:
            a[x]+=F(w,m)
        for x,w in right:
            b[x]+=F(w,n)
        return sum((abs(a[x]-b[x]) for x in set(a)|set(b)),F(0))/2

    def test_b11b1_arbitrary_product_event_sections(self):
        from itertools import product
        for wa in product(range(3),repeat=3):
            if not sum(wa):
                continue
            left=list(zip((0,0,1),wa))
            for wb in product(range(3),repeat=2):
                if not sum(wb):
                    continue
                right=list(zip((0,1),wb))
                rows=self._b11b1_product(left,right)
                m,n=sum(wa),sum(wb)
                self.assertEqual(sum(w for _,w in rows),m*n)
                for bits in product((False,True),repeat=4):
                    event={(x,y) for x,y in product(range(2),repeat=2) if bits[2*x+y]}
                    direct=sum(w for z,w in rows if z in event)
                    left_sum=sum(w*sum(v for y,v in right if (x,y) in event) for x,w in left)
                    right_sum=sum(v*sum(w for x,w in left if (x,y) in event) for y,v in right)
                    self.assertEqual(direct,left_sum)
                    self.assertEqual(direct,right_sum)
                    self.assertTrue(all(0<=sum(v for y,v in right if (x,y) in event)<=n for x in (0,1)))
                    self.assertTrue(all(0<=sum(w for x,w in left if (x,y) in event)<=m for y in (0,1)))
                    self.assertEqual(F(direct,m*n),
                        sum((F(w,m)*F(v,n) for x,w in left for y,v in right if (x,y) in event),F(0)))

    def test_b11b1_common_factors_and_general_product_bound(self):
        laws=[[(0,1)],[(1,3)],[(0,1),(1,1)],[(0,1),(0,1),(1,4),(2,0)],
              [(0,2),(2,1)],[(1,3),(2,5)]]
        for l in laws:
            for k in laws:
                delta=self._b11b1_tv_oracle(l,k)
                for r in laws:
                    self.assertEqual(self._b11b1_tv_oracle(self._b11b1_product(l,r),
                                                          self._b11b1_product(k,r)),delta)
                    self.assertEqual(self._b11b1_tv_oracle(self._b11b1_product(r,l),
                                                          self._b11b1_product(r,k)),delta)
                    for s in laws:
                        actual=self._b11b1_tv_oracle(self._b11b1_product(l,r),
                                                    self._b11b1_product(k,s))
                        self.assertLessEqual(actual,delta+self._b11b1_tv_oracle(r,s))
                        self.assertLessEqual(actual,1)

    def test_b11b1_generic_word_mass_and_length(self):
        from collections import Counter
        from itertools import product
        laws=[[(0,1),(1,2)],[(0,1),(0,2),(1,0)],[(0,2),(1,1),(2,3)]]
        for law in laws:
            m=sum(w for _,w in law)
            for n in range(6):
                rows=self._b11b1_words(law,n)
                self.assertEqual(sum(w for _,w in rows),m**n)
                self.assertTrue(all(len(word)==n for word,_ in rows))
                actual=Counter()
                for word,w in rows:
                    actual[word]+=w
                weights=Counter()
                for x,w in law:
                    weights[x]+=w
                expected=Counter()
                for word in product(weights,repeat=n):
                    w=1
                    for x in word:
                        w*=weights[x]
                    expected[word]=w
                self.assertEqual(actual,expected)
                if n==0:
                    self.assertEqual(rows,[((),1)])

    def test_b11b1_finite_word_bound_and_count_coarsening(self):
        from itertools import product
        laws=[[(0,q),(1,p)] for p,q in product(range(3),repeat=2) if p+q]
        laws.extend([[(0,1),(0,1),(1,3),(2,0)],[(0,2),(1,1),(2,2)]])
        for l in laws:
            for k in laws:
                delta=self._b11b1_tv_oracle(l,k)
                for n in range(5):
                    a=self._b11b1_words(l,n)
                    b=self._b11b1_words(k,n)
                    dw=self._b11b1_tv_oracle(a,b)
                    self.assertLessEqual(dw,n*delta)
                    self.assertLessEqual(dw,1)
                    counts_a=[(sum(word),w) for word,w in a]
                    counts_b=[(sum(word),w) for word,w in b]
                    dc=self._b11b1_tv_oracle(counts_a,counts_b)
                    self.assertLessEqual(dc,dw)
                    self.assertLessEqual(dc,n*delta)

    def test_b11b1_bernoulli_exact_distances_and_grid(self):
        from itertools import product
        params=[(p,q) for p,q in product(range(5),repeat=2) if p+q]
        for p,q in params:
            for r,s in params:
                l,k=[(0,q),(1,p)],[(0,s),(1,r)]
                actual=self._b11b1_tv_oracle(l,k)
                cross=F(abs(p*(r+s)-r*(p+q)),(p+q)*(r+s))
                self.assertEqual(actual,cross)
                self.assertEqual(actual,abs(F(p,p+q)-F(r,r+s)))
        for c in range(1,11):
            for a in range(c+1):
                plus=[(0,c-a),(1,c+a)]
                minus=[(0,c+a),(1,c-a)]
                fair=[(0,c),(1,c)]
                t=F(a,2*c)
                self.assertEqual(self._b11b1_tv_oracle(plus,minus),2*t)
                self.assertEqual(self._b11b1_tv_oracle(plus,fair),t)
                self.assertEqual(self._b11b1_tv_oracle(minus,fair),t)
                if 0<a and 2*a<=c:
                    self.assertTrue(0<t<=F(1,4))

    def test_b11b1_actual_zero_word_horizon(self):
        from itertools import product
        for p,q in product(range(4),repeat=2):
            if not p+q:
                continue
            for n in range(6):
                z=(0,)*n
                rows=self._b11b1_words([(0,q),(1,p)],n)
                total=sum(w for _,w in rows)
                mass=sum(w for word,w in rows if word==z)
                self.assertEqual(total,(p+q)**n)
                self.assertEqual(mass,q**n)
                self.assertLessEqual(mass,total)
                expected=F(total-mass,total)
                self.assertEqual(self._b11b1_tv_oracle([(z,1)],rows),expected)
                for r in (1,3):
                    zero=self._b11b1_words([(0,r),(1,0)],n)
                    self.assertEqual(self._b11b1_tv_oracle([(z,1)],zero),0)
                    self.assertEqual(self._b11b1_tv_oracle(zero,rows),expected)


    @staticmethod
    def _b11b2_compose_counts(law, rows, support):
        from math import prod
        masses={x:sum(w for _,w in rows[x]) for x in support}
        assert all(m>0 for m in masses.values())
        scale=prod(masses.values())
        factors={x:prod(masses[y] for y in support if y!=x) for x in support}
        assert len(set(support))==len(support)
        assert all(factors[x]*masses[x]==scale for x in support)
        return [(y,w*v*factors[x]) for x,w in law for y,v in rows[x]], scale

    @staticmethod
    def _b11b2_fraction_oracle(law, rows):
        from collections import defaultdict
        from fractions import Fraction
        result=defaultdict(Fraction)
        m=sum(w for _,w in law)
        assert m>0
        for x,w in law:
            n=sum(v for _,v in rows[x])
            assert n>0
            for y,v in rows[x]:
                result[y]+=Fraction(w,m)*Fraction(v,n)
        return dict(result)

    def test_b11b2_common_row_mass_and_events(self):
        from itertools import product
        laws=[[(0,1),(1,3)],[(0,2),(0,1),(1,0)],[(1,4)]]
        for weights in product(range(4),repeat=2):
            c=sum(weights)
            if not c:
                continue
            rows={0:[(0,weights[0]),(1,weights[1])],
                  1:[(0,weights[1]),(1,weights[0])]}
            for law in laws:
                actual=[(y,w*v) for x,w in law for y,v in rows[x]]
                m=sum(w for _,w in law)
                self.assertEqual(sum(w for _,w in actual),m*c)
                for bits in product((False,True),repeat=2):
                    event={x for x in range(2) if bits[x]}
                    left=sum(w for y,w in actual if y in event)
                    right=sum(w*sum(v for y,v in rows[x] if y in event)
                              for x,w in law)
                    self.assertEqual(left,right)
                    oracle=self._b11b2_fraction_oracle(law,rows)
                    self.assertEqual(F(left,m*c),sum((p for y,p in oracle.items() if y in event),F(0)))

    def test_b11b2_unequal_row_denominators(self):
        rows={0:[(0,1),(1,2)],1:[(0,2),(1,3),(1,1),(2,0)],
              2:[(2,7)],3:[(0,1),(2,10)]}
        for law in [[(0,1),(1,4),(2,0)],[(1,2),(1,3),(2,5)],[(2,4)]]:
            keys=sorted({x for x,_ in law})
            result,scale=self._b11b2_compose_counts(law,rows,keys)
            total=sum(w for _,w in result)
            self.assertEqual(total,sum(w for _,w in law)*scale)
            oracle=self._b11b2_fraction_oracle(law,rows)
            for y in range(3):
                self.assertEqual(F(sum(w for k,w in result if k==y),total),oracle.get(y,F(0)))

    def test_b11b2_support_independence(self):
        rows={0:[(0,1),(1,2)],1:[(1,2),(2,3)],2:[(0,11)],
              3:[(2,1),(0,12)]}
        law=[(0,3),(0,1),(1,2)]
        base,_=self._b11b2_compose_counts(law,rows,[0,1])
        for keys in [[1,0],[0,1,2],[3,2,1,0]]:
            expanded,_=self._b11b2_compose_counts(law,rows,keys)
            self.assertEqual(self._b11b1_tv_oracle(base,expanded),0)
        padded=law+[(2,0)]
        a,_=self._b11b2_compose_counts(padded,rows,[0,1,2])
        self.assertEqual(self._b11b1_tv_oracle(base,a),0)

    def test_b11b2_common_channel_tv_contraction(self):
        from itertools import product
        rows_bank=[
            {0:[(0,1),(1,2)],1:[(0,3),(1,1)],2:[(2,5)]},
            {0:[(0,1)],1:[(0,5)],2:[(0,3)]},
            {0:[(0,2),(0,1),(2,0)],1:[(1,2),(2,7)],2:[(0,1),(2,3)]}]
        laws=[[(0,1)],[(1,4)],[(2,3)],[(0,1),(1,1)],
              [(0,2),(0,1),(1,0),(2,3)],[(1,3),(2,5)]]
        for rows,l,k in product(rows_bank,laws,laws):
            left,_=self._b11b2_compose_counts(l,rows,sorted({x for x,_ in l}))
            right,_=self._b11b2_compose_counts(k,rows,sorted({x for x,_ in k}))
            self.assertLessEqual(self._b11b1_tv_oracle(left,right),self._b11b1_tv_oracle(l,k))
            for law,raw in ((l,left),(k,right)):
                oracle=self._b11b2_fraction_oracle(law,rows)
                total=sum(w for _,w in raw)
                for y in range(3):
                    self.assertEqual(F(sum(w for x,w in raw if x==y),total),oracle.get(y,F(0)))

    def test_b11b2_deterministic_row_boundary(self):
        from itertools import product
        laws=[[(0,1),(1,2),(2,3)],[(0,2),(0,3),(2,0)],[(2,7)]]
        for mapping in product(range(2),repeat=3):
            rows={x:[(mapping[x],1+x)] for x in range(3)}
            for law in laws:
                actual,_=self._b11b2_compose_counts(law,rows,sorted({x for x,_ in law}))
                expected=[(mapping[x],w) for x,w in law]
                self.assertEqual(self._b11b1_tv_oracle(actual,expected),0)


    @staticmethod
    def _b11b2b_add_rows(xs, ys):
        from itertools import zip_longest
        return [(p+r,q+s) for (p,q),(r,s) in zip_longest(xs,ys,fillvalue=(0,0))]

    @classmethod
    def _b11b2b_output(cls, rows):
        out=[]
        for p,q,weights in rows:
            out=cls._b11b2b_add_rows(out,[(w*p,w*q) for w in weights])
        return out

    @staticmethod
    def _b11b2b_input_contract(rows):
        if not rows:
            raise ValueError("empty input")
        mp=sum(p for p,_,_ in rows)
        mq=sum(q for _,q,_ in rows)
        d=sum(rows[0][2])
        if mp<=0 or mq!=mp or d<=0 or any(sum(ws)!=d for _,_,ws in rows):
            raise ValueError("require common positive input and row masses")
        return mp,d

    def test_b11b2b_indexed_support_and_half_l1(self):
        from itertools import product
        for n in range(1,4):
            vectors=[v for v in product(range(3),repeat=n) if sum(v)]
            for p in vectors:
                for q in vectors:
                    if sum(p)!=sum(q):
                        continue
                    m=sum(p)
                    for start in (0,3):
                        left=list(zip(range(start,start+n),p))
                        right=list(zip(range(start,start+n),q))
                        self.assertEqual(len({x for x,_ in left}),n)
                        self.assertEqual(sum(w for _,w in left),m)
                        self.assertEqual(sum(w for _,w in right),m)
                        for x in range(start+n+2):
                            expected=p[x-start] if start<=x<start+n else 0
                            self.assertEqual(sum(w for y,w in left if y==x),expected)
                        self.assertEqual(self._b11b1_tv_oracle(left,right),
                                         F(sum(abs(a-b) for a,b in zip(p,q)),2*m))

    def test_b11b2b_ragged_arbitrary_event_linearity(self):
        from itertools import product
        lists=[[],[(2,0)],[(1,3),(0,4)],[(0,1),(3,0),(2,2)]]
        for xs,ys in product(lists,repeat=2):
            out=self._b11b2b_add_rows(xs,ys)
            width=max(len(xs),len(ys))
            self.assertEqual(len(out),width)
            for i,z in enumerate(out):
                a=xs[i] if i<len(xs) else (0,0)
                b=ys[i] if i<len(ys) else (0,0)
                self.assertEqual(z,(a[0]+b[0],a[1]+b[1]))
            for bits in product((False,True),repeat=width):
                for side in (0,1):
                    for start in (0,4):
                        event={start+j for j,b in enumerate(bits) if b}
                        score=lambda zs: sum(z[side] for j,z in enumerate(zs)
                                             if start+j in event)
                        self.assertEqual(score(out),score(xs)+score(ys))

    def test_b11b2b_indexed_kernel_occurrences(self):
        rows=[(0,2,[0,3]),(2,0,[1,0,2]),(0,0,[3])]
        m,d=self._b11b2b_input_contract(rows)
        self.assertEqual((m,d),(2,3))
        kernel=lambda n: list(enumerate(rows[n][2] if n<len(rows) else [d]))
        for side in (0,1):
            actual_input=[(n,row[side]) for n,row in enumerate(rows)]
            for n,w in actual_input:
                self.assertLess(n,len(rows))
                self.assertEqual(kernel(n),list(enumerate(rows[n][2])))
                self.assertEqual(sum(v for _,v in kernel(n)),d)
                self.assertGreaterEqual(w,0)
        self.assertEqual(kernel(len(rows)),[(0,d)])
        self.assertEqual(kernel(len(rows)+2),[(0,d)])

    def test_b11b2b_legacy_output_event_and_mass(self):
        from itertools import product
        fixtures=[[(1,0,[0,2]),(0,1,[1,0,1])],
                  [(0,2,[3]),(1,1,[1,0,2]),(2,0,[0,3])],
                  [(1,2,[0,0,4]),(2,1,[4]),(0,0,[2,2])],
                  [(1,2,[1,2]),(2,1,[1,2])]]
        for rows in fixtures:
            m,d=self._b11b2b_input_contract(rows)
            out=self._b11b2b_output(rows)
            self.assertEqual(len(out),max(len(ws) for _,_,ws in rows))
            for side in (0,1):
                input_law=[(n,row[side]) for n,row in enumerate(rows)]
                kernel={n:list(enumerate(row[2])) for n,row in enumerate(rows)}
                mixture=self._b11b2_fraction_oracle(input_law,kernel)
                self.assertEqual(sum(z[side] for z in out),m*d)
                for bits in product((False,True),repeat=len(out)):
                    event={j for j,b in enumerate(bits) if b}
                    actual=sum(z[side] for j,z in enumerate(out) if j in event)
                    direct=sum(row[side]*sum(w for j,w in enumerate(row[2])
                                             if j in event) for row in rows)
                    self.assertEqual(actual,direct)
                    self.assertEqual(F(actual,m*d),
                        sum((v for y,v in mixture.items() if y in event),F(0)))

    def test_b11b2b_count_to_canonical_contraction(self):
        from itertools import product
        matrices=[[[1,2],[3],[0,1,2]],[[0,3],[0,3,0],[0,3]],
                  [[3],[0,0,3],[2,1]],[[1,1,1],[1,1,1],[1,1,1]]]
        inputs=[p for p in product(range(3),repeat=3) if sum(p)]
        for weights,p,q in product(matrices,inputs,inputs):
            if sum(p)!=sum(q):
                continue
            rows=list(zip(p,q,weights))
            m,d=self._b11b2b_input_contract(rows)
            out=self._b11b2b_output(rows)
            il1=sum(abs(a-b) for a,b in zip(p,q))
            ol1=sum(abs(a-b) for a,b in out)
            self.assertLessEqual(ol1,d*il1)
            raw=[list(enumerate([z[side] for z in out])) for side in (0,1)]
            ins=[list(enumerate(v)) for v in (p,q)]
            self.assertEqual(self._b11b1_tv_oracle(*ins),F(il1,2*m))
            self.assertEqual(self._b11b1_tv_oracle(*raw),F(ol1,2*m*d))
            kernel={n:list(enumerate(ws)) for n,ws in enumerate(weights)}
            canonical=[self._b11b2_compose_counts(law,kernel,list(range(len(weights))))[0]
                       for law in ins]
            for a,b in zip(raw,canonical):
                self.assertEqual(self._b11b1_tv_oracle(a,b),0)
            self.assertLessEqual(self._b11b1_tv_oracle(*canonical),F(il1,2*m))

    def test_b11b2b_equal_mass_contract_and_cross_scale_fixture(self):
        for rows in ([],[(0,0,[1])],[(1,2,[1])],[(1,1,[0])],
                     [(1,0,[1]),(0,1,[2])]):
            with self.assertRaises(ValueError):
                self._b11b2b_input_contract(rows)
        # Numerical witness only: the optional unequal-input-denominator
        # generalization is not part of the equal-total Lean theorem.
        p,q=[1,2,0],[0,2,3]
        mp,mq=sum(p),sum(q)
        self.assertNotEqual(mp,mq)
        cp,cq=[x*mq for x in p],[y*mp for y in q]
        self.assertEqual(sum(cp),mp*mq)
        self.assertEqual(sum(cq),mp*mq)
        self.assertEqual(self._b11b1_tv_oracle(list(enumerate(p)),list(enumerate(cp))),0)
        self.assertEqual(self._b11b1_tv_oracle(list(enumerate(q)),list(enumerate(cq))),0)
        rows=list(zip(cp,cq,[[1,2],[3],[0,0,3]]))
        m,d=self._b11b2b_input_contract(rows)
        out=self._b11b2b_output(rows)
        self.assertEqual(m,mp*mq)
        self.assertEqual(d,3)
        self.assertLessEqual(F(sum(abs(a-b) for a,b in out),2*m*d),
                             self._b11b1_tv_oracle(list(enumerate(p)),list(enumerate(q))))


    @staticmethod
    def _b11c1_label_contract(labels, row_laws):
        if not labels or len(set(labels))!=len(labels):
            raise ValueError("require nonempty distinct labels")
        for law in row_laws:
            if any(y not in labels or w<0 for y,w in law):
                raise ValueError("uncovered raw atom or negative weight")
            if sum(w for _,w in law)<=0:
                raise ValueError("require positive row mass")
        return True

    def test_b11c1_label_support_contract(self):
        for labels,rows in [([], [[(0,1)]]),([0,0],[[(0,1)]]),
                            ([0,1],[[(0,1),(2,0)]]),([0,1],[[]]),
                            ([0,1],[[(0,0),(1,0)]])]:
            with self.assertRaises(ValueError):
                self._b11c1_label_contract(labels,rows)
        labels=[0,1,2]
        rows={0:[(0,1),(0,2),(1,0)],1:[(1,2),(2,5)],
              2:[(2,1),(0,3),(2,0)]}
        self.assertTrue(self._b11c1_label_contract(labels,list(rows.values())))
        law=[(0,2),(0,1),(1,3),(2,0)]
        output,scale=self._b11b2_compose_counts(law,rows,[0,1,2])
        self.assertTrue(all(y in labels for y,_ in output))
        self.assertEqual(sum(w for _,w in output),sum(w for _,w in law)*scale)
        self.assertEqual({y for y,_ in output},{0,1,2})

    def test_b11c1_label_probability_and_complement(self):
        fixtures=[
            ([0,1,2],[(0,1),(0,2),(1,0),(2,5)]),
            ([0,1],[(0,0),(1,3),(1,1)]),
            ([5],[(5,1),(5,0),(5,4)]),
            ([0,1,2],[(0,2)])]
        for labels,law in fixtures:
            self.assertTrue(self._b11c1_label_contract(labels,[law]))
            m=sum(w for _,w in law)
            counts={y:sum(w for z,w in law if z==y) for y in labels}
            self.assertEqual(sum(counts.values()),m)
            self.assertEqual(sum((F(c,m) for c in counts.values()),F(0)),1)
            for y in labels+[99]:
                s=sum(w for z,w in law if z==y)
                e=sum(w for z,w in law if z!=y)
                self.assertEqual(e,m-s)
                self.assertEqual(F(s,m)+F(e,m),1)
                self.assertTrue(0<=F(s,m)<=1)
                self.assertTrue(0<=F(e,m)<=1)
            self.assertEqual(sum(w for z,w in law if z==99),0)
            if len(labels)==1:
                self.assertEqual(counts[labels[0]],m)

    def test_b11c1_actual_mixture_label_scores(self):
        from itertools import product
        labels=[0,1,2]
        rows={0:[(0,1),(1,2),(2,0)],1:[(0,2),(0,1),(2,2)]}
        for p,q in product(range(4),repeat=2):
            if p+q==0:
                continue
            law=[(0,p),(1,q),(0,0)]
            output,scale=self._b11b2_compose_counts(law,rows,[0,1])
            m=p+q
            oracle=self._b11b2_fraction_oracle(law,rows)
            for y in labels:
                count=sum(w for z,w in output if z==y)
                direct=sum(F(w,m)*F(sum(v for z,v in rows[x] if z==y),
                            sum(v for _,v in rows[x])) for x,w in law)
                self.assertEqual(F(count,m*scale),direct)
                self.assertEqual(direct,oracle.get(y,F(0)))
            self.assertEqual(sum((oracle.get(y,F(0)) for y in labels),F(0)),1)

    def test_b11c1_finite_event_perturbation(self):
        from itertools import product
        labels=[0,1,2]
        families=[
            {0:[(0,1),(1,2)],1:[(0,3),(2,1)]},
            {0:[(1,2),(1,1),(2,0)],1:[(0,1),(1,4)]},
            {0:[(2,1)],1:[(2,5)]}]
        laws=[[(0,1)],[(1,3)],[(0,2),(1,1)],
              [(0,1),(0,2),(1,0)],[(0,2),(1,5)]]
        for rows,l,q in product(families,laws,laws):
            left=self._b11b2_fraction_oracle(l,rows)
            right=self._b11b2_fraction_oracle(q,rows)
            delta=self._b11b1_tv_oracle(l,q)
            for bits in product((False,True),repeat=len(labels)):
                event={y for y,b in zip(labels,bits) if b}
                a=sum((left.get(y,F(0)) for y in event),F(0))
                b=sum((right.get(y,F(0)) for y in event),F(0))
                self.assertLessEqual(a,b+delta)
                self.assertLessEqual(b,a+delta)

    def test_b11c1_deterministic_point_row_agreement(self):
        from itertools import product
        laws=[[(0,1),(1,2)],[(0,3),(0,1),(1,0)],[(1,4)]]
        for f,law in product(product(range(3),repeat=2),laws):
            rows={x:[(f[x],1)] for x in range(2)}
            output,_=self._b11b2_compose_counts(law,rows,sorted({x for x,_ in law}))
            self.assertEqual(self._b11b1_tv_oracle(output,
                              [(f[x],w) for x,w in law]),0)

    def test_b11c1_binary_error_lower_bound(self):
        from itertools import product
        row_weights=[w for w in product(range(3),repeat=2) if sum(w)]
        input_weights=[w for w in product(range(3),repeat=2) if sum(w)]
        for a,b,p,q in product(row_weights,row_weights,input_weights,input_weights):
            rows={0:list(enumerate(a)),1:list(enumerate(b))}
            left=list(enumerate(p))
            right=list(enumerate(q))
            pl=self._b11b2_fraction_oracle(left,rows)
            pq=self._b11b2_fraction_oracle(right,rows)
            sl=pl.get(0,F(0))
            sq=pq.get(1,F(0))
            el=pl.get(1,F(0))
            eq=pq.get(0,F(0))
            self.assertEqual(sl+el,1)
            self.assertEqual(sq+eq,1)
            dv=self._b11b1_tv_oracle(left,right)
            dout=abs(sl-eq)
            self.assertLessEqual(dout,dv)
            self.assertLessEqual(1,el+eq+dout)
            self.assertLessEqual(1,el+eq+dv)
            if dv==0:
                self.assertEqual(el+eq,1)


    @staticmethod
    def _b11c2a_label_counts(labels, atoms):
        if not labels or len(set(labels))!=len(labels):
            raise ValueError("nonempty distinct labels required")
        if any(y not in labels or w<0 for y,w in atoms):
            raise ValueError("raw label coverage and nonnegative weights required")
        mass=sum(w for _,w in atoms)
        if mass<=0:
            raise ValueError("positive mass required")
        return [sum(w for z,w in atoms if z==y) for y in labels],mass

    def test_b11c2a_actual_reference_averaging(self):
        from itertools import product
        for k in range(1,5):
            labels=list(range(k))
            for weights in product(range(3),repeat=k):
                if not sum(weights):
                    continue
                atoms=list(zip(labels,weights))
                atoms+=[(0,0)]
                counts,m=self._b11c2a_label_counts(labels,atoms)
                self.assertEqual(sum(counts),m)
                self.assertEqual(sum((F(c,m) for c in counts),F(0)),1)
                witnesses=[y for y,c in zip(labels,counts) if k*c<=m]
                self.assertTrue(witnesses)
                self.assertTrue(all(y in labels for y in witnesses))
                if k==1:
                    self.assertEqual(counts,[m])

    def test_b11c2a_finite_common_reference_bound(self):
        # Small abstract finite probability families; no empirical data.
        from itertools import product
        for k in (1,2,3):
            labels=list(range(k))
            weights=[v for v in product(range(2),repeat=k) if sum(v)]
            outputs=[list(zip(labels,w)) for w in weights]
            for ref in outputs:
                counts,m=self._b11c2a_label_counts(labels,ref)
                for family in product(outputs,repeat=k):
                    eps=max(self._b11b1_tv_oracle(law,ref) for law in family)
                    errors=[]
                    for y,law in zip(labels,family):
                        cs,d=self._b11c2a_label_counts(labels,law)
                        errors.append(1-F(cs[y],d))
                        self.assertLessEqual(F(cs[y],d),F(counts[y],m)+eps)
                    self.assertTrue(any(F(k-1,k)<=err+eps for err in errors))
                    self.assertTrue(any(1<=err+F(1,k)+eps for err in errors))
                    if eps==0:
                        self.assertGreaterEqual(max(errors),F(k-1,k))

    def test_b11c2a_uniform_unit_weight_law(self):
        from itertools import product
        for labels in ([0],[2,5],[3,1,7],[0,2,4,8]):
            k=len(labels)
            atoms=[(y,1) for y in labels]
            counts,m=self._b11c2a_label_counts(labels,atoms)
            self.assertEqual(m,k)
            self.assertEqual(counts,[1]*k)
            self.assertEqual(sum(w for y,w in atoms if y==-1),0)
            for y in labels:
                success=F(sum(w for z,w in atoms if z==y),m)
                error=F(sum(w for z,w in atoms if z!=y),m)
                self.assertEqual(success,F(1,k))
                self.assertEqual(error,F(k-1,k))
                self.assertEqual(success+error,1)
            for bits in product((False,True),repeat=k):
                event={y for y,b in zip(labels,bits) if b}
                self.assertEqual(F(sum(w for y,w in atoms if y in event),m),F(len(event),k))

    def test_b11c2a_constant_law_composition(self):
        from itertools import product
        inputs=[[(0,1)],[(0,1),(1,3)],[(0,0),(1,2),(1,5),(2,0)]]
        for k,law in product(range(1,5),inputs):
            labels=list(range(k))
            unit=[(y,1) for y in labels]
            rows={x:unit for x,_ in law}
            raw=[(y,w*v) for x,w in law for y,v in rows[x]]
            counts,m=self._b11c2a_label_counts(labels,raw)
            self.assertEqual(m,k*sum(w for _,w in law))
            self.assertEqual(self._b11b1_tv_oracle(raw,unit),0)
            oracle=self._b11b2_fraction_oracle(law,rows)
            for y in labels:
                self.assertEqual(oracle.get(y,F(0)),F(1,k))
                self.assertEqual(1-F(counts[y],m),F(k-1,k))
                self.assertEqual(1-F(counts[y],m)+F(1,k),1)

    def test_b11c2a_finite_boundary_contract(self):
        for labels,atoms in [([],[(0,1)]),([0,0],[(0,1)]),
                             ([0],[(0,1),(1,0)]),([0],[(0,0)]),
                             ([0],[(0,-1)])]:
            with self.assertRaises(ValueError):
                self._b11c2a_label_counts(labels,atoms)
        for k in range(1,7):
            labels=list(range(k))
            ref=[(y,1) for y in labels]
            counts,m=self._b11c2a_label_counts(labels,ref)
            self.assertEqual(max(1-F(c,m) for c in counts),F(k-1,k))
            self.assertEqual(max(1-F(c,m) for c in counts)+F(1,k),1)


    @staticmethod
    def _b11c2b1_factor_fixture(m, ds, rden):
        from math import prod
        if m<=0 or rden<=0 or any(d<=0 for d in ds):
            raise ValueError("positive denominators required")
        dprod=prod(ds)
        D=m*dprod*rden
        return D,dprod*rden,[m*prod(ds[:i]+ds[i+1:])*rden
                            for i in range(len(ds))],m*dprod

    def _b11c2b1_count_fixture(self, labels, ref, family, radius):
        ac,m=self._b11c2a_label_counts(labels,ref)
        if len(family)!=len(labels) or radius<0:
            raise ValueError("finite family and nonnegative radius required")
        rows=[self._b11c2a_label_counts(labels,law) for law in family]
        ds=[d for _,d in rows]
        D,f0,fs,fe=self._b11c2b1_factor_fixture(m,ds,radius.denominator)
        pairs=[(ac[i]*f0,cs[i]*fs[i]) for i,(cs,_) in enumerate(rows)]
        return D,pairs,radius.numerator*fe

    def test_b11c2b1_positive_denominator_factors(self):
        for m,ds,rden in [(3,[2,7,5],11),(5,[3,3,3],2),
                           (1,[1],1),(6,[2,4,8,2],9)]:
            D,f0,fs,fe=self._b11c2b1_factor_fixture(m,ds,rden)
            self.assertGreater(D,0)
            self.assertEqual(m*f0,D)
            self.assertEqual(rden*fe,D)
            self.assertTrue(all(f>0 for f in fs))
            self.assertEqual([d*f for d,f in zip(ds,fs)],[D]*len(ds))
        for m,ds,rden in [(0,[1],1),(1,[0],1),(1,[1],0)]:
            with self.assertRaises(ValueError):
                self._b11c2b1_factor_fixture(m,ds,rden)

    def test_b11c2b1_actual_count_normalization(self):
        labels=[2,4,7]
        ref=[(2,1),(4,2),(4,1),(7,0)]
        family=[[(2,2),(4,1),(7,0)],[(2,0),(4,3),(7,2)],
                [(2,1),(4,2),(7,4),(7,1)]]
        radius=F(3,7)
        D,pairs,e=self._b11c2b1_count_fixture(labels,ref,family,radius)
        self.assertEqual(sum(a for a,_ in pairs),D)
        self.assertEqual(F(e,D),radius)
        for i,y in enumerate(labels):
            a,b=pairs[i]
            self.assertEqual(F(a,D),F(sum(w for z,w in ref if z==y),
                                       sum(w for _,w in ref)))
            self.assertEqual(F(b,D),F(sum(w for z,w in family[i] if z==y),
                                       sum(w for _,w in family[i])))
            self.assertEqual(F(D-b,D),F(sum(w for z,w in family[i] if z!=y),
                                         sum(w for _,w in family[i])))
            self.assertTrue(0<=a<=D and 0<=b<=D)

    def test_b11c2b1_perturbation_cross_multiplication(self):
        from itertools import product
        labels=[0,1]
        laws=[list(zip(labels,w)) for w in product(range(3),repeat=2) if sum(w)]
        for ref,u,v,radius in product(laws,laws,laws,(F(0),F(1,7),F(2,3),F(5,4))):
            family=[u,v]
            D,pairs,e=self._b11c2b1_count_fixture(labels,ref,family,radius)
            for i,(a,b) in enumerate(pairs):
                actual_ref=F(ref[i][1],sum(w for _,w in ref))
                actual_alt=F(family[i][i][1],sum(w for _,w in family[i]))
                self.assertEqual(b<=a+e,actual_alt<=actual_ref+radius)
                self.assertEqual(F(D-b,D),1-actual_alt)

    def test_b11c2b1_positional_repeated_pairs(self):
        labels=[9,2,7]
        ref=[(9,1),(2,1),(7,1)]
        family=[[(y,i+1) for y in labels] for i in range(3)]
        D,pairs,e=self._b11c2b1_count_fixture(labels,ref,family,F(0))
        self.assertEqual(len(pairs),len(labels))
        self.assertEqual(len(set(pairs)),1)
        self.assertEqual([y for y,p in zip(labels,pairs) if p==pairs[0]],labels)
        self.assertEqual(sum(a for a,_ in pairs),D)
        self.assertEqual(e,0)

    def test_b11c2b1_historical_error_ratio_equivalence(self):
        from itertools import product
        for k,D in product(range(1,6),range(1,10)):
            for s,e in product(range(D+1),range(2*D+1)):
                old=k*D<=D+k*e+k*(D-s)
                actual=F(k-1,k)<=F(D-s,D)+F(e,D)
                self.assertEqual(old,actual)

    def test_b11c2b1_historical_finite_witness(self):
        from itertools import product
        for k in (1,2,3):
            labels=list(range(k))
            # Abstract positive finite laws; these are numerical witnesses.
            laws=[list(zip(labels,w)) for w in product(range(2),repeat=k) if sum(w)]
            for ref in laws:
                for family in product(laws,repeat=k):
                    ref_counts,m=self._b11c2a_label_counts(labels,ref)
                    actual=[F(law[i][1],sum(w for _,w in law))
                            for i,law in enumerate(family)]
                    radius=max([F(0)]+[p-F(c,m) for p,c in zip(actual,ref_counts)])
                    D,pairs,e=self._b11c2b1_count_fixture(labels,ref,list(family),radius)
                    self.assertEqual(sum(a for a,_ in pairs),D)
                    self.assertTrue(all(b<=a+e and b<=D for a,b in pairs))
                    witnesses=[i for i,(_,b) in enumerate(pairs)
                               if k*b<=D+k*e and k*D<=D+k*e+k*(D-b)]
                    self.assertTrue(witnesses)
                    for i in witnesses:
                        self.assertLessEqual(F(k-1,k),1-actual[i]+radius)


    @staticmethod
    def _b11c2b2_grid_fixture(c,a):
        if c<=0 or a<=0 or 2*a>c:
            raise ValueError("positive center, separation and quarter restriction")
        return ([(0,c-a),(1,c+a)],[(0,c+a),(1,c-a)],[(0,c),(1,c)])

    def test_b11c2b2_rational_grid_contract(self):
        for c in range(2,15):
            for a in range(1,c//2+1):
                plus,minus,fair=self._b11c2b2_grid_fixture(c,a)
                t=F(a,2*c)
                self.assertTrue(0<t<=F(1,4))
                self.assertEqual(F(plus[1][1],2*c),F(1,2)+t)
                self.assertEqual(F(minus[1][1],2*c),F(1,2)-t)
                self.assertEqual(F(fair[1][1],2*c),F(1,2))
                self.assertEqual(self._b11b1_tv_oracle(plus,minus),2*t)
                self.assertEqual(self._b11b1_tv_oracle(plus,fair),t)
                self.assertEqual(self._b11b1_tv_oracle(minus,fair),t)
                self.assertTrue(plus!=minus and plus!=fair and minus!=fair)
                if 2*a==c:
                    self.assertEqual(t,F(1,4))
        for c,a in ((0,1),(2,0),(1,1),(3,2),(-2,1),(4,-1)):
            with self.assertRaises(ValueError):
                self._b11c2b2_grid_fixture(c,a)

    def test_b11c2b2_actual_word_mass_and_variation(self):
        for c,a in ((2,1),(4,1),(7,2),(8,4)):
            plus,minus,fair=self._b11c2b2_grid_fixture(c,a)
            t=F(a,2*c)
            for n in range(6):
                p,q,z=[self._b11b1_words(law,n) for law in (plus,minus,fair)]
                for law in (p,q,z):
                    self.assertEqual(sum(w for _,w in law),(2*c)**n)
                    self.assertTrue(all(len(word)==n for word,_ in law))
                self.assertLessEqual(self._b11b1_tv_oracle(p,q),2*n*t)
                self.assertLessEqual(self._b11b1_tv_oracle(p,z),n*t)
                self.assertLessEqual(self._b11b1_tv_oracle(q,z),n*t)
                if n==1:
                    self.assertEqual(self._b11b1_tv_oracle(p,q),2*t)
                    self.assertEqual(self._b11b1_tv_oracle(p,z),t)
                self.assertEqual(self._b11b1_tv_oracle(z,z),0)

    def _b11c2b2_fixed_output_fixture(self,laws,k):
        # Predetermined small abstract rows; no optimization or empirical data.
        keys=[word for word,_ in laws[0]]
        rows={word:[(j,1+(i+j)%k) for j in range(k)]
              for i,word in enumerate(keys)}
        raw=[]
        for law in laws:
            out=[(y,w*v) for word,w in law for y,v in rows[word]]
            oracle=self._b11b2_fraction_oracle(law,rows)
            counts,m=self._b11c2a_label_counts(list(range(k)),out)
            self.assertEqual(sum(counts),m)
            self.assertEqual([F(c,m) for c in counts],[oracle[j] for j in range(k)])
            raw.append(out)
        return raw

    def test_b11c2b2_binary_historical_bound(self):
        for c,a in ((2,1),(4,1),(7,2)):
            for n in range(4):
                p,q,z=[self._b11b1_words(law,n)
                       for law in self._b11c2b2_grid_fixture(c,a)]
                outputs=self._b11c2b2_fixed_output_fixture((p,q,z),2)
                eps=F(n*a,2*c)
                errors=[]
                for i,out in enumerate(outputs[:2]):
                    cs,d=self._b11c2a_label_counts([0,1],out)
                    errors.append(1-F(cs[i],d))
                self.assertLessEqual(1,sum(errors)+self._b11b1_tv_oracle(p,q))
                self.assertLessEqual(1,sum(errors)+2*eps)
                self.assertLessEqual(F(1,2),max(errors)+eps)
                D,pairs,e=self._b11c2b1_count_fixture([0,1],outputs[2],outputs[:2],eps)
                self.assertEqual(sum(x for x,_ in pairs),D)
                self.assertTrue(all(b<=x+e and b<=D for x,b in pairs))
                self.assertTrue(any(2*D<=D+2*e+2*(D-b) for _,b in pairs))

    def test_b11c2b2_three_label_historical_bound(self):
        for c,a in ((2,1),(5,1),(8,4)):
            for n in range(4):
                laws=[self._b11b1_words(law,n)
                      for law in self._b11c2b2_grid_fixture(c,a)]
                outputs=self._b11c2b2_fixed_output_fixture(laws,3)
                labels=[0,1,2]
                eps=F(n*a,2*c)
                errors=[]
                for i,out in enumerate(outputs):
                    cs,d=self._b11c2a_label_counts(labels,out)
                    errors.append(1-F(cs[i],d))
                D,pairs,e=self._b11c2b1_count_fixture(labels,outputs[2],outputs,eps)
                self.assertEqual(sum(x for x,_ in pairs),D)
                self.assertEqual(pairs[2][0],pairs[2][1])
                self.assertTrue(all(b<=x+e and b<=D for x,b in pairs))
                self.assertTrue(any(3*D<=D+3*e+3*(D-b) for _,b in pairs))
                self.assertLessEqual(F(2,3),max(errors)+eps)

    def test_b11c2b2_empty_word_boundary(self):
        for c,a in ((2,1),(9,2)):
            laws=[self._b11b1_words(law,0)
                  for law in self._b11c2b2_grid_fixture(c,a)]
            self.assertEqual(laws,[[ ((),1) ]]*3)
            self.assertEqual(self._b11b1_tv_oracle(laws[0],laws[1]),0)
            for k in (2,3):
                outputs=self._b11c2b2_fixed_output_fixture(laws,k)
                errors=[]
                for i in range(k):
                    cs,d=self._b11c2a_label_counts(list(range(k)),outputs[i])
                    errors.append(1-F(cs[i],d))
                self.assertGreaterEqual(max(errors),F(k-1,k))

    def test_b11c2b2_uniform_law_equality(self):
        for c,a in ((2,1),(7,1)):
            for n in (0,1,3):
                laws=[self._b11b1_words(law,n)
                      for law in self._b11c2b2_grid_fixture(c,a)]
                for k in (2,3):
                    labels=list(range(k))
                    unit=[(j,1) for j in labels]
                    for law in laws:
                        rows={word:unit for word,_ in law}
                        result=self._b11b2_fraction_oracle(law,rows)
                        self.assertEqual(sum(result.values()),1)
                        for y in labels:
                            self.assertEqual(result[y],F(1,k))
                            self.assertEqual(1-result[y],F(k-1,k))
                            if n==0:
                                self.assertEqual(1-result[y]+F(1,k),1)


    def test_b11d1_equal_mean_actual_laws(self):
        # The original M05.01 rows, including zero weights.
        p=[(0,0),(1,2),(2,0)]
        q=[(0,1),(1,0),(2,1)]
        point=[(1,1)]
        self.assertEqual([w for _,w in p],[0,2,0])
        self.assertEqual([w for _,w in q],[1,0,1])
        for law in (p,q):
            m=sum(w for _,w in law)
            self.assertEqual(m,2)
            self.assertEqual(F(sum(x*w for x,w in law),m),1)
        self.assertEqual(self._b11b1_tv_oracle(p,point),0)
        self.assertEqual(self._b11b1_tv_oracle(p,q),1)
        self.assertEqual(F(sum(w for x,w in p if x==1),2),1)
        self.assertEqual(F(sum(w for x,w in q if x==1),2),0)
        from itertools import product
        for flags in product((False,True),repeat=3):
            mass=F(sum(w for x,w in p if flags[x]),2)
            self.assertEqual(mass,F(int(flags[1])))

    def test_b11d1_overlapping_die_actual_law(self):
        rows=[(face,1) for face in range(1,7)]
        a={2,4,6}
        b={4,5,6}
        mass=sum(w for _,w in rows)
        self.assertEqual(mass,6)
        prob=lambda event:F(sum(w for x,w in rows if x in event),mass)
        self.assertEqual([prob({face}) for face,_ in rows],[F(1,6)]*6)
        self.assertEqual(prob(a),F(1,2))
        self.assertEqual(prob(b),F(1,2))
        self.assertEqual(prob(a&b),F(1,3))
        self.assertEqual(prob(a|b),F(2,3))
        self.assertEqual(prob(set(range(1,7))-(a|b)),F(1,3))
        self.assertEqual(prob(a)+prob(b),1)
        self.assertGreater(prob(a&b),0)
        self.assertGreater(1-prob(a|b),0)


    @staticmethod
    def _b11d2_normalized(rows):
        from collections import Counter
        counts=Counter()
        for value,weight in rows:
            assert weight>=0
            counts[value]+=weight
        mass=sum(counts.values())
        assert mass>0
        return {value:F(weight,mass) for value,weight in counts.items()}

    def _b11d2_tv(self,left,right):
        p,q=self._b11d2_normalized(left),self._b11d2_normalized(right)
        return sum((abs(p.get(x,F(0))-q.get(x,F(0))) for x in p.keys() | q.keys()),F(0))/2

    def test_b11d2_coin_product_parity(self):
        def coin(p):
            return [(0,24-p),(1,p)]
        def joint(a,b):
            return [((x,y),u*v) for x,u in coin(a) for y,v in coin(b)]
        p,q=joint(6,6),joint(3,8)
        normalized=self._b11d2_normalized
        self.assertEqual(normalized(coin(6))[1],F(1,4))
        self.assertEqual(normalized(coin(3))[1],F(1,8))
        self.assertEqual(normalized(coin(8))[1],F(1,3))
        self.assertEqual([sum(w for _,w in law) for law in (p,q)],[576,576])
        parity_p=[((x+y)%2,w) for (x,y),w in p]
        parity_q=[((x+y)%2,w) for (x,y),w in q]
        self.assertEqual([sum(w for x,w in law if x==1) for law in (parity_p,parity_q)],[216,216])
        self.assertEqual(normalized(parity_p),{0:F(5,8),1:F(3,8)})
        self.assertEqual(normalized(parity_p),normalized(parity_q))
        self.assertEqual(self._b11d2_tv(parity_p,parity_q),0)
        self.assertEqual(normalized(p)[(1,1)],F(1,16))
        self.assertEqual(normalized(q)[(1,1)],F(1,24))
        self.assertNotEqual(normalized(p),normalized(q))
        self.assertNotIn((6,6),((3,8),(8,3)))

    def test_b11d2_fixed_face_parity(self):
        p,q=[(1,1),(2,1)],[(3,1),(4,1)]
        self.assertEqual([sum(w for _,w in law) for law in (p,q)],[2,2])
        self.assertEqual(self._b11d2_tv(p,q),1)
        parity_p=[(x%2,w) for x,w in p]
        parity_q=[(x%2,w) for x,w in q]
        self.assertEqual(self._b11d2_normalized(parity_p),{0:F(1,2),1:F(1,2)})
        self.assertEqual(self._b11d2_normalized(parity_p),self._b11d2_normalized(parity_q))
        self.assertEqual(self._b11d2_tv(parity_p,parity_q),0)


    def test_b11d3_two_site_rational_cost(self):
        p,q=[(1,1)],[(0,1)]
        self.assertEqual(self._b11d2_tv(p,q),1)
        self.assertEqual(self._b11d2_normalized(p),{1:F(1)})
        self.assertEqual(self._b11d2_normalized(q),{0:F(1)})
        # Exactly the original four unit-count margins.
        from itertools import product
        admissible=[(a,b,c,d) for a,b,c,d in product(range(2),repeat=4)
                    if a+b==0 and c+d==1 and a+c==1 and b+d==0]
        self.assertEqual(admissible,[(0,0,1,0)])
        a,b,c,d=admissible[0]
        for n in (1,2,4,8):
            self.assertEqual(F(b+c,n),F(1,n))
        for k in (1,2,4,8):
            self.assertLess(F(b+c,k+1),F(1,k))

    def test_b11d3_fixed_conditioning_counterexample(self):
        # One stipulated textbook witness, not a general conditioning method.
        p,q=[(0,3),(1,1),(2,0)],[(0,3),(1,0),(2,1)]
        p0,q0=[w for _,w in p],[w for _,w in q]
        self.assertEqual(p0,[3,1,0])
        self.assertEqual(q0,[3,0,1])
        self.assertEqual(sum(p0),4)
        self.assertEqual(sum(q0),4)
        self.assertEqual(sum(abs(a-b) for a,b in zip(p0,q0)),2)
        self.assertEqual(self._b11d2_tv(p,q),F(1,4))
        cp,cq=[(0,0),(1,1),(2,0)],[(0,0),(1,0),(2,1)]
        self.assertEqual(sum(w for x,w in p if x in (1,2)),1)
        self.assertEqual(sum(w for x,w in q if x in (1,2)),1)
        self.assertEqual(cp,[(x,w if x in (1,2) else 0) for x,w in p])
        self.assertEqual(cq,[(x,w if x in (1,2) else 0) for x,w in q])
        self.assertEqual(self._b11d2_tv(cp,[(1,1)]),0)
        self.assertEqual(self._b11d2_tv(cq,[(2,1)]),0)
        self.assertEqual(self._b11d2_tv(cp,cq),1)


    def test_b11d4a_binary_fixed_joint_laws(self):
        p = [((0, 0), 1), ((1, 1), 1)]
        q = [((0, 1), 1), ((1, 0), 1)]
        normalized = self._b11d2_normalized
        for rows in (p, q):
            self.assertEqual(sum(w for _, w in rows), 2)
            for i in (0, 1):
                self.assertEqual(normalized([(xy[i], w) for xy, w in rows]),
                                 {0: F(1, 2), 1: F(1, 2)})
        self.assertEqual(sum(w for (x, y), w in p if x == y), 2)
        self.assertEqual(sum(w for (x, y), w in q if x == y), 0)
        self.assertEqual(self._b11d2_tv(p, q), 1)
        self.assertNotEqual(normalized(p), normalized(q))

    def test_b11d4a_scaled_allocation_laws(self):
        a = [((1, 1), 1), ((1, 1), 1)]
        b = [((2, 0), 1), ((0, 2), 1)]
        normalized = self._b11d2_normalized
        self.assertEqual(a[0], a[1])
        self.assertEqual(self._b11d2_tv(a, b), 1)
        for rows, expected_var, expected_eq in ((a, F(0), F(1)), (b, F(1, 4), F(0))):
            mass = sum(w for _, w in rows)
            self.assertEqual(mass, 2)
            self.assertEqual(normalized([(F(x + y, 2), w) for (x, y), w in rows]), {F(1): F(1)})
            for i in (0, 1):
                values = [(F(xy[i], 2), w) for xy, w in rows]
                mean = sum((x * w for x, w in values), F(0)) / mass
                variance = sum(((x - mean) ** 2 * w for x, w in values), F(0)) / mass
                self.assertEqual(mean, F(1, 2))
                self.assertEqual(variance, expected_var)
                centered = sum(w * (xy[i] - 1) ** 2 for xy, w in rows)
                self.assertEqual(F(centered, mass * 4), variance)
            self.assertEqual(F(sum(w for (x, y), w in rows if x == y), mass), expected_eq)
            swapped = [((y, x), w) for (x, y), w in rows]
            self.assertEqual(normalized(swapped), normalized(rows))
            self.assertEqual(self._b11d2_tv(swapped, rows), 0)
        self.assertNotEqual(normalized(a), normalized(b))


    def test_b11d4b_binary_signed_covariance(self):
        for rows, expected_n, expected in (
                ([((0, 0), 1), ((1, 1), 1)], 2, F(1, 4)),
                ([((0, 1), 1), ((1, 0), 1)], -2, F(-1, 4))):
            mass = sum(w for _, w in rows)
            self.assertEqual(mass, 2)
            mx = sum((F(x * w) for (x, y), w in rows), F(0)) / mass
            my = sum((F(y * w) for (x, y), w in rows), F(0)) / mass
            self.assertEqual((mx, my), (F(1, 2), F(1, 2)))
            product = sum((F(x * y * w) for (x, y), w in rows), F(0)) / mass
            centered = sum(w * (2 * x - 1) * (2 * y - 1) for (x, y), w in rows)
            self.assertEqual(centered, expected_n)
            self.assertEqual(mass * 4, 8)
            self.assertEqual(F(centered, mass * 4), expected)
            self.assertEqual(product - mx * my, expected)
            self.assertEqual(sum((w * (F(x) - mx) * (F(y) - my)
                                  for (x, y), w in rows), F(0)) / mass, expected)

    def test_b11d4b_allocation_signed_covariance(self):
        for rows, expected_n, expected in (
                ([((1, 1), 1), ((1, 1), 1)], 0, F(0)),
                ([((2, 0), 1), ((0, 2), 1)], -2, F(-1, 4))):
            mass = sum(w for _, w in rows)
            self.assertEqual(mass, 2)
            mx = sum((F(x, 2) * w for (x, y), w in rows), F(0)) / mass
            my = sum((F(y, 2) * w for (x, y), w in rows), F(0)) / mass
            self.assertEqual((mx, my), (F(1, 2), F(1, 2)))
            product = sum((F(x * y, 4) * w for (x, y), w in rows), F(0)) / mass
            centered = sum(w * (x - 1) * (y - 1) for (x, y), w in rows)
            self.assertEqual(centered, expected_n)
            self.assertEqual(mass * 4, 8)
            self.assertEqual(F(centered, mass * 4), expected)
            self.assertEqual(product - mx * my, expected)
            self.assertEqual(sum((w * (F(x, 2) - mx) * (F(y, 2) - my)
                                  for (x, y), w in rows), F(0)) / mass, expected)


    def test_b11d5_three_element_rational_example(self):
        for d, e in ((2, 1), (4, 1), (4, 3), (10, 1), (10, 9),
                     (101, 1), (101, 100), (12, 4)):
            with self.subTest(d=d, e=e):
                self.assertTrue(0 < e < d)
                p = (d - e, e, 0)
                q = (d - e, 0, e)
                self.assertEqual((sum(p), sum(q)), (d, d))
                self.assertEqual(sum(abs(a-b) for a,b in zip(p,q)), 2*e)
                pp = tuple(F(x, d) for x in p)
                qq = tuple(F(x, d) for x in q)
                self.assertEqual(sum(abs(a-b) for a,b in zip(pp,qq))/2, F(e,d))
                self.assertEqual((sum(pp[1:]), sum(qq[1:])), (F(e,d), F(e,d)))
                cp = tuple(F(x,e) for x in (0,p[1],p[2]))
                cq = tuple(F(x,e) for x in (0,q[1],q[2]))
                self.assertEqual((cp,cq), ((F(0),F(1),F(0)),(F(0),F(0),F(1))))
                self.assertEqual(sum(abs(a-b) for a,b in zip(cp,cq))/2, F(1))
        self.assertEqual(sum((0,0,0)), 0)


    def test_b12_12_fixed_periodic_probabilities(self):
        periodic_single = (0, 0, 1, 1)
        fair_single = (0, 1)
        periodic_pair = ((0, 0), (0, 1), (1, 1), (1, 0))
        fair_pair = ((0, 0), (0, 1), (1, 0), (1, 1))
        periodic_triple = ((0, 0, 1), (0, 1, 1), (1, 1, 0), (1, 0, 0))
        fair_triple = ((0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1),
                       (1, 0, 0), (1, 0, 1), (1, 1, 0), (1, 1, 1))
        self.assertEqual(tuple(map(len, (periodic_single, fair_single,
                                         periodic_pair, fair_pair,
                                         periodic_triple, fair_triple))),
                         (4, 2, 4, 4, 4, 8))
        for rows in (periodic_single, fair_single):
            self.assertEqual(tuple(F(rows.count(x), len(rows)) for x in (0, 1)),
                             (F(1, 2), F(1, 2)))
        for rows in (periodic_pair, fair_pair):
            self.assertEqual(tuple(F(rows.count(x), len(rows)) for x in fair_pair),
                             (F(1, 4),) * 4)
        self.assertEqual(F(periodic_triple.count((0, 0, 0)), 4), F(0))
        self.assertEqual(F(fair_triple.count((0, 0, 0)), 8), F(1, 8))


    def test_b12_13_fixed_die_endpoints(self):
        low = (1, 0, 0, 1, 0, 0)
        high = (1, 1, 0, 0, 0, 0)
        self.assertEqual((sum(low), sum(high)), (2, 2))
        lp = tuple(F(x, sum(low)) for x in low)
        hp = tuple(F(x, sum(high)) for x in high)
        self.assertEqual(lp, (F(1, 2), F(0), F(0), F(1, 2), F(0), F(0)))
        self.assertEqual(hp, (F(1, 2), F(1, 2), F(0), F(0), F(0), F(0)))
        self.assertEqual(sum(lp), 1)
        self.assertEqual(sum(hp), 1)
        self.assertEqual((sum(lp[1::2]), sum(hp[1::2])), (F(1, 2), F(1, 2)))
        self.assertEqual({lp[1], hp[1]}, {F(0), F(1, 2)})
        self.assertNotIn(F(1, 4), {lp[1], hp[1]})


    def test_b12_14_weighted_two_event_bounds(self):
        for both in range(4):
            for only_a in range(4):
                for only_b in range(4):
                    for neither in range(4):
                        d = both + only_a + only_b + neither
                        if d == 0:
                            continue
                        rows = ((0, both // 2), (1, only_a),
                                (2, only_b), (0, both - both // 2),
                                (3, neither), (1, 0))
                        a, b = {0, 1}, {0, 2}
                        def prob(event):
                            return F(sum(w for x, w in rows if x in event), d)
                        p, q = prob(a), prob(b)
                        joint = prob(a & b)
                        self.assertEqual(p, F(both + only_a, d))
                        self.assertEqual(q, F(both + only_b, d))
                        self.assertEqual(joint, F(both, d))
                        self.assertEqual(prob(a | b), F(both + only_a + only_b, d))
                        self.assertEqual(prob({3}), F(neither, d))
                        self.assertLessEqual(max(F(0), p + q - 1), joint)
                        self.assertLessEqual(joint, min(p, q))
                        if neither == 0:
                            self.assertEqual(joint, p + q - 1)
                        if only_a == 0 or only_b == 0:
                            self.assertEqual(joint, min(p, q))


    def test_b12_15_two_weight_normalization(self):
        for p in range(1, 9):
            for q in range(1, 9):
                for k in range(1, 9):
                    rows = ((True, p), (False, q))
                    scaled = tuple((b, w * k) for b, w in rows)
                    d, e = sum(w for _, w in rows), sum(w for _, w in scaled)
                    self.assertEqual(e, d * k)
                    def probability(table, event):
                        return F(sum(w for b, w in table if b in event),
                                 sum(w for _, w in table))
                    for event in (set(), {True}, {False}, {True, False}):
                        self.assertEqual(probability(rows, event),
                                         probability(scaled, event))
                    a, b = probability(rows, {True}), probability(rows, {False})
                    c = probability(scaled, {True})
                    f = probability(scaled, {False})
                    self.assertGreater(b, 0)
                    self.assertGreater(f, 0)
                    self.assertEqual(c * b, a * f)
                    self.assertEqual(c / f, F(p, q))
                    self.assertEqual((p * k) * q, (q * k) * p)


    def test_b12_16_scaled_die_endpoints(self):
        low = (1, 0, 0, 1, 0, 0)
        high = (1, 1, 0, 0, 0, 0)
        for m in range(1, 65):
            with self.subTest(m=m):
                scaled = [tuple(m * w for w in rows) for rows in (low, high)]
                self.assertEqual(scaled, [(m, 0, 0, m, 0, 0),
                                          (m, m, 0, 0, 0, 0)])
                laws = [tuple(F(w, sum(rows)) for w in rows) for rows in scaled]
                self.assertEqual([sum(rows) for rows in scaled], [2*m, 2*m])
                self.assertEqual(laws, [tuple(F(w, 2) for w in rows)
                                        for rows in (low, high)])
                self.assertEqual([sum(p[1::2]) for p in laws], [F(1, 2)] * 2)
                values = {p[1] for p in laws}
                self.assertEqual(values, {F(0), F(1, 2)})
                self.assertNotIn(F(1, 4), values)
                for n in range(2*m + 1):
                    self.assertEqual(F(n, 2*m) in values, n in (0, m))


    def test_b12_17_normalized_die_grid(self):
        for m in range(1, 9):
            with self.subTest(m=m):
                triples = [(a, b, m-a-b) for a in range(m+1)
                           for b in range(m-a+1)]
                values = set()
                for one, three, five in triples:
                    for two, four, six in triples:
                        rows = ((1, one), (3, three), (5, five),
                                (2, two), (4, four), (6, six))
                        d = sum(w for _, w in rows)
                        self.assertEqual(d, 2*m)
                        self.assertEqual(F(sum(w for x, w in rows if x % 2 == 0), d),
                                         F(1, 2))
                        p = F(sum(w for x, w in rows if x == 2), d)
                        self.assertEqual(p, F(two, 2*m))
                        values.add(p)
                self.assertEqual(values, {F(u, 2*m) for u in range(m+1)})
                for u in range(2*m+1):
                    self.assertEqual(F(u, 2*m) in values, u <= m)


    def test_b12_18_normalized_midpoint(self):
        source_rows = (((0, 1),), ((0, 0), (1, 3), (2, 5)),
                       ((2, 2), (2, 7), (3, 0)))
        for a in range(17):
            for b in range(17):
                target = F((a - b) ** 2, 4)
                for rows in source_rows:
                    with self.subTest(a=a, b=b, rows=rows):
                        midpoint_rows = tuple((a + b, w) for _, w in rows)
                        d = sum(w for _, w in midpoint_rows)
                        ea = F(sum(w * (x - 2*a)**2 for x, w in midpoint_rows), d)
                        eb = F(sum(w * (x - 2*b)**2 for x, w in midpoint_rows), d)
                        self.assertEqual(ea, (a-b)**2)
                        self.assertEqual(eb, (a-b)**2)
                        self.assertEqual(ea / 4, target)
                        self.assertEqual(eb / 4, target)
                        self.assertEqual((F(a+b, 2)-a)**2, target)
                        self.assertEqual((F(a+b, 2)-b)**2, target)
                        self.assertEqual(ea / 4, eb / 4)


    def test_b12_19_finite_squared_distance_bound(self):
        for a in range(7):
            for b in range(7):
                bound = F((a - b)**2, 4)
                for w0 in range(4):
                    for w1 in range(4):
                        for w2 in range(4):
                            rows = ((0, w0), (3, w1), (6, w2), (3, 0))
                            mass = sum(w for _, w in rows)
                            if mass == 0:
                                continue
                            def numerator(t):
                                return sum(w * (x - t)**2 for x, w in rows)
                            left = F(numerator(a), mass)
                            right = F(numerator(b), mass)
                            self.assertEqual(left * mass, numerator(a))
                            self.assertEqual(right * mass, numerator(b))
                            self.assertTrue(bound <= left or bound <= right)
                if (a + b) % 2 == 0:
                    midpoint = (a + b) // 2
                    self.assertEqual(F((midpoint-a)**2), bound)
                    self.assertEqual(F((midpoint-b)**2), bound)


    def test_b12_20_doubled_grid_squared_distance(self):
        for a in range(9):
            for b in range(9):
                target = F((a - b)**2, 4)
                self.assertEqual((2*a - 2*b)**2, 4*(a-b)**2)
                for w0 in range(4):
                    for w1 in range(4):
                        for w2 in range(4):
                            rows = ((0, w0), (1, w1), (9, w2), (1, 0))
                            mass = sum(w for _, w in rows)
                            if mass == 0:
                                continue
                            left = F(sum(w*(x-2*a)**2 for x, w in rows), 4*mass)
                            right = F(sum(w*(x-2*b)**2 for x, w in rows), 4*mass)
                            self.assertTrue(target <= left or target <= right)
                            middle = tuple((a+b, w) for _, w in rows)
                            self.assertEqual(F(sum(w*(x-2*a)**2 for x, w in middle), 4*mass), target)
                            self.assertEqual(F(sum(w*(x-2*b)**2 for x, w in middle), 4*mass), target)


    def test_b12_21_shared_absolute_distance(self):
        for a in range(7):
            for b in range(7):
                gap = abs(a-b)
                bound = F(gap, 2)
                for x in range(7):
                    self.assertLessEqual(gap, abs(x-a) + abs(x-b))
                for values in ((0,3,6), (6,0,3), (2,2,2)):
                    for w0 in range(4):
                        for w1 in range(4):
                            for w2 in range(4):
                                rows = ((0,w0), (1,w1), (2,w2), (1,0))
                                mass = sum(w for _, w in rows)
                                if mass == 0:
                                    continue
                                left = sum(w*abs(values[x]-a) for x,w in rows)
                                right = sum(w*abs(values[x]-b) for x,w in rows)
                                self.assertLessEqual(mass*gap, left+right)
                                self.assertTrue(bound <= F(left,mass) or bound <= F(right,mass))
                self.assertEqual(F(abs(a-a)+abs(b-a),2), bound)
                self.assertEqual(F(abs(a-b)+abs(b-b),2), bound)


    def test_b12_22_two_law_absolute_distance(self):
        from itertools import product
        vectors = tuple(product(range(3), repeat=3))
        weights = tuple(w for w in vectors if sum(w) > 0)
        checked = 0
        for p in weights:
            for q in weights:
                mp, mq = sum(p), sum(q)
                d = mp * mq
                left = tuple(w * mq for w in p)
                right = tuple(w * mp for w in q)
                overlap = sum(min(x, y) for x, y in zip(left, right))
                excess = sum(max(x-y, 0) for x, y in zip(left, right))
                self.assertEqual(overlap + excess, d)
                self.assertEqual(2*excess, sum(abs(x-y) for x,y in zip(left,right)))
                for f in vectors:
                    for a,b in product(range(3), repeat=2):
                        r = sum(w*abs(x-a) for w,x in zip(left,f))
                        s = sum(w*abs(x-b) for w,x in zip(right,f))
                        self.assertLessEqual(abs(a-b)*overlap, 2*max(r,s))
                        checked += 1
        self.assertEqual(checked, 164268)

        def quantities(p, q, f, a, b):
            def masses(rows):
                c = Counter()
                for x,w in rows:
                    c[x] += w
                total = sum(c.values())
                return {x:F(w,total) for x,w in c.items()}
            p, q = masses(p), masses(q)
            keys = p.keys() | q.keys()
            tv = sum(abs(p.get(x,0)-q.get(x,0)) for x in keys)/2
            overlap = sum(min(p.get(x,0),q.get(x,0)) for x in keys)
            r = sum(w*abs(f[x]-a) for x,w in p.items())
            s = sum(w*abs(f[x]-b) for x,w in q.items())
            self.assertEqual(overlap, 1-tv)
            bound = F(abs(a-b),2)*overlap
            self.assertLessEqual(bound, max(r,s))
            return tv,r,s,bound

        p = ((0,1),(1,1))
        q = ((0,1),(2,1))
        f = (2,0,4,0)
        self.assertEqual(quantities(p,q,f,0,4), (F(1,2),1,1,1))
        self.assertEqual(quantities(p,p,(2,2,4,0),0,4), (0,2,2,2))
        self.assertEqual(quantities(((1,3),(0,0)),((2,1),(0,0)),f,0,4), (1,0,0,0))
        self.assertEqual(quantities(p,q,f,2,2), (F(1,2),1,1,0))
        self.assertEqual(quantities(((0,1),(0,1),(1,2),(3,0)),((0,1),(2,2)),f,0,4),
                         (F(2,3),1,F(2,3),F(2,3)))
        base = quantities(p,q,f,0,4)
        for pp in (p, tuple(reversed(p)), ((0,3),(0,4),(1,7),(3,0))):
            for qq in (q, tuple(reversed(q)), ((2,5),(0,2),(0,3),(3,0))):
                self.assertEqual(quantities(pp,qq,f,0,4), base)


    def test_b12_24_rare_outlier(self):
        from itertools import product
        counts = [0, 0, 0, 0]
        for q in range(1, 9):
            d = q + 1
            for mu in range(1, 7):
                k = mu*d
                rows = ((0,q),(k,1))
                mean = sum(F(x*w,d) for x,w in rows)
                variance = sum(F(w,d)*(x-mean)**2 for x,w in rows)
                self.assertEqual(mean,mu)
                self.assertEqual(variance,mu*mu*q)
                counts[0] += 1
                for n in range(7):
                    words = tuple(product((0,k), repeat=n))
                    masses = {w:F(q**w.count(0),d**n) for w in words}
                    z = (0,)*n
                    self.assertEqual(sum(masses.values()),1)
                    self.assertEqual(masses[z],F(q**n,d**n))
                    tv = sum(abs(p-int(w==z)) for w,p in masses.items())/2
                    self.assertEqual(tv,1-masses[z])
                    self.assertLessEqual(tv,F(n,d))
                    counts[1] += 1
                    if n <= 3:
                        other = tuple(w for w in words if w != z)
                        for mask in range(1 << len(other)):
                            p = sum(masses[w] for j,w in enumerate(other) if (mask >> j)&1)
                            self.assertLessEqual(p,tv)
                            counts[2] += 1
        for n in range(21):
            for b in range(1,13):
                for a in range(1,b+1):
                    q = n*b+1
                    d = q+1
                    self.assertLessEqual(1-F(q,d)**n,F(n,d))
                    self.assertLess(F(n,d),F(a,b))
                    counts[3] += 1
        self.assertEqual(counts,[48,336,6672,1638])


    def test_b12_25_signed_scalar_intervals(self):
        from itertools import product
        counts = [0, 0, 0, 0, 0, 0, 0]
        classes = [0, 0, 0]
        for a, B in product(range(-8,9), range(6)):
            vals = {a-b for b in range(-B,B+1)}
            self.assertEqual(vals, set(range(a-B,a+B+1)))
            self.assertEqual(max(vals)-min(vals), 2*B)
            self.assertEqual(len(vals)==1, B==0)
            counts[0] += 1
            for t in range(-15,16):
                self.assertEqual(t in vals, a-B <= t <= a+B)
                counts[1] += 1
        for a,d,B,C in product(range(-8,9),range(-8,9),range(6),range(6)):
            bs = {b for b,c in product(range(-B,B+1),range(-C,C+1)) if b+c==d}
            vals = {a-b for b in bs}
            L,U = max(a-B,a-d-C),min(a+B,a-d+C)
            self.assertEqual(bs,set(range(max(-B,d-C),min(B,d+C)+1)))
            self.assertEqual(vals,set(range(L,U+1)))
            self.assertEqual(bool(vals), abs(d)<=B+C)
            self.assertEqual(not vals, L>U)
            counts[2] += 1
            if vals:
                self.assertEqual((min(vals),max(vals)),(L,U))
                self.assertEqual(U-L,min(2*B,2*C,B+C-abs(d)))
                self.assertEqual(len(vals)==1, B==0 or C==0 or abs(d)==B+C)
                classes[1 if L==U else 2] += 1
            else:
                classes[0] += 1
            for t in range(-15,16):
                self.assertEqual(t in vals,L<=t<=U)
                counts[3] += 1
            for t in vals:
                b,c = a-t,d-(a-t)
                self.assertEqual(t+b,a)
                self.assertEqual(b+c,d)
                self.assertLessEqual(abs(b),B)
                self.assertLessEqual(abs(c),C)
                counts[4] += 1
            if C==0:
                self.assertEqual(vals,{a-d} if abs(d)<=B else set())
                counts[5] += 1
            if B==0:
                self.assertEqual(vals,{a} if abs(d)<=C else set())
                counts[6] += 1
        self.assertEqual(counts,[102,3162,10404,322524,21862,1734,1734])
        self.assertEqual(classes,[3808,1955,4641])


    def test_b12_26_signed_midpoint(self):
        grid = tuple(range(-4,5))
        counts = [0]*10
        for mask in range(1,1<<len(grid)):
            vals = [x for i,x in enumerate(grid) if (mask>>i)&1]
            l,u = min(vals),max(vals)
            m,w = l+u,u-l
            counts[0] += 1
            counts[1] += int(len(vals)<u-l+1)
            counts[2] += int(l==u)
            counts[3] += int(m%2!=0)
            counts[4] += int(m not in [2*x for x in vals])
            self.assertEqual((abs(m-2*l),abs(m-2*u)),(w,w))
            counts[5] += 1
            for x in vals:
                self.assertLessEqual(abs(m-2*x),w)
                counts[6] += 1
            for c in range(-12,13):
                losses = [abs(c-2*x) for x in vals]
                worst = max(losses)
                self.assertEqual(worst,max(abs(c-2*l),abs(c-2*u)))
                self.assertLessEqual(w,worst)
                self.assertEqual(worst,w+abs(c-m))
                self.assertEqual(worst==w,c==m)
                counts[7] += 1
                counts[8] += len(vals)
                counts[9] += int(worst==w)
        self.assertEqual(counts,[511,466,9,224,363,511,2304,12775,57600,511])


    def test_b12_27_fixed_event_counterexamples(self):
        from fractions import Fraction as Q
        labels = ("a", "b", "neither")
        p98 = dict(zip(labels, (Q(1,20), Q(1,20), Q(18,20))))
        p99 = dict(zip(labels, (Q(9,200), Q(9,200), Q(182,200))))

        def probability(law, event):
            return sum((law[x] for x in event), Q(0))

        self.assertEqual(sum(p98.values()), 1)
        failures = ({"a"}, {"b"})
        for event in failures:
            self.assertEqual(probability(p98, event), Q(1,20))
            self.assertEqual(probability(p98, set(labels)-event), Q(19,20))
        intersection = failures[0] & failures[1]
        union = failures[0] | failures[1]
        self.assertEqual(probability(p98, intersection), 0)
        self.assertEqual(probability(p98, union), Q(1,10))
        self.assertEqual(probability(p98, set(labels)-union), Q(9,10))
        self.assertLess(probability(p98, set(labels)-union), Q(19,20))
        self.assertEqual(probability(p98, union),
                         sum(probability(p98, event) for event in failures))

        self.assertEqual(sum(p99.values()), 1)
        experts = ("a", "b")
        levels = {}
        crossings = {}
        for e in experts:
            for t in range(3):
                values = {x: Q(1) if t==0 else Q(21) if x==e else Q(11,191)
                          for x in labels}
                levels[e,t] = values
                self.assertTrue(all(v>0 for v in values.values()))
                self.assertEqual(sum(p99[x]*values[x] for x in labels), 1)
                self.assertEqual(sum(p99[x]*191*values[x] for x in labels),191)
                crossings[e,t] = {x for x in labels if values[x]>20}
                rate = probability(p99, crossings[e,t])
                self.assertEqual(rate, Q(0) if t==0 else Q(9,200))
                self.assertLess(rate, Q(1,20))
            self.assertEqual(levels[e,1], levels[e,2])
        for t in range(3):
            self.assertFalse(crossings["a",t] & crossings["b",t])
            avg = {x:(levels["a",t][x]+levels["b",t][x])/2 for x in labels}
            self.assertEqual(sum(p99[x]*avg[x] for x in labels), 1)
            self.assertTrue(all(v<20 for v in avg.values()))
            self.assertEqual(probability(p99,{x for x in labels if avg[x]>20}),0)
        # The comparison is confined to this fixed three-state fixture.
        winner = {x:"a" if levels["a",1][x]>=levels["b",1][x] else "b"
                  for x in labels}
        self.assertEqual(winner, {"a":"a", "b":"b", "neither":"a"})
        reported = {x:levels[winner[x],2][x] for x in labels}
        selected = {x for x in labels if reported[x]>20}
        self.assertEqual(selected,crossings["a",2] | crossings["b",2])
        self.assertEqual(probability(p99, selected), Q(9,100))
        self.assertGreater(probability(p99, selected), Q(1,20))


if __name__ == "__main__":
    unittest.main(verbosity=2)
