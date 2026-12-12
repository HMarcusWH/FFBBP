"""Bounded P1/P2-R1 original-new tests. Every failing source remains unchanged."""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import pytest
import numpy as np
from ffbbp import p1p2_r1_shared_reporting as m
from ffbbp import n29_variable_hgco as n29
from ffbbp import p1_f001_contracts as p1
from ffbbp_research_reference import p1p2_r1_independent_oracle as oracle

HERE=Path(__file__).resolve().parent.parent
CASES=HERE/'research_cases'   # staged frozen cases copied without mutating inherited F003
EXPECTED = {'CASE_A.json':'46ad0216a55905bc7a6f1a24ad460f2db3a92f6915b7822835a72b69a1bf7819',
            'CASE_B.json':'aba089965d98a6d1e39d22b884636c7106cd283ef144844f6df5596d3ffef0fc'}

@pytest.fixture(scope='module')
def scenarios():
    ans={}
    for name,expected in EXPECTED.items():
        c=json.loads((CASES/name).read_text())
        assert c['case_sha256']==expected
        ans[name]=c
    return ans

@pytest.fixture(scope='module')
def run_and_reference(scenarios):
    ans={}
    for name,case in scenarios.items():
        report,joint=m.run(case)
        check=oracle.review(case,report,joint)
        ans[name]=(report,joint,check)
    return ans

def refresh(c):
    c['case_sha256']=m.sha({k:v for k,v in c.items() if k!='case_sha256'})
    return c


def test_new_model_is_not_n29_relabel():
    assert m.MODEL_ID!=n29.MODEL_ID
    assert m.model_digest()=='431f9a952db6d0b8ad4d50a4f5b442db08127a0a246b555016461347e27dab1f'
    assert m.model_digest()==oracle.MODEL_SHA
    assert m.SUPPORT['physical_states']==len(m.h.STATES)==100


def test_p1_profile_is_typed_and_appropriately_scoped():
    p=m.profile();assert p.family=='JOINT_HGCO'
    assert p.identity=='fac7998de1b9563850a6ad0218218a92dce4f33054a26340338431836a2623ce'
    assert p.require('SYNTHETIC_REFERENCE') is True
    with pytest.raises(p1.Refusal,match='PROFILE_NOT_QUALIFIED'):p.require('REAL_WORLD')


def test_law_and_claim_separation():
    law=m.model_contract()
    assert law['separate_new_model_law'] is True
    assert law['real_source_qualified'] is False
    assert law['operational_authority'] is False
    assert law['clock']['out_of_sequence']=='NOT_ADMITTED'
    assert 'FULL_HGCO' in m.profile().family or m.profile().family=='JOINT_HGCO'


def test_inherited_source_lock_and_no_production_oracle_import():
    m.source_lock()
    src=Path(oracle.__file__).read_text()
    assert 'import p1p2_r1_shared_reporting' not in src
    assert 'from ffbbp import p1p2_r1_shared_reporting' not in src


@pytest.mark.parametrize('family', ['H','C'])
@pytest.mark.parametrize('sensor', ['A','B'])
@pytest.mark.parametrize('d', [0,1])
@pytest.mark.parametrize('lam', [0.0001,.2,1.5,6.,13.])
def test_full_reporting_probability_normalizes(family,sensor,d,lam):
    assert abs(m.local_probability_normalizer(lam,family,sensor,d)-1.)<2e-13


def test_report_regime_prior_rows_normalize():
    for s in m.h.STATES:
        assert .0<m.d0_prob(s)<1.
        assert abs(sum(m.prob_regime(d,m.d0_prob(s)) for d in (0,1))-1.)<1e-14
        for d0 in (0,1):
            p=m.d1_prob(d0,s)
            assert 0<p<1 and abs(sum(m.prob_regime(d1,p) for d1 in (0,1))-1.)<1e-14


def test_physical_state_and_report_transition_normalize():
    assert abs(sum(m.h.prior(s) for s in m.h.STATES)-1.)<2e-13
    for s in m.h.STATES:
        assert abs(sum(m.h.transition(s,t) for t in m.h.STATES)-1.)<2e-13
        for d0 in (0,1):
            assert abs(sum(m.h.transition(s,t)*m.prob_regime(d1,m.d1_prob(d0,t))
                           for t in m.h.STATES for d1 in (0,1))-1.)<2e-13


@pytest.mark.parametrize('name', ['CASE_A.json','CASE_B.json'])
def test_full_joint_independent_reference_and_mixture(run_and_reference,name):
    rep,joint,check=run_and_reference[name]
    assert rep['joint_size']==len(joint)==287296
    assert check['result']=='PASS_SCOPED_FULL_DISCRETE_JOINT_REFERENCE'
    assert check['reference_full_joint_entries']==len(joint)
    assert all(x<2e-12 for x in check['metrics'].values())
    assert abs(math.fsum(joint.values())-1)<1e-11
    assert len(rep['operator_mean'])==2 and np.array(rep['operator_covariance']).shape==(2,2)
    assert np.linalg.eigvalsh(rep['operator_covariance']).min()>0
    assert len(rep['operator_mixture_components'])==4
    assert sum(x['weight'] for x in rep['operator_mixture_components'])==pytest.approx(1.,abs=1e-12)


