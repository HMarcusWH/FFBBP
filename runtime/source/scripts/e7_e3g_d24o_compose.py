"""D24O ten-history exact-rational terminal-cardinality certification.

Source-numerical interval only, based on independently verified frozen D24N.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import argparse,json
COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
       '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
       '1_births_survive_1_late':2,'1_births_survive_no_late':1,
       '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
       '2_births_two_survive_no_late':2}
PARENT='FFBBP_D24N_SOURCE_BOUND_ADAPTIVE_TWO_SURVIVOR_TERMINAL_CERTIFICATE_V1'
CASE='FFBBP_D24O_ADAPTIVE_MIXED_SURVIVOR_NEWBORN_SOURCE_BETA_V1'
SCHEMA='FFBBP_D24O_ADAPTIVE_MIXED_SOURCE_BOUND_TERMINAL_CERTIFICATE_V1'
TARGET='1_births_survive_1_late'
TRUE_FLAGS=('local_split_priority_is_only_compute_policy','source_original_population_four_outcome_normalized',
  'source_old_survivor_newborn_STAY_MERGE','source_four_site_group_Gibbs_normalized',
  'source_extent_field_site_and_shared_nuisance_preserved','source_missing_A_no_zero_count_likelihood',
  'source_second_epoch_B_gaussian_mark_025','inherited_D24M_conditional_child_Beta_Taylor',
  'inherited_positive_Gaussian_exp_lemmas_required','exact_y_sqrt_W_Beta_cells_disjoint',
  'complete_partition_intersection_only')

def compose(parent,stage,require_improvement=False):
    if parent.get('schema')!=PARENT or parent.get('claim')!='SOFT_ONLY' or parent.get('mandatory_abstention') is not True:
        raise ValueError('D24O immutable parent/cap mismatch')
    if stage.get('schema')!=CASE or stage.get('claim')!='SOFT_ONLY' or stage.get('mandatory_abstention') is not True or stage.get('decision')!='ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY':
        raise ValueError('D24O source claim not admitted')
    for field in ('model_sha256','profile_sha256','observations_sha256'):
        if parent.get(field)!=stage.get(field):raise ValueError('D24O model or observation identity drift')
    if (stage.get('history_key')!=TARGET or
        type(stage.get('base_grid')) is not int or stage['base_grid'] not in (2,3,4,5) or
        type(stage.get('max_splits')) is not int or not 0<=stage['max_splits']<=512 or
        stage.get('curvature_slices') not in (1,2,4,8) or
        type(stage.get('local_newborn_curvature')) is not bool or
        type(stage.get('joint_newborn_taylor')) is not bool or
        (stage.get('joint_newborn_taylor') is True and (
           stage.get('source_newborn_exact_Beta_cell_moments') is not True or
           stage.get('source_newborn_C2_likelihood_derivative_bound') is not True or
           len(stage.get('newborn_curvature',{}))!=8)) or
        stage.get('initial_cells')!=stage['base_grid']**4 or
        stage.get('leaf_count')!=stage['initial_cells']+stage['max_splits'] or
        stage.get('total_evaluations')!=stage['initial_cells']+2*stage['max_splits'] or
        len(stage.get('split_history',[]))!=stage['max_splits'] or
        stage.get('exact_initial_parent_newborn_Beta_mass')!='1' or
        len(stage.get('global_curvature',{}))!=8 or
        len(stage.get('partition_sha256',''))!=64 or
        stage.get('second_epoch_tightened_terms',0)<=0 or
        any(stage.get(f) is not True for f in TRUE_FLAGS) or
        stage.get('full_joint_posterior_qualified') is not False or
        stage.get('real_world_actor_detection_qualified') is not False):
        raise ValueError('D24O complete source/partition proof flags missing')
    if set(parent.get('all_histories',{}))!=set(COUNT):raise ValueError('D24O invalid parent ten-history partition')
    entries={n:(Q(rec['lower_exact']),Q(rec['upper_exact'])) for n,rec in parent['all_histories'].items()}
    if any(not 0<a<=b or parent['all_histories'][n]['count']!=COUNT[n] for n,(a,b) in entries.items()):
        raise ValueError('D24O inherited probability law invalid')
    oldlo,oldhi=entries[TARGET]
    lo,hi=Q(stage['continuous_density_lower_exact']),Q(stage['continuous_density_upper_exact'])
    if not 0<lo<=hi:raise ValueError('D24O source integration not positive')
    newlo,newhi=max(oldlo,lo),min(oldhi,hi)
    if not 0<newlo<=newhi:raise ValueError('D24O incompatible source interval intersections')
    entries[TARGET]=(newlo,newhi)
    totals={k:(sum((v[0] for n,v in entries.items() if COUNT[n]==k),Q()),
               sum((v[1] for n,v in entries.items() if COUNT[n]==k),Q())) for k in range(3)}
    if not all(0<a<=b for a,b in totals.values()):raise ValueError('D24O evidence denominator invalid')
    probabilities={};errs=[]
    for k in range(3):
        a,b=totals[k]
        lower=a/(a+sum((totals[j][1] for j in range(3) if j!=k),Q()))
        upper=b/(b+sum((totals[j][0] for j in range(3) if j!=k),Q()))
        parentrec=parent['terminal_probabilities'][str(k)]
        pq=Q(parentrec['q2_exact']);allow=Q(parentrec['D12_allowance_exact'])
        if not Q(parentrec['posterior_lower_exact'])<=lower<=upper<=Q(parentrec['posterior_upper_exact']):
            raise ValueError('D24O posterior intervals not nested')
        error=max(abs(lower-pq-allow),abs(upper-pq+allow))
        if error>Q(parentrec['absolute_error_upper_exact']):raise ValueError('D24O error did not enclose parent')
        probabilities[str(k)]={'evidence_lower_exact':str(a),'evidence_upper_exact':str(b),
          'posterior_lower_exact':str(lower),'posterior_upper_exact':str(upper),
          'posterior_display':[float(lower),float(upper)],'q2_exact':str(pq),
          'D12_allowance_exact':str(allow),'absolute_error_upper_exact':str(error),
          'error_display':float(error)}
        errs.append(error)
    tv=max(errs); oldtv=Q(parent['D24N_tv_upper_exact'])
    if require_improvement and not tv<oldtv:raise ValueError('D24O no strict improvement')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
        'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL',
        'model_sha256':parent['model_sha256'],'profile_sha256':parent['profile_sha256'],
        'observations_sha256':parent['observations_sha256'],
        'D24N_tv_upper_exact':str(oldtv),'D24O_tv_upper_exact':str(tv),
        'D24O_tv_upper_display':float(tv),'strict_improvement':tv<oldtv,
        'TV_le_0_10_certified':tv<=Q(1,10),
        'source_history_lower_exact':str(newlo),'source_history_upper_exact':str(newhi),
        'source_history_display':[float(newlo),float(newhi)],
        'stage_partition_sha256':stage['partition_sha256'],
        'ten_history_classes_complete':True,
        'other_nine_histories_unchanged':all(entries[n]==(Q(rec['lower_exact']),Q(rec['upper_exact']))
                     for n,rec in parent['all_histories'].items() if n!=TARGET),
        'all_histories':{n:{'count':COUNT[n],'lower_exact':str(entries[n][0]),'upper_exact':str(entries[n][1]),
                     'improved':entries[n]!=(Q(parent['all_histories'][n]['lower_exact']),Q(parent['all_histories'][n]['upper_exact']))}
                     for n in sorted(COUNT)},
        'terminal_probabilities':probabilities,'positive_evidence_denominator':True,
        'full_evidence_lower_exact':str(sum((v[0] for v in totals.values()),Q())),
        'full_evidence_upper_exact':str(sum((v[1] for v in totals.values()),Q())),
        'historical_original_D9_archive_recovered':False,
        'full_joint_posterior_or_real_world_detection_qualified':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--case',required=True);
    p.add_argument('--out',required=True);p.add_argument('--require-improvement',action='store_true')
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise ValueError('D24O certificate overwrite refused')
    r=compose(json.loads(Path(a.parent).read_text()),json.loads(Path(a.case).read_text()),a.require_improvement)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24O TV upper =',r['D24O_tv_upper_display'],'met 0.10=',r['TV_le_0_10_certified'])
