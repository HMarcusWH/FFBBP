"""D24BQ sixteenth-cell controlled-source exact-real whole-history enclosure.

Refines *one original observed history* beyond D24BL's eighth cells. This is
NOT a certification of original executable Python/SciPy/libm rounding, nor an
unconditional algorithmic posterior error. Site/emission/Gibbs source factor
interval primitives are inherited mathematical premises, not independently
reproved here. The controlled D24BP evaluation is reference-only.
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

SCHEMA='FFBBP_D24BQ_ORIGINAL_SINGLE_SURVIVOR_SIXTEENTH_INTERVAL_V1'
HISTORY='1_births_survive_no_late'
CLAIM='PRIVATE_SOFT_ONLY_EXACT_REAL_SOURCE_CONDITIONAL_HISTORY_WITH_NATIVE_ROUNDING_OPEN'
PINS={'C06_B1_unavailable_unscheduled': {'BL': '7fc67a1ed7153fae64844fdf0980aa4c0ba86af09b10a07f09d479cfca7d1ca5', 'BP': 'a4567ba5b551742077c7eb33fc5ec4c48a1cba406ffd00bcaf15f78bdc703600', 'BK': 'ccff8646ee86f1a05821363cf3ab9d4980251dfb13b18a363e8eec2db851aede'}, 'C08_B1_shift_minus025': {'BL': 'bef276faec294ada1d497d752b789c9a9648e7941972afcbd5ea2297636553d8', 'BP': '5a0c7017550f9434e1fe63de8d4e8d2b7cab5cc077ed81cfd17eae8159f42c87', 'BK': 'b038c4b1db30a77e2b769f13ebdf574a4630f56ee330df109db243414b54fa61'}}
TV={'C06_B1_unavailable_unscheduled':'0.14345701279049708',
    'C08_B1_shift_minus025':'0.3066314220511233'}

def parent_certificate(root:Path,case:str,stage:str):
    if case not in PINS or stage not in ('BL','BP','BK'):
        raise Refusal('unregistered frozen source')
    rel={'BL':'d24bl_full_history','BP':'d24bp_controlled_beta','BK':'d24bk_grid'}[stage]
    # Explicit name so BL/BP/BK directory changes cannot silently pass.
    p=Path(root)/'evidence'/rel
    assert_name={'BL':'D24BL_CERT','BP':'D24BP_CERT','BK':'D24BK_CERT'}[stage]
    p=p/(case+'.'+assert_name+'.json')
    if not p.is_file() or p.is_symlink() or sha256(p.read_bytes()).hexdigest()!=PINS[case][stage]:
        raise Refusal('frozen parent source certificate missing/changed: '+stage)
    return json.loads(p.read_bytes())

def original_factor_bounds_sixteenth(root:Path,case:str,n:int=16):
    """Integrates a complete source disjoint history (k0=1,s1=1,j1=0).

    True conditional on each parent/child Beta grid cell, every source
    spatial, group, extent, population and likelihood factor is enclosed.
    This is a *source-conditional* enclosure using inherited rigorous factor
    primitives; source-executable IEEE/library rounding remains unaudited.
    """
    if case not in CASES or n != 16:raise Refusal('unsupported frozen case/grid')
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

def certify(root:Path,case:str):
    root=Path(root)
    if case not in CASES or case not in PINS:raise Refusal('case not frozen')
    old=parent_certificate(root,case,'BL')
    bp=parent_certificate(root,case,'BP')
    bk=parent_certificate(root,case,'BK')
    if (old.get('source_parent_grid')!=8 or
        old.get('count_TV_upper_new_proved') is not True or
        old.get('source_conditional_primitive_assumptions_remain') is not True or
        old.get('original_binary64_instruction_rounding_proved') is not False or
        bp.get('uniform_original_python_libm_rounding_certified') is not False or
        bk.get('integrated_complete_original_history_with_Janossy') is not False):
        raise Refusal('predecessor scientific limits changed')
    result=original_factor_bounds_sixteenth(root,case)
    previous=old['source_history_intervals']
    if len(previous)!=10:raise Refusal('original source history count changed')
    source_row=next((v for v in previous if v['history']==HISTORY),None)
    if source_row is None:raise Refusal('source survivor history missing')
    lo=max(Q(source_row['lower_exact']),Q(result['lower_exact']))
    hi=min(Q(source_row['upper_exact']),Q(result['upper_exact']))
    if not 0<lo<=hi:raise Refusal('source history intersection invalid')
    modified=[]
    for item in previous:
        row=dict(item)
        if row['history']==HISTORY:
            row['lower_exact'],row['upper_exact']=str(lo),str(hi)
        modified.append(row)
    if len({i['history'] for i in modified})!=10:raise Refusal('changed source partition')
    ev_l=sum((Q(i['lower_exact']) for i in modified),Q(0))
    ev_h=sum((Q(i['upper_exact']) for i in modified),Q(0))
    if not 0<ev_l<=ev_h:raise Refusal('common evidence not positive')
    count_lo=[sum((Q(i['lower_exact']) for i in modified if i['terminal_count']==k),Q(0)) for k in range(3)]
    count_hi=[sum((Q(i['upper_exact']) for i in modified if i['terminal_count']==k),Q(0)) for k in range(3)]
    q=tuple(Q(x) for x in old['original_count_comparator_exact'])
    if len(q)!=3 or sum(q)!=1:raise Refusal('original comparison vector changed')
    endpoints=[]
    for k in range(3):
        ol=sum((count_lo[j] for j in range(3) if j!=k),Q(0))
        oh=sum((count_hi[j] for j in range(3) if j!=k),Q(0))
        endpoints.extend([(abs(q[k]-count_lo[k]/(count_lo[k]+oh)),k,'LOWER'),
                          (abs(q[k]-count_hi[k]/(count_hi[k]+ol)),k,'UPPER')])
    tv,k,which=max(endpoints)
    if not (tv<Q(old['count_TV_upper_exact']) and k==2 and which=='UPPER'):
        raise Refusal('no valid original count improvement')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','classification':'PRIVATE','case':case,
        'parent_sha256':dict(PINS[case]),'history':HISTORY,
        'parent_grid':16,'child_halves_per_axis':2,
        'integrated_complete_original_history_source_conditional':True,
        'controlled_reference_evaluator_connected_as_native_numerical_accuracy_proof':False,
        'controlled_pointwise_reference_not_sufficient_for_uniform_history_rounding':True,
        'source_native_IEEE_libm_SciPy_uniform_rounding_certified':False,
        'source_factor_interval_premises_inherited':True,
        'numerical_native_observed_history_gate':'NUMERIC_INCONCLUSIVE',
        'source_conditional_details':result,
        'old_source_history_interval':[source_row['lower_exact'],source_row['upper_exact']],
        'intersection':[str(lo),str(hi)],
        'ten_history_intervals':modified,
        'q2_count_comparator_exact':[str(z) for z in q],
        'common_evidence_floor_exact':str(ev_l),'common_evidence_upper_exact':str(ev_h),
        'old_count_TV_upper_exact':old['count_TV_upper_exact'],
        'new_count_TV_upper_exact':str(tv),
        'active_count':k,'active_endpoint':which,
        'full_continuous_vs_atomic_W_TV_small_proved':False,
        'one_percent_or_high_fidelity_accuracy_proved':False,
        'original_B001_B068_new_full_acceptances':0,
        'real_source_rights_clock_trust_or_operational_authority':False,
        'github_lean_or_publication_used':False}

def dump(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