@pytest.mark.parametrize('name',['CASE_A.json','CASE_B.json'])
def test_both_exist_group_and_reporting_uncertainty(run_and_reference,name):
    rep=run_and_reference[name][0]
    z=rep['marginals'];assert 0<z['D1:1']<1 and 0<z['D0:1']<1
    assert z['BOTH_EXIST']>0 and z['BOTH_EXIST_AND_GROUPED']>0
    assert 0<z['P_GROUP_GIVEN_BOTH']<1
    assert abs(z['BOTH_EXIST']*z['P_GROUP_GIVEN_BOTH']-z['BOTH_EXIST_AND_GROUPED'])<1e-12
    assert sum(v for k,v in z.items() if k.startswith('D_PATH:'))==pytest.approx(1,abs=1e-12)
    assert sum(v for k,v in z.items() if k.startswith('H_PATH:'))==pytest.approx(1,abs=1e-12)
    assert sum(v for k,v in z.items() if k.startswith('N1:'))==pytest.approx(1,abs=1e-12)


def test_same_epoch_h_c_cannot_marginalize_regime_separately():
    s=next(v for v in m.h.STATES if v[0]==3 and v[2]==1 and v[1]==1)
    dprob=m.d0_prob(s)
    h=n29.make_op('H',0,'B','ACTIVE','EMPTY')
    c=n29.make_op('C',0,'A','ACTIVE','EMPTY',exposure=1.)
    hq=[m.h_parts(s,h,d)[0][1] for d in (0,1)]
    cq=[m.c_factor(s,c,d) for d in (0,1)]
    correct=(1-dprob)*hq[0]*cq[0]+dprob*hq[1]*cq[1]
    wrong=((1-dprob)*hq[0]+dprob*hq[1])*((1-dprob)*cq[0]+dprob*cq[1])
    assert abs(correct-wrong)>1e-5


def test_same_time_sensor_input_permutation_preserves_joint(scenarios,run_and_reference):
    x=deepcopy(scenarios['CASE_A.json'])
    for fam in ('H','C'):x[fam]=[list(reversed(v)) for v in x[fam]]
    x['O']=list(reversed(x['O']))
    refresh(x)
    rep,j=m.run(x)
    reference=run_and_reference['CASE_A.json'][1]
    assert set(j)==set(reference)
    assert max(abs(j[k]-reference[k]) for k in reference)<2e-17
    assert rep['one_physical_transition'] is True


@pytest.mark.parametrize('name',['CASE_A.json','CASE_B.json'])
def test_ledger_consumes_unique_source_roots_and_joint_nuisance(scenarios,name):
    b,ledger=m.validate(scenarios[name]);assert len(ledger.snapshot())==5
    assert len({raw for f in ledger.snapshot() for raw in f.raw_event_ids})==sum(len(f.raw_event_ids) for f in ledger.snapshot())
    e={i:set() for i in (0,1)}
    for f in ledger.snapshot():
        assert f.joint_dependency_id==f'FULL_HGCO_S_D_X_JOINT_EPOCH_{f.epoch_id}'
        e[f.epoch_id].add(f.shared_nuisance_id)
    assert all(len(x)==1 for x in e.values())


def test_missing_vs_empty_vs_unavailable_are_nonaliased(scenarios):
    x=scenarios['CASE_B.json'];b,_=m.validate(x);s=m.h.STATES[29]
    missing=n29.make_op('H',1,'B','SCHEDULED_MISSING')
    empty=n29.make_op('H',1,'B','ACTIVE','EMPTY')
    off=n29.make_op('H',1,'B','UNAVAILABLE')
    w=[m.h_parts(s,v,1)[0][1] for v in (missing,empty,off)]
    assert w[2]==1 and w[0]!=w[1] and w[1]!=w[2]
    assert b['H'][1]['B']['status']=='UNAVAILABLE'


def test_claims_and_refusal_are_not_qualified(run_and_reference):
    for rep,_,_ in run_and_reference.values():
        assert rep['claim']=='SOFT_ONLY'
        assert rep['causal_attribution']=='ABSTAIN'
        assert rep['independent_physical_calibration'] is False
        assert rep['real_source_admission']=='DENIED'
        assert rep['full_programme_release']=='DENY_FULL_RELEASE'
        assert rep['conditional_operator_X']=='ANALYTIC_GAUSSIAN_MIXTURE'


@pytest.mark.parametrize('bad',[
    ('model_id','UNRELATED_LAW'),('source_class','REAL_MEASURED'),('partition','CONFIRM'),
    ('rights','GRANTED_REAL'),('claim','OPERATIONAL'),('source_revision_id','STALE')])
