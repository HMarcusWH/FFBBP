"""Independent-history exact Fraction recomposition of a D24N source enclosure."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from fractions import Fraction as F
from .e7_e3g_d24m_independent import COUNT
PARENT='FFBBP_D24M_MIXED_SURVIVOR_NEWBORN_TERMINAL_CERTIFICATE_V1'
CASE='FFBBP_D24N_DISJOINT_ADAPTIVE_TWO_SURVIVOR_BETA_PARTITION_V1'
SCHEMA='FFBBP_D24N_SOURCE_BOUND_ADAPTIVE_TWO_SURVIVOR_TERMINAL_CERTIFICATE_V1'
TARGET='2_births_two_survive_no_late'
IDS=('model_sha256','profile_sha256','observations_sha256')
FLAGS=('selected_sensor_mask_preserved','field_group_site_extent_shared_nuisance_complete',
 'source_exact_rational_y_sqrt_Beta_partition','conditional_survivor_Beta_means_variances',
 'source_d24l_two_response_hessian_bound','four_site_gibbs_denominator_preserved',
 'adaptive_priority_not_integrand','interval_disjoint_partition_certified',
 'inherited_exp_Gaussian_lemmas_required','interval_intersection_enforced')


def compose(parent,case,strict=True):
    if (parent.get('schema')!=PARENT or parent.get('claim')!='SOFT_ONLY' or
        parent.get('mandatory_abstention') is not True):
        raise ValueError('D24N parent must be the frozen D24M terminal-count source certificate')
    if (case.get('schema')!=CASE or case.get('claim')!='SOFT_ONLY' or
        case.get('mandatory_abstention') is not True or
        case.get('decision')!='ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY'):
        raise ValueError('D24N stage claim not admitted')
    if any(case.get(k)!=parent.get(k) for k in IDS):raise ValueError('D24N source/provenance drift')
    if (case.get('history_key')!=TARGET or type(case.get('base_grid')) is not int or
        case['base_grid'] not in (2,3,4) or type(case.get('max_splits')) is not int or
        not 0<=case['max_splits']<=512 or
        case.get('curvature_slices') not in (2,4,8) or
        case.get('initial_cells')!=case['base_grid']**4 or
        case.get('total_cell_evaluations')!=case['initial_cells']+2*case['max_splits'] or
        case.get('leaves')!=case['initial_cells']+case['max_splits'] or
        case.get('exact_parent_Beta_mass')!='1' or
        len(case.get('split_history',[]))!=case['max_splits'] or
        len(case.get('curvature_suprema_exact',{}))!=64 or
        type(case.get('partition_sha256')) is not str or len(case['partition_sha256'])!=64 or
        any(case.get(x) is not True for x in FLAGS) or
        case.get('full_joint_posterior_certified') is not False or
        case.get('external_detection_qualified') is not False):
        raise ValueError('D24N adaptive source-grid proof, scope or coverage incomplete')
    if set(parent.get('all_histories',{}))!=set(COUNT):raise ValueError('D24N ten-history partition broken')
    current={n:(F(row['lower_exact']),F(row['upper_exact'])) for n,row in parent['all_histories'].items()}
    if any(not 0<a<=b or parent['all_histories'][n]['count']!=COUNT[n] for n,(a,b) in current.items()):
        raise ValueError('D24N inherited history missing or negative')
    x,y=F(case['continuous_density_lower_exact']),F(case['continuous_density_upper_exact'])
    if not 0<x<=y:raise ValueError('D24N nonpositive source history')
    oldlo,oldhi=current[TARGET];newlo=max(oldlo,x);newhi=min(oldhi,y)
    if not 0<newlo<=newhi:raise ValueError('D24N empty source intersection')
    current[TARGET]=(newlo,newhi)
    by={k:(sum((a for n,(a,b) in current.items() if COUNT[n]==k),F()),
           sum((b for n,(a,b) in current.items() if COUNT[n]==k),F())) for k in range(3)}
    if any(not 0<a<=b for a,b in by.values()):raise ValueError('D24N evidence denominator invalid')
    tp={};errors=[]
    for k in range(3):
        a,b=by[k]
        pl=a/(a+sum((by[j][1] for j in range(3) if j!=k),F()))
        pu=b/(b+sum((by[j][0] for j in range(3) if j!=k),F()))
        o=parent['terminal_probabilities'][str(k)]
        q=F(o['q2_exact']);d=F(o['D12_allowance_exact'])
        if not F(o['posterior_lower_exact'])<=pl<=pu<=F(o['posterior_upper_exact']):
            raise ValueError('D24N posterior bound worsened')
        error=max(abs(pl-q-d),abs(pu-q+d))
        if error>F(o['absolute_error_upper_exact']):raise ValueError('D24N error bound worsened')
        errors.append(error)
        tp[str(k)]={'evidence_lower_exact':str(a),'evidence_upper_exact':str(b),
          'posterior_lower_exact':str(pl),'posterior_upper_exact':str(pu),
          'posterior_display':[float(pl),float(pu)],'q2_exact':str(q),
          'D12_allowance_exact':str(d),'absolute_error_upper_exact':str(error),'error_display':float(error)}
    tv=max(errors);old=F(parent['D24M_tv_upper_exact'])
    if strict and not tv<old:raise ValueError('D24N requires true source-bound TV improvement')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
      'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL',**{k:parent[k] for k in IDS},
      'D24M_tv_upper_exact':str(old),'D24N_tv_upper_exact':str(tv),
      'D24N_tv_upper_display':float(tv),'strict_improvement':tv<old,
      'TV_le_0_10_certified':tv<=F(1,10), 'source_integral_interval_improved':(newlo,newhi)!=(oldlo,oldhi),
      'source_history_lower_exact':str(newlo),'source_history_upper_exact':str(newhi),
      'source_history_display':[float(newlo),float(newhi)],
      'stage_partition_sha256':case['partition_sha256'],'base_grid':case['base_grid'],'max_splits':case['max_splits'],
      'ten_history_classes_complete':True,
      'other_nine_histories_unchanged':all(current[n]==(F(p['lower_exact']),F(p['upper_exact'])) for n,p in parent['all_histories'].items() if n!=TARGET),
      'all_histories':{n:{'count':COUNT[n], 'lower_exact':str(current[n][0]),'upper_exact':str(current[n][1]),
         'inherited_lower_exact':parent['all_histories'][n]['lower_exact'],
         'inherited_upper_exact':parent['all_histories'][n]['upper_exact'],
         'improved':current[n]!=(F(parent['all_histories'][n]['lower_exact']),F(parent['all_histories'][n]['upper_exact']))} for n in sorted(COUNT)},
      'terminal_probabilities':tp,
      'positive_evidence_denominator':True,
      'full_evidence_lower_exact':str(sum((v[0] for v in by.values()),F())),
      'full_evidence_upper_exact':str(sum((v[1] for v in by.values()),F())),
      'historical_original_D9_archive_recovered':False,
      'full_joint_posterior_or_real_world_detection_qualified':False}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--parent',required=True);a.add_argument('--case',required=True);a.add_argument('--out',required=True)
    v=a.parse_args();out=Path(v.out)
    if out.exists():raise ValueError('D24N certificate overwrite denied')
    result=compose(json.loads(Path(v.parent).read_text()),json.loads(Path(v.case).read_text()))
    out.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24N source-bound terminal TV <=',result['D24N_tv_upper_display'])
