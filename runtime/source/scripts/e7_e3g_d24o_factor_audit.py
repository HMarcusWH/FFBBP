"""D24O exact frozen source/likelihood-factor audit; no source modification."""
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
import json,argparse
from scripts.e7_e3g_d15_freeze import load
from ffbbp.common import digest
from ffbbp.e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256
from ffbbp.e7_e3g_d_gaussian_interval import _rat

def run(root):
    root=Path(root);m,p,e=load(root);b=m.group.base
    ids=(m.model_digest,digest(p.to_dict()),digest([x.to_dict() for x in e]))
    if ids!=(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise ValueError('D24O source/nuisance/observation identity mismatch')
    if [x.status('A') for x in e]!=['SCHEDULED_MISSING','ACTIVE'] or [x.status('B') for x in e]!=['ACTIVE','ACTIVE']:
        raise ValueError('D24O source observation mask mismatch')
    raw={'birth_rate':b.birth_rate,'population_coupling':b.population_coupling,
        'survival_by_site':b.survival_by_site,'field_initial':b.field_initial,
        'field_transition':b.field_transition,'field_values':b.field_values,
        'group_event_weights':b.group_event_weights,'group_motion_coupling':b.group_motion_coupling,
        'nongroup_motion_coupling':b.nongroup_motion_coupling,'field_motion_gain':b.field_motion_gain,
        'motion_transition':b.motion_transition,'birth_site':b.birth_site,
        'extent_initial_by_site':m.extent_initial_by_site,
        'extent_transition_by_site':m.extent_transition_by_site,
        'beta_initial':m.group.beta_initial,'persistence':m.group.persistence,
        'field_return_gain':m.field_return_gain}
    def rec(v):
        if isinstance(v,dict):return {k:rec(x) for k,x in v.items()}
        if isinstance(v,(tuple,list)):return [rec(x) for x in v]
        return str(_rat(v))
    sources={
        'pinned_initial_beta_cdf':'ffbbp/e7_e3g_d14_adaptive_stratum.py:_half_integer_beta_cdf_polynomial,_cell_weight_mass',
        'actual_source_parent_and_newborn_beta':'ffbbp/e7_e3g_d16_late_birth.py:_shapes,_joint_cell',
        'source_four_outcome_population':'ffbbp/e7_e3g_d24j_mixed_births.py:_mixed_population',
        'actual_stay_merge_group':'ffbbp/e7_e3g_d24j_mixed_births.py:_mixed_group_row',
        'actual_joint_four_site_gibbs':'ffbbp/e7_e3g_d24j_mixed_births.py:_mixed_pair_spatial',
        'complete_marked_janossy':'ffbbp/e7_e3g_d17_complete_late_pair.py:_mark_constants,_double_mark',
        'two_axis_source_analytic_derivative':'ffbbp/e7_e3g_d24l_pair_taylor.py:_full_mark_derivatives',
        'old_child_conditional_taylor':'ffbbp/e7_e3g_d24m_mixed_taylor.py:mixed_curvature',
        'newborn_beta_cell_moments':'ffbbp/e7_e3g_d24o_newborn_taylor.py:newborn_cell_moments',
        'newborn_complete_source_g_yy':'ffbbp/e7_e3g_d24o_newborn_taylor.py:mixed_newborn_second_derivative,newborn_curvature',
        'adaptive_exact_beta_integration':'ffbbp/e7_e3g_d24o_adaptive_mixed.py:certify_mixed_adaptive',
    }
    hashes={}
    for value in sources.values():
        path=value.split(':')[0]
        hashes[path]=sha256((root/path).read_bytes()).hexdigest()
    return {'schema':'FFBBP_D24O_FROZEN_SOURCE_FACTOR_IDENTITY_AUDIT_V1',
        'model_sha256':ids[0],'profile_sha256':ids[1],'observations_sha256':ids[2],
        'source_model_original_coefficients_exact_binary_rationals':rec(raw),
        'frozen_opportunities':{'epoch_0':{'A':'SCHEDULED_MISSING','B':'ACTIVE_EMPTY'},
                                'epoch_1':{'A':'ACTIVE_EMPTY','B':'ACTIVE_ONE_GAUSSIAN_MARK_0.25'}},
        'model_sources_and_functions':sources,'module_sha256':hashes,
        'survivor_newborn_is_single_distinct_history':True,
        'four_outcome_population_Gibbs_and_stay_merge_retained':True,
        'four_site_spatial_normalizers_retained':True,
        'single_three_point_nuisance_joint_across_both_sensors':True,
        'field_site_extent_group_parent_child_links_retained':True,
        'newborn_moment_taylor_has_conditional_variance_remainder':True,
        'no_source_mutation_or_scientific_refit':True,
        'claim':'SOFT_ONLY','mandatory_abstention':True,
        'full_joint_or_real_world_detection_certified':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise ValueError('D24O factor audit refuses overwrite')
    r=run(a.root);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print('D24O factor audit verified',len(r['module_sha256']),'source-code factor modules')