def test_invalid_source_model_rights_claim_or_revision_denied(scenarios,bad):
    x=deepcopy(scenarios['CASE_A.json']);x[bad[0]]=bad[1];refresh(x)
    with pytest.raises((m.Refusal,n29.Refusal,p1.Refusal)):m.validate(x)


def test_tampered_case_without_rehash_denied(scenarios):
    x=deepcopy(scenarios['CASE_A.json']);x['H'][1][0]['mark']=.45
    with pytest.raises(m.Refusal,match='CASE_SHA_MISMATCH'):m.validate(x)


def test_duplicate_derived_and_raw_roots_denied(scenarios):
    x=deepcopy(scenarios['CASE_A.json'])
    x['derived_proposals'].append(deepcopy(x['derived_proposals'][0]));refresh(x)
    with pytest.raises(n29.Refusal):m.validate(x)
    x=deepcopy(scenarios['CASE_A.json'])
    x['C'][1][0]['raw_origin_id']=x['H'][1][0]['raw_origin_id'];refresh(x)
    with pytest.raises(n29.Refusal):m.validate(x)


def test_derived_feature_cannot_become_independent_evidence(scenarios):
    x=deepcopy(scenarios['CASE_A.json']);x['derived_proposals'][0]['not_evidence']=False;refresh(x)
    with pytest.raises(n29.Refusal):m.validate(x)


@pytest.mark.parametrize('change',[
  ('H',0,1,'status','SCHEDULED_MISSING'),
  ('C',1,0,'exposure',-1.),
  ('H',1,0,'mark',float('nan')),
  ('C',1,1,'event','SINGLE')
])
def test_incoherent_observation_or_exposure_denied(scenarios,change):
    fam,t,sensor,key,value=change
    x=deepcopy(scenarios['CASE_A.json']);x[fam][t][sensor][key]=value
    try:refresh(x)
    except (n29.Refusal,p1.Refusal):return
    with pytest.raises((m.Refusal,n29.Refusal,p1.Refusal)):m.validate(x)


def test_unscheduled_clock_denied(scenarios):
    x=deepcopy(scenarios['CASE_A.json']);x['physical_times']=[100.,101.3];refresh(x)
    with pytest.raises((m.Refusal,n29.Refusal,p1.Refusal)):m.validate(x)


def test_wrong_model_profile_digest_denied(scenarios):
    x=deepcopy(scenarios['CASE_A.json']);x['model_sha256']='0'*64;refresh(x)
    with pytest.raises(m.Refusal):m.validate(x)


def test_independent_oracle_rejects_wrong_full_joint_coordinate(run_and_reference,scenarios):
    case=scenarios['CASE_A.json'];rep,orig,_=run_and_reference['CASE_A.json']
    tampered=orig.copy();k=next(iter(tampered));tampered[k]*=.5
    with pytest.raises(ValueError,match='discrepancy'):oracle.review(case,rep,tampered)


def test_independent_oracle_rejects_missing_coordinate(run_and_reference,scenarios):
    case=scenarios['CASE_A.json'];rep,orig,_=run_and_reference['CASE_A.json']
    tampered=orig.copy();tampered.pop(next(iter(tampered)))
    with pytest.raises(ValueError,match='support'):oracle.review(case,rep,tampered)


def test_independent_oracle_rejects_misleading_covariance(run_and_reference,scenarios):
    case=scenarios['CASE_A.json'];rep,orig,_=run_and_reference['CASE_A.json']
    tampered=deepcopy(rep);tampered['operator_covariance'][0][1]+=.002
    with pytest.raises(ValueError,match='discrepancy'):oracle.review(case,tampered,orig)


def test_empty_source_factor_not_invented(scenarios):
    x=deepcopy(scenarios['CASE_B.json'])
    # H epoch0 both unavailable: no H factor should be inserted (not an observed empty).
    x['H'][0][0]=n29.make_op('H',0,'A','UNAVAILABLE')
    x['H'][0][1]=n29.make_op('H',0,'B','UNAVAILABLE');refresh(x)
    _,ledger=m.validate(x)
    assert len(ledger.snapshot())==4
    assert not any(v.likelihood_model_id.endswith('/H') and v.epoch_id==0 for v in ledger.snapshot())


def test_source_lock_rejects_wrong_inherited_hash(monkeypatch):
    bad=dict(m.BASE_HASHES);bad['ffbbp/n29_variable_hgco.py']='0'*64
    monkeypatch.setattr(m,'BASE_HASHES',bad)
    with pytest.raises(m.Refusal,match='INHERITED_SOURCE_HASH_MISMATCH'):m.source_lock()


def test_independent_oracle_rejects_wrong_conditional_gaussian_component(run_and_reference,scenarios):
    case=scenarios['CASE_A.json'];rep,orig,_=run_and_reference['CASE_A.json']
    tampered=deepcopy(rep);tampered['operator_mixture_components'][0]['weight']+=.003
    with pytest.raises(ValueError,match='component discrepancy'):oracle.review(case,tampered,orig)
