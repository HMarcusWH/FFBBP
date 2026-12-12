"""D24BQ independent reversed exact-real whole-history review, 16 parent cells.

No import of the D24BQ producer or D24BL producer. Own positive recurrence
for the original conditional Beta cell masses at 160 bits, independent loop
order, exact 1024 complete original history-box vertices. Inherited source
factor envelopes are SHARED premises; native IEEE rounding remains OPEN.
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

SCHEMA='FFBBP_D24BQ_INDEPENDENT_REVERSE_ORDER_SIXTEENTH_HISTORY_V1'
HISTORY='1_births_survive_no_late'
CASES_PARENTS={'C06_B1_unavailable_unscheduled': {'BL': '7fc67a1ed7153fae64844fdf0980aa4c0ba86af09b10a07f09d479cfca7d1ca5', 'BP': 'a4567ba5b551742077c7eb33fc5ec4c48a1cba406ffd00bcaf15f78bdc703600', 'BK': 'ccff8646ee86f1a05821363cf3ab9d4980251dfb13b18a363e8eec2db851aede'}, 'C08_B1_shift_minus025': {'BL': 'bef276faec294ada1d497d752b789c9a9648e7941972afcbd5ea2297636553d8', 'BP': '5a0c7017550f9434e1fe63de8d4e8d2b7cab5cc077ed81cfd17eae8159f42c87', 'BK': 'b038c4b1db30a77e2b769f13ebdf574a4630f56ee330df109db243414b54fa61'}}
class Reject(ValueError):pass

def reverse_history_sixteenth(root:Path,case:str,n:int=16):
    if n!=16 or case not in CASES_PARENTS:raise Reject('unregistered reviewer domain')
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

def verify(root:Path,certpath:Path,case:str):
    root=Path(root);certpath=Path(certpath)
    if case not in CASES_PARENTS or certpath.is_symlink():raise Reject('unregistered frozen C06/C08 source')
    obj=json.loads(certpath.read_bytes())
    if obj.get('schema')!='FFBBP_D24BQ_ORIGINAL_SINGLE_SURVIVOR_SIXTEENTH_INTERVAL_V1' or obj.get('case')!=case or obj.get('parent_grid')!=16 or obj.get('classification')!='PRIVATE' or obj.get('claim')!='SOFT_ONLY':
        raise Reject('unregistered claim/case/parent grid')
    falseflags=('controlled_reference_evaluator_connected_as_native_numerical_accuracy_proof',
    'source_native_IEEE_libm_SciPy_uniform_rounding_certified',
    'full_continuous_vs_atomic_W_TV_small_proved','one_percent_or_high_fidelity_accuracy_proved',
    'real_source_rights_clock_trust_or_operational_authority','github_lean_or_publication_used')
    if any(obj.get(z) is not False for z in falseflags) or obj.get('numerical_native_observed_history_gate')!='NUMERIC_INCONCLUSIVE' or obj.get('original_B001_B068_new_full_acceptances')!=0:
        raise Reject('forged scientific claim')
    if obj.get('source_factor_interval_premises_inherited') is not True or obj.get('controlled_pointwise_reference_not_sufficient_for_uniform_history_rounding') is not True:
        raise Reject('erased numerical premise')
    pins=CASES_PARENTS[case]
    for stage,dir,suf in (('BL','d24bl_full_history','D24BL_CERT'),('BP','d24bp_controlled_beta','D24BP_CERT'),('BK','d24bk_grid','D24BK_CERT')):
        p=root/'evidence'/dir/(case+'.'+suf+'.json')
        if not p.is_file() or p.is_symlink() or sha256(p.read_bytes()).hexdigest()!=pins[stage]:raise Reject('parent source or math certificate changed')
    if obj.get('parent_sha256')!=pins:raise Reject('forged parent source certificate pins')
    frozen=json.loads((root/'evidence/d24bl_full_history'/(case+'.D24BL_CERT.json')).read_text())
    interval,pairs,betamass=reverse_history_sixteenth(root,case)
    cert=obj['source_conditional_details']
    low,high=R(cert['lower_exact']),R(cert['upper_exact'])
    if not 0<low<=interval[0]<=interval[1]<=high:raise Reject('whole-history source interval not independently enclosed')
    for k,vals in pairs.items():
        p=cert['field_pairs'][k]
        if not R(p['lo'])<=vals[0]<=vals[1]<=R(p['hi']):raise Reject('field branch source factor outside producer')
    if not R(cert['beta_only_sum_lower'])<=betamass[0]<=1<=betamass[1]<=R(cert['beta_only_sum_upper']):
        raise Reject('source beta birth-survivor normalization')
    inherited={x['history']:x for x in frozen['source_history_intervals']}
    proposal=obj['ten_history_intervals']
    if len(inherited)!=10 or len(proposal)!=10 or len({x['history'] for x in proposal})!=10:raise Reject('history class substitution')
    prior=inherited[HISTORY]
    actual=(max(low,R(prior['lower_exact'])),min(high,R(prior['upper_exact'])))
    if actual[0]<=0 or actual[0]>actual[1] or list(map(str,actual))!=obj['intersection']:
        raise Reject('wrong original history interval intersection')
    for row in proposal:
        h=row['history']
        if h not in inherited or row['terminal_count']!=inherited[h]['terminal_count']:raise Reject('changed original history identity')
        want=actual if h==HISTORY else (R(inherited[h]['lower_exact']),R(inherited[h]['upper_exact']))
        if (R(row['lower_exact']),R(row['upper_exact']))!=want:raise Reject('non-target original source history tampering')
    if [str(z) for z in (R(x) for x in frozen['original_count_comparator_exact'])]!=obj['q2_count_comparator_exact']:
        raise Reject('finite q2 comparator changed')
    q=[R(v) for v in frozen['original_count_comparator_exact']]
    mx=(R(-1),None,None);vertices=0
    for bits in product((0,1),repeat=10):
        masses=[R(row['upper_exact'] if b else row['lower_exact']) for row,b in zip(proposal,bits)]
        evidence=sum(masses,R(0))
        if evidence<=0:raise Reject('nonpositive common evidence')
        cnt=[sum((val for val,row in zip(masses,proposal) if row['terminal_count']==k),R(0)) for k in range(3)]
        score=max(abs(cnt[k]/evidence-q[k]) for k in range(3))
        if score>mx[0]:mx=(score,bits,cnt)
        vertices+=1
    floor=sum((R(row['lower_exact']) for row in proposal),R(0))
    ceil=sum((R(row['upper_exact']) for row in proposal),R(0))
    if vertices!=1024 or floor<=0 or floor!=R(obj['common_evidence_floor_exact']) or ceil!=R(obj['common_evidence_upper_exact']):
        raise Reject('exact source evidence denominator invalid')
    if mx[0]!=R(obj['new_count_TV_upper_exact']) or mx[0]>=R(frozen['count_TV_upper_exact']) or mx[0]>=R(obj['old_count_TV_upper_exact']):
        raise Reject('unproved count-TV improvement')
    if obj.get('active_count')!=2 or obj.get('active_endpoint')!='UPPER':raise Reject('wrong active endpoint')
    return {'schema':SCHEMA,'case':case,'claim':'SOFT_ONLY','classification':'PRIVATE',
        'independent_160bit_beta_positive_recurrence':True,
        'independent_reverse_source_factor_order':True,
        'shared_inherited_source_factor_interval_primitives_not_reproved':True,
        'independent_original_complete_history_lower_exact':str(interval[0]),
        'independent_original_complete_history_upper_exact':str(interval[1]),
        'independent_all_1024_posterior_vertices_checked':vertices,
        'new_source_conditional_count_TV_upper_exact':str(mx[0]),
        'common_evidence_lower_exact':str(floor),
        'source_native_uniform_IEEE_rounding_proved':False,
        'native_integration_gate':'NUMERIC_INCONCLUSIVE',
        'real_world_or_operational_authority':False}

def dump(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())
