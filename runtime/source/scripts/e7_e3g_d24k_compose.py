"""D24K source-specific, single-history exact-Fraction posterior recomposition.

D24J is an immutable parent; exactly one class can tighten. The source's
frozen D12 reported-q2 arithmetic allowances and all other nine histories
remain unchanged. This is a terminal-cardinality subcertificate, not a full
joint posterior or a real-world detection claim.
"""
from __future__ import annotations
from fractions import Fraction as F
import json,argparse,hashlib
from pathlib import Path

H={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
'1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
'1_births_survive_1_late':2,'1_births_survive_no_late':1,
'2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
'2_births_two_survive_no_late':2}
PARENT_SCHEMA='FFBBP_D24J_SOURCE_BOUND_DEPENDENCY_AWARE_TERMINAL_CARDINALITY_V1'
CASE_SCHEMA='FFBBP_D24K_SECOND_ORDER_SOURCE_SURVIVOR_BETA_V1'
SCHEMA='FFBBP_D24K_SOURCE_BOUND_TERMINAL_CARDINALITY_V1'

def compose(parent,case):
    if parent.get('schema')!=PARENT_SCHEMA or parent.get('mandatory_abstention') is not True:
        raise ValueError('D24K original D24J certified parent unavailable')
    if case.get('schema')!=CASE_SCHEMA or case.get('mandatory_abstention') is not True or case.get('claim')!='SOFT_ONLY':
        raise ValueError('D24K unqualified survivor source integral refused')
    ids=('model_sha256','profile_sha256','observations_sha256')
    if any(case.get(x)!=parent.get(x) for x in ids):
        raise ValueError('D24K frozen model, nuisance or observation mismatch')
    if (case.get('history_key')!='1_births_survive_no_late' or
        case.get('parent_grid') not in (8,16,32) or
        case.get('curvature_response_slices')!=8 or
        case.get('joint_mark_unimodal') is not True or
        case.get('exact_Beta_initial_probability_mass')!='1' or
        case.get('exact_conditional_parent_Beta_mean_and_variance') is not True or
        case.get('second_derivative_encloses_complete_field_site_extent_and_shared_nuisance_likelihood') is not True or
        case.get('source_selected_A_scheduled_missing_B_zero_then_A_zero_B_mark_025') is not True or
        case.get('unmodified_nonpolynomial_source_child_Beta') is not True or
        case.get('source_model_or_observation_modified') is not False or
        case.get('evaluated_discrete_field_site_extent_next_field_terms')!=16*case['parent_grid']**2):
        raise ValueError('D24K unsupported survivor source-integral proof or grid')
    if set(parent.get('ten_histories',{}))!=set(H):
        raise ValueError('D24K incomplete disjoint history inventory')
    prev={n:(F(x['lower_exact']),F(x['upper_exact'])) for n,x in parent['ten_histories'].items()}
    if any(parent['ten_histories'][n].get('count')!=H[n] for n in H):
        raise ValueError('D24K history terminal count changed')
    if any(not 0<a<=b for a,b in prev.values()):raise ValueError('D24K invalid inherited density interval')
    lo=F(case['continuous_density_lower_exact']);hi=F(case['continuous_density_upper_exact'])
    if not 0<lo<=hi:raise ValueError('D24K invalid child-source density interval')
    target='1_births_survive_no_late';a,b=prev[target]
    final=dict(prev);final[target]=(max(a,lo),min(b,hi))
    if final[target][0]>final[target][1]:
        raise ValueError('D24K incompatible source history enclosures')
    by={k:(sum((v[0] for n,v in final.items() if H[n]==k),F()),
           sum((v[1] for n,v in final.items() if H[n]==k),F())) for k in range(3)}
    if not all(0<l<=u for l,u in by.values()):raise ValueError('D24K posterior denominator invalid')
    probs={};errors=[]
    for k in range(3):
        lk,uk=by[k]
        lower=lk/(lk+sum((by[j][1] for j in range(3) if j!=k),F()))
        upper=uk/(uk+sum((by[j][0] for j in range(3) if j!=k),F()))
        old=parent['terminal_probabilities'][str(k)]
        source=F(old['q2_exact']);allowance=F(old['D12_allowance_exact'])
        error=max(abs(lower-source-allowance),abs(upper-source+allowance))
        if not (F(old['posterior_lower_exact'])<=lower<=upper<=F(old['posterior_upper_exact'])):
            raise ValueError('D24K posterior not nested in D24J')
        if error>F(old['absolute_error_upper_exact']):raise ValueError('D24K q2 allowance exceeds old error')
        probs[str(k)]={'evidence_lower_exact':str(lk),'evidence_upper_exact':str(uk),
                     'posterior_lower_exact':str(lower),'posterior_upper_exact':str(upper),
                     'posterior_display':[float(lower),float(upper)],
                     'q2_exact':str(source),'D12_allowance_exact':str(allowance),
                     'absolute_error_upper_exact':str(error),'error_display':float(error)}
        errors.append(error)
    tv=max(errors)
    if tv>F(parent['D24J_tv_upper_exact']):raise ValueError('D24K TV bound regression')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
        'decision':'ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY',
        **{s:parent[s] for s in ids},
        'D24J_tv_upper_exact':parent['D24J_tv_upper_exact'],
        'D24K_tv_upper_exact':str(tv),'D24K_tv_upper_display':float(tv),
        'strict_improvement':tv<F(parent['D24J_tv_upper_exact']),
        'improvement_exact':str(F(parent['D24J_tv_upper_exact'])-tv),
        'survivor_grid':case['parent_grid'],
        'survivor_enclosure_lower_exact':str(final[target][0]),
        'survivor_enclosure_upper_exact':str(final[target][1]),
        'full_evidence_lower_exact':str(sum((v[0] for v in by.values()),F())),
        'full_evidence_upper_exact':str(sum((v[1] for v in by.values()),F())),
        'all_histories':{n:{'count':H[n],'lower_exact':str(final[n][0]),
                            'upper_exact':str(final[n][1]),
                            'D24J_lower_exact':str(prev[n][0]),
                            'D24J_upper_exact':str(prev[n][1]),
                            'improved':final[n]!=prev[n]} for n in sorted(H)},
        'terminal_probabilities':probs,
        'other_nine_histories_unchanged':all(final[n]==prev[n] for n in H if n!=target),
        'positive_evidence_denominator':True,
        'full_joint_field_group_site_extent_posterior_certified':False,
        'historical_original_D9_archive_recovered':False,
        'real_world_actor_identification_or_deployment_qualified':False}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--parent',required=True);a.add_argument('--survivor',required=True);a.add_argument('--out',required=True)
    c=a.parse_args(); p=Path(c.out)
    if p.exists():raise ValueError('D24K output overwrite refused')
    r=compose(json.loads(Path(c.parent).read_text()),json.loads(Path(c.survivor).read_text()))
    p.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print('D24K TV',r['D24K_tv_upper_display'],'improved',r['strict_improvement'])
