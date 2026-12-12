"""D24P source-bound 192-split extension: exact rational terminal-cardinality bound.

Retains D24O source likelihood/operator, changes only exact partition resolution.
No scientific claim beyond one frozen synthetic terminal-cardinality marginal.
"""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
import argparse,hashlib,json

KEY='1_births_survive_1_late'
COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
       '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
       '1_births_survive_1_late':2,'1_births_survive_no_late':1,
       '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
       '2_births_two_survive_no_late':2}
SCHEMA='FFBBP_D24P_FROZEN_MIXED_BETA_ADAPTIVE_TERMINAL_CERTIFICATE_V1'
S_STAGE='FFBBP_D24O_ADAPTIVE_MIXED_SURVIVOR_NEWBORN_SOURCE_BETA_V1'
S_PARENT='FFBBP_D24O_ADAPTIVE_MIXED_SOURCE_BOUND_TERMINAL_CERTIFICATE_V1'
REQUIRED=('local_split_priority_is_only_compute_policy','source_original_population_four_outcome_normalized','source_old_survivor_newborn_STAY_MERGE',
          'source_four_site_group_Gibbs_normalized','source_extent_field_site_and_shared_nuisance_preserved',
          'source_missing_A_no_zero_count_likelihood','source_second_epoch_B_gaussian_mark_025',
          'inherited_D24M_conditional_child_Beta_Taylor','inherited_positive_Gaussian_exp_lemmas_required',
          'exact_y_sqrt_W_Beta_cells_disjoint','complete_partition_intersection_only',
          'source_newborn_exact_Beta_cell_moments','source_newborn_C2_likelihood_derivative_bound')

