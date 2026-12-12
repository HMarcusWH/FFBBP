"""Phase D20 complete initial-two-birth double-survivor mathematical checks."""
from __future__ import annotations
import copy,json,shutil
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import pytest
from ffbbp.common import Refusal
from ffbbp.continuous_influence import _base_stub
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_d20_initial_pair_double_survivor import (
    SCHEMA,_both_survive,_group_row,_second_pair_spatial,_child_boxes,
    _second_pair_full_mixture,certify_initial_pair_both_survive)
from ffbbp.e7_e3g_d19_initial_pair_single_survivor import _one_survivor_probability
from ffbbp.e7_e3g_d18_initial_pair_extinct import _p_zero_given_pair
from ffbbp.e7_e3g_d17_complete_late_pair import _mark_constants
from scripts.e7_e3g_d16_freeze import load
from scripts.e7_e3g_d20_freeze import merge,STAGES
from scripts.e7_e3g_d20_independent_fraction import compute as independent_fraction
from scripts.e7_e3g_d20_independent_witnesses import compute as independent_witness

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence/e7_e3g_d20_research'
def get(name):return json.loads((EVIDENCE/name).read_text())

@pytest.mark.parametrize('name,grid,radius,full',STAGES)
def test_frozen_stage_contract(name,grid,radius,full):
    doc=get(name)
    assert doc['schema']==SCHEMA and doc['claim']=='SOFT_ONLY' and doc['mandatory_abstention']
    assert doc['grid']==grid and doc['cell_count']==grid**4 and doc['exact_Beta_initial_cell_mass']=='1'
    assert doc['second_group_site_extent_exact_mixture_enclosed'] is full
    assert doc['moment_radius_exact']==(str(radius) if radius else None)
    assert doc['evaluated_first_discrete_field_group_site_extent_next_field_terms']==grid**4*128
    assert Q(0)<Q(doc['continuous_density_lower_exact'])<Q(doc['continuous_density_upper_exact'])
    assert doc['full_two_survivor_history_certified'] is True
    assert doc['all_mixed_one_survivor_plus_newborn_histories_certified'] is False
    assert doc['full_continuous_W_quadrature_bias_or_posterior_certified'] is False

@pytest.mark.parametrize('name,grid,radius,full',[
 STAGES[0],STAGES[1],STAGES[2],STAGES[3]])
def test_exact_stage_recomputed(name,grid,radius,full):
    r=certify_initial_pair_both_survive(*load(ROOT),grid=grid,moment_radius=radius,exact_second_mixture=full)
    assert r==get(name)

@pytest.mark.parametrize('grouped,sites',list(product((False,True),list(product((0,1),repeat=2)))))
def test_joint_normalized_both_survive_and_probability_partition(grouped,sites):
    model,profile,epochs=load(ROOT);b=model.group.base
    p0=Q.from_float(b.survival_by_site[sites[0]]);p1=Q.from_float(b.survival_by_site[sites[1]]);eta=Q.from_float(b.population_coupling)
    ans=_both_survive(p0,p1,grouped,eta)
    group=((0,1),) if grouped else ((0,),(1,))
    world=(0,2,((0,sites[0],(.3,.4)),(1,sites[1],(.7,.6))),group)
    src=b.population_kernel(_base_stub(model.group,world))
    p=next(z for survivor,k,z in src if survivor==(0,1) and k==0)
    assert ans[0]-Q(1,10**12)<=Q.from_float(p)<=ans[1]+Q(1,10**12)
    dead=_p_zero_given_pair(sites[0],sites[1],grouped,p0,p1,eta)
    lone0=_one_survivor_probability(p0,p1,grouped,eta,0)
    lone1=_one_survivor_probability(p0,p1,grouped,eta,1)
    assert sum(x[0] for x in (dead,lone0,lone1,ans))<=1<=sum(x[1] for x in (dead,lone0,lone1,ans))

@pytest.mark.parametrize('grouped',(False,True))
def test_second_group_events_normalized_and_source_matched(grouped):
    m,_,_=load(ROOT)
    row=_group_row(m,grouped)
    assert len(row)==2 and sum(row.values(),Q(0))==1
    assert set(e for e,parts in row)==({'STAY','SPLIT'} if grouped else {'STAY','MERGE'})

@pytest.mark.parametrize('oldsites,grouped,field',list(product(list(product((0,1),repeat=2)),(False,True),(0,1))))
def test_actual_second_gibbs_spatial_row_inside_rational_intervals(oldsites,grouped,field):
    m,_,_=load(ROOT)
    w0=(.27,.31);w1=(.63,.72)
    r0=tuple(Q.from_float(x) for x in (m.group.response(field,w0),)*2)
    r1=tuple(Q.from_float(x) for x in (m.group.response(field,w1),)*2)
    # Use exact-real field dot product rather than rounded source response as
    # the point sent to rational spatial bound.
    coeff=tuple(Q.from_float(x) for x in m.group.base.field_values[field])
    r0=(sum(coeff[j]*Q.from_float(w0[j]) for j in range(2)),)*2
    r1=(sum(coeff[j]*Q.from_float(w1[j]) for j in range(2)),)*2
    got=_second_pair_spatial(m,oldsites,grouped,field,r0,r1)
    gr=((0,1),) if grouped else ((0,),(1,))
    old=(0,2,((0,oldsites[0],w0),(1,oldsites[1],w1)),gr)
    src=m.group.spatial_kernel(old,(0,1),gr,field,(w0,w1))
    assert len(got)==len(src)==4
    for (s,p),interval in zip(src,got):
        assert interval[0]-Q(1,10**12)<=Q.from_float(p)<=interval[1]+Q(1,10**12)


