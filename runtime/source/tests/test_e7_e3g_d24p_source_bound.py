"""D24P narrow source-bound continuation. Never authorizes full posterior or real-world use."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
import copy,json,pytest
from scripts.e7_e3g_d24p_certify import compose,COUNT
from scripts.e7_e3g_d24p_independent import audit,audit_partition
from scripts.e7_e3g_d24o_independent import check as old_audit

E=Path(__file__).resolve().parents[1]/'evidence'
OLD=E/'e7_e3g_d24o_research';NOW=E/'e7_e3g_d24p_research'

def loaded():
    vals=[json.loads(x.read_text()) for x in (OLD/'D24O_TERMINAL_CERTIFICATE.json',
         OLD/'D24O_FINAL_MIXED_SOURCE.json',NOW/'D24P_EXTENDED_MIXED_SOURCE.json',
         NOW/'D24P_TERMINAL_CERTIFICATE.json')]
    return vals

def test_source_bound_stage_inherits_old_prefix_and_Beta_support():
    old,prior,stage,cert=loaded()
    p=audit_partition(stage,prior)
    assert p['leaves']==273 and p['exact_mass']=='1'
    assert stage['split_history'][:128]==prior['split_history']
    assert cert['stage_partition_sha256']==p['partition_sha256']

def test_original_D24O_certificate_preserved():
    parent=json.loads((E/'e7_e3g_d24n_research/D24N_TERMINAL_CERTIFICATE.json').read_text())
    old,prior,_,_=loaded()
    assert old_audit(parent,prior,old)['total_history_numerical_checks']==4096
    assert old['D24O_tv_upper_display']==0.10098820642675209

def test_independent_fraction_composition_and_corners():
    old,prior,stage,cert=loaded()
    assert compose(old,prior,stage)==cert
    result=audit(old,stage,cert,prior)
    assert result['total_exact_history_vertex_checks']==4096
    assert result['TV_upper_exact']==cert['D24P_tv_upper_exact']
    assert result['source_partition_leaves']==273

@pytest.mark.parametrize('field,invalid',[
   ('model_sha256','wrong'),('profile_sha256','wrong'),('observations_sha256','wrong'),
   ('mandatory_abstention',False),('claim','OPERATIONAL'),('history_key','0_births_0_late'),
   ('full_joint_posterior_qualified',True),('real_world_actor_detection_qualified',True),
   ('base_grid',4),('max_splits',193),('curvature_slices',1),
   ('joint_newborn_taylor',False),('local_newborn_curvature',True),
   ('source_original_population_four_outcome_normalized',False),
   ('source_four_site_group_Gibbs_normalized',False),
   ('source_second_epoch_B_gaussian_mark_025',False),
   ('source_newborn_C2_likelihood_derivative_bound',False),
   ('complete_partition_intersection_only',False),
   ('exact_initial_parent_newborn_Beta_mass','0.9'),
   ('leaf_count',274),('total_evaluations',467)])
def test_composer_rejects_stage_mutations(field,invalid):
    old,prior,stage,_=loaded();stage[field]=invalid
    with pytest.raises((ValueError,KeyError,TypeError)):compose(old,prior,stage)

@pytest.mark.parametrize('field,invalid',[
 ('claim','OPERATIONAL'),('mandatory_abstention',False),
 ('full_joint_posterior_or_real_world_detection_qualified',True),
 ('historical_original_D9_archive_recovered',True),
 ('stage_partition_sha256','0'*64),('D24P_tv_upper_exact','1/10')])
def test_independent_refuses_promotion_or_arithmetic_tamper(field,invalid):
    old,prior,stage,cert=loaded();cert[field]=invalid
    with pytest.raises((ValueError,KeyError,TypeError)):
        audit(old,stage,cert,prior)

@pytest.mark.parametrize('attack',['repeated_split','bad_axis','nonexistent_parent','missing_split','bad_mass','wrong_digest','broken_ancestor'])
def test_independent_partition_refuses_adversarial_geometry(attack):
    old,prior,stage,_=loaded()
    e=stage['split_history']
    if attack=='repeated_split':e[20]=copy.deepcopy(e[19]);e[20]['step']=21
    elif attack=='bad_axis':e[12]['axis']=4
    elif attack=='nonexistent_parent':e[1]['parent_y']=[['0','1/3']]*4
    elif attack=='missing_split':e.pop()
    elif attack=='bad_mass':stage['exact_initial_parent_newborn_Beta_mass']='99/100'
    elif attack=='wrong_digest':stage['partition_sha256']='0'*64
    elif attack=='broken_ancestor':prior['split_history'][10]['axis']=3-prior['split_history'][10]['axis']
    with pytest.raises((ValueError,KeyError,TypeError)):audit_partition(stage,prior)

@pytest.mark.parametrize('name',sorted(COUNT))
def test_all_ten_histories_have_correct_exhaustive_count(name):
    old,_,_,cert=loaded()
    a=cert['all_histories'][name];b=old['all_histories'][name]
    assert a['count']==COUNT[name] and b['count']==COUNT[name]
    assert Q(b['lower_exact'])<=Q(a['lower_exact'])<=Q(a['upper_exact'])<=Q(b['upper_exact'])
    if name!='1_births_survive_1_late':assert a['lower_exact']==b['lower_exact'] and a['upper_exact']==b['upper_exact']

def test_goal_bit_derived_from_exact_tv_not_declared_by_text():
    *_,cert=loaded()
    assert cert['TV_le_0_10_certified']==(Q(cert['D24P_tv_upper_exact'])<=Q(1,10))
    assert cert['claim']=='SOFT_ONLY' and cert['mandatory_abstention'] is True
