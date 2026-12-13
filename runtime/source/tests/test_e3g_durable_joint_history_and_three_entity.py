"""E1/G atomic FFBSi journal and independently reconstructed 3-entity temporal law."""
from dataclasses import replace,asdict
import json,math,sqlite3,subprocess,sys
import pytest
from ffbbp.common import digest,Refusal,BudgetExceeded,write_json
from ffbbp.gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
from ffbbp.gaussian_group_bridge_durable import DurableGaussianGroupSession
from ffbbp.gaussian_group_bridge_durable_smoothing import DurableGaussianGroupSmoothedSession,SCHEMA
from ffbbp.gaussian_group_bridge_three_entity_temporal_reference import three_entity_two_epoch_reference
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from tests.test_e3g_two_entity_temporal_smoothing import tiny_model,epochs


def three_model(*,coupling=None):
    m=tiny_model(sites=1,extents=1)
    b=m.group.base
    b=replace(b,max_live=3,max_ever_born=3,max_births_per_epoch=2,
          field_values=(b.field_values[0],),field_initial=(1.,),field_transition=((1.,),))
    if coupling is not None:b=replace(b,population_coupling=coupling)
    return replace(m,group=replace(m.group,base=b))


def small_session(tmp_path,**kw):
    return DurableGaussianGroupSmoothedSession(tmp_path/'s.sqlite',tiny_model(sites=1,extents=1),
            [(0,1),(1,2)],particles=16,smoothing_paths=3,
            max_backward_terms=64,**kw)


def test_durable_history_commits_clouds_and_pair_marginals(tmp_path):
    e=epochs(a=(.12,),c=(.8,))
    with small_session(tmp_path) as d:
        r=d.apply(e[1].opportunities[0],expected_generation=0)
        assert r['kind']=='NEW' and r['generation']==1
        assert r['smoothed_joint_history']['smoothed_epochs'][0]['ordinal_pair_posteriors']
        s=d.latest()
        assert s['history_commit_semantics']=='ATOMIC_PARTICLES_CLOUDS_BACKWARD_PATHS_SOURCE_FACTORS'
        assert len(s['full_joint_filtering_clouds'])==2
        assert s['smoothed_joint_history']['sampled_backward_cloud_indices']
        assert s['smoothed_joint_history_digest']==digest(s['smoothed_joint_history'])
        assert s['full_cloud_digest']==digest(s['full_joint_filtering_clouds'])
        assert d.verify()['schema']==SCHEMA
        d.apply(e[0].opportunities[0],expected_generation=1)
        assert d.verify(deep=True)['generation']==2
    with small_session(tmp_path) as r:
        assert r.verify(deep=True)['generation']==2
        assert r.latest()['smoothed_joint_history_digest']==digest(r.latest()['smoothed_joint_history'])
        assert r.latest()['smoothed_joint_history']['source_digest']


def test_durable_history_order_invariance_of_final_source_set(tmp_path):
    e=epochs(a=(.13,),b=(),c=(.6,),d=())
    a=[e[0].opportunities[0],e[1].opportunities[0]]
    b=a[::-1]
    records=[]
    for j,seq in enumerate((a,b)):
        path=tmp_path/f'order{j}.db'
        with DurableGaussianGroupSmoothedSession(path,tiny_model(sites=1,extents=1),
                [(0,1),(1,2)],particles=18,smoothing_paths=3,max_backward_terms=60) as s:
            for k,op in enumerate(seq):s.apply(op,expected_generation=k)
            records.append(s.latest())
    for k in ('posterior','full_joint_filtering_clouds','smoothed_joint_history',
              'smoothed_joint_history_digest','source_ledger_digest'):
        assert records[0][k]==records[1][k]


