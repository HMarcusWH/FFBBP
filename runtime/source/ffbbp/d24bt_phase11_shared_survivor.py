"""D24BT Phase 11: normalized shared-child Beta contraction for one survivor, no late birth.

Original source C06/C08, two physical epochs, original initial Beta and
parent-dependent conditional Beta kernels. The one child has two axes;
P(child high) = 1 - P(child low) in BOTH group/sensor branches. Conditional
child axes independent given parent W, not marginally independent of parent.
Positive scalar likelihood intervals are inherited source-specific premises.
PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE. No native SciPy/libm certificate.
"""
from __future__ import annotations
import hashlib
import json
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from pathlib import Path

from ffbbp.d24bk_parent_grid import axis_cell, validate_source
from ffbbp.d24bj_survivor_origin_audit import source_inputs
from ffbbp.d24at_birth_cell_envelopes import cell_sites, cell_epoch_emission
from ffbbp.d24au_survivor_beta_cells import mixed_site_intervals
from ffbbp.d24as_field_site_envelope import extent_weight, bounded_expectation_by_site
from ffbbp.d24ar_global_envelope import f, exp_bounds, _source_pop_first_bounds
from ffbbp.d24bg_joint_child_simplex import I, SC, ZERO
from ffbbp.d24bt_phase9_history_normalizer import original, HISTORY, count_mass, tight_box_tv, outward_decimal_upper, Refusal
from ffbbp.d24bt_phase10_shared_k1_late import certify as phase10_certify, source_check as source_check_phase10

SCHEMA='FFBBP_D24BT_PHASE11_SHARED_SURVIVOR_K1_COUNT1_V1'
TARGET='1_births_survive_no_late'


def _enclose_pair(v):
    if len(v)!=2:return False
    return 0 <= F(v[0]) <= F(v[1])


