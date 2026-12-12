"""R8.1 synthetic fifth-profile full Poisson-tilted Gaussian transaction tests."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import sqlite3

import pytest

from ffbbp import p1p2_r81_transaction as T
from ffbbp import p1p2_r81_dispatch as D
from ffbbp import p1p2_r80_contract as C
from ffbbp import p1p2_r75_dispatch as OLD
from ffbbp_research_reference import p1p2_r81_offline as O

ROOT=Path(__file__).resolve().parent.parent
CASES=sorted(p.stem for p in (ROOT/'research_cases').glob('R80_CASE_*.json'))

def case(name='R80_CASE_02_JOINT_GCO_NO_H_MARKS'):
    return json.loads((ROOT/'research_cases'/f'{name}.json').read_text())

def make(tmp_path,name='R80_CASE_02_JOINT_GCO_NO_H_MARKS',commit=False):
    t=T.Transaction.initialize(tmp_path/'r81.sqlite',case(name))
    if commit:t.run(t.token())
    return t

def change(fam,status,value):return {'status':status,'count' if fam=='C' else 'marks':value}


def test_registry_exact_five_and_retain_older_four():
    new=D.capabilities();old=OLD.capabilities()
    assert new['schema']==D.SCHEMA and new['profiles'][:4]==old['profiles']
    assert len(new['profiles'])==5 and len({x['profile_id'] for x in new['profiles']})==5
    assert new['profiles'][-1]['profile_id']==T.PROFILE_ID
    assert new['profiles'][-1]['retains_non_gaussian_functional_density']
    assert new['profiles'][-1]['source_roots']==list(C.ROOT_KEYS)
    assert new['cross_profile_fusion'] is False and new['programme_release']==T.RELEASE


def test_maths_files_explicit_hash_lock():T.math_lock()

def test_new_profile_identity_stable():
    assert D.capabilities()['profiles'][-1]['registry_identity_sha256']==T.profile_identity()==O.identity()
    assert T.guard_digest()==O.GUARD_SHA
    assert len(T.ROOTS)==7

@pytest.mark.parametrize('name',CASES)
def test_all_frozen_r80_models_commit_complete_functional_posterior(tmp_path,name):
    j=make(tmp_path,name)
    before=j.token();assert before['claim']=='ABSTAIN'
    r=j.run(before);snap=j.inspect()
    assert r['component_count']==len(snap['posterior']['components'])>0
    assert snap['status']=='COMMITTED_CURRENT_SYNTHETIC'
    assert snap['posterior']['journal_functional_schema']=='FFBBP_R81_FULL_POISSON_TILTED_GAUSSIAN_ORIGIN_DENSITY_V1'
    assert snap['posterior']['count_model_frozen_parameters']==case(name)['c']
    assert snap['posterior']['unconditional_gaussian_posterior_claim'] is False
    assert len(snap['source_factors'])==7
    assert snap['posterior']['common_coordinates']==['F0','F1','Z','B0','B1','Q_OPERATOR_E1']
    assert j.token()['claim']=='SOFT_ONLY' and j.token()['programme_release']=='DENY_FULL_RELEASE'
    j.close()

@pytest.mark.parametrize('name',CASES[:10])
def test_independent_b_offline_all_frozen_cases(tmp_path,name):
    j=make(tmp_path,name,True)
    result=j.verify(j.anchor())
    assert result['full_functional_snapshots_recomputed']==1
    assert result['source_factor_rows']==7
    assert result['maximum_absolute_posterior_difference']<T.TOL
    assert all(x['full_functional_gaussian_base_and_poisson_tilt_recomputed'] for x in result['snapshots'])
    j.close()

@pytest.mark.parametrize('field',('gaussian_base_mean','gaussian_base_covariance','posterior_mean','posterior_covariance','functional_tilt'))
def test_posterior_persists_every_functional_field(tmp_path,field):
    j=make(tmp_path,commit=True)
    component=j.inspect()['posterior']['components'][0]
    assert field in component
    if field=='functional_tilt':
        assert component[field]['kind']=='EXP_LINEAR_POISSON_TILT_OVER_FULL_GAUSSIAN_BASE'
        assert component[field]['linear_indices']==[1,2,len(component['coordinates'])-1]
        assert component[field]['count']==case()['c']['count']
    j.close()


def test_source_pending_abstain_and_original_historical_claim(tmp_path):
    j=make(tmp_path,commit=True);head=j.token()
    new=j.correct(head,'test:count','E1_C','CORRECT',change('C','ACTIVE',1))
    assert new['claim']=='ABSTAIN' and new['source_generation']==1
    assert j.inspect()['posterior'] is None and j.inspect()['status']=='SOURCE_PENDING_RECOMPUTE'
    assert j.inspect(0)['status']=='SUPERSEDED_NOT_CURRENT'
    assert j.inspect(0)['claim']=='HISTORICAL_ONLY'
    assert j.inspect()['source_factors'][0]['source_revision']==0
    with pytest.raises(T.Refusal):j.correct(new,'early','E1_C','CORRECT',change('C','ACTIVE',2))
    j.run(new);assert j.inspect()['status']=='COMMITTED_CURRENT_SYNTHETIC';j.close()


@pytest.mark.parametrize('slot,action,payload',[ 
    ('E0_H0','RETURN',{'status':'ACTIVE','marks':[]}),
    ('E0_H1','CORRECT',{'status':'ACTIVE','marks':[]}),
    ('E1_H0','CORRECT',{'status':'ACTIVE','marks':[]}),
    ('E1_H1','CORRECT',{'status':'ACTIVE','marks':[0.1]}),
    ('E1_G','CORRECT',{'status':'ACTIVE','marks':[]}),
    ('E1_C','CORRECT',{'status':'ACTIVE','count':0}),
    ('E1_O','CORRECT',{'status':'ACTIVE','marks':[]}),
])
def test_each_of_seven_raw_source_roots_changes_once(tmp_path,slot,action,payload):
    j=make(tmp_path,'R80_CASE_01_JOINT_GCO_TWO_H_MARKS',True)
    before=j.inspect()['source_factors']
    j.correct(j.token(),'root-'+slot,slot,action,payload)
    after=j.inspect()['source_factors']
    assert len(after)==7
    old={v['slot']:v for v in before};new={v['slot']:v for v in after}
    assert new[slot]['source_revision']==1 and new[slot]['factor_id']!=old[slot]['factor_id']
    assert all(new[x]['factor_id']==old[x]['factor_id'] for x in T.ROOTS if x!=slot)
    assert all(new[x]['source_root']==old[x]['source_root'] for x in T.ROOTS)
    j.run(j.token());assert j.verify(j.anchor())['full_functional_snapshots_recomputed']==2
    j.close()

@pytest.mark.parametrize('slot',('E0_H1','E1_G','E1_C','E1_O'))
def test_withdraw_and_active_empty_or_observed_zero_return(tmp_path,slot):
    j=make(tmp_path,'R80_CASE_01_JOINT_GCO_TWO_H_MARKS',True)
    j.correct(j.token(),'withdraw-'+slot,slot,'WITHDRAW')
    assert next(x for x in j.inspect()['source_factors'] if x['slot']==slot)['factor_role']=='UNAVAILABLE_NO_EVIDENCE'
    j.run(j.token())
    f=slot[-1];payload=change(f,'ACTIVE',0 if f=='C' else [])
    j.correct(j.token(),'return-'+slot,slot,'RETURN',payload)
    assert next(x for x in j.inspect()['source_factors'] if x['slot']==slot)['factor_role']!='UNAVAILABLE_NO_EVIDENCE'
    j.run(j.token())
    assert j.verify(j.anchor())['full_functional_snapshots_recomputed']==3
    j.close()

@pytest.mark.parametrize('slot',('E1_G','E1_C','E1_O'))
def test_scheduled_missing_and_return_to_observed_zero(tmp_path,slot):
    j=make(tmp_path,'R80_CASE_01_JOINT_GCO_TWO_H_MARKS',True)
    f=slot[-1]
    j.correct(j.token(),'missing-'+slot,slot,'MARK_MISSING',change(f,'SCHEDULED_MISSING',None))
    assert next(x for x in j.inspect()['source_factors'] if x['slot']==slot)['factor_role']=='SCHEDULED_MISSING_REPORT_LIKELIHOOD'
    j.run(j.token())
    j.correct(j.token(),'report-'+slot,slot,'REPORT',change(f,'ACTIVE',0 if f=='C' else []))
    j.run(j.token())
    assert j.verify(j.anchor())['source_factor_rows']==21
    j.close()

@pytest.mark.parametrize('bad',[ 
    {'status':'ACTIVE','count':6}, {'status':'ACTIVE','count':-1},
    {'status':'ACTIVE','count':1.5}, {'status':'ACTIVE','count':None},
    {'status':'UNAVAILABLE','count':0},
    {'status':'ACTIVE','count':2,'model':'forged'},
    {'status':'SCHEDULED_MISSING','count':None},
    {'status':'ACTIVE','marks':[1]},
])
def test_nonconforming_c_source_rejected(tmp_path,bad):
    j=make(tmp_path,commit=True)
    old=j.token()
    with pytest.raises((T.Refusal,C.Refusal,ValueError)):
        j.correct(old,'bad-c','E1_C','CORRECT',bad)
    assert j.token()==old;j.close()

@pytest.mark.parametrize('action,payload',[
    ('WITHDRAW',{'status':'UNAVAILABLE','count':None}),
    ('CORRECT',None),
    ('CORRECT',{'status':'ACTIVE','count':2}),
    ('RETURN',{'status':'ACTIVE','count':0}),
    ('ANYTHING',{'status':'ACTIVE','count':0}),
])
def test_wrong_event_transitions_rejected(tmp_path,action,payload):
    j=make(tmp_path,commit=True);old=j.token()
    with pytest.raises(T.Refusal):j.correct(old,'wrong-event','E1_C',action,payload)
    assert j.token()==old;j.close()

@pytest.mark.parametrize('slot,payload',[ 
    ('E1_G',{'status':'ACTIVE','marks':[0.1,0.2]}),
    ('E1_O',{'status':'ACTIVE','marks':[0.1]}),
    ('E0_H1',{'status':'ACTIVE','marks':[23.0]}),
    ('E0_H1',{'status':'SCHEDULED_MISSING','marks':None}),
])
def test_unsupported_observation_law_rejected(tmp_path,slot,payload):
    j=make(tmp_path,'R80_CASE_01_JOINT_GCO_TWO_H_MARKS',True)
    before=j.token()
    with pytest.raises((T.Refusal,C.Refusal)):
        j.correct(before,'wrong-source',slot,'CORRECT',payload)
    assert j.token()==before;j.close()


def test_stale_revision_and_pending_replay_refused(tmp_path):
    j=make(tmp_path,commit=True);before=j.token()
    j.correct(before,'new1','E1_C','CORRECT',change('C','ACTIVE',1))
    with pytest.raises(T.Stale):j.run(before)
    with pytest.raises(T.Stale):j.correct(before,'new2','E1_G','CORRECT',change('G','ACTIVE',[]))
    with pytest.raises(T.Refusal):j.correct(j.token(),'new2','E1_G','CORRECT',change('G','ACTIVE',[]))
    j.close()


def test_initial_mutation_refused(tmp_path):
    j=make(tmp_path)
    with pytest.raises(T.Refusal):j.correct(j.token(),'early','E1_C','CORRECT',change('C','ACTIVE',1))
    assert j.token()['source_generation']==0
    j.close()


def test_duplicate_event_id_refused_after_commit(tmp_path):
    j=make(tmp_path,commit=True)
    j.correct(j.token(),'same-id','E1_C','CORRECT',change('C','ACTIVE',1));j.run(j.token())
    with pytest.raises(T.Refusal):j.correct(j.token(),'same-id','E1_G','CORRECT',change('G','ACTIVE',[]))
    j.close()


def test_prepared_commit_tamper_rejected_atomically(tmp_path):
    j=make(tmp_path);tok=j.token();prepared=j.prepare(tok)
    modified=copy.deepcopy(prepared);modified['posterior_sha']='0'*64
    with pytest.raises(T.Refusal):j.commit(modified,tok)
    assert j.inspect()['posterior'] is None
    j.commit(prepared,tok)
    assert j.verify(j.anchor())['full_functional_snapshots_recomputed']==1
    j.close()


def test_crash_before_commit_rolls_back(tmp_path):
    j=make(tmp_path);tok=j.token()
    with pytest.raises(T.Refusal):j.commit(j.prepare(tok),tok,crash_before_commit=True)
    assert j.token()==tok and j.inspect()['posterior'] is None
    j.run(j.token());assert j.inspect()['status']=='COMMITTED_CURRENT_SYNTHETIC'
    j.close()


def test_same_source_cannot_be_double_counted_as_independent_factor(tmp_path):
    j=make(tmp_path,commit=True)
    old=j.inspect()['source_factors']
    j.correct(j.token(),'update-c','E1_C','CORRECT',change('C','ACTIVE',1))
    new=j.inspect()['source_factors']
    assert len({r['factor_id'] for r in new})==7
    assert sum(a['factor_id']!=b['factor_id'] for a,b in zip(old,new))==1
    j.close()


def test_no_repeated_commit_of_same_generation(tmp_path):
    j=make(tmp_path,commit=True)
    with pytest.raises(T.Refusal):j.run(j.token())
    j.close()


def test_sql_trigger_immutability_guards(tmp_path):
    j=make(tmp_path,commit=True)
    for table in ('joint_snapshots','source_factor_versions'):
        with pytest.raises(sqlite3.IntegrityError):
            j.db.execute(f'UPDATE {table} SET source_gen=source_gen WHERE rowid=(SELECT min(rowid) FROM {table})')
        with pytest.raises(sqlite3.IntegrityError):j.db.execute(f'DELETE FROM {table} WHERE rowid=(SELECT min(rowid) FROM {table})')
    j.close()


def test_sql_event_insert_guard_before_initial_commit(tmp_path):
    j=make(tmp_path)
    with pytest.raises(sqlite3.IntegrityError):
        j.db.execute('INSERT INTO source_events VALUES (?,?,?,?)',(1,'forged','{}','x'))
    j.close()


def test_pending_token_stays_abstain_after_reopen(tmp_path):
    j=make(tmp_path,commit=True);j.correct(j.token(),'pending','E1_C','CORRECT',change('C','ACTIVE',1))
    token=j.token();p=j.path;j.close()
    j=T.Transaction(p)
    assert j.token()==token and j.inspect()['claim']=='ABSTAIN'
    j.run(token)
    assert j.verify(j.anchor())['full_functional_snapshots_recomputed']==2
    j.close()


def test_offline_rejects_bad_expected_anchor(tmp_path):
    j=make(tmp_path,commit=True)
    wrong=j.anchor();wrong['source_generation']=5
    with pytest.raises(O.Refusal):j.verify(wrong)
    j.close()


def test_independent_oracle_tampering_refused(tmp_path,monkeypatch):
    j=make(tmp_path)
    def bad_solve(c):
        out=original(c);out['components'][0]['posterior_mean'][0]+=0.05;return out
    original=T.B.solve;monkeypatch.setattr(T.B,'solve',bad_solve)
    with pytest.raises(T.Refusal):j.prepare(j.token())
    j.close()


def test_gaussian_projection_not_accepted_as_functional_snapshot(tmp_path):
    j=make(tmp_path)
    p=j.prepare(j.token());blob=p['posterior_blob']
    posterior=T.decode(blob,p['posterior_sha'],p['component_count'])
    posterior['components'][0].pop('functional_tilt')
    forged=copy.deepcopy(p);forged['posterior_blob'],forged['posterior_sha'],forged['component_count']=T.serialize(posterior)
    with pytest.raises(T.Refusal):j.commit(forged,j.token())
    j.close()


def test_duplicate_profile_db_rejected(tmp_path):
    j=make(tmp_path);j.close()
    with pytest.raises(T.Refusal):T.Transaction.initialize(tmp_path/'r81.sqlite',case())


def test_fifth_facade_init_run_verify(tmp_path):
    d=D.Broker.initialize(tmp_path/'fifth.sqlite',case(),T.PROFILE_ID)
    token=d.token();assert token['r81_dispatch_schema']==D.SCHEMA
    d.run(token)
    assert d.status()['claim']=='SOFT_ONLY'
    result=d.verify(d.anchor())
    assert result['independent_offline_review']['full_functional_snapshots_recomputed']==1
    d.close()


def test_fifth_facade_wrong_profile_open_refused(tmp_path):
    d=D.Broker.initialize(tmp_path/'fifth.sqlite',case(),T.PROFILE_ID);d.close()
    older=OLD.capabilities()['profiles'][0]['profile_id']
    with pytest.raises(D.Refusal):D.Broker.open(tmp_path/'fifth.sqlite',older)


def test_fifth_facade_epoch_zero_gco_refused(tmp_path):
    d=D.Broker.initialize(tmp_path/'fifth.sqlite',case(),T.PROFILE_ID);d.run(d.token())
    with pytest.raises(D.Refusal):d.correct(d.token(),'bad','C',0,'C','CORRECT',change('C','ACTIVE',1))
    d.close()


def test_fifth_facade_wrong_sensor_refused(tmp_path):
    d=D.Broker.initialize(tmp_path/'fifth.sqlite',case(),T.PROFILE_ID);d.run(d.token())
    with pytest.raises(D.Refusal):d.correct(d.token(),'bad','H',0,'G','CORRECT',{'status':'ACTIVE','marks':[]})
    d.close()


def test_fifth_facade_wrong_expected_token_refused(tmp_path):
    d=D.Broker.initialize(tmp_path/'fifth.sqlite',case(),T.PROFILE_ID)
    token=d.token();token['r81_profile_id']='UNRELATED_PROFILE'
    with pytest.raises(D.Stale):d.run(token)
    d.close()


def test_fifth_facade_source_revision_and_return(tmp_path):
    d=D.Broker.initialize(tmp_path/'fifth.sqlite',case(),T.PROFILE_ID);d.run(d.token())
    d.correct(d.token(),'withdraw','C',1,'C','WITHDRAW')
    assert d.status()['claim']=='ABSTAIN'
    d.run(d.token())
    d.correct(d.token(),'return','C',1,'C','RETURN',{'status':'ACTIVE','count':0})
    d.run(d.token());assert d.verify(d.anchor())['independent_offline_review']['source_factor_rows']==21
    d.close()


def test_full_five_generation_demo(tmp_path):
    from scripts.p1p2_r81_demo import run
    summary=run(tmp_path/'demo')
    assert summary['generations']==5
    assert summary['source_factor_records']==35
    assert summary['component_counts']==[40,40,40,10,10]
    assert summary['review_status']=='PASS_SCOPED_R81_INDEPENDENT_FULL_FUNCTIONAL_POISSON_TILT_REPLAY'


def test_five_generation_demo_reproducible_bytes(tmp_path):
    from scripts.p1p2_r81_demo import run
    a=run(tmp_path/'one');b=run(tmp_path/'two')
    assert a==b
    for filename in ('r81_fifth_profile.sqlite','generation_ledger.json','native_anchor.json','independent_offline_review.json','summary.json'):
        assert (tmp_path/'one'/filename).read_bytes()==(tmp_path/'two'/filename).read_bytes()


def test_replay_on_all_revisions_does_not_reuse_previous_posterior(tmp_path):
    j=make(tmp_path,commit=True);r0=j.inspect()['posterior_sha256']
    j.correct(j.token(),'count-revision','E1_C','CORRECT',change('C','ACTIVE',1))
    assert j.inspect(0)['posterior_sha256']==r0
    j.run(j.token());assert j.inspect()['posterior_sha256']!=r0
    assert j.verify(j.anchor())['full_functional_snapshots_recomputed']==2
    j.close()


def test_refuse_releasing_fifth_profile():
    assert D.capabilities()['programme_release']==T.RELEASE
    assert not D.capabilities()['operational_authorization']
    assert not D.capabilities()['independent_science']