def test_correction_revisions_recompute_full_smoothed_history(tmp_path):
    e=epochs(a=(.15,),c=(.5,))
    with small_session(tmp_path) as s:
        first=e[0].opportunities[0];s.apply(first,expected_generation=0)
        before=s.latest()['smoothed_joint_history_digest']
        corrected=replace(first,revision=1,source_sha256=digest('rev1'),marks=((1.7,),))
        result=s.apply(corrected,expected_generation=1,expected_revision=0)
        assert result['kind']=='CORRECT'
        assert result['smoothed_joint_history_digest']!=before
        with pytest.raises(Refusal):s.apply(corrected,expected_generation=1,expected_revision=0)
        assert s.verify(deep=True)['generation']==2
    fresh=tmp_path/'fresh.sqlite'
    with DurableGaussianGroupSmoothedSession(fresh,tiny_model(sites=1,extents=1),
            [(0,1),(1,2)],particles=16,smoothing_paths=3,max_backward_terms=64) as s:
        # A fresh run with already revised records must be prepared as new revision 0.
        initial=replace(corrected,revision=0)
        s.apply(initial,expected_generation=0)
        assert s.latest()['smoothed_joint_history']['smoothed_epochs']==result['smoothed_joint_history']['smoothed_epochs']
        assert s.latest()['full_cloud_digest']==digest(s.latest()['full_joint_filtering_clouds'])


def test_wrong_frozen_profile_schema_and_filter_db_refused(tmp_path):
    with small_session(tmp_path) as s:s.apply(epochs()[0].opportunities[0],expected_generation=0)
    with pytest.raises(Refusal):DurableGaussianGroupSmoothedSession(tmp_path/'s.sqlite',tiny_model(sites=1,extents=1),
                        [(0,1),(1,2)],particles=16,smoothing_paths=4,max_backward_terms=64)
    with pytest.raises(Refusal):DurableGaussianGroupSession(tmp_path/'s.sqlite',tiny_model(sites=1,extents=1),
                        [(0,1),(1,2)],particles=16)


def test_fail_after_write_and_backward_budget_leave_no_partial_head(tmp_path):
    e=epochs()
    with small_session(tmp_path) as s:
        with pytest.raises(RuntimeError):s.apply(e[0].opportunities[0],expected_generation=0,fail_after_write=True)
        assert s.verify(deep=True)['generation']==0
        with pytest.raises(Refusal):s.apply(replace(e[0].opportunities[0],revision=1),expected_generation=0)
    with pytest.raises(BudgetExceeded):DurableGaussianGroupSmoothedSession(tmp_path/'too_small.sqlite',tiny_model(sites=1,extents=1),
                      [(0,1),(1,2)],particles=40,smoothing_paths=20,max_backward_terms=100)
    assert not (tmp_path/'too_small.sqlite').exists()


def test_tampered_ancestry_and_source_head_refused(tmp_path):
    with small_session(tmp_path) as s:s.apply(epochs()[0].opportunities[0],expected_generation=0)
    con=sqlite3.connect(tmp_path/'s.sqlite')
    row=con.execute('SELECT snapshot FROM operation_log WHERE seq=1').fetchone()[0]
    obj=json.loads(row);obj['full_joint_filtering_clouds'][0][0]['weight']=0.0
    con.execute('UPDATE operation_log SET snapshot=? WHERE seq=1',(json.dumps(obj),));con.commit();con.close()
    with small_session(tmp_path) as s:
        with pytest.raises(Refusal):s.verify(deep=True)


def test_three_entity_reference_marginal_normalization_and_interaction():
    m=three_model();e=epochs(a=(.1,),c=(.8,))
    r=three_entity_two_epoch_reference(m,e,order=2)
    assert r['complete_history_terms']>1000
    for key in ('cardinality_epoch0','cardinality_epoch1'):
        assert math.fsum(r[key].values())==pytest.approx(1,abs=3e-12)
    assert r['cardinality_epoch0']['3']==0
    assert 0<r['cardinality_epoch1']['3']<1
    assert r['event_merge_epoch0']>0
    assert r['event_split_epoch1']>0
    assert r['p_cogroup_1_2_epoch1']>0
    assert r['p_three_all_cogroup_epoch1']>0
    for t in range(2):
        for i,x in r['ordinal_W_mean_given_present'][t].items():
            if x is not None:assert all(0<z<1 for z in x)
    neutral=three_entity_two_epoch_reference(three_model(coupling=0),e,order=2)
    assert abs(neutral['log_evidence']-r['log_evidence'])>1e-5


