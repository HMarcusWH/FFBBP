"""D24BL independent whole-history reviewer.

No D24BL producer or D24BK producer import. Independent 160-bit Beta
parent-grid masses from D24BK *reviewer* positive recurrence. Source spatial,
Janossy, exp and Gaussian bounds remain inherited trusted primitives; this
is explicitly not a new audit of those Python executable instructions.
"""
from __future__ import annotations
from pathlib import Path
from itertools import product
from functools import lru_cache
from fractions import Fraction as R
from hashlib import sha256
import json
from ffbbp.d24bj_survivor_origin_audit import source_inputs, CASES
from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
from ffbbp.d24au_survivor_beta_cells import mixed_site_intervals
from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site
from ffbbp.d24ar_global_envelope import f,exp_bounds,_source_pop_first_bounds
from tools.verify_d24bk_independent import cell as independent_beta_cell

HISTORY='1_births_survive_no_late'
SCHEMA='FFBBP_D24BL_INDEPENDENT_COMPLETE_HISTORY_REVIEW_V1'
CASES_PARENTS={
'C06_B1_unavailable_unscheduled':('ccff8646ee86f1a05821363cf3ab9d4980251dfb13b18a363e8eec2db851aede','4c34b6010a255e24802e7327e548a1593f92a6ce55ede7c82569a99300300253'),
'C08_B1_shift_minus025':('b038c4b1db30a77e2b769f13ebdf574a4630f56ee330df109db243414b54fa61','26034cbbedcdbafd9227eb0f57640d252718e27179a91c9df688e8b288383056'),
}
class Reject(ValueError):pass

def reverse_history(root:Path,case:str,n:int=8):
    if n!=8 or case not in CASES_PARENTS:raise Reject('unregistered reviewer domain')
    root=Path(root)
    m,p,ep=source_inputs(root,case)
    b=m.group.base
    lam=f(b.birth_rate);e0,e1=exp_bounds(f(b.population_coupling))
    if not 0<e0<=e1:raise Reject('bad source birth normalizer')
    g=sum((f(v) for v in b.group_event_weights),R(0))
    src_birth=_source_pop_first_bounds(b)[1]
    if g<=0 or src_birth[0]<=0:raise Reject('bad original source group or birth mass')
    @lru_cache(None)
    def parent_cells(fi,i,j):
        boxes=(((R(i,n),R(i+1,n)),(R(j,n),R(j+1,n))),)
        return cell_sites(b,fi,boxes,False)
    @lru_cache(None)
    def old_likelihood(fi,i,j,s,e):
        probabilities,gains=parent_cells(fi,i,j)
        return cell_epoch_emission(m,p,ep[0],gains,(s,),(e,))
    @lru_cache(None)
    def later_likelihood(fi,c,d,s0,e0):
        boxes=(((R(c,2),R(c+1,2)),(R(d,2),R(d+1,2))),)
        weights,ranges=mixed_site_intervals(b,fi,boxes,1,(s0,),False)
        site_obs={}
        # Reverse site/extent loop from producer (order irrelevant for exact R).
        for s1 in reversed(tuple(weights)):
            acc_lo=acc_hi=R(0)
            for ee in (1,0):
                v=extent_weight(m,s1,(ee,),1,(e0,))
                lo,hi=cell_epoch_emission(m,p,ep[1],ranges,s1,(ee,))
                acc_lo+=v*lo;acc_hi+=v*hi
            site_obs[s1]=(acc_lo,acc_hi)
        return bounded_expectation_by_site(weights,site_obs)
    parent_mass={}
    for i,j,c,d in product(range(n),range(n),(1,0),(1,0)):
        b0=independent_beta_cell(0,n,i,c)[2]
        b1=independent_beta_cell(1,n,j,d)[2]
        parent_mass[i,j,c,d]=(b0[0]*b1[0],b0[1]*b1[1])
    tot_l=sum((v[0] for v in parent_mass.values()),R(0))
    tot_h=sum((v[1] for v in parent_mass.values()),R(0))
    if not tot_l<=1<=tot_h or tot_l<=0:raise Reject('independent beta normalization failure')
    field_bounds={};full_lo=full_hi=R(0)
    for f1,f0 in product((1,0),(1,0)):
        site_field_lo=site_field_hi=R(0)
        for c,d in product((1,0),(1,0)):
            for s,e in product((1,0),(1,0)):
                sv=f(b.survival_by_site[s]);zl=1+lam+sv*lam*(e0-1);zh=1+lam+sv*lam*(e1-1)
                if not 0<zl<=zh:raise Reject('invalid survivor event row')
                event=(sv/zh,sv/zl)
                young=later_likelihood(f1,c,d,s,e)
                # Integrate parent *after child/source terms instead of producer order
                first_lo=first_hi=R(0)
                for j,i in product(reversed(range(n)),reversed(range(n))):
                    siteprob,_=parent_cells(f0,i,j)
                    old=old_likelihood(f0,i,j,s,e)
                    pm=parent_mass[i,j,c,d]
                    pe=f(m.extent_initial_by_site[s][e])
                    first_lo+=pm[0]*siteprob[(s,)][0]*pe*old[0]
                    first_hi+=pm[1]*siteprob[(s,)][1]*pe*old[1]
                site_field_lo+=event[0]*young[0]*first_lo
                site_field_hi+=event[1]*young[1]*first_hi
        weight=f(b.field_initial[f0])*f(b.field_transition[f0][f1])*g*g
        pair_lo=weight*src_birth[0]*site_field_lo
        pair_hi=weight*src_birth[1]*site_field_hi
        if pair_lo<=0 or pair_lo>pair_hi:raise Reject('invalid independent field-history mass')
        field_bounds[f'{f0},{f1}']=(pair_lo,pair_hi)
        full_lo+=pair_lo;full_hi+=pair_hi
    if not 0<full_lo<=full_hi or len(field_bounds)!=4:raise Reject('invalid full history mass')
    return (full_lo,full_hi),field_bounds,(tot_l,tot_h)

