"""D24M add-only exact-rational ten-history posterior, inherited D12 allowances."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from fractions import Fraction as F
from .e7_e3g_d24l_independent import COUNT
SCHEMA='FFBBP_D24M_MIXED_SURVIVOR_NEWBORN_TERMINAL_CERTIFICATE_V1'
CASE='FFBBP_D24M_MIXED_SURVIVOR_NEWBORN_SOURCE_SECOND_ORDER_BETA_V1'
PARENT='FFBBP_D24L_TWO_SURVIVOR_SOURCE_BOUND_TERMINAL_CERTIFICATE_V1'
TARGET='1_births_survive_1_late'

def compose(parent,case,require_improvement=True):
    if parent.get('schema')!=PARENT or parent.get('claim')!='SOFT_ONLY' or parent.get('mandatory_abstention') is not True:
        raise ValueError('D24M requires immutable D24L soft-only certificate')
    if case.get('schema')!=CASE or case.get('claim')!='SOFT_ONLY' or case.get('mandatory_abstention') is not True:
        raise ValueError('D24M claim/source admission refused')
    ids=('model_sha256','profile_sha256','observations_sha256')
    if any(case.get(k)!=parent.get(k) for k in ids):raise ValueError('D24M source identity drift')
    if (case.get('history_key')!=TARGET or
       type(case.get('parent_grid')) is not int or case['parent_grid'] not in (2,3,4,5,6,8) or
       type(case.get('newborn_grid')) is not int or case['newborn_grid'] not in (2,3,4,5,6,8) or
       case.get('exact_parent_Beta_cell_count')!=case['parent_grid']**2 or
       case.get('exact_newborn_Beta_cell_count')!=case['newborn_grid']**2 or
       case.get('exact_parent_Beta_mass')!='1' or case.get('exact_newborn_Beta_mass')!='1' or
       case.get('discrete_prefix_terms')!=case['parent_grid']**2*case['newborn_grid']**2*16 or
       case.get('second_epoch_terms_tightened',0)<=0 or
       case.get('curvature_slices') not in (1,2,4,8) or
       case.get('source_integrand_not_replaced') is not True or
       any(case.get(k) is not True for k in (
           'conditional_survivor_Beta_means_variances_exact',
           'genuine_newborn_initial_Beta_integrated',
           'joint_marked_nuisance_Janossy_full_support',
           'population_four_outcome_Gibbs_normalized',
           'mixed_STAY_MERGE_and_four_site_Gibbs_normalized',
           'complete_extent_field_site_group_factors',
           'one_shared_nuisance_sign_per_epoch',
           'observed_mask_A_missing_B_zero_A_zero_B_mark_025'))):
        raise ValueError('D24M missing source-specific proof/coverage flags')
    if set(parent.get('all_histories',{}))!=set(COUNT):raise ValueError('D24M ten-history completeness')
    prior={n:(F(p['lower_exact']),F(p['upper_exact'])) for n,p in parent['all_histories'].items()}
    if any(parent['all_histories'][n]['count']!=COUNT[n] or not 0<prior[n][0]<=prior[n][1] for n in COUNT):
        raise ValueError('D24M inherited partition count/interval invalid')
    a=F(case['continuous_density_lower_exact']);b=F(case['continuous_density_upper_exact'])
    if not 0<a<=b:raise ValueError('D24M invalid source density')
    new=dict(prior);oldlo,oldhi=prior[TARGET];new[TARGET]=(max(oldlo,a),min(oldhi,b))
    if not 0<new[TARGET][0]<=new[TARGET][1]:raise ValueError('D24M contradictory source evidence')
    grouped={k:(sum((v[0] for n,v in new.items() if COUNT[n]==k),F()),
                 sum((v[1] for n,v in new.items() if COUNT[n]==k),F())) for k in range(3)}
    if not all(0<a<=b for a,b in grouped.values()):raise ValueError('D24M nonpositive density')
    probabilities={};errs=[]
    for k in range(3):
        lk,uk=grouped[k]
        low=lk/(lk+sum((grouped[j][1] for j in range(3) if j!=k),F()))
        high=uk/(uk+sum((grouped[j][0] for j in range(3) if j!=k),F()))
        org=parent['terminal_probabilities'][str(k)]
        q=F(org['q2_exact']);d=F(org['D12_allowance_exact'])
        if not F(org['posterior_lower_exact'])<=low<=high<=F(org['posterior_upper_exact']):
            raise ValueError('D24M worsened posterior interval')
        dev=max(abs(low-q-d),abs(high-q+d))
        if dev>F(org['absolute_error_upper_exact']):raise ValueError('D24M worsened cardinality error')
        errs.append(dev)
        probabilities[str(k)]={'evidence_lower_exact':str(lk),'evidence_upper_exact':str(uk),
            'posterior_lower_exact':str(low),'posterior_upper_exact':str(high),
            'posterior_display':[float(low),float(high)],'q2_exact':str(q),
            'D12_allowance_exact':str(d),'absolute_error_upper_exact':str(dev),
            'error_display':float(dev)}
    tv=max(errs);last=F(parent['D24L_tv_upper_exact'])
    if require_improvement and tv>=last:raise ValueError('D24M no strict source-bound TV improvement')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
        'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL',**{k:parent[k] for k in ids},
        'D24L_tv_upper_exact':str(last),'D24M_tv_upper_exact':str(tv),
        'D24M_tv_upper_display':float(tv),'improvement_exact':str(last-tv),
        'strict_improvement':tv<last,'reaches_0_15':tv<=F(15,100),
        'source_history_lower_exact':str(new[TARGET][0]),
        'source_history_upper_exact':str(new[TARGET][1]),
        'source_history_display':[float(new[TARGET][0]),float(new[TARGET][1])],
        'ten_history_classes_complete':True,'other_nine_histories_unchanged':all(new[n]==prior[n] for n in COUNT if n!=TARGET),
        'full_evidence_lower_exact':str(sum((a for a,b in grouped.values()),F())),
        'full_evidence_upper_exact':str(sum((b for a,b in grouped.values()),F())),
        'all_histories':{n:{'count':COUNT[n], 'lower_exact':str(new[n][0]),'upper_exact':str(new[n][1]),
                    'inherited_lower_exact':str(prior[n][0]),'inherited_upper_exact':str(prior[n][1]),
                    'improved':new[n]!=prior[n]} for n in sorted(COUNT)},
        'terminal_probabilities':probabilities,'positive_evidence_denominator':True,
        'historical_original_D9_archive_recovered':False,
        'full_joint_posterior_or_deployment_qualified':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--parent',required=True);ap.add_argument('--case',required=True);ap.add_argument('--out',required=True)
    a=ap.parse_args();p=Path(a.out)
    if p.exists():raise ValueError('D24M refuses frozen output overwrite')
    r=compose(json.loads(Path(a.parent).read_text()),json.loads(Path(a.case).read_text()))
    p.write_text(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24M conditional TV <=',r['D24M_tv_upper_display'])
