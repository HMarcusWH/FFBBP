"""Numerical regressions for research diagnostics, replay and distance estimates."""
from fractions import Fraction
import math
import unittest

from ffbbp import Budget, Refusal, example_model
from ffbbp.fidelity import FidelityPlan, adaptive_analyze
from ffbbp.field import InferenceConfig
from ffbbp.geometry import fit_signatures, spatial_basis_model
from ffbbp.metrics import gaussian_crps, gospa
from ffbbp.observations import Scan
from ffbbp.privacy import EncryptedRecallClient, EncryptedRecallServer, PaillierPrivate


class DistanceError(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = PaillierPrivate.generate()

    def test_returned_bounds_cover_encoded_and_decoded_distances(self):
        for x, y, bound, scale in (
            (.1, -.2, .2, 10**18),
            (1.1, -1.7, 2., 10**18 + 63),
            (.25, -.25, .25, 2),
            (5e-324, 0., 5e-324, 10**300),
        ):
            with self.subTest(x=x, y=y, bound=bound, scale=scale):
                client = EncryptedRecallClient(self.key, 1, scale, bound)
                server = EncryptedRecallServer(self.key.public, [[y]], scale, bound)
                result = client.decrypt_scores(server.evaluate(client.query([x])), 1)
                exact = (Fraction(x) - Fraction(y)) ** 2
                encoded = Fraction(round(x * scale) - round(y * scale), scale) ** 2
                decoded = Fraction(result['squared_distances'][0])
                error = Fraction(result['quantization_distance_squared_error_bound'])
                self.assertLessEqual(abs(encoded - exact), error)
                self.assertLessEqual(abs(decoded - exact), error)

    def test_unrepresentable_decoded_range_refused_before_scoring(self):
        with self.assertRaises(Refusal):
            EncryptedRecallClient(self.key, 1, 1, 1e160)


class Escalation(unittest.TestCase):
    def test_existing_larger_hypothesis_allocation_is_preserved(self):
        scans = [Scan(t, float(t), 's', f'e{t}', ((.1,), (.25,))) for t in range(3)]
        run = adaptive_analyze(
            example_model(), scans, InferenceConfig(engine='finite'),
            Budget(max_hypotheses=16),
            plan=FidelityPlan(max_attempts=2, hypothesis_cap=1, local_mass_tolerance=1e-12))
        history = run['fidelity']['attempts']
        self.assertEqual([x['budget']['max_hypotheses'] for x in history], [16])
        self.assertEqual(run['fidelity']['status'], 'UNRESOLVED_COMPUTE_DIAGNOSTIC')

    def test_particle_cap_does_not_reverse_hypothesis_escalation(self):
        scans = [Scan(t, float(t), 's', f'e{t}', ((.1,), (.25,))) for t in range(2)]
        run = adaptive_analyze(
            example_model(), scans, InferenceConfig(engine='rbpf', particles=4),
            Budget(max_hypotheses=1),
            plan=FidelityPlan(max_attempts=2, particle_cap=1, local_mass_tolerance=0.))
        history = run['fidelity']['attempts']
        self.assertEqual([x['budget']['max_hypotheses'] for x in history], [1, 4])
        self.assertEqual([x['inference_config']['particles'] for x in history], [4, 4])


class NumericDomains(unittest.TestCase):
    def test_crps_point_mass_and_tiny_positive_scale(self):
        self.assertEqual(gaussian_crps(0., 0., 1.), 1.)
        self.assertEqual(gaussian_crps(0., 5e-324, 1.), 1.)
        self.assertAlmostEqual(gaussian_crps(0., 1., 0.), (math.sqrt(2) - 1) / math.sqrt(math.pi))
        for sigma in (-1., math.inf, math.nan):
            with self.subTest(sigma=sigma), self.assertRaises(Refusal):
                gaussian_crps(0., sigma, 1.)

    def test_gospa_finite_inputs(self):
        with self.assertRaises(Refusal):
            gospa([[math.inf]], [])
        with self.assertRaises(Refusal):
            gospa([], [], cutoff=math.nan)

    def test_signature_covariance_finite_before_and_after_propagation(self):
        rows = [dict(record_id=str(i), partition='TRAIN', features=[1.]) for i in range(3)]
        transform = fit_signatures(rows)
        for variance in (math.inf, 1e308):
            with self.subTest(variance=variance), self.assertRaises(Refusal):
                transform.transform([1.], [[variance]])
        with self.assertRaises(Refusal):
            fit_signatures(rows, clip=math.inf)

    def test_spatial_coordinates_finite(self):
        model = example_model()
        with self.assertRaises(Refusal):
            spatial_basis_model(model, [[math.inf]] * model.D, [[0.]])
