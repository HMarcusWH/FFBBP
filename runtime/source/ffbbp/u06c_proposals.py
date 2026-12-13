"""U06-C proposal kernels for the unchanged U05 joint laws.

Finite: complete B016 (world,event) support, q with a positive support floor.
Continuous: normalized defensive mixture over the entire B017 W vector;
all other stages retain the original kernels. Densities are with respect to
Lebesgue measure on the live W coordinates, not a categorical approximation.
These are numerical research algorithms, not interval or scientific certificates.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
import math
import random
from typing import Any

from .common import BudgetExceeded, NumericInconclusive, Refusal, digest
from .continuous_influence import _base_stub, _beta_logpdf
from .continuous_influence_smc import ContinuousTransitionSampler
from .u05_joint import JointEpoch, JointPopulationModel, joint_likelihood
from .u06b_u05_bridge import normalized_proposal_from_logits
from .variable_group import _choice


@dataclass(frozen=True)
class ProposalSpec:
    """Frozen algorithm parameters; none changes the physical model digest."""
    finite_kind: str = 'LIKELIHOOD_GUIDED'
    guide_strength: float = 0.75
    uniform_floor: float = 0.05
    continuous_strength: float = 2.0
    continuous_mean: tuple[float, float] = (0.65, 0.55)
    defensive_mass: float = 0.25
    graph_seed: int = 17
    max_transition_terms: int = 2000
    max_enumerated_terms: int = 1_000_000
    max_cached_parents: int = 1000

    def __post_init__(self):
        if self.finite_kind not in ('PRIOR', 'LIKELIHOOD_GUIDED', 'NATIVE_PYG_RESEARCH'):
            raise Refusal('U06C unknown finite proposal')
        for name, lo, hi in (('guide_strength', 0., 2.), ('uniform_floor', .001, .5),
                             ('continuous_strength', 0., 20.), ('defensive_mass', .05, .95)):
            value = getattr(self, name)
            if type(value) not in (int, float) or not math.isfinite(value) or not lo <= value <= hi:
                raise Refusal('U06C invalid '+name)
            object.__setattr__(self, name, float(value))
        if not isinstance(self.continuous_mean, (tuple, list)) or len(self.continuous_mean) != 2:
            raise Refusal('U06C requires two continuous proposal means')
        if any(type(x) not in (int, float) or not math.isfinite(x) or not .05 <= x <= .95
               for x in self.continuous_mean):
            raise Refusal('U06C continuous mean outside support contract')
        object.__setattr__(self, 'continuous_mean', tuple(float(x) for x in self.continuous_mean))
        for name, lo, hi in (('graph_seed', 0, 2**32-1), ('max_transition_terms', 1, 2000),
                             ('max_enumerated_terms', 1, 10_000_000), ('max_cached_parents', 1, 10000)):
            v = getattr(self, name)
            if type(v) is not int or not lo <= v <= hi:
                raise Refusal('U06C invalid '+name)

    @property
    def proposal_digest(self):
        return digest(asdict(self))


def beta_vector_log_densities(weights, shapes, *, strength, means, defensive_mass):
    """Return log p_W and log q_W for one shared mixture selector.

    q_W = alpha * product Beta(a,b) + (1-alpha) * product Beta(a+s*m,b+s*(1-m)).
    The same old-state-dependent shapes define p_W on births and survivors.
    Direct W coordinates: identity map, Jacobian 1. Empty population: mass 1.
    """
    spec = ProposalSpec(continuous_strength=strength, continuous_mean=means,
                        defensive_mass=defensive_mass)
    if not isinstance(weights, (tuple, list)) or not isinstance(shapes, (tuple, list)) or len(weights) != len(shapes):
        raise Refusal('U06C W/density shape mismatch')
    if len(weights) > 12:
        raise Refusal('U06C continuous density dimension cap')
    pterms = []; qterms = []
    for w, row in zip(weights, shapes):
        if not isinstance(w, (tuple, list)) or len(w) != 2 or not isinstance(row, (tuple, list)) or len(row) != 2:
            raise Refusal('U06C two-coordinate Beta density required')
        for j, (x, ab) in enumerate(zip(w, row)):
            if not isinstance(ab, (tuple, list)) or len(ab) != 2:
                raise Refusal('U06C Beta shape pair')
            a, b = ab
            if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0. or v > 100. for v in (a, b)):
                raise Refusal('U06C unsupported Beta shapes')
            if type(x) not in (int, float) or not math.isfinite(x) or not 0. < x < 1.:
                raise Refusal('U06C W must be interior')
            pterms.append(_beta_logpdf(x, a, b))
            qterms.append(_beta_logpdf(x, a+spec.continuous_strength*spec.continuous_mean[j],
                                       b+spec.continuous_strength*(1.-spec.continuous_mean[j])))
    lp = math.fsum(pterms)
    if spec.continuous_strength == 0. or not weights:
        return lp, lp
    lq = math.fsum(qterms)
    u = math.log(spec.defensive_mass)+lp
    v = math.log1p(-spec.defensive_mass)+lq
    peak = max(u, v)
    mixed = peak+math.log(math.exp(u-peak)+math.exp(v-peak))
    if not all(math.isfinite(x) for x in (lp, mixed)):
        raise NumericInconclusive('U06C nonfinite density')
    return lp, mixed


class FiniteProposalSampler:
    """Complete one-step supports cached per old world and current source epoch.

    CoupledGroupFilter supplies ancestors from the previous filtered weights.
    No per-ancestor normalization of L*p/q is performed by this sampler.
    """
    def __init__(self, model, *, spec, seed, event_boost=1.):
        if not isinstance(model, JointPopulationModel) or model.continuous:
            raise Refusal('U06C finite sampler requires B016')
        if not isinstance(spec, ProposalSpec):
            raise Refusal('U06C frozen proposal spec required')
        if type(event_boost) not in (int, float) or not math.isfinite(event_boost) or not 0. < event_boost <= 100.:
            raise Refusal('U06C invalid event boost')
        self.joint = model; self.spec = spec; self.event_boost = float(event_boost)
        self.rng = random.Random(seed)
        self.spatial_draws = 0; self.spatial_accepted = 0
        self.epoch = None; self.cache = {}
        self.enumerated_terms = 0; self.guide_likelihood_evaluations = 0
        self.proposal_draws = 0; self.native_calls = 0

    def set_epoch(self, epoch):
        self.joint.validate_epoch(epoch)
        self.epoch = epoch
        self.cache = {}

    def support(self, old):
        if self.epoch is None:
            raise Refusal('U06C epoch must be bound before proposing')
        self.joint.group.validate_world(old)
        if old in self.cache:
            return self.cache[old]
        if len(self.cache) >= self.spec.max_cached_parents:
            raise BudgetExceeded('U06C cached-parent work cap')
        states = tuple(self.joint.group.transition_events(old, max_terms=self.spec.max_transition_terms))
        if not states or len(states) > self.spec.max_transition_terms:
            raise BudgetExceeded('U06C transition support cap')
        if self.enumerated_terms+len(states) > self.spec.max_enumerated_terms:
            raise BudgetExceeded('U06C cumulative enumeration work cap')
        if any(not math.isfinite(float(p)) or p < 0. for _, _, p in states):
            raise Refusal('U06C invalid original transition mass')
        # Only exactly zero model mass is removed; no positive tail is pruned.
        states = tuple((s, e, float(p)) for s, e, p in states if p > 0.)
        total = math.fsum(p for _, _, p in states)
        if not math.isclose(total, 1., rel_tol=0., abs_tol=2e-10):
            raise Refusal('U06C incomplete original transition law')
        scores = [0.]*len(states)
        if self.spec.finite_kind == 'LIKELIHOOD_GUIDED':
            for i, (s, _, _) in enumerate(states):
                likelihood = joint_likelihood(self.joint, s, self.epoch)
                # Clip ONLY the guide, never the target likelihood or its weights.
                scores[i] = self.spec.guide_strength*max(-30., min(30., math.log(likelihood) if likelihood > 0. else -30.))
            self.guide_likelihood_evaluations += len(states)
        elif self.spec.finite_kind == 'NATIVE_PYG_RESEARCH':
            # Enter the same transactional refusal path on CPU-only installs
            # that omit Torch itself or lack the native shared libraries.
            try:
                import torch
            except (ImportError, OSError) as exc:
                raise Refusal('native PyG environment missing') from exc
            from .u06b_native_adapters import native_pyg_logits
            # The inherited adapter seeds Torch; contain that side effect locally.
            with torch.random.fork_rng(devices=[]):
                result = native_pyg_logits(self.joint, [s for s, _, _ in states],
                          seed=self.spec.graph_seed, allow_untrained_research=True)
            scores = [self.spec.guide_strength*x for x in result['graph_logits']]
            self.native_calls += 1
        logits = [math.log(p)+score+(math.log(self.event_boost) if e != 'STAY' else 0.)
                  for (_, e, p), score in zip(states, scores)]
        q = tuple(normalized_proposal_from_logits(logits, uniform_floor=self.spec.uniform_floor))
        self.enumerated_terms += len(states)
        value = (states, q)
        self.cache[old] = value
        return value

    def sample(self, old):
        states, q = self.support(old)
        i = _choice(self.rng, q)
        state, event, p = states[i]
        self.proposal_draws += 1
        return state, event, math.log(p)-math.log(q[i])

    def work(self):
        return {'transition_terms_enumerated': self.enumerated_terms,
                'guide_likelihood_evaluations': self.guide_likelihood_evaluations,
                'proposal_draws': self.proposal_draws, 'native_graph_calls': self.native_calls,
                'spatial_rejection_draws': 0}


class ContinuousProposalSampler(ContinuousTransitionSampler):
    """Original discrete/Gibbs laws plus normalized, density-corrected W mixture."""
    def __init__(self, model, *, spec, seed, event_boost=1., max_stage_draws=10000, max_total_draws=1_000_000):
        if not isinstance(spec, ProposalSpec):
            raise Refusal('U06C frozen proposal spec required')
        super().__init__(model, seed=seed, event_boost=event_boost,
                         max_stage_draws=max_stage_draws, max_total_draws=max_total_draws)
        self.spec = spec; self.proposal_draws = 0; self.beta_coordinates = 0
        self.epoch = None

    def set_epoch(self, epoch):
        if not isinstance(epoch, JointEpoch):
            raise Refusal('U06C typed epoch required')
        self.epoch = epoch

    def sample(self, old):
        m = self.model; m.validate_world(old); b = m.base
        field = _choice(self.rng, b.field_initial if old is None else b.field_transition[old[0]])
        populations = b.population_kernel(_base_stub(m, old))
        survivors, nnew, _ = populations[_choice(self.rng, [p for s, k, p in populations])]
        nextid = 0 if old is None else old[1]
        ids = tuple(sorted(survivors+tuple(range(nextid, nextid+nnew))))
        groups = b.group_kernel(_base_stub(m, old), ids)
        tilted = [p*(self.event_boost if e != 'STAY' else 1.) for e, g, p in groups]
        tilt_total = math.fsum(tilted)
        event, part, _ = groups[_choice(self.rng, tilted)]
        event_ratio = math.log(tilt_total)-(math.log(self.event_boost) if event != 'STAY' else 0.)
        shapes = tuple(m.influence_shapes(old, i) for i in ids)
        strength = self.spec.continuous_strength
        # Zero tilt is intentionally bit-for-bit compatible with the base sampler.
        use_tilt = bool(ids) and strength > 0. and self.rng.random() >= self.spec.defensive_mass
        draw_shapes = tuple(tuple((a+(strength*self.spec.continuous_mean[j] if use_tilt else 0.),
                                    c+(strength*(1.-self.spec.continuous_mean[j]) if use_tilt else 0.))
                                   for j, (a, c) in enumerate(row)) for row in shapes)
        weights = tuple(tuple(self.rng.betavariate(a, c) for a, c in row) for row in draw_shapes)
        if any(not 0. < x < 1. for row in weights for x in row):
            raise NumericInconclusive('U06C Beta sample reached boundary')
        lp, lq = beta_vector_log_densities(weights, shapes, strength=strength,
                    means=self.spec.continuous_mean, defensive_mass=self.spec.defensive_mass)
        previous = {} if old is None else {i:s for i,s,_ in old[2]}
        bases = tuple(b.motion_transition[previous[i]] if i in previous else b.birth_site for i in ids)
        high = sum(abs(b.field_motion_gain*m.response(field, w)) for w in weights)
        high += max(0., b.group_motion_coupling, b.nongroup_motion_coupling)*len(ids)*(len(ids)-1)/2
        sites = () if not ids else None
        for _ in range(self.max_stage_draws) if ids else ():
            if self.spatial_draws >= self.max_total_draws:
                raise BudgetExceeded('U06C cumulative original Gibbs sampling cap')
            self.spatial_draws += 1
            positions = tuple(_choice(self.rng, row) for row in bases)
            score = m.spatial_log_score(old, ids, positions, part, field, weights)
            base_score = math.fsum(math.log(row[k]) for row,k in zip(bases, positions))
            if self.rng.random() < math.exp(min(0., score-base_score-high)):
                sites = positions; self.spatial_accepted += 1; break
        if sites is None:
            raise BudgetExceeded('U06C original Gibbs stage cap')
        world = (field, nextid+nnew, tuple((i,s,w) for i,s,w in zip(ids,sites,weights)), part)
        m.validate_world(world)
        self.proposal_draws += 1; self.beta_coordinates += 2*len(ids)
        return world, event, event_ratio+(lp-lq)

    def work(self):
        return {'proposal_draws': self.proposal_draws, 'beta_coordinates_sampled': self.beta_coordinates,
                'spatial_rejection_draws': self.spatial_draws,
                'spatial_accepted': self.spatial_accepted,
                'continuous_target_over_proposal_bound': 1./self.spec.defensive_mass,
                'bound_excludes_discrete_event_ratio_and_observation_likelihood': True}
