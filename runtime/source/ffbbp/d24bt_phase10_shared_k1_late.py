"""D24BT Phase 10: original k1-survivor + one late birth, shared-axis contraction.

PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE. For the source-specific finite
history 1_births_survive_1_late only, uses inherited exact-real interval
primitives and a single set of four conditional half-cell probabilities across
all child alternatives. Parent W0 -> survivor W1 remains an actual Beta-Markov
conditional; two newborn W1 axes use distinct initial Beta distributions.
Group STAY/MERGE is mixed BEFORE the joint four-axis expectation. Conditional
on fixed parent W0, all four child coordinates are independent, hence the
multi-affine child expectation has extrema at the 2**4 shared box vertices.

This DOES NOT certify native SciPy/libm/floating execution or nontrivial
joint/source realizability of the extremal ten-history box corner.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from hashlib import sha256
import json
from ffbbp.d24bf_count2_late_sixteenth import (
    CASES, Refusal, TARGET, PROTOCOL_SHA, admitted_case, f, exp_bounds,
    _source_pop_first_bounds, birth_sixteenth_mass, source_parent_box,
    conditional_axis0_eighth, conditional_survivor_cell_mass, birth_cell_mass,
    cell_sites, cell_epoch_emission, mixed_site_intervals,
    extent_weight, bounded_expectation_by_site,
)
from ffbbp.d24bg_joint_child_simplex import I,SC,ZERO
from ffbbp.d24bt_shared_parameter_vertex import vertex_exact
from ffbbp.d24bt_phase9_history_normalizer import original as phase9_original, HISTORY, count_mass, tight_box_tv, outward_decimal_upper

SCHEMA='FFBBP_D24BT_PHASE10_ONE_SURVIVOR_LATE_BIRTH_SHARED_BETA_V1'
SOURCE_GUARDS={
    'ffbbp/d24bf_count2_late_sixteenth.py': 'dd6ccbea7c268caa5801ff54a0ae43859e59f0500f204b01cb3e62dd510341ef',
    'ffbbp/d24bt_shared_parameter_vertex.py': '887042edb791d8c55959a1739cf0e517714ed61c41351c67265264642d43f9c6',
    'ffbbp/d24bt_phase9_history_normalizer.py': '06a33a2cf8683ac8e0d32c90945807bfe6b0fccd16072bcf08f586099093c2e2',
    'ffbbp/d24av_survivor_parent_quarter.py': 'f351ba7a07960ef4b3210d8b9f66fc9060ca767be4abc940666b3e37b23ccf10',
    'ffbbp/d24au_survivor_beta_cells.py': '5c7576aa169f6ad958055d6a0289ed0604658873fc750ca4fd9bcb48c9997bce',
    'ffbbp/d24bg_joint_child_simplex.py': '5ce1c48e5481f76b19a387d09d1ef15dbd11af73e23cec30faf155564f67cb07',
    'ffbbp/d24at_birth_cell_envelopes.py': '0b239a79dd15ad5965ab2a2f5309d7098e3983db51a96dac0b60166804f89e2c',
    'ffbbp/d24as_field_site_envelope.py': 'e2f2c39b28f0b1bec5aac1a1db28b82b2b08d1d3d14629ec48840cd2d415bca8',
    'ffbbp/d24ar_global_envelope.py': '5c37784c120957093c87943da74359adb77857247b9410ba58d8c7d247061314',
    'ffbbp/continuous_influence.py': 'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
}


def source_check(root:Path,case:str):
    if case not in CASES:raise Refusal('unregistered source case')
    for name,digest in SOURCE_GUARDS.items():
        p=Path(root)/name
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=digest:
            raise Refusal('original source owner changed: '+name)
    p=Path(root)/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('immutable original D24R protocol missing/changed')
    return p


def single_axis_zero_probability(axis:int,parent_code:int):
    """True half-cell P0 lies inside interval, P1=1-P0 exactly."""
    if axis==0:
        a,b=conditional_axis0_eighth(parent_code//2,0)
        c,d=conditional_axis0_eighth(parent_code//2,1)
    elif axis==1:
        a,b=conditional_survivor_cell_mass(1,parent_code,0)
        c,d=conditional_survivor_cell_mass(1,parent_code,1)
    elif axis==2:
        a,b=birth_cell_mass(0,0);c,d=birth_cell_mass(0,1)
    elif axis==3:
        a,b=birth_cell_mass(1,0);c,d=birth_cell_mass(1,1)
    else:raise Refusal('not original 4 source axes')
    l=max(F(a),1-F(d));h=min(F(b),1-F(c))
    if not 0<=l<=h<=1:raise Refusal('incompatible source cell halves')
    return (l.numerator*SC//l.denominator,-(-(h.numerator*SC)//h.denominator))

@lru_cache(maxsize=32)
def parent_shared_ranges(c0:int,c1:int):
    if type(c0) is not int or type(c1) is not int or not 0<=c0<16 or not 0<=c1<2:
        raise Refusal('invalid original parent grid')
    return (single_axis_zero_probability(0,c0),
            single_axis_zero_probability(1,c1),
            single_axis_zero_probability(2,0),
            single_axis_zero_probability(3,0))


def source_integral_shared(root:Path,case:str):
    """All four field pairs / 16x2 parent cells / both group paths.

    Each t1 child response is interval-enclosed using SAME probability
    vector across group branches and child bit patterns, before weighting by
    the original t0 group, survival, site and extent factors.
    """
    proto=source_check(root,case)
    _,model,profile,epochs=admitted_case(proto,case)
    b=model.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count)!=(2,2,2,2):
        raise Refusal('original bounded source population changed')
    shapes=tuple((f(a),f(bb),f(model.group.persistence[j])) for j,(a,bb) in enumerate(model.group.beta_initial))
    if shapes!=((F(2),F(2),F(9)),(F(5,2),F(2),F(8))):
        raise Refusal('original parent-dependent Beta law changed')
    weights=tuple(f(v) for v in b.group_event_weights)
    raw=sum(weights,F(0))
    if raw!=F(2**54+1,2**54):raise Refusal('raw group row silently normalized')
    groups=((False,weights[0]+weights[1]),(True,weights[2]))
    if any(v<=0 for _,v in groups) or sum((v for _,v in groups),F(0))!=raw:
        raise Refusal('original group STAY/MERGE alternatives invalid')
    birth=I.enc(*_source_pop_first_bounds(b)[1])
    lam=f(b.birth_rate);gel,geh=exp_bounds(f(b.population_coupling))
    if not 0<gel<=geh:raise Refusal('nonpositive population coupling')
    @lru_cache(maxsize=None)
    def surv_and_late(s0:int):
        s=f(b.survival_by_site[s0]);zl=1+lam+s*lam*(gel-1);zu=1+lam+s*lam*(geh-1)
        if not 0<zl<=zu:raise Refusal('original survivor+late normalizer invalid')
        return I.enc(s*lam*gel/zu,s*lam*geh/zl)
    @lru_cache(maxsize=None)
    def first_site(f0,c0,c1):return cell_sites(b,f0,source_parent_box(c0,c1),False)
    @lru_cache(maxsize=None)
    def first_emission(f0,c0,c1,s0,e0):
        return I.enc(*cell_epoch_emission(model,profile,epochs[0],first_site(f0,c0,c1)[1],(s0,),(e0,)))
    @lru_cache(maxsize=None)
    def second_like(f1,bits,s0,e0,g1):
        # The second t1 group state must be retained; old/new site and
        # extent variables are marginalized once, not duplicated.
        from ffbbp.d24au_survivor_beta_cells import cell_box
        prob,gain=mixed_site_intervals(b,f1,cell_box(bits),1,(s0,),g1)
        site_like={}
        for s1 in prob:
            lo=hi=F(0)
            for ext1 in product((0,1),repeat=2):
                ex=extent_weight(model,s1,ext1,1,(e0,))
                event=cell_epoch_emission(model,profile,epochs[1],gain,s1,ext1)
                lo+=ex*event[0];hi+=ex*event[1]
            site_like[s1]=(lo,hi)
        return I.enc(*bounded_expectation_by_site(prob,site_like))
    # Each source g1 outcome is integrated under one and the same W1 law.
    @lru_cache(maxsize=None)
    def child_table(f1,s0,e0):
        out=[]
        for bits in product((0,1),repeat=4):
            value=ZERO
            for g1,gw in groups:value=value + I.enc(gw)*second_like(f1,bits,s0,e0,g1)
            out.append(value)
        if len(out)!=16 or any(v.l<=0 for v in out):raise Refusal('invalid source child table')
        return tuple(out)
    @lru_cache(maxsize=None)
    def child(f1,c0,c1,s0,e0):
        return vertex_exact(child_table(f1,s0,e0),parent_shared_ranges(c0,c1))
    pairs={};overall=ZERO
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for c0,c1 in product(range(16),range(2)):
            parent=I.enc(birth_sixteenth_mass(c0))*I.enc(*birth_cell_mass(1,c1))
            sitep,_=first_site(f0,c0,c1)
            for s0,e0 in product((0,1),repeat=2):
                site=I.enc(*sitep[(s0,)])
                e=I.enc(f(model.extent_initial_by_site[s0][e0]))
                subtotal+=parent*site*e*first_emission(f0,c0,c1,s0,e0)*surv_and_late(s0)*child(f1,c0,c1,s0,e0)
        coefficient=f(b.field_initial[f0])*f(b.field_transition[f0][f1])*raw
        contrib=I.enc(coefficient)*birth*subtotal
        if contrib.l<=0:raise Refusal('source field pair no positive support')
        pairs[f'{f0},{f1}']={'lower_exact':str(F(contrib.l,SC)),'upper_exact':str(F(contrib.h,SC))}
        overall+=contrib
    if len(pairs)!=4 or overall.l<=0 or overall.l>overall.h:raise Refusal('full history incomplete')
    return {'history':TARGET,'lower_exact':str(F(overall.l,SC)),
            'upper_exact':str(F(overall.h,SC)), 'field_pair_terms':pairs,
            'source_parent_cells':32,'source_child_bits':16,'shared_probability_axes':4,
            'joint_child_vertices_per_context':16,'normalized_group_weight_raw':str(raw),
            'inherit_source_factor_envelopes_without_reproof':True,
            'original_native_IEEE_libm_rounding_certified':False}


def certify(root:Path,case:str):
    root=Path(root)
    parents,masses,q=phase9_original(root,case)
    old=masses[5]
    if HISTORY[5][0]!=TARGET:raise Refusal('target history index changed')
    new=source_integral_shared(root,case)
    lo=max(old[0],F(new['lower_exact']));hi=min(old[1],F(new['upper_exact']))
    if not 0<lo<=hi:raise Refusal('independent source exact-real history intervals conflict')
    updated=list(masses);updated[5]=(lo,hi)
    score,k,which=tight_box_tv(count_mass(updated),q)
    old_score,_,_=tight_box_tv(count_mass(masses),q)
    if not score<old_score or which!='UPPER' or k not in (1,2):
        raise Refusal('source posterior bound worsened or target changed')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
            'case':case,'history':TARGET,'raw_refinement':new,
            'inherited_history_interval':list(map(str,old)),
            'intersection_history_interval':[str(lo),str(hi)],
            'history_lower_strictly_improved':lo>old[0],
            'history_upper_strictly_improved':hi<old[1],
            'exact_inherited_count_TV_upper':str(old_score),
            'new_source_conditional_count_TV_upper_exact':str(score),
            'count_TV_strictly_improved':score<old_score,
            'corrected_outward_17dp_count_TV_upper':outward_decimal_upper(score),
            'finite_q2_count_comparator_exact':list(map(str,q)),
            'original_common_evidence_floor_exact':str(sum(a for a,b in updated)),
            'original_common_evidence_upper_exact':str(sum(b for a,b in updated)),
            'original_count_TV_box_corner_source_realizable_proved':False,
            'source_integrand_proved_independently_of_inherited_factor_lemmas':False,
            'native_libm_lgamma_log1p_betaincinv_fsum_certified':False,
            'original_full_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
            'full_original_ten_history_joint_posterior_proved':False,
            'all_B001_B068_new_full_acceptances':0,
            'real_world_operational_causal_actor_or_privacy_authority':False,
            'github_lean_or_publication':False}
