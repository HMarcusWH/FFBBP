"""Ordered, bounded evaluation of separate synthetic kernel hypotheses.

Each job retains its seed, smoothing results and provenance. Nothing pools or
weights the answers. Parallelism is opt-in. Configure BLAS threads separately.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context

from .advance_dynamic import Kernel, METHODS, infer, validate
from .common import BudgetExceeded, Refusal, digest


@dataclass(frozen=True)
class Hypothesis:
    kernel: Kernel
    seed: int
    method: str = 'TEMPORAL_GRAPH'
    particles: int = 256
    candidates: int = 3
    move: bool = True

    def cost(self, epochs):
        if (type(self.kernel) is not Kernel or type(self.method) is not str
                or self.method not in METHODS or type(self.move) is not bool):
            raise Refusal('hypothesis configuration')
        for n, low, high in ((self.seed, 0, 2**32-1), (self.particles, 8, 4096),
                             (self.candidates, 1, 8)):
            if type(n) is not int or not low <= n <= high:
                raise BudgetExceeded('invalid batch contract')
        return epochs*self.particles*(self.candidates + int(self.move))


def _solve(job):
    model, epochs, h, draws = job
    result = infer(model, epochs, kernel=h.kernel, seed=h.seed, particles=h.particles,
                   candidates=h.candidates, method=h.method, move=h.move, max_draws=draws,
                   max_evaluations=h.cost(len(epochs)))
    if result['work']['target_evaluations'] != h.cost(len(epochs)):
        raise Refusal('batch work disagreement')
    return {'hypothesis_digest': digest(h), 'result': result}


def evaluate_hypotheses(model, epochs, hypotheses, *, max_evaluations, workers=1,
                        max_draws_per_job=1000000, role='SYNTHETIC_DEVELOPMENT'):
    """Admit the complete batch before dispatch. A failed trial fails the batch."""
    if type(hypotheses) not in (tuple, list) or not 1 <= len(hypotheses) <= 64:
        raise BudgetExceeded('one to 64 trials')
    if type(epochs) not in (tuple, list) or not 1 <= len(epochs) <= 4:
        raise Refusal('bounded epochs')
    epochs, hypotheses = tuple(epochs), tuple(hypotheses)
    for n, limit in ((workers, 4), (max_evaluations, 1000000), (max_draws_per_job, 2000000)):
        if type(n) is not int or not 1 <= n <= limit:
            raise BudgetExceeded('batch limits')
    cost = 0
    for h in hypotheses:
        if type(h) is not Hypothesis:
            raise Refusal('require frozen hypotheses')
        cost += h.cost(len(epochs))
        validate(model, epochs, h.kernel, role)
    if cost > max_evaluations:
        raise BudgetExceeded('aggregate likelihood budget')
    ids = tuple(map(digest, hypotheses))
    if len(set(ids)) != len(ids):
        raise Refusal('duplicate trial')
    tasks = [(model, epochs, h, max_draws_per_job) for h in hypotheses]
    if workers == 1 or len(tasks) == 1:
        answers = list(map(_solve, tasks))
    else:
        with ProcessPoolExecutor(max_workers=min(workers, len(tasks)),
                                 mp_context=get_context('spawn')) as pool:
            answers = list(pool.map(_solve, tasks, chunksize=1))
    if tuple(x['hypothesis_digest'] for x in answers) != ids:
        raise Refusal('trial order mismatch')
    return dict(schema='PRIVATE_ORDERED_HYPOTHESES_1', observations_sha256=digest(epochs),
                target_evaluations=cost, draw_cap=max_draws_per_job*len(answers),
                results=answers, release='DENY_FULL_RELEASE', synthetic_only=True)
