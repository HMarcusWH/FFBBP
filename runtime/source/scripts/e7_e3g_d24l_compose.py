"""D24L strict single-history exact-rational terminal-count recomposition.

Uses D24K's ten original disjoint histories, exact D12 q2 numerical allowances,
and one add-only D24L source-integrated two-survivor interval. Strictly no
posterior means, midpoint/MC approximations or alteration of frozen laws.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import json,argparse
from .e7_e3g_d24k_compose import H

SCHEMA='FFBBP_D24L_TWO_SURVIVOR_SOURCE_BOUND_TERMINAL_CERTIFICATE_V1'
PARENT='FFBBP_D24K_SOURCE_BOUND_TERMINAL_CARDINALITY_V1'
CASE='FFBBP_D24L_TWO_SURVIVORS_JOINT_SOURCE_SECOND_ORDER_BETA_V1'


def compose(parent,case):
    if parent.get('schema')!=PARENT or parent.get('mandatory_abstention') is not True:
        raise ValueError('D24L requires authentic D24K positive conditional terminal-count certificate')
    if case.get('schema')!=CASE or case.get('claim')!='SOFT_ONLY' or case.get('mandatory_abstention') is not True:
        raise ValueError('D24L original source-only, soft-scoped integral required')
    ids=('model_sha256','profile_sha256','observations_sha256')
    if any(case.get(x)!=parent.get(x) for x in ids):
        raise ValueError('D24L model/profile/observation identity mismatch')
    if (case.get('history_key')!='2_births_two_survive_no_late' or
        case.get('parent_grid') not in (2,3,4) or
        case.get('parent_cell_count')!=case.get('parent_grid')**4 or
        case.get('curvature_slices') not in (2,4,8) or
        case.get('exact_parent_Beta_mass')!='1' or
        case.get('joint_two_response_second_order_taylor') is not True or
        case.get('conditional_survivor_Beta_exact_means_variance') is not True or
        case.get('four_site_source_Gibbs_positive_normalizers') is not True or
        case.get('first_and_second_group_site_extent_mixtures_complete') is not True or
        case.get('one_shared_nuisance_sign_per_epoch') is not True or
        case.get('source_integrand_not_replaced') is not True or
        case.get('observed_mask_A_missing_B_zero_A_zero_B_mark_025') is not True or
        case.get('number_of_first_epoch_and_next_field_terms') != case['parent_grid']**4*128 or
        case.get('conditional_second_epoch_terms_tightened',0) <= 0 or
        len(case.get('curvature_suprema_exact',{}))!=64):
        raise ValueError('D24L source-specific proof, coverage, or grid contract failed')
    if set(parent.get('all_histories',{}))!=set(H):raise ValueError('D24L missing 10 history partition')
    prev={n:(F(x['lower_exact']),F(x['upper_exact'])) for n,x in parent['all_histories'].items()}
    if any(not 0<prev[n][0]<=prev[n][1] or parent['all_histories'][n]['count']!=H[n] for n in H):
        raise ValueError('D24L invalid inherited history or terminal count')
    target=case['history_key']
    lo=F(case['continuous_density_lower_exact']);hi=F(case['continuous_density_upper_exact'])
    if not 0<lo<=hi:raise ValueError('D24L source likelihood positivity failed')
    final=dict(prev);a,b=prev[target];final[target]=max(a,lo),min(b,hi)
    if not 0<final[target][0]<=final[target][1]:raise ValueError('D24L conflicting source bounds')
    by={k:(sum((v[0] for n,v in final.items() if H[n]==k),F()),
           sum((v[1] for n,v in final.items() if H[n]==k),F())) for k in range(3)}
    if any(not 0<a<=b for a,b in by.values()):raise ValueError('D24L nonpositive common evidence')
    probs={};err=[]
    for k in range(3):
        a,b=by[k]
        lower=a/(a+sum((by[j][1] for j in range(3) if j!=k),F()))
        upper=b/(b+sum((by[j][0] for j in range(3) if j!=k),F()))
        origin=parent['terminal_probabilities'][str(k)]
        q=F(origin['q2_exact']);d=F(origin['D12_allowance_exact'])
        delta=max(abs(lower-q-d),abs(upper-q+d))
        if not F(origin['posterior_lower_exact'])<=lower<=upper<=F(origin['posterior_upper_exact']):
            raise ValueError('D24L posterior interval not nested')
        if delta>F(origin['absolute_error_upper_exact']):raise ValueError('D24L D12 numerical bounds widened')
        probs[str(k)]={'evidence_lower_exact':str(a),'evidence_upper_exact':str(b),
            'posterior_lower_exact':str(lower),'posterior_upper_exact':str(upper),
            'posterior_display':[float(lower),float(upper)],'q2_exact':str(q),
            'D12_allowance_exact':str(d),'absolute_error_upper_exact':str(delta),
            'error_display':float(delta)}
        err.append(delta)
    tv=max(err);old=F(parent['D24K_tv_upper_exact'])
    if not tv<old:raise ValueError('D24L only seals a strictly stronger numerical certificate')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY',
        'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL', 'mandatory_abstention':True,
        **{s:parent[s] for s in ids},
        'D24K_tv_upper_exact':str(old),'D24L_tv_upper_exact':str(tv),
        'D24L_tv_upper_display':float(tv),'strict_improvement':True,
        'improvement_exact':str(old-tv),'parent_grid':case['parent_grid'],
        'case_history_key':target,
        'source_history_lower_exact':str(final[target][0]),
        'source_history_upper_exact':str(final[target][1]),
        'full_evidence_lower_exact':str(sum((v[0] for v in by.values()),F())),
        'full_evidence_upper_exact':str(sum((v[1] for v in by.values()),F())),
        'all_histories':{n:{'count':H[n], 'lower_exact':str(final[n][0]),
          'upper_exact':str(final[n][1]),'inherited_lower_exact':str(prev[n][0]),
          'inherited_upper_exact':str(prev[n][1]),
          'improved':final[n]!=prev[n]} for n in sorted(H)},
        'other_nine_histories_unchanged':all(final[n]==prev[n] for n in H if n!=target),
        'terminal_probabilities':probs,
        'positive_evidence_denominator':True,'historical_original_D9_archive_recovered':False,
        'full_joint_posterior_or_deployment_qualified':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--parent',required=True);ap.add_argument('--case',required=True);ap.add_argument('--out',required=True)
    args=ap.parse_args();out=Path(args.out)
    if out.exists():raise ValueError('D24L refuses output overwrite')
    result=compose(json.loads(Path(args.parent).read_text()),json.loads(Path(args.case).read_text()))
    out.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24L composed TV ≤',result['D24L_tv_upper_display'])