def child_probability_ranges(axis:int,grid:int,index:int):
    """Shared p(child bit0) with exact bit1 complement, bound uniformly in parent cell."""
    left=axis_cell(axis,grid,index,0)
    right=axis_cell(axis,grid,index,1)
    p0=tuple(map(F,left['conditional']));p1=tuple(map(F,right['conditional']))
    lo=max(p0[0],1-p1[1]);hi=min(p0[1],1-p1[0])
    if not 0<=lo<=hi<=1:raise Refusal('inconsistent conditional Beta probability simplex')
    return (lo.numerator*SC//lo.denominator,-(-hi.numerator*SC//hi.denominator))


def child_shared_vertex2(table:tuple[I,...],ranges:tuple[tuple[int,int],...]):
    if len(table)!=4 or len(ranges)!=2 or any(not isinstance(x,I) for x in table):
        raise Refusal('non-source child probability structure')
    if any(not 0<=lo<=hi<=SC for lo,hi in ranges):raise Refusal('invalid source conditional Beta axis')
    lower=None;upper=None
    for c0,c1 in product((0,1),repeat=2):
        p0=ranges[0][c0];p1=ranges[1][c1]
        l=h=0
        for (b0,b1),v in zip(product((0,1),repeat=2),table):
            w=(p0 if b0==0 else SC-p0)*(p1 if b1==0 else SC-p1)
            l+=w*v.l;h+=w*v.h
        lower=l if lower is None else min(lower,l)
        upper=h if upper is None else max(upper,h)
    den=SC*SC
    return I(lower//den,-(-upper//den))


def shared_integral(root:Path,case:str,grid:int=8):
    root=Path(root)
    source_check_phase10(root,case)
    validate_source(root,case)
    if grid not in (4,8,16):raise Refusal('unsupported parent grid')
    model,profile,epochs=source_inputs(root,case)
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch,base.site_count)!=(2,2,2,2):
        raise Refusal('original bounded source support changed')
    gg=sum((f(x) for x in base.group_event_weights),F(0))
    if gg != F(2**54+1,2**54):raise Refusal('source raw group row altered')
    initial=I.enc(*_source_pop_first_bounds(base)[1])
    lam=f(base.birth_rate);el,eh=exp_bounds(f(base.population_coupling))
    if not 0<el<=eh:raise Refusal('nonpositive coupling envelope')
    @lru_cache(None)
    def parent(i:int,j:int):
        bm0=tuple(map(F,axis_cell(0,grid,i,0)['birth_mass']))
        bm1=tuple(map(F,axis_cell(1,grid,j,0)['birth_mass']))
        box=(((F(i,grid),F(i+1,grid)),(F(j,grid),F(j+1,grid))),)
        return I.enc(*bm0)*I.enc(*bm1), box, (child_probability_ranges(0,grid,i),child_probability_ranges(1,grid,j))
    @lru_cache(None)
    def parent_site(field,i,j):return cell_sites(base,field,parent(i,j)[1],False)
    @lru_cache(None)
    def first_emit(field,i,j,site,ext):
        return I.enc(*cell_epoch_emission(model,profile,epochs[0],parent_site(field,i,j)[1],(site,),(ext,)))
    @lru_cache(None)
    def child_emit(field,site0,ext0,b0,b1):
        box=(((F(b0,2),F(b0+1,2)),(F(b1,2),F(b1+1,2))),)
        spatial,gain=mixed_site_intervals(base,field,box,1,(site0,),False)
        site_like={}
        for sites in spatial:
            lower=upper=F(0)
            for e in (0,1):
                v=extent_weight(model,sites,(e,),1,(ext0,))
                L,U=cell_epoch_emission(model,profile,epochs[1],gain,sites,(e,))
                lower+=v*L;upper+=v*U
            site_like[sites]=(lower,upper)
        return I.enc(*bounded_expectation_by_site(spatial,site_like))
    @lru_cache(None)
    def childtable(field,site0,ext0):
        a=tuple(child_emit(field,site0,ext0,b0,b1) for b0,b1 in product((0,1),repeat=2))
        if len(a)!=4 or any(z.l<=0 for z in a):raise Refusal('invalid original positive child factor')
        return a
    @lru_cache(None)
    def event(site0):
        s=f(base.survival_by_site[site0])
        zl=1+lam+s*lam*(el-1);zh=1+lam+s*lam*(eh-1)
        if not 0<zl<=zh:raise Refusal('source one-survivor normalization invalid')
        return I.enc(s/zh,s/zl)
    field_terms={};total=ZERO
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for i,j in product(range(grid),repeat=2):
            birth,_,rng=parent(i,j)
            positions,_=parent_site(f0,i,j)
            for site,ext in product((0,1),repeat=2):
                spatial=I.enc(*positions[(site,)])
                extent=I.enc(f(model.extent_initial_by_site[site][ext]))
                child=child_shared_vertex2(childtable(f1,site,ext),rng)
                subtotal+=birth*spatial*extent*first_emit(f0,i,j,site,ext)*event(site)*child
        coeff=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gg*gg
        contribution=I.enc(coeff)*initial*subtotal
        if contribution.l<=0:raise Refusal('nonpositive original source field pair')
        field_terms[f'{f0},{f1}']={'lower_exact':str(F(contribution.l,SC)),'upper_exact':str(F(contribution.h,SC))}
        total+=contribution
    if len(field_terms)!=4 or total.l<=0:raise Refusal('incomplete original four field-pair source')
    return {'history':TARGET,'grid':grid,'parent_cells':grid*grid,
        'joint_child_bit_states':4,'shared_probability_vertices_per_context':4,
        'original_field_pairs':field_terms,'raw_group_row_exact':str(gg),
        'mass_lower_exact':str(F(total.l,SC)),'mass_upper_exact':str(F(total.h,SC)),
        'conditional_Beta_joint_coordinate_dependence_preserved':True,
        'inherited_source_factor_lemmas_reproved':False,
        'native_math_libm_fsum_betaincinv_rounding_proved':False}


def certify(root:Path,case:str,grid:int=8):
    root=Path(root)
    parent=phase10_certify(root,case)
    _,masses,q=original(root,case)
    values=list(masses)
    values[5]=tuple(map(F,parent['intersection_history_interval']))
    if HISTORY[6][0]!=TARGET:raise Refusal('original history index changed')
    old=values[6]
    calc=shared_integral(root,case,grid)
    lo=max(old[0],F(calc['mass_lower_exact']))
    hi=min(old[1],F(calc['mass_upper_exact']))
    if not 0<lo<=hi:raise Refusal('incompatible source-conditional history evidence')
    values[6]=(lo,hi)
    tv,k,ep=tight_box_tv(count_mass(values),q)
    prev=F(parent['new_source_conditional_count_TV_upper_exact'])
    if tv>prev:raise Refusal('TV widened on intersection')
    return {'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'history':TARGET,'source_shared_survivor_calculation':calc,
        'inherited_mass_interval_exact':[str(x) for x in old],
        'intersected_mass_interval_exact':[str(lo),str(hi)],
        'lower_strictly_improved':lo>old[0],'upper_strictly_improved':hi<old[1],
        'prior_phase10_count_TV_upper_exact':str(prev),
        'new_source_conditional_count_TV_upper_exact':str(tv),
        'count_TV_strictly_improved':tv<prev,
        'corrected_outward_17dp_TV_upper':outward_decimal_upper(tv),
        'active_count':k,'active_endpoint':ep,
        'ten_history_mass_intervals_exact':[[str(a),str(b)] for a,b in values],
        'positive_common_evidence_mass_floor_exact':str(sum(x[0] for x in values)),
        'positive_common_evidence_mass_upper_exact':str(sum(x[1] for x in values)),
        'native_full_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
        'inherited_exact_real_source_factor_lemmas_not_mechanized':True,
        'all_B001_B068_new_full_acceptances':0,
        'original_native_rounding_or_real_world_operational_claim':False,
        'github_lean_or_publication':False}