def test_three_entity_all_unavailable_normalizes_and_zero_future_factor():
    m=three_model();e=epochs(a=(),b=(),c=(),d=())
    un=[replace(ep,opportunities=tuple(replace(op,status='UNAVAILABLE',marks=()) for op in ep.opportunities)) for ep in e]
    r=three_entity_two_epoch_reference(m,un,order=2)
    assert r['log_evidence']==pytest.approx(0.,abs=2e-12)
    assert r['cardinality_epoch1']['3']>0


def test_three_entity_refusal_scope_duplicate_and_budget():
    m=three_model();e=epochs()
    with pytest.raises(Refusal):three_entity_two_epoch_reference(tiny_model(),e)
    with pytest.raises(Refusal):three_entity_two_epoch_reference(m,e,order=3)
    with pytest.raises(BudgetExceeded):three_entity_two_epoch_reference(m,e,max_terms=8)
    duplicate=replace(e[1].opportunities[0],raw_origin_sha256=e[0].opportunities[0].raw_origin_sha256)
    with pytest.raises(Refusal):three_entity_two_epoch_reference(m,[e[0],replace(e[1],opportunities=(duplicate,e[1].opportunities[1]))])


def test_three_entity_full_smoother_pair_specific_marginals():
    m=three_model();e=epochs()
    sm=GaussianGroupBridgeHistorySmoother(m,particles=850,seed=30)
    result=sm.run(e)
    z=sm.smooth(paths=150,max_backward_terms=150000,include_lineages=True)
    assert len(z['smoothed_epochs'][0]['ordinal_pair_posteriors'])>=1
    p=next(x for x in z['smoothed_epochs'][1]['ordinal_pair_posteriors'] if x['birth_ordinals']==[0,1])
    assert 0<=p['p_both_exist_and_cogroup']<=p['p_both_exist']<=1
    assert len(z['sampled_backward_cloud_indices'])==150
    assert result['cardinality_posterior']['3']>0


def test_three_entity_cli_reference_option(tmp_path):
    m=three_model();e=epochs(a=(.1,),c=(.8,))
    path=tmp_path/'model.json';ep=tmp_path/'e.json';out=tmp_path/'o.json'
    write_json(path,m.to_dict());write_json(ep,[x.to_dict() for x in e])
    subprocess.run([sys.executable,'-m','ffbbp','e3-g-joint-history',
       '--model',str(path),'--epochs-json',str(ep),'--particles','140',
       '--path-draws','10','--max-backward-terms','3000',
       '--compare-three-entity-two-epoch','--quadrature-order','2','--out',str(out)],
       capture_output=True,text=True,check=True)
    data=json.loads(out.read_text())
    assert data['three_entity_two_epoch_numerical_reference']['cardinality_epoch1']['3']>0
    assert data['three_entity_reference_diagnostic']['absolute_final_three_live_error']<.25


def test_durable_history_cli_and_legacy_filter_only_remain_distinct(tmp_path):
    m=tiny_model(sites=1,extents=1);e=epochs()
    p=tmp_path/'model.json';win=tmp_path/'windows.json';ops=tmp_path/'arrivals.json';out=tmp_path/'res.json'
    write_json(p,m.to_dict());write_json(win,[[0,1],[1,2]])
    write_json(ops,[{'opportunity':asdict(e[0].opportunities[0]),
              'expected_generation':0,'expected_revision':None}])
    subprocess.run([sys.executable,'-m','ffbbp','e3-g-durable-history',
         '--model',str(p),'--windows-json',str(win),'--arrivals-json',str(ops),
         '--sqlite',str(tmp_path/'d.sqlite'),'--particles','16',
         '--path-draws','3','--max-backward-terms','64','--out',str(out)],
         capture_output=True,text=True,check=True)
    data=json.loads(out.read_text())
    assert data['session_verify']['schema']==SCHEMA
    assert data['session_verify']['history_cloud_and_path_verified']
    assert data['latest']['smoothed_joint_history']['sampled_backward_cloud_indices']
