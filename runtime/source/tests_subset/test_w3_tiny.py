import copy,json,hashlib,math
import pytest
from ffbbp_research_reference.w3_joint_tiny import build_case,check_case,run,assert_kernels_normalized,Refusal,canonical_digest,source_case_digest,prior,transition,STATES
from ffbbp_research_reference.w3_independent_oracle import exhaustive_joint

def test_normalized_kernels():
    assert len(STATES)==100
    assert assert_kernels_normalized()

def test_all_three_nonalias_cases_and_joint_oracle():
    infos={}
    for mode in ('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'):
        case=build_case(mode)
        report,a=run(case)
        ev,b=exhaustive_joint(case)
        assert abs(report['likelihood_evidence']-ev)<1e-11
        assert set(a)==set(b)
        assert max(abs(a[k]-b[k]) for k in a)<2e-12
        assert abs(math.fsum(a.values())-1)<5e-12
        assert report['physical_epochs']==2 and report['physical_transitions']==1
        assert report['posterior_includes']==['physical_entity_history','group_co_membership','overlapping_responses','dynamic_field','nuisance','sensor_mark_origins']
        assert report['claim']=='SOFT_ONLY' and report['derived_proposals_ingested_as_likelihood'] is False
        assert report['full_joint_under_exact_new_finite_toy_model_only'] is True
        # no hard labels; assigned origins include at least clutter and one entity.
        origins=' '.join(report['posterior_marginals'])
        assert 'ORIGIN0:B:CLUTTER' not in origins # A epoch-0 also scheduled
        assert any('ENTITY_0' in x for x in report['posterior_marginals'] if x.startswith('ORIGIN0:'))
        infos[mode]=report['likelihood_evidence']
    assert len(set(round(v,12) for v in infos.values()))==3

def test_duplicate_raw_and_forged_derived_factor_refused():
    x=build_case()
    x['epochs'][1]['opportunities'][0]['raw_origin_id']='raw-B0'
    x['case_sha256']=canonical_digest({k:v for k,v in x.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(x)
    x=build_case();x['derived_proposals'][0]['not_evidence']=False
    x['case_sha256']=canonical_digest({k:v for k,v in x.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(x)

def test_missing_empty_and_revision_refusals():
    x=build_case('UNAVAILABLE');x['epochs'][1]['opportunities'][1]['status']='ACTIVE'
    with pytest.raises(Refusal):run(x)
    x=build_case('UNAVAILABLE');x['epochs'][1]['opportunities'][1]['raw_origin_id']='raw-fake'
    x['case_sha256']=canonical_digest({k:v for k,v in x.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(x)
    x=build_case('ACTIVE');x['epochs'][1]['opportunities'][1]['marks']=[.25]
    x['case_sha256']=canonical_digest({k:v for k,v in x.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(x)


def test_same_time_sensor_ordering_is_semantic_invariant():
    x=build_case('SCHEDULED_MISSING')
    original,xj=run(x)
    y=copy.deepcopy(x)
    for ep in y['epochs']:ep['opportunities'].reverse()
    assert source_case_digest({k:v for k,v in y.items() if k!='case_sha256'})==x['case_sha256']
    reordered,yj=run(y)
    assert original==reordered
    assert xj==yj

def test_clock_and_unknown_model_rejection():
    x=build_case();x['epochs'][1]['time']=100.
    x['case_sha256']=canonical_digest({k:v for k,v in x.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(x)
    x=build_case();x['model_id']='SURVEILLANCE_AWARE_MODEL'
    x['case_sha256']=canonical_digest({k:v for k,v in x.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(x)
