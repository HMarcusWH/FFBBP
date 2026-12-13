"""Tiny H/G/C/O *in-process source contract*, refusal-focused tests."""
from dataclasses import replace,FrozenInstanceError
from fractions import Fraction as Q
import json,copy
from pathlib import Path
import pytest
from ffbbp.d24ay_hgco_typed_pilot import (
 Refusal,SourceCase,SourceOpportunity,JointPosteriorOwner,JointFiniteModel,
 LikelihoodProposal,World,INDEPENDENCE,MODEL_ID,example_model,example_case,
 example_factors,example_run)
from tools.verify_d24ay_hgco_independent import review,Refusal as ReviewRefusal

SRC=Path(__file__).resolve().parents[1]

def test_independent_synthetic_direct_world_oracle():
    j=json.loads((SRC/'evidence/d24ay_error_budget/D24AY_SYNTHETIC_HGCO_JOINT_WITNESS.json').read_text())
    assert review(j)['worlds_per_case']==16

def test_source_joint_normalization_and_marginals():
    o=example_run();p=o.posterior
    assert len(p)==16 and sum(p)==1 and min(p)>0
    for name,d in o.marginals().items():assert sum(d.values())==1
    assert {name:float(v['1']) for name,v in o.marginals().items()}!= {'H':.5,'G':.5,'C':.5,'O':.5}

@pytest.mark.parametrize('status',['ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'])
def test_distinct_B_status_semantics(status):
    o=example_run(status)
    assert sum(o.posterior)==1 and len(o.accepted_blocks)==3

def test_unavailable_vs_scheduled_missing_not_collapsed():
    o1=example_run('UNAVAILABLE');o2=example_run('SCHEDULED_MISSING');o3=example_run('ACTIVE')
    assert o1.posterior!=o2.posterior and o2.posterior!=o3.posterior

def test_block_order_invariance():
    model=example_model();case=example_case();p=example_factors(model,case)
    x=JointPosteriorOwner.begin(model,case);y=JointPosteriorOwner.begin(model,case)
    for pr in p:x=x.admit(pr)
    for pr in reversed(p):y=y.admit(pr)
    assert x.posterior==y.posterior and sum(x.unnormalized)==sum(y.unnormalized)

def test_no_mutation_or_duplicate_source():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    x=JointPosteriorOwner.begin(model,case);y=x.admit(p)
    assert x.accepted_blocks==() and y.accepted_blocks==('AB0',)
    with pytest.raises(Refusal):y.admit(p)
    with pytest.raises(FrozenInstanceError):p.block_id='ATTACK'

def test_stale_case_revision_refused():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    stale=replace(case,source_revision='revision-2')
    with pytest.raises(Refusal):JointPosteriorOwner.begin(model,stale).admit(p)

def test_stale_model_digest_refused():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    wrong=replace(p,model_digest='0'*64)
    with pytest.raises(Refusal):JointPosteriorOwner.begin(model,case).admit(wrong)

def test_wrong_port_declared_refused():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    wrong=replace(p,port='EXPOSURE_COUNT',base_measure='COUNTING')
    with pytest.raises(Refusal):JointPosteriorOwner.begin(model,case).admit(wrong)

def test_unsupported_model_posterior_as_likelihood_refused():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    with pytest.raises(Refusal):replace(p,role='POSTERIOR_SCORE')

def test_uncommitted_factor_profile_refused():
    model=example_model();case=example_case()
    with pytest.raises(Refusal):JointPosteriorOwner.begin(model,replace(case,factor_commitments=()))

def test_arbitrary_factor_table_mutation_refused_even_with_correct_source_digest():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    bad=replace(p,likelihoods=(Q(1),)*16)
    with pytest.raises(Refusal):JointPosteriorOwner.begin(model,case).admit(bad)

def test_zero_evidence_refused():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    with pytest.raises(Refusal):JointPosteriorOwner(model,case,(Q(0),)*16)

def test_no_unknown_derived_factor_admission():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    wrong=replace(p,block_id='NEW_DERIVED_CAMERA_A0')
    with pytest.raises(Refusal):JointPosteriorOwner.begin(model,case).admit(wrong)

