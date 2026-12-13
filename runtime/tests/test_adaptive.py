"""Small exact checks for the adaptive study. The full numerical replay is opt-in."""
from copy import deepcopy
from fractions import Fraction as Q
import json
from pathlib import Path
import unittest

from ffbbp import advance_adaptive as study


class AdaptiveGeometry(unittest.TestCase):
    def test_strict_budget_includes_parents(self):
        for limit in (False, 5832., 5831, 12001, '12000', None):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                study._budget(limit)
        for limit, splits in ((5832, 0), (5833, 0), (5834, 1), (11999, 3083), (12000, 3084)):
            self.assertEqual(study._budget(limit), splits)
            self.assertLessEqual(study.BASE + 2*splits, limit)
        for workers in (True, 1.0, 0, 5):
            with self.subTest(workers=workers), self.assertRaisesRegex(ValueError, 'worker'):
                study.run('.', workers=workers)

    def test_partition_coverage_and_no_dropped_mass(self):
        boxes = study._grid(study.fixed.sources())
        self.assertEqual(len(set(boxes)), 5832)
        for k in range(3):
            edges = sorted({box[k] for box in boxes})
            self.assertEqual(len(edges), 18)
            self.assertEqual((edges[0][0], edges[-1][1]), (-8., 8.))
            self.assertTrue(all(u[1] == v[0] for u, v in zip(edges, edges[1:])))
            for box in boxes[::149]:
                a, b = box[k]
                left, right = study._split(box, k, (a+b)/2)
                self.assertEqual(left[k][1], right[k][0])
                self.assertEqual((left[k][0], right[k][1]), (a, b))
                self.assertEqual(left[:k]+left[k+1:], box[:k]+box[k+1:])
                self.assertEqual(right[:k]+right[k+1:], box[:k]+box[k+1:])
        self.assertEqual(study._geometry(boxes), study._geometry(reversed(boxes)))

    def test_invalid_cut_or_duplicate_refused(self):
        box = ((-1., 1.),)*3
        for axis, cut in ((-1, 0.), (3, 0.), (True, 0.), (0, 1.), (0, -1.),
                          (2, float('nan')), (2, float('inf'))):
            with self.subTest(axis=axis, cut=cut), self.assertRaises(ValueError):
                study._split(box, axis, cut)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            study._batch(None, [box, box], 1)

    def test_ratio_rounds_outward_and_requires_positive_denominator(self):
        bounds = ((Q(3), Q(4)), (Q(1), Q(1)), (Q(-1), Q(-1)), (Q(-1), Q(1)))
        tail = [Q(1)] * 4
        pairs = study._posterior({0: (0, bounds)}, tail)
        expected = ((3, 5), (0, Q(2, 3)), (Q(-2, 3), 0), (Q(-2, 3), Q(2, 3)))
        for row, (lower, upper) in zip(pairs, expected):
            lo, hi = study._pair(row)
            self.assertLessEqual(lo, lower)
            self.assertGreaterEqual(hi, upper)
            self.assertLess(hi - lo - (upper-lower), Q(1, 10**58))
        with self.assertRaisesRegex(ValueError, 'strictly positive'):
            study._posterior({0: (0, ((Q(0), Q(1)),) + bounds[1:])}, tail)

    def test_no_nonfinite_reversed_or_huge_endpoints(self):
        for row in (['1', '0'], ['NaN', '1'], ['0', '1e1000'], [0, 1], ['0']):
            with self.subTest(row=row), self.assertRaises(ValueError):
                study._pair(row)


class AdaptiveReceipt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((Path(__file__).resolve().parents[1] /
                                 'records/adaptive.json').read_bytes())

    def test_saved_enclosures_and_budget(self):
        summary = study.validate(self.result)
        self.assertEqual(self.result['evaluations'], 12000)
        self.assertEqual(self.result['final_boxes'], 8916)
        self.assertEqual(self.result['splits_by_axis'], [1305, 1224, 555])
        self.assertEqual(self.result['grid_sha256'],
                         '68db7401d3f8f68d41d13e3780d5784c84e87ff35e8fe18c24e8299e673aa47d')
        self.assertEqual(summary['mean_signs'], ['UNRESOLVED', 'POSITIVE', 'UNRESOLVED'])
        for row in summary['widths']:
            self.assertLess(Q(row['refined']), Q(row['initial']))

    def test_mutated_control_and_geometry_accounting(self):
        for key, value in (('initial_boxes', 5832.), ('evaluations', 12001),
                           ('final_boxes', 12000), ('archive_sha256', '1'*64),
                           ('grid_sha256', 'bad'), ('splits_by_axis', [True, 3083, 0]),
                           ('formal_proof', 0), ('independent_review', True),
                           ('programme_release', 'GO')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                study.validate({**self.result, key: value})

    def test_saved_tail_or_intervals_must_be_consistent(self):
        for field in ('tail', 'initial', 'refined'):
            row = deepcopy(self.result)
            if field == 'tail':
                row[field]['bounds'][0] = '0'
            else:
                row[field][1] = ['8', '9']
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.validate(row)


if __name__ == '__main__':
    unittest.main()
