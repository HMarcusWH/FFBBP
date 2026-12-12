"""D24BL: source-conditional complete original k=1,s=1,j=0 history enclosure.

Uses D24BK integrated parent-Beta/child-half probability enclosures with
uniform-on-each-cell source spatial, extent and original sensor Janossy bounds.
No full original Python float instruction-DAG proof. PRIVATE / SOFT_ONLY.
"""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from functools import lru_cache
from hashlib import sha256
import json
from ffbbp.d24bj_survivor_origin_audit import source_inputs,CASES,Refusal
from ffbbp.d24bk_parent_grid import axis_cell,validate_source
from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
from ffbbp.d24au_survivor_beta_cells import mixed_site_intervals
from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site
from ffbbp.d24ar_global_envelope import f,exp_bounds,_source_pop_first_bounds,ordered

HISTORY='1_births_survive_no_late'
CLAIM='PRIVATE_SOFT_ONLY_SOURCE_CONDITIONAL_SINGLE_SURVIVOR_COMPLETE_HISTORY'
SCHEMA='FFBBP_D24BL_ORIGINAL_SINGLE_SURVIVOR_HISTORY_INTERVAL_V1'
UPPERS={'C06_B1_unavailable_unscheduled':'0.1502614491538477',
        'C08_B1_shift_minus025':'0.3297337790271541'}
D24BH_CUSTODY={
'C06_B1_unavailable_unscheduled':'4c34b6010a255e24802e7327e548a1593f92a6ce55ede7c82569a99300300253',
'C08_B1_shift_minus025':'26034cbbedcdbafd9227eb0f57640d252718e27179a91c9df688e8b288383056'}
PARENT_CUSTODY={
'C06_B1_unavailable_unscheduled':'ccff8646ee86f1a05821363cf3ab9d4980251dfb13b18a363e8eec2db851aede',
'C08_B1_shift_minus025':'b038c4b1db30a77e2b769f13ebdf574a4630f56ee330df109db243414b54fa61'}

