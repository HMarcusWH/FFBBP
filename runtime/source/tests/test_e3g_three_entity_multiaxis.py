"""Independent E3/G three-entity *multi-site*, *multi-extent*, *changing-field* oracle.

Fast tests are exact within their finite quadrature; one slow-order check is
specifically numerical convergence, not a universal numerical certificate.
"""
from dataclasses import replace
import json,math,subprocess,sys
from pathlib import Path
import pytest
from ffbbp.common import Refusal,BudgetExceeded,digest
from ffbbp.gaussian_group_bridge_three_entity_multiaxis_reference import three_entity_multiaxis_two_epoch_reference as ref
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from scripts.verify_e3g_three_multiaxis import model_for_case,run


def model():return model_for_case(0,20261013)

def epochs(m=None,*,all_unavailable=False):
    m=m or model();rows=[]
    for t in range(2):
        opp=[]
        for name in sorted(m.observation.sensors):
            source=digest(('three-multiaxis',t,name))
            marks=((.2,),) if t==1 and name=='A' and not all_unavailable else ()
            opp.append(GaussianSensorOpportunity(t,name,f'full_{t}_{name}',source,t+.4,
                marks,'UNAVAILABLE' if all_unavailable else 'ACTIVE',raw_origin_sha256=source))
        rows.append(GaussianPhysicalEpoch(t,t,t+1,tuple(opp)))
    return tuple(rows)


def test_joint_prior_normalization_all_unavailable():
    m=model();p=ref(m,epochs(m,all_unavailable=True))
    assert abs(p['log_evidence'])<1e-12
    for key in ('cardinality_epoch0','cardinality_epoch1','field_epoch0','field_epoch1'):
        assert abs(sum(p[key].values())-1)<1e-12
    assert p['cardinality_epoch1']['3']>0
    assert p['numerical_interval_certified'] is False


def test_two_sites_two_extents_and_evolving_fields_are_jointly_nontrivial():
    m=model();z=ref(m,epochs(m))
    assert z['evaluated_complete_histories']>100
    assert z['p_same_site_of_first_two_live_epoch1']>0
    assert z['field_epoch0']!=z['field_epoch1']
    assert 0<z['field_epoch1']['0']<1
    assert 0<z['p_cogroup_0_1_epoch1']<1
    assert z['ordinal_extent_given_present'][1]['0']['1']>0
    assert z['ordinal_site_given_present'][1]['0']['1']>0


def test_interacting_spatial_gibbs_changes_same_site_probability():
    m=model();e=epochs(m)
    z=ref(m,e)
    b=replace(m.group.base,group_motion_coupling=-.9,nongroup_motion_coupling=.85)
    alt=replace(m,group=replace(m.group,base=b))
    zz=ref(alt,e)
    assert abs(z['p_same_site_of_first_two_live_epoch1']-zz['p_same_site_of_first_two_live_epoch1'])>1e-3


def test_future_returns_update_earlier_group_or_field():
    m=model();e=epochs(m)
    a=ref(m,e)
    op=e[1].opportunities[0]
    ep=replace(e[1],opportunities=(replace(op,marks=((1.25,),)),)+e[1].opportunities[1:])
    z=ref(m,(e[0],ep))
    assert abs(z['p_cogroup_0_1_epoch0']-a['p_cogroup_0_1_epoch0'])>1e-5 or abs(z['field_epoch0']['0']-a['field_epoch0']['0'])>1e-5


def test_budget_exhaustion_refuses_instead_of_partial_posterior():
    m=model()
    with pytest.raises(BudgetExceeded):ref(m,epochs(m),max_terms=2)
    with pytest.raises(BudgetExceeded):ref(m,epochs(m),max_states=2)