def test_raw_source_reused_in_independent_block_refused():
    case=example_case();ops=list(case.observations)
    ops[2]=replace(ops[2],raw_root=ops[0].raw_root)
    with pytest.raises(Refusal):replace(case,observations=tuple(ops))

def test_correlated_nuisance_split_across_source_blocks_refused():
    case=example_case();ops=list(case.observations)
    ops[1]=replace(ops[1],block_id='DIFFERENT_BLOCK')
    with pytest.raises(Refusal):replace(case,observations=tuple(ops))

def test_missing_conditional_independence_declaration_refused():
    case=example_case()
    with pytest.raises(Refusal):replace(case,conditional_independence_declaration='UNESTABLISHED')

def test_unavailable_can_never_add_raw_observation():
    with pytest.raises(Refusal):SourceOpportunity('X',0,'B','JOINT_SENSOR','UNAVAILABLE',(), 'stale-raw','eta0')

def test_missing_report_cannot_carry_observed_mark():
    with pytest.raises(Refusal):SourceOpportunity('X',0,'B','JOINT_SENSOR','SCHEDULED_MISSING',(Q(1),), 'raw','eta0')

def test_active_empty_is_a_valid_distinct_status():
    empty=SourceOpportunity('X',0,'B','JOINT_SENSOR','ACTIVE',(), 'raw','eta0')
    assert empty.status=='ACTIVE' and empty.marks==()

def test_zero_exposure_no_positive_count():
    with pytest.raises(Refusal):SourceOpportunity('C1',1,'COUNT','EXPOSURE_COUNT','ACTIVE',(Q(1),),'meter',None,Q(0))

def test_zero_exposure_observed_zero_is_neutral():
    model=example_model();case=example_case(count_exposure=Q(0),count_mark=Q(0))
    pf={p.block_id:p for p in example_factors(model,case)}
    assert set(pf['C1'].likelihoods)=={Q(1)}
    assert sum(JointPosteriorOwner.begin(model,case).admit(pf['C1']).unnormalized)==1

def test_count_exposure_missing_differs_from_zero():
    op=SourceOpportunity('C1',1,'COUNT','EXPOSURE_COUNT','SCHEDULED_MISSING',(),'raw-count',None,Q(0))
    assert op.status=='SCHEDULED_MISSING' and op.exposure==0

def test_unsupported_float_likelihood_refused():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    with pytest.raises(Refusal):replace(p,likelihoods=(0.5,)*16)

def test_untyped_measure_refused():
    model=example_model();case=example_case();p=example_factors(model,case)[0]
    with pytest.raises(Refusal):replace(p,base_measure='UNSPECIFIED')

def test_incomplete_joint_state_space_refused():
    m=example_model()
    with pytest.raises(Refusal):JointFiniteModel(m.worlds[:-1],m.prior[:-1])

@pytest.mark.parametrize('forgery', ['native_HGCO_integration_qualified','real_source_or_actor_inference','new_B_task_acceptances','extra'])
def test_independent_oracle_rejects_forged_witness(forgery):
    p=SRC/'evidence/d24ay_error_budget/D24AY_SYNTHETIC_HGCO_JOINT_WITNESS.json'
    doc=json.loads(p.read_text())
    doc[forgery]=1 if forgery!='extra' else True
    with pytest.raises(ReviewRefusal):review(doc)

@pytest.mark.parametrize('field',['model_digest','evidence_exact','source_sha256','table_digests'])
def test_independent_oracle_rejects_tampered_math(field):
    p=SRC/'evidence/d24ay_error_budget/D24AY_SYNTHETIC_HGCO_JOINT_WITNESS.json'
    doc=json.loads(p.read_text())
    if field=='model_digest':doc['model_digest']='0'*64
    elif field=='evidence_exact':doc['cases'][0][field]='1'
    elif field=='source_sha256':doc['cases'][0][field]='0'*64
    elif field=='table_digests':doc['cases'][0][field][0]='0'*64
    with pytest.raises(ReviewRefusal):review(doc)