def original_factor_bounds(root:Path,case:str,n:int):
    """Integrates a complete source disjoint history (k0=1,s1=1,j1=0).

    True conditional on each parent/child Beta grid cell, every source
    spatial, group, extent, population and likelihood factor is enclosed.
    This is a *source-conditional* enclosure using inherited rigorous factor
    primitives; source-executable IEEE/library rounding remains unaudited.
    """
    if case not in CASES or n not in (4,8):raise Refusal('unsupported frozen case/grid')
    root=Path(root);validate_source(root,case)
    model,pr,ep=source_inputs(root,case)
    b=model.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count)!=(2,2,2,2):
        raise Refusal('original population cap changed')
    birth=_source_pop_first_bounds(b)[1]
    g=sum((f(x) for x in b.group_event_weights),Q(0))
    if g<=0:raise Refusal('nonpositive source group row')
    lam=f(b.birth_rate);el,eh=exp_bounds(f(b.population_coupling))
    if not (0<el<=eh):raise Refusal('nonpositive original Gibbs coefficient')
    old_mass={}
    for a,j in product(range(n),repeat=2):
        old_mass[a,j]={}
        for c,d in product((0,1),repeat=2):
            x=tuple(map(Q,axis_cell(0,n,a,c)['integrated_joint']))
            y=tuple(map(Q,axis_cell(1,n,j,d)['integrated_joint']))
            old_mass[a,j][c,d]=(x[0]*y[0],x[1]*y[1])
    # Source birth+survival kernel is normalized; outward joint boxes enclose 1.
    masslo=sum((z[0] for x in old_mass.values() for z in x.values()),Q(0))
    masshi=sum((z[1] for x in old_mass.values() for z in x.values()),Q(0))
    if not 0<masslo<=1<=masshi:raise Refusal('invalid integrated parent-grid Beta normalization')

    @lru_cache(None)
    def old_sites(field,ai,bi):
        boxes=(((Q(ai,n),Q(ai+1,n)),(Q(bi,n),Q(bi+1,n))),)
        return cell_sites(b,field,boxes,False)
    @lru_cache(None)
    def old_emit(field,ai,bi,s,e):
        _,gain=old_sites(field,ai,bi)
        return cell_epoch_emission(model,pr,ep[0],gain,(s,),(e,))
    @lru_cache(None)
    def young_emit(field,c,d,site0,ext0):
        boxes=(((Q(c,2),Q(c+1,2)),(Q(d,2),Q(d+1,2))),)
        probabilities,gains=mixed_site_intervals(b,field,boxes,1,(site0,),False)
        site_like={}
        for s in probabilities:
            lo=hi=Q(0)
            for e in (0,1):
                ext=extent_weight(model,s,(e,),1,(ext0,))
                eprob=cell_epoch_emission(model,pr,ep[1],gains,s,(e,))
                lo+=ext*eprob[0];hi+=ext*eprob[1]
            site_like[s]=ordered(lo,hi)
        return bounded_expectation_by_site(probabilities,site_like)
    @lru_cache(None)
    def event(site0):
        ps=f(b.survival_by_site[site0]);
        zlo=1+lam+ps*lam*(el-1)
        zhi=1+lam+ps*lam*(eh-1)
        if not 0<zlo<=zhi:raise Refusal('invalid source surviving event normalizer')
        return (ps/zhi,ps/zlo)

    components={};lo=hi=Q(0)
    for f0,f1 in product((0,1),repeat=2):
        v0=v1=Q(0)
        for a,j in product(range(n),repeat=2):
            probs,_=old_sites(f0,a,j)
            for s,e in product((0,1),repeat=2):
                ps=probs[(s,)]
                pext=f(model.extent_initial_by_site[s][e])
                old=old_emit(f0,a,j,s,e)
                ev=event(s)
                lold=ps[0]*pext*old[0]*ev[0]
                uold=ps[1]*pext*old[1]*ev[1]
                for c,d in product((0,1),repeat=2):
                    bm=old_mass[a,j][c,d]
                    young=young_emit(f1,c,d,s,e)
                    v0+=lold*bm[0]*young[0]
                    v1+=uold*bm[1]*young[1]
        qfield=f(b.field_initial[f0])*f(b.field_transition[f0][f1])*g*g
        if not 0<qfield:raise Refusal('nonpositive source field/group coefficient')
        pairlo=qfield*birth[0]*v0
        pairhi=qfield*birth[1]*v1
        components[f'{f0},{f1}']={'lo':str(pairlo),'hi':str(pairhi)}
        lo+=pairlo;hi+=pairhi
    if not 0<lo<=hi:raise Refusal('invalid complete history enclosure')
    return {'grid_n':n,'lower_exact':str(lo),'upper_exact':str(hi),
       'beta_only_sum_lower':str(masslo),'beta_only_sum_upper':str(masshi),
       'field_pairs':components,'population_history':HISTORY,
       'source_emission_includes_original_shared_nuisance':True,
       'source_group_coefficients_not_renormalized':True,
       'source_compatible_original_observations':True,
       'source_complete_history_integral_enclosed_under_inherited_factor_primitives':True}