def test_raw_source_duplicate_or_unavailable_with_marks_refused():
    m=model();e=epochs(m)
    other=e[1].opportunities[0]
    duplicate=replace(other,raw_origin_sha256=e[0].opportunities[0].raw_origin_sha256)
    with pytest.raises(Refusal):ref(m,(e[0],replace(e[1],opportunities=(duplicate,)+e[1].opportunities[1:])))
    # Strict source constructor refuses impossible input even before inference.
    with pytest.raises(Refusal):replace(other,status='UNAVAILABLE',marks=((.2,),))


def test_wrong_sensor_clock_and_unknown_availability_refused():
    m=model();e=epochs(m);op=e[0].opportunities[0]
    for bad in (replace(op,clock_lower=-1.),replace(op,status='UNKNOWN')):
        with pytest.raises(Refusal):ref(m,(replace(e[0],opportunities=(bad,)+e[0].opportunities[1:]),e[1]))


def test_one_epoch_or_wrong_birth_cap_refused():
    m=model();e=epochs(m)
    with pytest.raises(Refusal):ref(m,e[:1])
    b=replace(m.group.base,max_births_per_epoch=3)
    with pytest.raises(Refusal):ref(replace(m,group=replace(m.group,base=b)),e)


def test_two_quadrature_orders_converge_on_joint_multiaxis_fixture():
    m=model();e=epochs(m)
    low=ref(m,e,order=1)
    high=ref(m,e,order=2,max_terms=2_000_000)
    assert high['evaluated_complete_histories']>low['evaluated_complete_histories']
    assert abs(high['log_evidence']-low['log_evidence'])<.003
    assert abs(high['field_epoch1']['0']-low['field_epoch1']['0'])<.003
    assert high['numerical_interval_certified'] is False


def test_source_separated_campaign_pilot():
    r=run(cases=3,particles=1000,smooth_cases=0)
    assert r['passed']==3 and r['refused']==0 and r['failed']==0
    assert r['event_counts']['SPLIT']+r['event_counts']['MERGE']>=0


def test_cli_produces_new_independent_numerical_reference(tmp_path):
    m=model();e=epochs(m)
    mp=tmp_path/'model.json';ep=tmp_path/'epochs.json';out=tmp_path/'result.json'
    mp.write_text(json.dumps(m.to_dict()));ep.write_text(json.dumps([x.to_dict() for x in e]))
    root=Path(__file__).resolve().parents[1]
    q=subprocess.run([sys.executable,'-m','ffbbp','e3-g-joint-history',
          '--model',str(mp),'--epochs-json',str(ep),'--particles','80',
          '--path-draws','4','--max-backward-terms','400',
          '--compare-three-entity-multiaxis','--three-multiaxis-order','1',
          '--out',str(out)],cwd=root,capture_output=True,text=True,timeout=45)
    assert q.returncode==0, q.stderr
    z=json.loads(out.read_text())
    assert z['three_entity_multiaxis_reference']['numerical_interval_certified'] is False
    assert z['three_entity_multiaxis_diagnostics']['scope'].startswith('3_ORDINALS')


def test_restricting_axes_reproduces_independent_dev17_three_entity_oracle():
    """Source-lineage reduction: same model => same law without spatial/extent/field."""
    from scripts.verify_e3g_three_entity_and_durable import model_for_case as old_case
    from ffbbp.gaussian_group_bridge_three_entity_temporal_reference import three_entity_two_epoch_reference
    from scripts.verify_e3_g_bridge import world_step,gen_epoch
    import random
    m=old_case(0,20261013);rng=random.Random(12345)
    state=None;eps=[]
    for t in range(2):
        state,_=world_step(m,state,rng)
        eps.append(gen_epoch(m,state,rng,0,t))
    previous=three_entity_two_epoch_reference(m,eps,order=2)
    new=ref(m,eps,order=2)
    assert abs(new['log_evidence']-previous['log_evidence'])<2e-12
    for key in ('cardinality_epoch0','cardinality_epoch1'):
        assert max(abs(new[key][j]-previous[key][j]) for j in previous[key])<2e-12
    assert abs(new['p_cogroup_0_1_epoch1']-previous['p_cogroup_0_1_epoch1'])<2e-12
