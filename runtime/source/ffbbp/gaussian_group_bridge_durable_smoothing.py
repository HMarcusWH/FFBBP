"""E3/G atomic SQLite source/revision journal with frozen full genealogy and FFBSi.

A separate opt-in session identity and snapshot contract, preserving the original
filter-only DurableGaussianGroupSession. Every committed update stores all
represented filtering particle clouds, sampled backward paths, smoothed epoch
marginals and source-to-factor dependencies in the SAME SQLite transaction.
A failed smoothing calculation cannot commit even the updated observation.
The hash chain and deep verification replay every journal prefix deterministically.
All inference remains finite-particle and binary64, not exact posterior inference.
"""
from __future__ import annotations
from .common import Refusal, BudgetExceeded, digest
from .gaussian_group_bridge_durable import DurableGaussianGroupSession
from .gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother

SCHEMA='FFBBP_E1_E3_G_DURABLE_JOINT_HISTORY_V1'


class DurableGaussianGroupSmoothedSession(DurableGaussianGroupSession):
    def __init__(self, path, model, windows, *, smoothing_paths=12,
                 smoothing_seed=170117, max_backward_terms=12000,
                 max_spatial_assignments=20000, **kwargs):
        if type(smoothing_paths) is not int or not 1<=smoothing_paths<=500:
            raise Refusal('durable backward smoothing draw cap 1..500')
        if type(smoothing_seed) is not int or not 0<=smoothing_seed<2**63:
            raise Refusal('durable smoothing seed must be a bounded nonnegative integer')
        if type(max_backward_terms) is not int or not 1<=max_backward_terms<=200000:
            raise Refusal('durable smoothing transition-evaluation budget')
        if type(max_spatial_assignments) is not int or not 1<=max_spatial_assignments<=200000:
            raise Refusal('durable smoothing spatial-assignment budget')
        # Check worst-case work before opening/creating a database.
        given_particles=kwargs.get('particles',200)
        if (type(given_particles) is int and isinstance(windows,(tuple,list)) and
             smoothing_paths*given_particles*max(0,len(windows)-1)>max_backward_terms):
            raise BudgetExceeded('durable FFBSi worst-case work exceeds declared budget')
        self._durable_smoothing_schema=SCHEMA
        self._durable_smoothing_profile={
            'paths':smoothing_paths,'seed':smoothing_seed,
            'max_backward_terms':max_backward_terms,
            'max_spatial_assignments':max_spatial_assignments,
            'include_lineages':True,
            'claim':'SOFT_ONLY',
        }
        super().__init__(path,model,windows,**kwargs)
        n=self.profile['particles'];h=len(self.windows)
        if smoothing_paths*n*(h-1)>max_backward_terms:
            self.close()
            raise BudgetExceeded('durable FFBSi worst-case work exceeds declared budget')

    def _run(self, records):
        epochs,missing,unavailable=self._build_epochs(records)
        engine=GaussianGroupBridgeHistorySmoother(self.model,**self.profile)
        filtering=engine.run(epochs)
        cfg=self._durable_smoothing_profile
        smoothed=engine.smooth(paths=cfg['paths'],seed=cfg['seed'],
                 max_backward_terms=cfg['max_backward_terms'],
                 max_spatial_assignments=cfg['max_spatial_assignments'],
                 include_lineages=True)
        clouds=[[
            {'state':p.state,'event':p.event,'weight':p.weight,'ancestor':p.ancestor}
            for p in cloud] for cloud in engine.clouds]
        if len(clouds)!=len(self.windows):raise Refusal('missing joint smoothing cloud')
        for t,cloud in enumerate(clouds):
            if len(cloud)!=self.profile['particles']:
                raise Refusal('incomplete durable cloud')
        last=clouds[-1]
        lineage=smoothed['sampled_backward_cloud_indices']
        if len(lineage)!=cfg['paths'] or any(len(indices)!=len(clouds) or
                any(type(i) is not int or not 0<=i<len(clouds[t]) for t,i in enumerate(indices))
                for indices in lineage):raise Refusal('invalid sampled backward lineage')
        ledger=self._ledger_digest(records)
        return {'schema':SCHEMA,'posterior':filtering,'particle_cloud':last,
             'full_joint_filtering_clouds':clouds,'full_cloud_digest':digest(clouds),
             'smoothed_joint_history':smoothed,
             'smoothed_joint_history_digest':digest(smoothed),
             'observed_source_factors':len(records),
             'absent_no_record':missing,'explicit_source_unavailable':unavailable,
             'source_ledger_digest':ledger,
             'source_reanalysis':'DETERMINISTIC_FIXED_SEED_FULL_FROZEN_HORIZON',
             'history_commit_semantics':'ATOMIC_PARTICLES_CLOUDS_BACKWARD_PATHS_SOURCE_FACTORS',
             'full_joint_target_claim':'SMC_AND_FFBSI_APPROXIMATION_NOT_EXACT',
             'source_authenticity':'NOT_ESTABLISHED','claim':'SOFT_ONLY'}

    def verify(self,*,deep=True):
        out=super().verify(deep=deep)
        out['schema']=SCHEMA
        out['history_cloud_and_path_verified']=deep
        out['claim']='SOFT_ONLY'
        return out
