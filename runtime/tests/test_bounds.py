"""Fixed-domain arithmetic, numerical truth and explicit refusal regressions."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as Q
from itertools import combinations_with_replacement, product
from math import erf, sqrt
from unittest.mock import patch
import json
from pathlib import Path
import random
import unittest

from ffbbp import advance_bounds as b
from ffbbp import advance_bounds_pair as p
from ffbbp.common import NumericInconclusive, Refusal, canonical, digest
from ffbbp.u07_joint_reference import COModel, QuadraturePolicy, quadrature, solve
from scripts.u07_campaign import cases
from scripts.advance_bounds import ARTIFACT, run


class Arithmetic(unittest.TestCase):
    def contains(self, x, r):
        self.assertLessEqual(x[0], b.S*r)
        self.assertGreaterEqual(x[1], b.S*r)

    def test_signed_outward_rounding(self):
        rand = random.Random(127)
        for _ in range(500):
            a = Q(rand.randint(-1000,1000),rand.randint(1,100))
            c = Q(rand.randint(1,1000),rand.randint(1,100))
            aa,cc = b._ratio(a.numerator,a.denominator),b._ratio(c.numerator,c.denominator)
            self.contains(b._mul(aa,cc),a*c)
            self.contains(b._div(aa,cc),a/c)
            self.contains(b._shrink(aa,7),a/7)
            self.contains(b._mul(b._sqrt(cc), b._sqrt(cc)),c)
            self.contains(b._neg(aa), -a)

    def test_extrema_match_all_four_products(self):
        points = [-2*b.S, -b.S-1, -1, 0, 1, b.S+1, 2*b.S]
        inputs = list(combinations_with_replacement(points, 2))
        for x, y in product(inputs, repeat=2):
            products = [a*c for a, c in product(x, y)]
            lo, hi = min(products), max(products)
            self.assertEqual(b._extrema(x, y), (lo, hi))
            self.assertEqual(b._mul(x, y), (lo//b.S, -((-hi)//b.S)))

    def test_sum_rounds_only_after_accumulation(self):
        rand = random.Random(27464)
        for _ in range(500):
            xs = [tuple(sorted(rand.randint(-2*b.S,2*b.S) for _ in range(2))) for _ in range(20)]
            ys = [tuple(sorted(rand.randint(-2*b.S,2*b.S) for _ in range(2))) for _ in range(20)]
            terms = [[a*c for a, c in product(x, y)] for x, y in zip(xs, ys)]
            lo = sum(map(min, terms))
            hi = sum(map(max, terms))
            self.assertEqual(b._sum_products(xs, ys), (lo//b.S, -((-hi)//b.S)))

    def test_fused_horner_matches_unfused_rounding(self):
        rand = random.Random(20261212)
        limit = 128*b.S
        intervals = [(-limit,limit),(-limit,-limit),(limit,limit),(0,0),(-1,1)]
        for _ in range(500):
            intervals.append(tuple(sorted(rand.randint(-limit,limit) for _ in range(2))))
        for x in intervals:
            t = b._shrink(x, 256)
            v = b.ONE
            for j in range(42,0,-1):
                v = b._add(b.ONE, b._shrink(b._mul(v,t),j))
            v = b._expand(v,1)
            for _ in range(8):
                v = b._mul(v,v)
            self.assertEqual(b._exp(x),v)

    def test_coefficients_are_immutable_and_factor_local(self):
        x = b._ratio(1,32)
        count = b._count_coefficients(x, 'exact', 2)
        point = b._operator_coefficients(x,'point',.7,False)
        normal = b._gaussian(x,b._iv(.1),b._iv(.45))
        for row in [count, point, normal]:
            self.assertIsInstance(row,tuple)
            self.assertTrue(all(type(t) is tuple for t in row))
        self.assertIs(count,b._count_coefficients(x,'exact',2))
        self.assertIs(point,b._operator_coefficients(x,'point',.7,False))
        self.assertNotEqual(count,b._count_coefficients(x,'exact',5))
        self.assertNotEqual(point,b._operator_coefficients(x,'point',.7,True))
        self.assertNotEqual(point,b._operator_coefficients(x,'point',-.4,False))
        for cache in [b._gaussian,b._operator_coefficients,b._count_coefficients]:
            self.assertEqual(cache.cache_info().maxsize,2*b.PANELS)

    def test_tensor_symmetry_guard_and_full_grid_parity(self):
        # Original 512 x 512 computation, 16 pairs before expanding remainders.
        self.assertEqual(digest(p._integrals()),
                         '85185178cd9875026da29595ea8d37c202721aab52b090e687957affb706f825')
        axis = list(p._axis(True))
        axis[0] = axis[1]
        with patch.object(p,'_axis',return_value=iter(axis)), self.assertRaises(NumericInconclusive):
            p._symmetric_axis(True)

    def test_denominator_refusal(self):
        for v in [b.ZERO,(-1,1),(-5,-1)]:
            with self.assertRaises(NumericInconclusive):
                b._inv(v)

    def test_constants_and_exponential(self):
        self.contains(b.PI, Q('3.1415926535897932384626433832795028841971693993751'))
        self.contains(b._exp(b.ONE), Q('2.7182818284590452353602874713526624977572470937000'))
        self.contains(b._exp(b.ZERO), 1)
        self.assertLess(b._exp(b._iv(-80))[1], 2*10**13)
        self.assertLess(b._exp(b._iv(-79))[1], 6*10**13)
        with self.assertRaises(NumericInconclusive):
            b._exp(b._iv(129))

    def test_t5_centered_integral(self):
        # t=1 at the upper endpoint of the centered antiderivative.
        x = b._sqrt(b._iv(5))
        ref = b._add(b._ratio(1,4),b._div(b._ratio(2,3),b.PI))
        got = b._primitive(x,b.ONE)
        self.assertLessEqual(max(got[0],ref[0]),min(got[1],ref[1]))
        self.contains(b._primitive(b.ZERO,b.ONE),0)

    def test_shifted_rule_moments(self):
        points = p._rule()
        self.assertEqual(len(points),32)
        powers = [b.ONE for _ in points]
        for k in range(64):
            s = b._sum_products(powers, [w for x,w in points])
            self.contains(s, Q(1,k+1))
            self.assertLess(s[1]-s[0], b.S//10**18)
            powers = [b._mul(v,x) for v,(x,w) in zip(powers,points)]

    def test_explicit_tensor_tail(self):
        # Cauchy--Schwarz: 4 * (4 exp(-79)) < (10^-16)^2.
        self.assertLess(16*b._exp(b._iv(-79))[1], b.S//10**32)


class Bounded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.m, policy = cases()[6]
        cls.result = solve(cls.m,policy)
        cls.cert = b.certify(cls.m,cls.result)

    def test_all_eleven_frozen_targets(self):
        computed = run()
        stored = json.loads(ARTIFACT.read_text())
        self.assertEqual(canonical(computed),canonical(stored))
        self.assertEqual(len(stored['cases']),11)
        axes=[]
        for row in stored['cases'].values():
            c = row['enclosure']
            self.assertFalse(row['estimate']['certified_total_error'])
            self.assertGreater(Q(c['evidence_interval'][0]),0)
            for k in ('mean_error_upper','variance_error_upper','log_evidence_error_upper'):
                self.assertLess(Q(c[k]),Q(1,50000))
            axes.extend(c['positive_axes'])
        self.assertEqual(len(axes),13)
        self.assertEqual(sum(r['diagnostics']['legacy_gate']=='OUTSIDE' for r in axes),12)
        # Rebuild the prior payload layout for an independent numeric regression.
        # The two changed certificate identifiers are compared in V2 above.
        legacy = deepcopy(computed['cases'])
        for row in legacy.values():
            old = row['estimate']
            old['positive_axis_probability_estimate'] = old.pop('diagnostics')['legacy_positive_node_sum']
            del old['positive_axes'], old['positive_axis_work']
            cert = row['enclosure']
            del cert['schema'], cert['result_digest']
            for axis in cert['positive_axes']:
                axis.update(axis.pop('diagnostics'))
        self.assertEqual(digest(legacy),
                         '7712be4609ffb85523d0c8b1a7ead98739ee240e87f0c953da878f2e0d4d3b20')
        for a in axes:
            l,u = map(Q,a['probability_interval'])
            self.assertTrue(0 <= l <= u <= 1)
            self.assertLessEqual(max(abs(Q(a['midpoint'])-x) for x in (l,u)), Q(a['midpoint_error_upper']))
            self.assertLess(Q(a['midpoint_error_upper']), Q(1,10**10))

    def test_default_and_explicit_diagnostics_are_separate(self):
        for _, model, policy in cases():
            result = solve(model, policy)
            self.assertEqual(result['schema'],'U07_JOINT_REFERENCE_RESULT_V2')
            summary = result['numerical_summary']
            check = b.certify if len(model.axes)==1 else p.certify_pair
            cert = check(model,result)
            self.assertEqual(summary['positive_axes'],cert['positive_axes'])
            self.assertNotIn('legacy',str((result,cert)))
            self.assertNotIn('positive_axis_probability_estimate',summary)
            self.assertEqual(summary['positive_axis_work'],
                             {'scalar_panels':256, 'tensor_pairs':0} if len(model.axes)==1
                             else {'scalar_panels':0, 'tensor_pairs':262144})
            self.assertTrue(all(a['use']=='SPLIT_INTERVAL_ONLY' for a in cert['positive_axes']))
            altered = deepcopy(result)
            altered['numerical_summary']['positive_axes'][-1]['midpoint'] = '0'
            with self.assertRaises(Refusal):
                check(model,altered)

    def test_discontinuous_statistic(self):
        _,m,policy = cases()[6]
        audited = solve(m, policy, diagnostics=True)
        axis = b.certify(m,audited)['positive_axes'][0]
        diag = axis.pop('diagnostics')
        self.assertEqual(diag['legacy_gate'],'OUTSIDE')
        self.assertGreater(Q(diag['legacy_error_interval'][0]), Q('0.06566'))
        self.assertLess(Q(diag['legacy_error_interval'][1]), Q('0.06567'))
        self.assertTrue(Q('0.69178') < Q(axis['midpoint']) < Q('0.69179'))
        self.assertEqual(axis, self.cert['positive_axes'][0])
        self.assertLess(diag['legacy_estimate'],.65)
        self.assertGreater(Q(axis['probability_interval'][0]), Q('.65'))

    def test_missing_or_malformed_sign_data_refused(self):
        for bad in [None, [], [{'axis':0, 'use':'UNAVAILABLE'}], [float('nan')]]:
            result = deepcopy(self.result)
            result['numerical_summary']['positive_axes'] = bad
            with self.assertRaises(Refusal):
                b.certify(self.m,result)
        for bad in [None,{}, {'legacy_positive_node_sum':[True]}, {'legacy_positive_node_sum':[1.01]}]:
            result = deepcopy(self.result)
            result['numerical_summary']['diagnostics'] = bad
            with self.assertRaises(Refusal):
                b.certify(self.m,result)
        for bad in [0,'yes',None]:
            with self.assertRaises(Refusal):
                solve(self.m,diagnostics=bad)
            with self.assertRaises(Refusal):
                quadrature(self.m,32,diagnostics=bad)

    def test_unsupported_models_skip_sign_integration(self):
        unsupported = [replace(self.m,domain_id='OTHER'),replace(p.pair(True),mean=(.1,.1)),
                       COModel((0.,)*3,((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),('a','b','c'),())]
        with patch.object(p, '_integrals',side_effect=AssertionError), patch.object(
                b,'_enclose',side_effect=AssertionError):
            for m, policy in zip(unsupported, [cases()[6][2],cases()[10][2],QuadraturePolicy(8,9)]):
                summary = solve(m,policy)['numerical_summary']
                self.assertEqual(summary['positive_axes'],
                                 [dict(axis=i,use='UNAVAILABLE') for i in range(len(m.axes))])
                self.assertEqual(summary['positive_axis_work'],dict(scalar_panels=0,tensor_pairs=0))
                self.assertNotIn('diagnostics',summary)

    def test_analytic_prior_and_odd_order(self):
        m = replace(self.m,factors=())
        target = Q(.5*(1+erf(.1/sqrt(.9))))
        single = quadrature(m,48)
        summary = solve(m)['numerical_summary']
        self.assertNotIn('diagnostics',single)
        self.assertEqual(single['positive_axes'],summary['positive_axes'])
        low, high = map(Q,summary['positive_axes'][0]['probability_interval'])
        self.assertTrue(low <= target <= high)
        self.assertGreater(low,Q('.559'))
        symmetric = replace(cases()[8][1],factors=())
        odd = solve(symmetric,QuadraturePolicy(8,9),diagnostics=True)['numerical_summary']
        self.assertLess(odd['diagnostics']['legacy_positive_node_sum'][0],.30)
        low, high = map(Q,odd['positive_axes'][0]['probability_interval'])
        self.assertTrue(low <= Q(1,2) <= high)

    def test_sign_symmetry(self):
        _,m,policy = cases()[8]
        c = b.certify(m,solve(m,policy))
        for key,x in [('positive_probability_interval',Q(1,2)),('mean_interval',Q(0))]:
            self.assertTrue(Q(c[key][0]) <= x <= Q(c[key][1]))

    def test_unobserved_prior(self):
        m = replace(self.m,factors=())
        c = b.certify(m,solve(m))
        for k,value in [('mean_interval',.1),('variance_interval',.45),('evidence_interval',1)]:
            self.assertTrue(Q(c[k][0])<=Q(value)<=Q(c[k][1]))

    def test_shifted_solver_results_refuse(self):
        for key, new in [('posterior_mean_estimate',[.1]),
                         ('posterior_covariance_estimate',[[.5]]),
                         ('log_evidence_estimate',-10.)]:
            r = deepcopy(self.result)
            r['numerical_summary'][key] = new
            with self.assertRaises(NumericInconclusive):
                b.certify(self.m,r)

    def test_bad_input_shape(self):
        for i in [6,9]:
            _,m,policy = cases()[i]
            r = solve(m,policy)
            summary = r['numerical_summary']
            summary['posterior_mean_estimate'] = {x:'malformed' for x in summary['posterior_mean_estimate']}
            with self.assertRaises(Refusal):
                (b.certify if i==6 else p.certify_pair)(m,r)

    def test_cross_target_and_tamper(self):
        r = deepcopy(self.result)
        r['functional_target']['domain_id'] = 'another'
        with self.assertRaises(Refusal):
            b.certify(self.m,r)
        c = deepcopy(self.cert)
        c['mean_interval'][1]='0'
        with self.assertRaises(Refusal):
            b.verify(self.m,self.result,c)
        self.assertTrue(b.verify(self.m,self.result,self.cert))

    def test_profile_locked(self):
        c,o = self.m.factors
        for changes in [dict(domain_id='OTHER'),dict(factors=(replace(c,exposure=1.),o)),
                        dict(factors=(c,replace(o,df=7.))),
                        dict(factors=(c,replace(o,reading=3.00001))),
                        dict(factors=(replace(c,lower=11,upper=11),o))]:
            with self.assertRaises(Refusal):
                b._law(replace(self.m,**changes))
        with self.assertRaises(Refusal):
            p.certify_pair(replace(p.pair(True),mean=(.1,.1)), self.result)


if __name__ == '__main__':
    unittest.main()