def test_four_coordinate_survivor_moment_box_probability():
    m,_,_=load(ROOT)
    box=(Q(0),Q(1,4),Q(1,4),Q(1,2),Q(1,2),Q(3,4),Q(3,4),Q(1))
    inner,pmin,tails=_child_boxes(m,box,Q(2,5))
    assert len(inner)==8 and len(tails)==4
    assert pmin==max(Q(0),1-sum(tails,Q(0)))
    assert all(0<=inner[j]<inner[j+1]<=1 for j in range(0,8,2))


def test_refined_and_moment_bounds_nested_and_q2_source_contained():
    a=get('D20_PAIR_G2_COARSE.json');b=get('D20_PAIR_G2_FULL_MIX.json');c=get('D20_PAIR_G2_FULL_MIX_MOMENTS.json')
    assert Q(a['continuous_density_lower_exact'])<=Q(b['continuous_density_lower_exact'])<=Q(c['continuous_density_lower_exact'])
    assert Q(a['continuous_density_upper_exact'])>=Q(b['continuous_density_upper_exact'])>=Q(c['continuous_density_upper_exact'])
    q=Q.from_float(get('D20_SOURCE_Q2.json')['source_q2_likelihood_contribution_binary64'])
    assert get('D20_SOURCE_Q2.json')['second_epoch_full_pair_paths']==1048576
    for name,_,_,_ in STAGES:
        v=get(name);assert Q(v['continuous_density_lower_exact'])<q<Q(v['continuous_density_upper_exact'])


def test_105digit_reference_points():
    assert independent_witness(ROOT)==get('D20_INDEPENDENT_105DIGIT_WITNESSES.json')


def test_frozen_fraction_and_disjoint_parent_merge():
    assert merge(ROOT)==get('D20_FINAL_MATHEMATICAL_CERTIFICATE.json')
    assert independent_fraction(ROOT)==get('D20_INDEPENDENT_FRACTION.json')
    r=merge(ROOT)
    assert r['all_N0_two_N1_two_survivor_histories_integrated'] is True
    assert r['full_continuous_W_quadrature_bias_or_posterior_certified'] is False
    assert r['mandatory_abstention'] is True
    assert Q(r['new_full_observation_evidence_lower_exact'])>Q(r['inherited_D19_full_observation_evidence_lower_exact'])

@pytest.mark.parametrize('grid,radius,flag',[(0,None,False),(3,None,False),(True,None,False),(1,True,False),(1,Q(1,3),False),(1,None,1)])
def test_bad_grid_tail_or_integrator_option_refused(grid,radius,flag):
    with pytest.raises(Refusal):certify_initial_pair_both_survive(*load(ROOT),grid=grid,moment_radius=radius,exact_second_mixture=flag)


def test_frozen_source_digest_and_observation_nuisance_mutations_refused():
    m,p,e=load(ROOT)
    md=copy.deepcopy(m.to_dict());md['field_return_gain']+=.001
    with pytest.raises(Refusal):certify_initial_pair_both_survive(GaussianGroupBridgeModel.from_dict(md),p,e)
    pd=copy.deepcopy(p.to_dict());pd['shared_state_probability']+=.01
    with pytest.raises(Refusal):certify_initial_pair_both_survive(m,SelectedGaussianProfile.from_dict(pd),e)


def _fixture(tmp):
    target=tmp/'evidence/e7_e3g_d20_research';target.mkdir(parents=True)
    for p in EVIDENCE.glob('*.json'):shutil.copy2(p,target/p.name)
    orig=tmp/'evidence/e7_e3g_d19_research';orig.mkdir(parents=True)
    for name in ('D19_FINAL_MATHEMATICAL_CERTIFICATE.json','D19_FROZEN_CONTENT_HASHES.json'):
        shutil.copy2(ROOT/'evidence/e7_e3g_d19_research'/name,orig/name)
    return target,orig


def test_claim_promotion_refused_by_merge(tmp_path):
    target,parent=_fixture(tmp_path)
    q=target/'D20_PAIR_G2_FULL_MIX_MOMENTS.json';a=json.loads(q.read_text());a['full_continuous_W_quadrature_bias_or_posterior_certified']=True;q.write_text(json.dumps(a))
    with pytest.raises(Refusal):merge(tmp_path)


def test_predecessor_tamper_refused_by_merge(tmp_path):
    target,parent=_fixture(tmp_path)
    p=parent/'D19_FINAL_MATHEMATICAL_CERTIFICATE.json';a=json.loads(p.read_text());a['mandatory_abstention']=False;p.write_text(json.dumps(a))
    with pytest.raises(Refusal):merge(tmp_path)


def test_missing_stage_or_source_diagnostic_refused(tmp_path):
    target,parent=_fixture(tmp_path)
    q=target/'D20_SOURCE_Q2.json';a=json.loads(q.read_text());a['second_epoch_full_pair_paths']=15;q.write_text(json.dumps(a))
    with pytest.raises(Refusal):merge(tmp_path)
    shutil.copy2(EVIDENCE/q.name,q)
    (target/'D20_PAIR_G1_COARSE.json').unlink()
    with pytest.raises(FileNotFoundError):merge(tmp_path)