def certify(root:Path,case:str,n:int=8):
    if case not in CASES or n not in (4,8):raise Refusal('unsupported case/grid')
    root=Path(root)
    proof=root/'evidence/d24bk_grid'/f'{case}.D24BK_CERT.json'
    if not proof.exists() or proof.is_symlink() or sha256(proof.read_bytes()).hexdigest()!=PARENT_CUSTODY[case]:
        raise Refusal('unaligned original D24BK evidence')
    old=json.loads(proof.read_bytes())
    if old.get('classification')!='PRIVATE' or old.get('claim')!='PRIVATE_SOFT_ONLY_EXACT_REAL_BETA_SUBKERNEL_ONLY':
        raise Refusal('unsupported predecessor scientific claim')
    result=original_factor_bounds(root,case,n)
    # The compatible old complete original history interval is inherited
    # from D24BH via immutable source chain. Intersection not extrapolation.
    parent_file=root/'evidence/d24bh_factor_dag'/f'{case}.D24BH_CERT.json'
    if parent_file.is_symlink() or not parent_file.is_file() or sha256(parent_file.read_bytes()).hexdigest()!=D24BH_CUSTODY[case]:
        raise Refusal('original complete-history certificate identity changed')
    prev=json.loads(parent_file.read_bytes())
    if prev.get('claim')!='SOFT_ONLY' or prev.get('classification')!='PRIVATE' or prev.get('complete_original_source_instruction_DAG_proved') is not False:
        raise Refusal('incompatible inherited scientific scope')
    rows=prev.get('ten_history_intervals') or []
    row=next((r for r in rows if r.get('history')==HISTORY),None)
    if row is None:raise Refusal('parent complete-history source record absent')
    old_lo,old_hi=Q(row['lower_exact']),Q(row['upper_exact'])
    new_lo,new_hi=Q(result['lower_exact']),Q(result['upper_exact'])
    a,b=max(old_lo,new_lo),min(old_hi,new_hi)
    # A valid independent enclosure must overlap the previous certified box.
    if not 0<a<=b:raise Refusal('conflicting independently enclosed original history')
    updated=[]
    for row0 in rows:
        newrow=dict(row0)
        if row0['history']==HISTORY:
            newrow['lower_exact']=str(a)
            newrow['upper_exact']=str(b)
        updated.append(newrow)
    if len(updated)!=10 or len({r['history'] for r in updated})!=10:
        raise Refusal('incomplete history partition')
    lo=[sum((Q(z['lower_exact']) for z in updated if z['terminal_count']==j),Q(0)) for j in range(3)]
    hi=[sum((Q(z['upper_exact']) for z in updated if z['terminal_count']==j),Q(0)) for j in range(3)]
    floor=sum(lo);ceil=sum(hi)
    if not 0<floor<=ceil:raise Refusal('nonpositive observed evidence denominator')
    q=[Q(z) for z in prev['q2_posterior_exact']]
    if len(q)!=3 or sum(q)!=1:raise Refusal('original count comparator changed')
    endpoints=[]
    for k in range(3):
        other_l=sum((lo[j] for j in range(3) if j!=k),Q(0))
        other_h=sum((hi[j] for j in range(3) if j!=k),Q(0))
        low=lo[k]/(lo[k]+other_h)
        high=hi[k]/(hi[k]+other_l)
        endpoints.extend([(abs(q[k]-low),k,'LOWER'),(abs(q[k]-high),k,'UPPER')])
    score,active,which=max(endpoints)
    prior_score=Q(prev['count_TV_new_upper_exact'])
    if score>prior_score:raise Refusal('unjustified weakening of inherited bound')
    return {'schema':SCHEMA,'case_id':case,'claim':'SOFT_ONLY','classification':'PRIVATE',
         'parent_D24BK_cert_sha256':PARENT_CUSTODY[case],
         'history':HISTORY,'source_parent_grid':n,'source_conditional_details':result,
         'inherited_history_interval':[str(old_lo),str(old_hi)],
         'intersection':[str(a),str(b)],
         'strict_source_history_improvement':a>old_lo or b<old_hi,
         'parent_D24BH_cert_sha256':D24BH_CUSTODY[case],
         'source_history_intervals':updated,
         'original_count_comparator_exact':[str(z) for z in q],
         'evidence_lower_exact':str(floor),'evidence_upper_exact':str(ceil),
         'old_count_TV_upper_exact':str(prior_score),
         'count_TV_upper_exact':str(score),
         'active_count':active,'active_endpoint':which,
         'count_TV_strictly_improved':score<prior_score,
         'count_TV_upper_new_proved':True,
         'C06_previous_Wfree_count_TV_upper':UPPERS[CASES[0]],
         'C08_previous_Wfree_count_TV_upper':UPPERS[CASES[1]],
         'original_binary64_instruction_rounding_proved':False,
         'full_source_instruction_DAG_proved':False,
         'source_conditional_primitive_assumptions_remain':True,
         'full_continuous_vs_atomic_W_TV_small_proved':False,
         'one_percent_posterior_accuracy_proved':False,
         'real_world_source_security_or_legal_authority':False,
         'new_original_B001_B068_full_task_acceptances':0,
         'github_or_lean_used':False}
