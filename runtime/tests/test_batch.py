import unittest
from unittest.mock import patch
from ffbbp.advance_dynamic import demo_model, Kernel, infer, synthetic_epoch
from ffbbp.advance_batch import Hypothesis, evaluate_hypotheses
from ffbbp.common import Refusal, BudgetExceeded, canonical


class Batch(unittest.TestCase):
    def setUp(self):
        self.model = demo_model(continuous=False)
        self.epochs = [synthetic_epoch(0), synthetic_epoch(1)]
        self.jobs = [Hypothesis(Kernel(seconds=t), 900+t, particles=16) for t in (1, 2, 3)]

    def test_equal_with_spawn_and_individual(self):
        one, two = [evaluate_hypotheses(self.model, self.epochs, self.jobs,
                    max_evaluations=384, workers=n) for n in (1, 2)]
        self.assertEqual(canonical(one), canonical(two))
        self.assertEqual(one['target_evaluations'], 384)
        for job, answer in zip(self.jobs, two['results'], strict=True):
            self.assertEqual(canonical(answer['result']), canonical(infer(
                self.model, self.epochs, kernel=job.kernel, seed=job.seed, particles=16,
                max_evaluations=128)))

    def test_aggregate_refused_before_scheduling(self):
        with patch('ffbbp.advance_batch.ProcessPoolExecutor') as dispatch:
            for opts in (dict(max_evaluations=383),dict(workers=True),dict(workers=5),
                         dict(max_draws_per_job=0),dict(role='unsupported')):
                with self.assertRaises(Refusal):
                    evaluate_hypotheses(self.model, self.epochs, self.jobs,
                                        **{**dict(workers=2,max_evaluations=384),**opts})
            dispatch.assert_not_called()

    def test_failed_trial_never_returns_subset(self):
        with self.assertRaises(BudgetExceeded):
            evaluate_hypotheses(self.model,self.epochs,self.jobs,max_evaluations=384,
                                max_draws_per_job=1)

    def test_invalid_jobs(self):
        for jobs in ([], self.jobs*2, self.jobs*22, [None],
                     [Hypothesis(Kernel(), True)], [Hypothesis(Kernel(), 1, method='OTHER')]):
            with self.assertRaises(Refusal):
                evaluate_hypotheses(self.model,self.epochs,jobs,max_evaluations=1000)
