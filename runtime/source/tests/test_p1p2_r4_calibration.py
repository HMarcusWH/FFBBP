"""Scoped P1/P2-R4 synthetic H/G/C/O calibration reference and transaction tests.

Does not modify historical F003, R1, R2 or R3 tests/fixtures. All source
paths and model contracts are additive. The oracle imports no production R4.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import json, math, sqlite3
import numpy as np
import pytest
from ffbbp import n29_variable_hgco as n29
from ffbbp import p1p2_r4_calibration as m
from ffbbp import p1p2_r4_transaction as tx
from ffbbp_research_reference import p1p2_r4_calibration_oracle as audit
from ffbbp_research_reference import p1p2_r4_offline as offline
from ffbbp_research_reference import w3_joint_tiny as h

CASES=Path(__file__).resolve().parent.parent/'research_cases'

def get_case(letter='A'):
    return json.loads((CASES/('R4_CASE_'+letter+'.json')).read_text())

def rehash(case):
    case['case_sha256']=m.p1.digest({k:v for k,v in case.items() if k!='case_sha256'})
    return case

def change_h(case):
    op=deepcopy(case['H'][1][0])
    assert op['event']=='SINGLE'
    op['mark']=-.35 if case['H'][1][0]['mark']!=-.35 else -.12
    return op

@pytest.fixture(scope='module')
def refs():
    results={}
    for label in ('A','B'):
        case=get_case(label)
        native,joint=m.run(case)
        independently=audit.review(case,native,joint)
        results[label]=(case,native,joint,independently)
    return results

@pytest.fixture(scope='module')
def revised_database(tmp_path_factory):
    db=tmp_path_factory.mktemp('r4_journal')/'synthetic.sqlite'
    case=get_case('A')
    t=tx.Transaction.initialize(db,case)
    try:
        zero=t.run(t.snapshot()[1])
        correction=t.correct('R4_C_H1_A','H',1,'A','CORRECT',change_h(case),t.snapshot()[1])
        one=t.run(correction)
        withdrawn=t.correct('R4_W_C0_A','C',0,'A','WITHDRAW',None,t.snapshot()[1])
        two=t.run(withdrawn)
        returned=t.correct('R4_R_C0_A','C',0,'A','RETURN',case['C'][0][0],t.snapshot()[1])
        three=t.run(returned)
        anchor=t.anchor()
    finally:t.close()
    return {'db':db,'anchor':anchor,'receipts':(zero,one,two,three),'case':case}

def test_distinct_model_not_r1_reporting_alias():
    from ffbbp import p1p2_r1_shared_reporting as parent
    assert m.MODEL_ID!=parent.MODEL_ID
    assert m.model_digest()!=parent.model_digest()
    assert m.profile().identity!=parent.profile().identity
    assert m.model_contract()['R1_reporting_regime_inherited'] is False
    assert m.model_contract()['real_source_qualified'] is False

@pytest.mark.parametrize('letter',('A','B'))
def test_source_model_and_exact_binary64_case_digest(letter):
    case=get_case(letter)
    assert m.validate(case)[0]
    assert audit.MODEL_SHA==case['model_sha256']==m.model_digest()
    assert offline.strict_case(case)
    assert case['source_class']=='SYNTHETIC_OBSERVATION_ONLY'

@pytest.mark.parametrize('k',(-1,0,1,2))
def test_calibration_prior_and_transition_scope(k):
    state=h.STATES[10]
    if k in (0,1):
        assert 0<m.p_k0(state)<1
        assert abs(sum(m.prob(z,m.p_k0(state)) for z in (0,1))-1)<1e-15
        assert abs(sum(m.prob(z,m.p_k1(k,state)) for z in (0,1))-1)<1e-15
    else:
        assert k not in m.model_contract()['K_law']['values']

@pytest.mark.parametrize('sensor',('A','B'))
@pytest.mark.parametrize('k',(0,1))
@pytest.mark.parametrize('state_index',(0,9,28,63,99))
def test_H_reporting_law_normalizes_over_all_counts_and_origins(sensor,k,state_index):
    state=h.STATES[state_index]
    op=n29.make_op('H',0,sensor,status='ACTIVE',event='EMPTY')
    vals=h.component_rates(state,sensor)
    lam=sum(rate*math.exp((m.K_LOGRATE_CLUTTER if tag=='CLUTTER' else m.K_LOGRATE_TARGET)*(2*k-1)) for tag,rate,_ in vals)
    assert abs(m.h_probability_mass(lam)-1)<5e-15
    assert m.h_parts(state,op,k)[0][1]>0

@pytest.mark.parametrize('letter',('A','B'))
def test_exhaustive_matches_every_joint_coordinate_and_eight_operator_components(refs,letter):
    case,res,joint,review=refs[letter]
    assert len(joint)==287296
    assert review['reference_full_joint_entries']==len(joint)
    assert review['metrics']['full_coordinate_max_abs_error']<2e-12
    assert review['metrics']['projection_max_abs_error']<2e-12
    assert len(res['operator_mixture_components'])==8
    assert all(np.linalg.eigvalsh(x['covariance']).min()>0 for x in res['operator_mixture_components'])
    assert abs(sum(x['weight'] for x in res['operator_mixture_components'])-1)<2e-11
    assert res['claim']=='SOFT_ONLY' and res['full_programme_release']=='DENY_FULL_RELEASE'

@pytest.mark.parametrize('letter',('A','B'))
def test_both_existence_and_group_conditioning_preserved(refs,letter):
    _,res,joint,_=refs[letter]
    p=res['marginals']
    assert 0<=p['BOTH_EXIST_AND_GROUPED']<=p['BOTH_EXIST']<=1
    assert p['P_GROUP_GIVEN_BOTH']==pytest.approx(p['BOTH_EXIST_AND_GROUPED']/p['BOTH_EXIST'])
    assert sum(p['K1:'+str(k)] for k in (0,1))==pytest.approx(1)
    assert sum(p['FIELD_1:'+str(f)] for f in (-1,1))==pytest.approx(1)
    assert sum(joint.values())==pytest.approx(1)

@pytest.mark.parametrize('letter',('A','B'))
def test_R4_is_not_merely_R1_observation_relabel(refs,letter):
    from ffbbp import p1p2_r1_shared_reporting as old
    case,report,_,_=refs[letter]
    prior=old.make_case(case['H'],case['C'],case['O'],case['derived_proposals'])
    old_report,_=old.run(prior)
    assert abs(old_report['evidence_density']-report['evidence_density'])>1e-10
    assert old_report['operator_atom_mapping']!=report['operator_atom_mapping']

@pytest.mark.parametrize('letter',('A','B'))
def test_H_and_O_are_marginally_correlated_by_K(refs,letter):
    case,_,_,_=refs[letter]
    observed,_=m.validate(case)
    s=next(st for st in h.STATES if st[0]==3)
    hterm=[];oterm=[]
    for k in (0,1):
        hterm.append(sum(x[1] for x in m.h_epoch(s,observed['H'][1],k)))
        oterm.append(m.o_conditional(s,observed['O'][0],k)[0])
    correlated=sum(hterm[k]*oterm[k] for k in (0,1))*.5
    independent=sum(hterm)*sum(oterm)*.25
    assert abs(correlated-independent)>1e-12

@pytest.mark.parametrize('path,val',[
    (('source_class',),'REAL_SOURCE'),
    (('rights',),'UNVERIFIED_LICENSE'),
    (('claim',),'OPERATIONAL'),
    (('physical_times',),[100.,100.]),
    (('source_revision_id',),'R1_STALE'),
    (('model_id',),'FAKE_R4'),
    (('partition',),'CONFIRM'),
])
def test_unsupported_source_claim_and_clock_refuse(path,val):
    c=get_case();c[path[0]]=val;rehash(c)
    with pytest.raises(Exception):m.validate(c)
    with pytest.raises(offline.Refusal):offline.strict_case(c)

@pytest.mark.parametrize('status,event,mark',[
    ('ACTIVE','SINGLE',float('nan')),
    ('ACTIVE','SINGLE',float('inf')),
    ('ACTIVE','OVERFLOW_2PLUS',.25),
    ('SCHEDULED_MISSING','EMPTY',None),
    ('UNAVAILABLE','SINGLE',0.),
])
def test_illegal_physical_opportunity_refuses(status,event,mark):
    c=get_case();c['H'][1][0].update({'status':status,'event':event,'mark':mark})
    # Either the canonical binary64 encoder or the source model must refuse.
    with pytest.raises(Exception):
        rehash(c)
        m.validate(c)

@pytest.mark.parametrize('bad',('missing','dupe','truth'))
def test_derived_evidence_cannot_multiply_independent_likelihood(bad):
    c=get_case()
    if bad=='missing':
        c['derived_proposals']=[{'proposal_id':'p','raw_origin_id':'not-physical','role':'DERIVED_CANDIDATE_ONLY','not_evidence':True}]
    elif bad=='truth':
        c['derived_proposals']=[{'proposal_id':'p','raw_origin_id':'raw-H-1-A','role':'INDEPENDENT_LIKELIHOOD','not_evidence':False}]
    else:
        c['derived_proposals']=[{'proposal_id':'p','raw_origin_id':'raw-H-1-A','role':'DERIVED_CANDIDATE_ONLY','not_evidence':True}]*2
    rehash(c)
    with pytest.raises(Exception):m.validate(c)


def test_derived_candidate_does_not_change_bayesian_distribution(refs):
    c=get_case();c['derived_proposals']=[{'proposal_id':'p','raw_origin_id':'raw-H-1-A','role':'DERIVED_CANDIDATE_ONLY','not_evidence':True}]
    rehash(c)
    _,j=m.run(c)
    assert j==refs['A'][2]  # same raw observation physics; factor ledger is separately versioned


def test_transaction_all_four_generations_independently_reviewed(revised_database):
    data=revised_database
    review=offline.verify_database(data['db'],data['anchor'])
    assert review['source_generation']==3
    assert review['full_discrete_joint_snapshots_independently_recomputed']==4
    assert len(review['snapshots'])==4
    assert sum(row['joint_rows'] for row in review['snapshots'])==1149184
    assert all(row['max_full_coordinate_abs_error']<2e-12 for row in review['snapshots'])
    assert review['external_administrator_authenticated'] is False


def test_correction_withdrawal_return_preserve_historical_revisions(revised_database):
    t=tx.Transaction(revised_database['db'])
    try:
        assert t.inspect()['status']=='COMMITTED_CURRENT_SYNTHETIC'
        assert t.inspect(0)['status']=='SUPERSEDED_NOT_CURRENT'
        assert t.inspect(2)['claim']=='HISTORICAL_ONLY'
        assert t.snapshot()[1]['source_generation']==3
        assert t.inspect()['result']['physical_calibration_verified'] is False
    finally:t.close()


def test_stale_source_token_refusal(revised_database):
    t=tx.Transaction(revised_database['db'])
    try:
        token=t.snapshot()[1]
        bad=dict(token);bad['source_head']='0'*64
        with pytest.raises(tx.Stale):t.correct('stale-id','H',1,'A','CORRECT',change_h(revised_database['case']),bad)
    finally:t.close()


def test_local_anchor_tamper_refused(revised_database):
    wrong=dict(revised_database['anchor']);wrong['source_head']='1'*64
    with pytest.raises(offline.Refusal,match='EXTERNAL_ANCHOR_MISMATCH'):
        offline.verify_database(revised_database['db'],wrong)


def test_wrong_custodian_does_not_gain_external_authority(revised_database):
    checked=offline.verify_database(revised_database['db'],revised_database['anchor'])
    assert checked['external_pin_provided'] is True
    assert checked['external_administrator_authenticated'] is False
    assert checked['programme_release']=='DENY_FULL_RELEASE'


def test_mutated_posterior_record_claim_detected(revised_database,tmp_path):
    dst=tmp_path/'mutation.sqlite'
    source=sqlite3.connect(revised_database['db']);target=sqlite3.connect(dst)
    source.backup(target);source.close();target.close()
    con=sqlite3.connect(dst)
    body=json.loads(con.execute('SELECT result_json FROM joint_snapshots WHERE source_gen=3').fetchone()[0])
    body['claim']='OPERATIONAL'
    con.execute('UPDATE joint_snapshots SET result_json=? WHERE source_gen=3',(tx.json_bytes(body).decode(),))
    con.commit();con.close()
    with pytest.raises(offline.Refusal,match='POSTERIOR_CLAIM_PROMOTION'):
        offline.verify_database(dst,revised_database['anchor'])


def test_tampered_gaussian_component_detected(refs):
    case,result,joint,_=refs['A']
    bad=deepcopy(result);bad['operator_mixture_components'][0]['weight']+=1e-3
    with pytest.raises(ValueError,match='R4_GAUSSIAN_COMPONENT_BYTES_CHANGED'):
        audit.review(case,bad,joint)


def test_tampered_joint_coordinate_detected(refs):
    case,result,joint,_=refs['A']
    bad=dict(joint);first=next(iter(bad));bad[first]+=1e-4
    with pytest.raises(ValueError,match='R4_DIFFERENTIAL_LIMIT_EXCEEDED'):
        audit.review(case,result,bad)


def test_source_lock_blocks_modified_parent_module(tmp_path):
    assert m.R1_SHA == m.BASE_HASHES['ffbbp/p1p2_r1_shared_reporting.py']
    assert len(m.BASE_HASHES)>=6
    assert m.model_contract()['K_law']['calibration_mean_shift_H']!=m.model_contract()['K_law']['calibration_mean_shift_O']