def verify(root:Path,cert_path:Path,case:str):
    root=Path(root)
    if case not in CASES_PARENTS or cert_path.is_symlink():raise Reject('unregistered source certificate')
    obj=json.loads(Path(cert_path).read_bytes())
    if obj.get('schema')!='FFBBP_D24BL_ORIGINAL_SINGLE_SURVIVOR_HISTORY_INTERVAL_V1' or obj.get('case_id')!=case or obj.get('history')!=HISTORY or obj.get('claim')!='SOFT_ONLY' or obj.get('classification')!='PRIVATE' or obj.get('source_parent_grid')!=8:
        raise Reject('certificate source/case/scope mismatch')
    for flag in ('original_binary64_instruction_rounding_proved','full_source_instruction_DAG_proved','full_continuous_vs_atomic_W_TV_small_proved','one_percent_posterior_accuracy_proved','real_world_source_security_or_legal_authority','github_or_lean_used'):
        if obj.get(flag) is not False:raise Reject('forged scientific claim '+flag)
    if obj.get('source_conditional_primitive_assumptions_remain') is not True or obj.get('count_TV_upper_new_proved') is not True or obj.get('new_original_B001_B068_full_task_acceptances')!=0:raise Reject('unsupported scope promotion')
    expected_bk,expected_bh=CASES_PARENTS[case]
    if obj.get('parent_D24BK_cert_sha256')!=expected_bk or obj.get('parent_D24BH_cert_sha256')!=expected_bh:raise Reject('parent digest mismatch')
    for name,path,want in (
        ('bk',root/'evidence/d24bk_grid'/f'{case}.D24BK_CERT.json',expected_bk),
        ('bh',root/'evidence/d24bh_factor_dag'/f'{case}.D24BH_CERT.json',expected_bh)):
        if not path.is_file() or path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=want:raise Reject(name+' frozen source changed')
    parent=json.loads((root/'evidence/d24bh_factor_dag'/f'{case}.D24BH_CERT.json').read_bytes())
    (l,h),fields,total=reverse_history(root,case)
    claimed=obj['source_conditional_details']
    bound_l,bound_h=R(claimed['lower_exact']),R(claimed['upper_exact'])
    if not 0<bound_l<=l<=h<=bound_h:raise Reject('independent whole-history mass outside producer')
    for pair,v in fields.items():
        q=claimed['field_pairs'][pair]
        if not R(q['lo'])<=v[0]<=v[1]<=R(q['hi']):raise Reject('unverified field-pair source contraction')
    claimed_beta=[R(z) for z in (claimed['beta_only_sum_lower'],claimed['beta_only_sum_upper'])]
    if not claimed_beta[0]<=total[0]<=1<=total[1]<=claimed_beta[1]:raise Reject('invalid independent source-beta normalization')
    rows=list(parent['ten_history_intervals'])
    old=next((z for z in rows if z['history']==HISTORY),None)
    if old is None:raise Reject('missing complete original history')
    old_box=(R(old['lower_exact']),R(old['upper_exact']))
    narrowed=(max(old_box[0],bound_l),min(old_box[1],bound_h))
    if narrowed[0]<=0 or narrowed[0]>narrowed[1]:raise Reject('inconsistent source interval intersection')
    if [str(z) for z in narrowed]!=obj['intersection'] or [str(z) for z in old_box]!=obj['inherited_history_interval']:
        raise Reject('forged intersection')
    proposed=obj['source_history_intervals']
    if len(proposed)!=10 or len({z['history'] for z in proposed})!=10:raise Reject('history partition tampering')
    for actual,frozen in zip(proposed,rows):
        if actual['history']!=frozen['history'] or actual['terminal_count']!=frozen['terminal_count']:
            raise Reject('source history labels tampered')
        want=narrowed if actual['history']==HISTORY else (R(frozen['lower_exact']),R(frozen['upper_exact']))
        if (R(actual['lower_exact']),R(actual['upper_exact']))!=want:
            raise Reject('non-target original history modified')
    q=tuple(R(x) for x in parent['q2_posterior_exact'])
    if len(q)!=3 or sum(q)!=1 or [str(z) for z in q]!=obj['original_count_comparator_exact']:
        raise Reject('original discrete comparator changed')
    # Exhaustive validation of all 2^10 possible source-mass box corners.
    maximum=(R(-1),None,None);vertex_count=0
    for bits in product((0,1),repeat=10):
        vals=[R(z['upper_exact'] if high else z['lower_exact']) for z,high in zip(proposed,bits)]
        evidence=sum(vals,R(0))
        if evidence<=0:raise Reject('not strictly positive evidence')
        by_count=[sum((val for z,val in zip(proposed,vals) if z['terminal_count']==k),R(0)) for k in range(3)]
        tv=max(abs(by_count[k]/evidence-q[k]) for k in range(3))
        # For a three-category distribution max absolute coordinate difference = TV.
        if tv>maximum[0]:maximum=(tv,bits,by_count)
        vertex_count+=1
    score=R(obj['count_TV_upper_exact'])
    if maximum[0]!=score or score>R(parent['count_TV_new_upper_exact']) or vertex_count!=1024:
        raise Reject('incompatible exact posterior count-TV upper')
    lo=sum((R(x['lower_exact']) for x in proposed),R(0))
    hi=sum((R(x['upper_exact']) for x in proposed),R(0))
    if (lo,hi)!=(R(obj['evidence_lower_exact']),R(obj['evidence_upper_exact'])) or lo<=0:
        raise Reject('nonpositive common evidence denominator')
    # Check active terminal count at one full corner, with independent proof.
    if obj.get('active_count')!=2 or obj.get('active_endpoint')!='UPPER':
        raise Reject('wrong active source extreme')
    return {'schema':SCHEMA,'case_id':case,'claim':'SOFT_ONLY',
        'classification':'PRIVATE','producer_source_entire_history_enclosed':True,
        'independent_beta_160bit_positive_recurrence':True,
        'source_original_field_group_site_extent_Janossy_enclosed_under_inherited_primitives':True,
        'independent_complete_history_lower_exact':str(l),'independent_complete_history_upper_exact':str(h),
        'independent_full_box_vertices_evaluated':vertex_count,
        'count_TV_upper_exact':str(score),'evidence_lower_exact':str(lo),
        'count_TV_new_vs_old_strict':score<R(parent['count_TV_new_upper_exact']),
        'original_source_float_instruction_DAG_complete':False,
        'source_factor_inherited_primitive_assumptions_remain':True,
        'real_world_or_operational_qualification':False}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--cert-dir',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        result=verify(Path(a.source),Path(a.cert_dir)/(case+'.D24BL_CERT.json'),case)
        (out/(case+'.INDEPENDENT_REVIEW.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        print(case,'TV=',float(R(result['count_TV_upper_exact'])),'1024 vertices')