def compose(parent,oldstage,stage,*,require_improvement=True):
    if parent.get('schema')!=S_PARENT or parent.get('claim')!='SOFT_ONLY' or parent.get('mandatory_abstention') is not True:
        raise ValueError('D24P inherited D24O authority invalid')
    if stage.get('schema')!=S_STAGE or oldstage.get('schema')!=S_STAGE or stage.get('claim')!='SOFT_ONLY':
        raise ValueError('D24P source-bound stage identity invalid')
    for f in ('model_sha256','profile_sha256','observations_sha256'):
        if len(str(parent.get(f,'')))!=64 or not parent[f]==oldstage.get(f)==stage.get(f):
            raise ValueError('D24P frozen source/observation changed')
    for f in REQUIRED:
        if stage.get(f) is not True or oldstage.get(f) is not True:raise ValueError('D24P frozen source dependency lost: '+f)
    if (stage.get('base_grid'),stage.get('max_splits'),stage.get('curvature_slices'))!=(3,192,2):
        raise ValueError('D24P independent source partition profile changed')
    if (oldstage.get('base_grid'),oldstage.get('max_splits'),oldstage.get('curvature_slices'))!=(3,128,2):
        raise ValueError('D24P inherited source partition profile changed')
    if any(v.get('joint_newborn_taylor') is not True or v.get('local_newborn_curvature') is not False for v in (oldstage,stage)):
        raise ValueError('D24P derivative/nuisance operators changed')
    if not (stage.get('exact_initial_parent_newborn_Beta_mass')=='1' and
            stage.get('initial_cells')==81 and stage.get('leaf_count')==273 and
            stage.get('total_evaluations')==465 and len(stage.get('split_history',[]))==192):
        raise ValueError('D24P grid normalization, count or output missing')
    if stage['split_history'][:128]!=oldstage['split_history']:
        raise ValueError('D24P is not an add-only continuation of the inherited partition')
    if not(stage.get('history_key')==KEY and stage.get('mandatory_abstention') is True
      and stage.get('decision')=='ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY'
      and stage.get('full_joint_posterior_qualified') is False
      and stage.get('real_world_actor_detection_qualified') is False):
        raise ValueError('D24P claim scope or history mutated')
    if set(parent.get('all_histories',{}))!=set(COUNT):raise ValueError('D24P history partition changed')
    initial={k:(Q(x['lower_exact']),Q(x['upper_exact'])) for k,x in parent['all_histories'].items()}
    if any(not 0<v[0]<=v[1] or parent['all_histories'][k]['count']!=COUNT[k] for k,v in initial.items()):
        raise ValueError('D24P invalid inherited history mass')
    stage_bounds=(Q(stage['continuous_density_lower_exact']),Q(stage['continuous_density_upper_exact']))
    if not 0<stage_bounds[0]<=stage_bounds[1]:raise ValueError('D24P stage not positive')
    old_bounds=initial[KEY]
    improved=(max(old_bounds[0],stage_bounds[0]),min(old_bounds[1],stage_bounds[1]))
    if not 0<improved[0]<=improved[1]:raise ValueError('D24P source interval incompatible')
    if require_improvement and improved==old_bounds:raise ValueError('D24P source bound unchanged')
    intervals=dict(initial);intervals[KEY]=improved
    mass={j:(sum((v[0] for k,v in intervals.items() if COUNT[k]==j),Q()),
             sum((v[1] for k,v in intervals.items() if COUNT[k]==j),Q())) for j in range(3)}
    if not all(0<a<=b for a,b in mass.values()):raise ValueError('D24P no positive evidence denominator')
    posterior={};upper_tv=Q()
    for j in range(3):
        a,b=mass[j]
        pmin=a/(a+sum((mass[l][1] for l in range(3) if l!=j),Q()))
        pmax=b/(b+sum((mass[l][0] for l in range(3) if l!=j),Q()))
        old=parent['terminal_probabilities'][str(j)]
        q=Q(old['q2_exact']);d=Q(old['D12_allowance_exact'])
        if not Q(old['posterior_lower_exact'])<=pmin<=pmax<=Q(old['posterior_upper_exact']):
            raise ValueError('D24P new probability intervals not nested')
        err=max(abs(pmin-(q+d)),abs(pmin-(q-d)),abs(pmax-(q+d)),abs(pmax-(q-d)))
        if err>Q(old['absolute_error_upper_exact']):raise ValueError('D24P error larger than inherited')
        upper_tv=max(upper_tv,err)
        posterior[str(j)]={'evidence_lower_exact':str(a),'evidence_upper_exact':str(b),
            'posterior_lower_exact':str(pmin),'posterior_upper_exact':str(pmax),
            'posterior_display':[float(pmin),float(pmax)],'q2_exact':str(q),
            'D12_allowance_exact':str(d),'absolute_error_upper_exact':str(err)}
    old_tv=Q(parent['D24O_tv_upper_exact'])
    if require_improvement and not upper_tv<old_tv:raise ValueError('D24P no strict global TV improvement')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
        'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL','historical_original_D9_archive_recovered':False,
        'full_joint_posterior_or_real_world_detection_qualified':False,
        'model_sha256':parent['model_sha256'],'profile_sha256':parent['profile_sha256'],
        'observations_sha256':parent['observations_sha256'],
        'source_stage_schema':S_STAGE,'D24O_parent_tv_upper_exact':str(old_tv),
        'D24P_tv_upper_exact':str(upper_tv),'D24P_tv_upper_display':float(upper_tv),
        'TV_le_0_10_certified':upper_tv<=Q(1,10),
        'strict_improvement':upper_tv<old_tv,'source_history_key':KEY,
        'source_history_lower_exact':str(improved[0]),'source_history_upper_exact':str(improved[1]),
        'source_history_display':[float(improved[0]),float(improved[1])],
        'source_interval_intersection_only':True,'other_nine_histories_unchanged':True,
        'stage_partition_sha256':stage['partition_sha256'],
        'inherited_128_splits_prefix_verified':True,
        'positive_evidence_denominator':True,
        'all_histories':{k:{'count':COUNT[k],'lower_exact':str(v[0]),'upper_exact':str(v[1]),
                 'improved':k==KEY and v!=old_bounds} for k,v in sorted(intervals.items())},
        'terminal_probabilities':posterior,
        'full_evidence_lower_exact':str(sum((v[0] for v in mass.values()),Q())),
        'full_evidence_upper_exact':str(sum((v[1] for v in mass.values()),Q()))}

def main():
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--old-stage',required=True)
    p.add_argument('--new-stage',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    out=Path(a.out)
    if out.exists():raise ValueError('D24P refuses to overwrite any output')
    data=[json.loads(Path(x).read_text()) for x in (a.parent,a.old_stage,a.new_stage)]
    r=compose(*data)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24P: certified-under-assumptions TV=',r['D24P_tv_upper_display'],
        'goal <=0.10=',r['TV_le_0_10_certified'])

if __name__=='__main__':main()
