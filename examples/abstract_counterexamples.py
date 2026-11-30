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


if __name__ == "__main__":
    unittest.main(verbosity=2)
