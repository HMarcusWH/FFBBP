"""D24BT Phase 12 candidate: shared conditional Beta axes for k2 birth/one survivor.

Exact-real source-conditional interval inclusion only. Preserve original source.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
from ffbbp.d24av_survivor_parent_quarter import quarter_parent_cells,quarter_parent_box,parent_joint_birth_mass,survivor_axis0_parent_quarter_cell
from ffbbp.d24au_survivor_beta_cells import conditional_survivor_cell_mass, mixed_site_intervals
from ffbbp.d24aw_k2_one_survivor import source_masks,source_group_weights
from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site
from ffbbp.d24ar_global_envelope import f,_source_pop_first_bounds
from ffbbp.d24bf_count2_late_sixteenth import admitted_case, PROTOCOL_SHA,Refusal
from ffbbp.d24bg_joint_child_simplex import I,SC,ZERO
from ffbbp.d24bt_phase11_shared_survivor import child_shared_vertex2
from ffbbp.d24bt_phase10_shared_k1_late import source_check as frozen_source_check
from ffbbp.d24bt_phase9_history_normalizer import HISTORY, count_mass, tight_box_tv, outward_decimal_upper

TARGET='2_births_one_survive_no_late'
SCHEMA='FFBBP_D24BT_PHASE12_K2_ONE_SURVIVOR_SHARED_BETA_V1'
PRIOR_CERT_SHA={
 'C06_B1_unavailable_unscheduled':'05a3dd45ec10ea771b078292ad617081ea3de8ca5f7735c371d7a54091b7bcc2',
 'C08_B1_shift_minus025':'5df792dafb650b434230a50b9200e2087d175c019c92de66a35e3bc8c0ecd5fc'}
PREDECESSOR_SOURCE_SHA='490250ae80c244591fb9fcc376ebb11fa435cf7db368ce8b26c51d13d7cd353d'

def _source_guard(root,case):
    import hashlib
    if case not in PRIOR_CERT_SHA:raise Refusal('unregistered C06/C08 source case')
    frozen_source_check(root,case)
    p=root/'ffbbp/d24bt_phase11_shared_survivor.py'
    if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=PREDECESSOR_SOURCE_SHA:
        raise Refusal('prior Phase11 original-source module changed')
    prior=root/'evidence/d24bt_phase11'/f'{case}.D24BT_PHASE11_CERT.json'
    if prior.is_symlink() or not prior.is_file() or hashlib.sha256(prior.read_bytes()).hexdigest()!=PRIOR_CERT_SHA[case]:
        raise Refusal('prior Phase11 original-case certificate changed')
    return prior


def _prob_range(code):
    q,h=code
    v0=tuple(map(F,survivor_axis0_parent_quarter_cell(q,0)))
    v1=tuple(map(F,survivor_axis0_parent_quarter_cell(q,1)))
    w0=tuple(map(F,conditional_survivor_cell_mass(1,h,0)))
    w1=tuple(map(F,conditional_survivor_cell_mass(1,h,1)))
    def pair(a,b):
        lo=max(a[0],1-b[1]);hi=min(a[1],1-b[0]);
        if not 0<=lo<=hi<=1:raise Refusal('invalid shared child probability')
        return lo.numerator*SC//lo.denominator,-(-hi.numerator*SC//hi.denominator)
    return pair(v0,v1),pair(w0,w1)


def run(root,case):
    import hashlib
    root=Path(root)
    _source_guard(root,case)
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if protocol.is_symlink() or hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('original protocol changed')
    _,model,profile,epochs=admitted_case(protocol,case)
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch,base.site_count)!=(2,2,2,2):raise Refusal('source bounded model changed')
    w=tuple(f(x) for x in base.group_event_weights)
    gg=sum(w,F(0))
    if gg!=F(2**54+1,2**54):raise Refusal('source group row changed')
    group0=((False,w[0]+w[1]),(True,w[2]))
    birth=I.enc(*_source_pop_first_bounds(base)[2])
    @lru_cache(None)
    def first_site(f0,codes,g0):return cell_sites(base,f0,quarter_parent_box(codes),g0)
    @lru_cache(None)
    def first_emit(f0,codes,g0,sites0,ext0):
        return I.enc(*cell_epoch_emission(model,profile,epochs[0],first_site(f0,codes,g0)[1],sites0,ext0))
    @lru_cache(None)
    def second_emit(f1,oldsite,oldext,b0,b1):
        box=(((F(b0,2),F(b0+1,2)),(F(b1,2),F(b1+1,2))),)
        spatial,gains=mixed_site_intervals(base,f1,box,1,(oldsite,),False)
        site_like={}
        for sites1 in spatial:
            lo=hi=F(0)
            for ext in (0,1):
                pw=extent_weight(model,sites1,(ext,),1,(oldext,))
                ell,u=cell_epoch_emission(model,profile,epochs[1],gains,sites1,(ext,))
                lo+=pw*ell;hi+=pw*u
            site_like[sites1]=(lo,hi)
        return I.enc(*bounded_expectation_by_site(spatial,site_like))
    @lru_cache(None)
    def child_table(f1,site,ext):
        v=tuple(second_emit(f1,site,ext,b0,b1) for b0,b1 in product((0,1),repeat=2))
        if len(v)!=4 or any(z.l<=0 for z in v):raise Refusal('negative child t1 factor')
        return v
    @lru_cache(None)
    def child(f1,code,site,ext):return child_shared_vertex2(child_table(f1,site,ext),_prob_range(code))
    fields={};full=ZERO
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for codes in quarter_parent_cells(2):
            codes=tuple(codes)
            pold=I.enc(*parent_joint_birth_mass(codes))
            for g0,gwt in group0:
                ps,_=first_site(f0,codes,g0)
                for sites0 in product((0,1),repeat=2):
                    psite=I.enc(*ps[sites0])
                    masks=source_masks(base,sites0,g0,1)
                    for ext0 in product((0,1),repeat=2):
                        extw=I.enc(f(model.extent_initial_by_site[sites0[0]][ext0[0]])*f(model.extent_initial_by_site[sites0[1]][ext0[1]]))
                        shared=pold*I.enc(gwt)*psite*extw*first_emit(f0,codes,g0,sites0,ext0)
                        for who,pmask in masks:
                            if len(who)!=1:raise Refusal('source k2s1 mask invalid')
                            old=who[0]
                            subtotal += shared*I.enc(*pmask)*child(f1,codes[old],sites0[old],ext0[old])
        coeff=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gg
        res=birth*I.enc(coeff)*subtotal
        if not res.l>0:raise Refusal('nonpositive history field term')
        fields[f'{f0},{f1}']=[str(F(res.l,SC)),str(F(res.h,SC))]
        full+=res
    return {'case':case,'history':TARGET,'lower_exact':str(F(full.l,SC)),'upper_exact':str(F(full.h,SC)),
            'field_pairs':fields,'parent_joint_cells':64,'survivor_parent_cell_coordinates':2,
            'shared_child_vertices':4,'old_parent_identity_masks':2,'raw_group_sum_exact':str(gg)}


def certify(root,case):
    """Intersect exact source-conditional intervals; do not upgrade native status."""
    import json
    root=Path(root)
    prior_path=_source_guard(root,case)
    prior=json.loads(prior_path.read_bytes())
    if (prior.get('classification')!='PRIVATE' or prior.get('claim')!='SOFT_ONLY'
        or prior.get('native_full_history_numeric_gate')!='NUMERIC_INCONCLUSIVE'
        or prior.get('all_B001_B068_new_full_acceptances')!=0):
        raise Refusal('prior source status illegally promoted')
    m=[tuple(map(F,z)) for z in prior['ten_history_mass_intervals_exact']]
    if len(m)!=10 or HISTORY[8]!=(TARGET,1):raise Refusal('original ten physical histories changed')
    old=m[8]
    computed=run(root,case)
    lo=max(old[0],F(computed['lower_exact']))
    hi=min(old[1],F(computed['upper_exact']))
    if not 0<lo<hi or not (lo>old[0] and hi<old[1]):
        raise Refusal('no compatible two-sided tightening')
    m[8]=(lo,hi)
    bq=root/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json'
    q=tuple(map(F,json.loads(bq.read_bytes())['q2_count_comparator_exact']))
    tv,active,endpoint=tight_box_tv(count_mass(m),q)
    oldtv=F(prior['new_source_conditional_count_TV_upper_exact'])
    if not tv<oldtv:raise Refusal('no tightened count posterior bound')
    den_lo=sum((r[0] for r in m),F(0))
    den_hi=sum((r[1] for r in m),F(0))
    if not 0<den_lo<=den_hi:raise Refusal('common evidence normalization invalid')
    return {'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'target_history':TARGET,'source_conditional_calculation':computed,
        'inherited_phase11_cert_sha256':PRIOR_CERT_SHA[case],
        'inherited_history_interval_exact':list(map(str,old)),
        'intersected_history_interval_exact':[str(lo),str(hi)],
        'strict_lower_history_improvement':lo>old[0], 'strict_upper_history_improvement':hi<old[1],
        'prior_phase11_count_TV_upper_exact':str(oldtv),
        'new_source_conditional_count_TV_upper_exact':str(tv),
        'corrected_outward_17dp_TV_upper':outward_decimal_upper(tv),
        'active_count':active,'active_endpoint':endpoint,
        'ten_history_mass_intervals_exact':[[str(l),str(u)] for l,u in m],
        'common_evidence_lower_exact':str(den_lo),'common_evidence_upper_exact':str(den_hi),
        'original_source_shared_continuous_W_correlations_fully_integrated':False,
        'inherited_exact_real_source_factor_lemmas_reproved':False,
        'native_full_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
        'native_SciPy_fsum_libm_rounding_proved':False,
        'original_B001_B068_new_full_acceptances':0,
        'real_world_causal_actor_or_operational_authority':False,
        'github_lean_or_publication':False}
