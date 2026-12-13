"""W2/W3: admitted D24R C05/C06/C07 selected-observation *pilot*.

Treat each physical epoch as ONE world transition and a JOINT sensor-likelihood
factor under its shared-nuisance law.  SCHEDULED_MISSING contributes a
reporting-observation factor; UNAVAILABLE is unscheduled and contributes one;
ACTIVE with no marks is genuinely observed empty.  Exact source custody and
one-use raw factor ancestry are required.  The result is conditional on GIVEN
worlds; it is NOT a continuous-G posterior or a mechanism detector.
"""
from __future__ import annotations
from dataclasses import asdict
from fractions import Fraction
import math

from .common import Refusal, digest
from .evidence_graph import EvidenceGraph,EvidenceNode
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile,selected_epoch_likelihood
from .gaussian_group_bridge import GaussianGroupBridgeModel

SCHEMA='FFBBP_W2W3_D24AD1_C05_C06_C07_SELECTED_CASE_PILOT_V1'
MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
MEASURE='SELECTED_POISSON_GAUSSIAN_SHARED_NUISANCE_JOINT_EPOCH_V1'
CASE_VALUES={
 'C05_B1_scheduled_missing':[1,'B','scheduled_missing'],
 'C06_B1_unavailable_unscheduled':[1,'B','unscheduled'],
 'C07_B1_empty':[1,'B','active_empty'],
}


def _assert_case(case):
    if not isinstance(case,dict) or case.get('id') not in CASE_VALUES or case.get('change_value')!=CASE_VALUES[case['id']]:
        raise Refusal('W2W3 expected one preregistered C05/C06/C07 case')
    if len(case.get('epochs',[]))!=2:
        raise Refusal('W2W3 two physical epochs required')
    model=GaussianGroupBridgeModel.from_dict(case['model'])
    profile=SelectedGaussianProfile.from_dict(case['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in case['epochs'])
    if (model.model_digest!=MODEL or case.get('model_digest')!=MODEL or
        digest(profile.to_dict())!=PROFILE or case.get('profile_digest')!=PROFILE or
        digest([ep.to_dict() for ep in epochs])!=case.get('observation_digest')):
        raise Refusal('W2W3 source/model/profile/observation digest mismatch')
    if any(ep.epoch.epoch!=i for i,ep in enumerate(epochs)):
        raise Refusal('W2W3 same-time source opportunities cannot be physical epochs')
    for ep in epochs:
        ids=[x.sensor_id for x in ep.epoch.opportunities]
        if sorted(ids)!=['A','B']:
            raise Refusal('W2W3 expected precisely both declared sensors')
        if any(x.epoch!=ep.epoch.epoch for x in ep.epoch.opportunities):
            raise Refusal('W2W3 sensor epoch mismatch')
        if len({x.event_time for x in ep.epoch.opportunities})!=1:
            raise Refusal('W2W3 mixed same-epoch event-time unqualified')
        if any(x.partition!='EXPERIMENT' for x in ep.epoch.opportunities):
            raise Refusal('W2W3 only frozen synthetic EXPERIMENT observations')
    t1={'A':epochs[1].status('A'),'B':epochs[1].status('B')}
    if t1['A']!='ACTIVE' or t1['B']!={
        'C05_B1_scheduled_missing':'SCHEDULED_MISSING',
        'C06_B1_unavailable_unscheduled':'UNAVAILABLE',
        'C07_B1_empty':'ACTIVE'}[case['id']]:
        raise Refusal('W2W3 second-epoch reporting law changed')
    if any(op.marks for op in epochs[1].epoch.opportunities):
        raise Refusal('W2W3 second-epoch marks not empty')
    return model,profile,epochs


def joint_factor_graph(model,profile,epochs):
    """One *joint* evidence factor per physical epoch, not one per nuisance."""
    graph=EvidenceGraph();summary=[]
    for t,ep in enumerate(epochs):
        roots=[]
        statuses={}
        for op in ep.epoch.opportunities:
            state=ep.status(op.sensor_id)
            statuses[op.sensor_id]=state
            if state=='UNAVAILABLE':continue
            # Each origin is supplied by a synthetic source record.  This is
            # an ancestry check, not proof the physical inputs were true.
            raw=op.raw_origin_sha256
            if not isinstance(raw,str) or len(raw)!=64 or any(c not in '0123456789abcdef' for c in raw):
                raise Refusal('W2W3 missing authenticatable synthetic raw-origin digest')
            root='source:'+raw
            graph.add(EvidenceNode(root,'SOURCE',op.source_sha256,partition='EXPERIMENT'))
            roots.append(root)
        if roots:
            node='joint-epoch:'+str(t)
            factor_digest=digest({'epoch':t,'opportunities':ep.to_dict(),
                                  'model':model.model_digest,'profile':digest(profile.to_dict()),
                                  'semantics':MEASURE})
            graph.add(EvidenceNode(node,'FACTOR',factor_digest,tuple(roots),
                                   partition='EXPERIMENT',likelihood_semantics=MEASURE))
            graph.admit_factor(node,model_digest=model.model_digest,epoch=t)
            # A retransmitted/recomputed result cannot be multiplied twice.
            assert graph.admit_factor(node,model_digest=model.model_digest,epoch=t) is False
        summary.append({'physical_epoch':t,'statuses':statuses,'source_roots':len(roots),
                        'joint_factor':bool(roots),'model_transition_count_increment':1 if t else 0})
    return graph,summary


def conditional_probe(case,worlds):
    model,profile,epochs=_assert_case(case)
    if not isinstance(worlds,(tuple,list)) or len(worlds)!=2:
        raise Refusal('W2W3 expects two explicitly supplied conditional world representatives')
    graph,opportunities=joint_factor_graph(model,profile,epochs)
    checks=[]
    for t,ep in enumerate(epochs):
        for wi,world in enumerate(worlds):
            a=selected_epoch_likelihood(model,world,ep,profile,'A')
            b=selected_epoch_likelihood(model,world,ep,profile,'B')
            if not (math.isfinite(a) and math.isfinite(b) and a>=0 and b>=0):
                raise Refusal('W2W3 nonfinite/nonpositive source Janossy')
            if not math.isclose(a,b,rel_tol=5e-11,abs_tol=1e-14):
                raise Refusal('W2W3 independent-enumeration conditional A/B mismatch')
            checks.append({'physical_epoch':t,'conditional_world_index':wi,
                           'source_algorithm_A':a,'source_algorithm_B':b,
                           'A_B_match':True})
    return {'schema':SCHEMA,'case_id':case['id'],'claim':'SOFT_ONLY',
            'mandatory_abstention':True,'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL',
            'model_sha256':MODEL,'profile_sha256':PROFILE,
            'observation_sha256':case['observation_digest'],
            'opportunities':opportunities,'factor_graph_sha256':graph.graph_digest,
            'joint_epoch_factors_count':len(graph.factors),'physical_transition_count':len(epochs)-1,
            'source_A_B_conditional_matches':len(checks),'conditional_world_epoch_checks':checks,
            'conditional_worlds_supplied_not_inferred':True,
            'shared_nuisance_marginalized_once_per_epoch':True,
            'unscheduled_not_observed_empty':True,
            'measurement_truth_or_calibration_verified':False,
            'complete_history_posterior_or_TV_certified':False,
            'H_G_integrated_general_posterior_qualified':False,
            'operational_or_actor_identification_authority':False}
