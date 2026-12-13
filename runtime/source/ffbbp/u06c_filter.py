"""Multi-epoch importance proposals in the actual unchanged U05 particle owner.

Reuses the U05 likelihood, resampling/update, retained genealogy and smoother.
A proposal is algorithm state; no proposal score becomes a source factor.
"""
from __future__ import annotations
from dataclasses import asdict, replace
import copy
from .common import Refusal, digest
from .multisensor_group import PhysicalEpoch, ObservationOpportunity
from .u05_joint import JointPopulationModel, CountOpportunity, OperatorOpportunity
from .u05_joint_smc import CoupledGroupFilter
from .u06c_proposals import ProposalSpec, FiniteProposalSampler, ContinuousProposalSampler


class CorrectedCoupledGroupFilter(CoupledGroupFilter):
    def __init__(self, model, *, proposal=None, **kwargs):
        super().__init__(model, **kwargs)
        self.proposal = proposal if proposal is not None else ProposalSpec()
        if not isinstance(self.proposal, ProposalSpec):
            raise Refusal('U06C frozen ProposalSpec required')
        if model.continuous and self.proposal.finite_kind == 'NATIVE_PYG_RESEARCH':
            raise Refusal('U06C native finite graph scores are not a B017 density')
        if model.continuous:
            self.sampler = ContinuousProposalSampler(model.group, spec=self.proposal, seed=self.seed,
                event_boost=self.event_boost, max_stage_draws=self.max_stage_draws,
                max_total_draws=self.max_total_draws)
        else:
            self.sampler = FiniteProposalSampler(model, spec=self.proposal, seed=self.seed,
                                                event_boost=self.event_boost)

    def update(self, epoch):
        # Save additional proposal/cache/work state, which the base filter does
        # not know about. Frozen models/specifications need not be deep copied.
        protected = {'joint', 'model', 'spec', 'rng'}
        saved = {k: copy.deepcopy(v) for k,v in vars(self.sampler).items() if k not in protected}
        rng_state = self.sampler.rng.getstate()
        before = len(self.epochs)
        try:
            self.sampler.set_epoch(epoch)
            increment = super().update(epoch)
            if len(self.epochs) == before:  # exact idempotent replay: no cache/work changes
                for k,v in saved.items(): setattr(self.sampler, k, v)
                self.sampler.rng.setstate(rng_state)
            else:
                self.trace[-1]['proposal_digest'] = self.proposal.proposal_digest
                self.trace[-1]['proposal_work'] = self.sampler.work()
            return increment
        except Exception:
            for k in set(vars(self.sampler))-protected-set(saved): delattr(self.sampler, k)
            for k,v in saved.items(): setattr(self.sampler, k, v)
            self.sampler.rng.setstate(rng_state)
            raise

    def correct(self, source_id, event_id, replacement, *, lag=2):
        """Full clean replay using the SAME frozen proposal, not its defaults.

        Replay failure leaves the original posterior, factors, random state and
        work counters unchanged. Corrections invalidate the source-bound guide.
        """
        if type(lag) is not int or lag < 0:
            raise Refusal('U06C invalid correction lag')
        key = (source_id, event_id)
        if key not in self.factors:
            raise Refusal('U06C correction key absent')
        if not isinstance(replacement, (ObservationOpportunity, CountOpportunity, OperatorOpportunity)):
            raise Refusal('U06C typed replacement required')
        oldrev, oldhash, at = self.factors[key]
        if (replacement.source_id, replacement.event_id) != key:
            raise Refusal('U06C source identity changed')
        if replacement.revision == oldrev and replacement.factor_digest == oldhash: return False
        if replacement.revision <= oldrev: raise Refusal('U06C stale revision')
        if len(self.epochs)-1-at > lag: raise Refusal('U06C revision beyond lag')
        epochs = list(self.epochs)
        ep = epochs[at]
        if key == (ep.c.source_id, ep.c.event_id):
            if not isinstance(replacement, CountOpportunity): raise Refusal('U06C C role immutable')
            ep = replace(ep, c=replacement)
        elif key == (ep.o.source_id, ep.o.event_id):
            if not isinstance(replacement, OperatorOpportunity): raise Refusal('U06C O role immutable')
            ep = replace(ep, o=replacement)
        else:
            if not isinstance(replacement, ObservationOpportunity): raise Refusal('U06C H role immutable')
            if key not in {(x.source_id, x.event_id) for x in ep.h.opportunities}:
                raise Refusal('U06C source not found in physical epoch')
            ops = tuple(replacement if (x.source_id,x.event_id)==key else x for x in ep.h.opportunities)
            ep = replace(ep, h=PhysicalEpoch(ep.epoch, ep.event_time, ops, ep.h.epoch_id))
        epochs[at] = ep
        fresh = type(self)(self.model, proposal=self.proposal, particles=self.particles_n, seed=self.seed,
                event_boost=self.event_boost, max_epochs=self.max_epochs, max_marks=self.max_marks,
                max_stage_draws=self.max_stage_draws, max_total_draws=self.max_total_draws,
                overlap_threshold=self.overlap_threshold)
        fresh.run(epochs)
        for name in ('layers','epochs','factors','raw_roots','trace','log_evidence','sampler'):
            setattr(self, name, getattr(fresh, name))
        self.generation += 1
        self.revisions.append({'key':key, 'from':oldrev, 'to':replacement.revision,
            'generation':self.generation, 'posterior_digest':digest(self.posterior_samples()),
            'proposal_digest':self.proposal.proposal_digest})
        return True

    def result(self):
        value = super().result()
        value['status'] = 'U06C_U05_MULTI_EPOCH_IMPORTANCE_CORRECTED_RESEARCH'
        value['proposal'] = asdict(self.proposal)
        value['proposal_digest'] = self.proposal.proposal_digest
        value['proposal_work'] = self.sampler.work()
        value['assurance'].update({
            'original_U05_joint_likelihood_unchanged': True,
            'importance_correction_inside_multiepoch_owner': True,
            'continuous_density_not_categorical': self.model.continuous,
            'continuous_proposal_measure': 'LIVE_W_LEBESGUE_IDENTITY_JACOBIAN' if self.model.continuous else None,
            'native_GP_PyG_qualification': False,
            'trained_graph_advantage_demonstrated': False,
            'proposal_scores_are_evidence': False})
        return value
