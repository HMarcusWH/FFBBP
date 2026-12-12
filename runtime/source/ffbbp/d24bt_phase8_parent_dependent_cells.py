"""FFBBP D24BT phase 8: parent-dependent, conditional-Beta cell integration.

PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE. This module certifies FOUR specific
positive source-compatible k2/s2 structural paths, not all 4096. The remaining
4092 paths retain prior all-W bounds. A hybrid improvement is thus sound
without pretending to a completed original ten-history or native IEEE proof.

Measure semantics: parent W~original birth Beta. Given parent W, child W is
conditional Beta, not independent newborn birth prior. Each parent quarter/half
box gives rigorously enclosed child half-cell probabilities (inherited D24AV),
whose actual values must sum to one. A rational bounded-simplex LP integrates
in-box lower/upper exact-real controlled Janossy and spatial factors.

The frozen group weights remain RAW with exact row sum 1+2^-54.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from itertools import product
import json
from .d24bt_phase7_two_survivor_measure import (
    CASES,SC,D,Refusal,root_check,full_history,_n2_path,_source_scalar,
    _factor_maps,canon,
)
from .d24bt_phase5_allw_factors import (
    frozen,allw_epoch,allw_spatial,
)
from .d24bt_phase6_structural_catalog import jkey,skey,_repr_key
from .d24av_survivor_parent_quarter import (
    quarter_parent_box,parent_joint_birth_mass,conditional_survivor_child_mass,
)
from .d24au_survivor_beta_cells import cell_box
from .d24bt_phase4_controlled_factors import q

SOURCE_GUARDS = {
    'ffbbp/d24bt_phase7_two_survivor_measure.py': '5216d54374a4a46833412a09dcc01e67b465228f23624381a7ac3a8535c62446',
    'ffbbp/d24av_survivor_parent_quarter.py': 'f351ba7a07960ef4b3210d8b9f66fc9060ca767be4abc940666b3e37b23ccf10',
    'ffbbp/d24bt_phase5_allw_factors.py': 'a7606280bd68290b009a844fd34ce4a55489d46f1d6d49fe1348fa79b886744a',
    'ffbbp/continuous_influence.py': 'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
}
SCHEMA='FFBBP_D24BT_PHASE8_PARENT_DEPENDENT_4PATH_CELL_INTEGRATION_V1'

def check_guards(root):
    root=Path(root)
    for rel,expected in SOURCE_GUARDS.items():
        p=root/rel
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=expected:
            raise Refusal('changed immutable inherited D24BT source owner: '+rel)
    return True

MAX_PARENT_CELLS=64
MAX_CHILD_CELLS=16
MAX_SELECTED_PATHS=4
MAX_CELL_PAIRS=4096
PARENT_CODES=tuple(product(tuple(product(range(4),range(2))),repeat=2))
CHILD_CODES=tuple(product((0,1),repeat=4))
assert len(PARENT_CODES)==MAX_PARENT_CELLS and len(CHILD_CODES)==MAX_CHILD_CELLS


def simplex_opt(bounds, values, maximize):
    """Exact greedy LP over {l_i<=p_i<=u_i, sum(p)=1}.

    Fill capacities in ascending order of objective coefficients for min,
    descending for max. Exchange argument establishes global optimum, with
    strict rational arithmetic and no floating optimization dependency.
    """
    if len(bounds)!=len(values) or len(bounds)!=MAX_CHILD_CELLS:
        raise Refusal('wrong source child partition shape')
    bounds=tuple((F(a),F(b)) for a,b in bounds)
    values=tuple(F(z) for z in values)
    if any(not 0<=a<=b<=1 for a,b in bounds) or any(v<0 for v in values):
        raise Refusal('invalid probability interval or nonnegative factor')
    lo=sum((a for a,b in bounds),F(0))
    hi=sum((b for a,b in bounds),F(0))
    if not lo<=1<=hi:raise Refusal('conditional Beta simplex not feasible')
    p=[a for a,b in bounds];remaining=1-lo
    for i in sorted(range(len(values)),key=lambda j:(-values[j] if maximize else values[j],j)):
        add=min(remaining,bounds[i][1]-bounds[i][0]);p[i]+=add;remaining-=add
        if remaining==0:break
    if remaining!=0 or sum(p,F(0))!=1:
        raise Refusal('simplex filling failed exact normalization')
    return sum((p[i]*values[i] for i in range(len(values))),F(0))


def selected_paths(paths):
    """One fixed group/site/extent world per original field pair, before numerics."""
    result={}
    for old,new in paths:
        if not _n2_path(old,new):continue
        if (len(old[0][3])!=1 or len(new[0][3])!=2 or
            tuple(x[1] for x in old[0][2])!=(0,1) or
            tuple(x[1] for x in new[0][2])!=(1,0) or
            tuple(x[1] for x in old[1])!=(0,1) or
            tuple(x[1] for x in new[1])!=(1,0)):
            continue
        key=(old[0][0],new[0][0])
        if key in result:raise Refusal('ambiguous selected original source path')
        result[key]=(old,new)
    if set(result)!=set(product((0,1),repeat=2)):
        raise Refusal('source four-field-pair coverage changed')
    return result


def wfactor_at(model,profile,epoch,old,new,box,at_parent):
    if at_parent:
        j=allw_epoch(model,profile,epoch,old,box)
        s,_=allw_spatial(model,None,old,box)
    else:
        j=allw_epoch(model,profile,epoch,new,box)
        s,_=allw_spatial(model,old,new,box)
    jl,ju=j.rational();sl,su=s.rational()
    if not 0<jl<=ju or not 0<sl<=su:
        raise Refusal('nonpositive conditional cell factor')
    return jl*sl,ju*su


def coarse_path(model,cert,old,new):
    j,s=_factor_maps(cert)
    ret=_source_scalar(model,old,new)
    for f in (j[_repr_key(jkey(0,old))],s[_repr_key(skey(0,None,old))],
              j[_repr_key(jkey(1,new))],s[_repr_key(skey(1,old,new))]):
        ret=ret*f
    return F(ret.lo,SC),F(ret.hi,SC)


def integral_for_path(model,profile,epochs,old,new):
    if not _n2_path(old,new):raise Refusal('not frozen k2/s2 history')
    if MAX_SELECTED_PATHS*MAX_PARENT_CELLS*MAX_CHILD_CELLS>MAX_CELL_PAIRS:
        raise Refusal('precommitted resource cap exceeded')
    child_factors=[]
    for child_bits in CHILD_CODES:
        box=cell_box(child_bits)
        child_factors.append(wfactor_at(model,profile,epochs[1],old,new,box,False))
    parent_raw={}
    total_lower=total_upper=F(0)
    lower_slack=upper_slack=F(0)
    sum_parent_mass_lo=sum_parent_mass_hi=F(0)
    min_cond_sum_lo=F(2)
    max_cond_sum_hi=F(0)
    for parent_codes in PARENT_CODES:
        oldbox=quarter_parent_box(parent_codes)
        jlo,jhi=wfactor_at(model,profile,epochs[0],old,new,oldbox,True)
        plo,phi=parent_joint_birth_mass(parent_codes)
        if not 0<plo<=phi<=1:raise Refusal('invalid parent Beta cell mass')
        sum_parent_mass_lo+=plo;sum_parent_mass_hi+=phi
        child_bounds=tuple(conditional_survivor_child_mass(parent_codes,bits,(0,1),0)
                           for bits in CHILD_CODES)
        lo=sum((l for l,h in child_bounds),F(0))
        hi=sum((h for l,h in child_bounds),F(0))
        min_cond_sum_lo=min(min_cond_sum_lo,lo)
        max_cond_sum_hi=max(max_cond_sum_hi,hi)
        child_low=simplex_opt(child_bounds,[z[0] for z in child_factors],False)
        child_high=simplex_opt(child_bounds,[z[1] for z in child_factors],True)
        if not 0<child_low<=child_high:raise Refusal('invalid conditional Beta expectation')
        total_lower+=plo*jlo*child_low
        total_upper+=phi*jhi*child_high
    if not sum_parent_mass_lo<=1<=sum_parent_mass_hi:
        raise Refusal('parent Beta cells cannot normalize')
    source=_source_scalar(model,old,new)
    pl,ph=F(source.lo,SC),F(source.hi,SC)
    result=pl*total_lower,ph*total_upper
    if not 0<result[0]<=result[1]:raise Refusal('nonpositive path integral')
    return result,{'parent_cell_count':MAX_PARENT_CELLS,
       'child_cell_count_per_parent':MAX_CHILD_CELLS,
       'parent_child_cell_pairs':MAX_PARENT_CELLS*MAX_CHILD_CELLS,
       'birth_parent_cell_lower_mass_sum_exact':str(sum_parent_mass_lo),
       'birth_parent_cell_upper_mass_sum_exact':str(sum_parent_mass_hi),
       'conditional_child_interval_sum_lower_min_exact':str(min_cond_sum_lo),
       'conditional_child_interval_sum_upper_max_exact':str(max_cond_sum_hi),
       'all_factors_original_joint_source_world':True,
       'children_conditioned_on_parent_cell':True,
       'child_probability_simplex_exactly_normalized':True,
       'no_native_scipy_error_included':True}


def asbounds(x):return {'lower_exact':str(x[0]),'upper_exact':str(x[1])}


def produce(root,case):
    root=Path(root)
    if case not in CASES:raise Refusal('unadmitted source case')
    check_guards(root)
    cert6=root_check(root,case)
    model,profile,epochs,all_k2,total,fields,groups=full_history(root,case)
    choices=selected_paths(all_k2)
    if len(choices)!=MAX_SELECTED_PATHS:raise Refusal('lost four source field pairs')
    reductions_lo=reductions_hi=F(0)
    summary={}
    for key,(old,new) in sorted(choices.items()):
        tbound,proof=integral_for_path(model,profile,epochs,old,new)
        prior=coarse_path(model,cert6,old,new)
        intersection=(max(tbound[0],prior[0]),min(tbound[1],prior[1]))
        if not 0<intersection[0]<=intersection[1]:
            raise Refusal('new source-cell integral disjoint from Phase7 compatible path')
        reductions_lo+=intersection[0]-prior[0]
        reductions_hi+=prior[1]-intersection[1]
        summary[f'{key[0]},{key[1]}']={
            'source_old':repr(old), 'source_new':repr(new),
            'coarse_full_W_original_path_mass':asbounds(prior),
            'new_parent_dependent_cell_mass':asbounds(tbound),
            'compatible_intersection':asbounds(intersection),
            'new_cell_proof':proof,
            'lower_strictly_improved':intersection[0]>prior[0],
            'upper_strictly_improved':intersection[1]<prior[1],
        }
    full_previous=(F(total.lo,SC),F(total.hi,SC))
    hybrid=(full_previous[0]+reductions_lo,full_previous[1]-reductions_hi)
    if not (0<full_previous[0]<=hybrid[0]<=hybrid[1]<=full_previous[1]):
        raise Refusal('hybrid partition correction outside original full-W total')
    p7file=root/'evidence/d24bt_phase7'/f'{case}.D24BT_PHASE7_CERT.json'
    p7=json.loads(p7file.read_text())
    if p7.get('claim')!='SOFT_ONLY' or p7.get('case')!=case:
        raise Refusal('original Phase7 comparison changed')
    p7v=p7['all_W_integrated_history_mass']
    if tuple((F(p7v[k]) for k in ('lower_exact','upper_exact')))!=full_previous:
        raise Refusal('Phase7 source-mass identity mismatch')
    prev=p7['intersection_with_inherited_history']
    old_int=(F(prev['lower_exact']),F(prev['upper_exact']))
    hybrid_intersection=(max(hybrid[0],old_int[0]),min(hybrid[1],old_int[1]))
    if not 0<hybrid_intersection[0]<=hybrid_intersection[1]:
        raise Refusal('hybrid enclosure incompatible with Phase1 inherited bounds')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'case':case,'history':'2_births_two_survive_no_late',
        'source_original_discrete_k2_s2_paths':4096,
        'source_representative_refined_paths':len(choices),
        'source_unrefined_paths_retaining_Phase7_bounds':4096-len(choices),
        'source_field_pair_coverage':'four selected world representatives only, not every path',
        'parent_grid':'axis0 quarters, axis1 halves for each of two parents',
        'child_grid':'both survivor child axes halves for each of two entities',
        'cell_pairs_computed':len(choices)*MAX_PARENT_CELLS*MAX_CHILD_CELLS,
        'path_integrals':summary,
        'prior_Phase7_whole_W_history':asbounds(full_previous),
        'new_hybrid_four_cell_paths_plus_old_remaining_history':asbounds(hybrid),
        'intersection_with_inherited_Phase1':asbounds(hybrid_intersection),
        'strictly_improved_over_Phase7_lower':hybrid[0]>full_previous[0],
        'strictly_improved_over_Phase7_upper':hybrid[1]<full_previous[1],
        'source_conditional_Beta_CDF_lemma_inherited_not_reproved':True,
        'full_4096_path_CDF_grid_integration_proved':False,
        'full_original_ten_history_posterior_proved':False,
        'native_rounding_for_betaincinv_fsum_libm_scipy_proved':False,
        'original_native_numeric_gate':'NUMERIC_INCONCLUSIVE',
        'original_Wfree_count_TV_ceiling_unchanged':'0.14050131440316804' if case.startswith('C06') else '0.2997277341396577',
        'no_original_B001_B068_exit_promoted':True,
        'no_real_world_causal_actor_operational_public_authority':True}

# Complete 4096-path continuation, with source-equivalent factor caching.
# The D24BT Phase7 source's W-independent structural scalar remains unchanged.
FULL_PATH_CAP=4096
OLD_FACTOR_CAP=64
NEW_FACTOR_CAP=256
MAX_FACTOR_BOX_EVALUATIONS=OLD_FACTOR_CAP*MAX_PARENT_CELLS+NEW_FACTOR_CAP*MAX_CHILD_CELLS
MAX_SIMPLEX_SOLVES=2*NEW_FACTOR_CAP*MAX_PARENT_CELLS
MAX_ACCUMULATIONS=FULL_PATH_CAP*MAX_PARENT_CELLS
FULL_SCHEMA='FFBBP_D24BT_PHASE8_FULL_4096_SOURCE_K2_BETA_CELL_TRANSPORT_V1'


def old_sig(old):return jkey(0,old),skey(0,None,old)
def new_sig(old,new):return jkey(1,new),skey(1,old,new)


def produce_full_4096(root,case):
    """Complete k2/s2 dependent-Beta cell enclosure across ALL 4096 paths.

    The t0 factor only depends on the (epoch0 Janossy, spatial) pair;
    the t1 factor only on (epoch1 Janossy, prev-sites/current spatial).
    Each cached signature retains original field/group/site/extent/sensor inputs.
    The 64x16 parent/child grid probability bounds are the same for every
    structural path because birth/conditional-Beta priors are shared. Group,
    population, field, site and extent *structural probabilities* remain
    path-specific and are multiplied separately, never discarded.
    """
    root=Path(root)
    check_guards(root)
    cert6=root_check(root,case)
    model,profile,epochs,paths,prior_mass,prior_field,groups=full_history(root,case)
    if len(paths)!=FULL_PATH_CAP:raise Refusal('frozen complete k2 support changed')
    if tuple(tuple(q(v) for v in pair) for pair in model.group.beta_initial)!=(
            (F(2),F(2)),(F(5,2),F(2))):raise Refusal('Beta initial prior changed')
    if tuple(q(v) for v in model.group.persistence)!=(F(9),F(8)):
        raise Refusal('Beta conditional shape model changed')

    initial_pairs={};final_pairs={}
    for old,new in paths:
        initial_pairs.setdefault(old_sig(old),old)
        final_pairs.setdefault(new_sig(old,new),(old,new))
    if len(initial_pairs)!=OLD_FACTOR_CAP or len(final_pairs)!=NEW_FACTOR_CAP:
        raise Refusal('source factor-signature count incompatible with cache plan')
    if (len(initial_pairs)*MAX_PARENT_CELLS+len(final_pairs)*MAX_CHILD_CELLS
            > MAX_FACTOR_BOX_EVALUATIONS):raise Refusal('all source factor boxes exceed budget')
    if len(final_pairs)*MAX_PARENT_CELLS*2>MAX_SIMPLEX_SOLVES or len(paths)*MAX_PARENT_CELLS>MAX_ACCUMULATIONS:
        raise Refusal('conditional Beta integration budget exceeded')

    # Uniform exact source W domain partition and conditional Markov mass.
    parent_boxes=tuple(quarter_parent_box(x) for x in PARENT_CODES)
    child_boxes=tuple(cell_box(x) for x in CHILD_CODES)
    parent_mass=tuple(parent_joint_birth_mass(x) for x in PARENT_CODES)
    if not (sum((z[0] for z in parent_mass),F(0))<=1<=sum((z[1] for z in parent_mass),F(0))):
        raise Refusal('original birth Beta partition excludes unit probability')
    conditional=tuple(tuple(conditional_survivor_child_mass(c,b,(0,1),0)
                      for b in CHILD_CODES) for c in PARENT_CODES)
    for row in conditional:
        if not sum((a for a,b in row),F(0))<=1<=sum((b for a,b in row),F(0)):
            raise Refusal('source survivor conditional cell bounds not normalizable')

    # All later integration is outward dyadic-112. Avoid unbounded rational
    # denominator growth in a >4 million conceptual cell calculation.
    parent_mass_D=tuple(D.from_bounds(a,b) for a,b in parent_mass)
    old_factors={}
    for key,old in sorted(initial_pairs.items()):
        old_factors[key]=tuple(D.from_bounds(*wfactor_at(model,profile,epochs[0],old,None,box,True))
                                for box in parent_boxes)
    child_expect={}
    for key,(old,new) in sorted(final_pairs.items()):
        factors=tuple(wfactor_at(model,profile,epochs[1],old,new,box,False)
                      for box in child_boxes)
        child_expect[key]=tuple(D.from_bounds(
             simplex_opt(conditional[i],[p[0] for p in factors],False),
             simplex_opt(conditional[i],[p[1] for p in factors],True))
             for i in range(MAX_PARENT_CELLS))
    if len(old_factors)!=OLD_FACTOR_CAP or len(child_expect)!=NEW_FACTOR_CAP:
        raise Refusal('incomplete normalized Beta source factor cache')

    jmap,smap=_factor_maps(cert6)
    old_total_lo=old_total_hi=F(0)
    new_total_lo=new_total_hi=F(0)
    old_lo_integer=old_hi_integer=new_lo_integer=new_hi_integer=0
    improved_lower_count=improved_upper_count=0
    field_groups={str(a)+','+str(b):{'path_count':0,'lower':0,'upper':0}
                  for a,b in product((0,1),repeat=2)}
    representative={}
    fourpaths=selected_paths(paths)
    selected_worlds=set(fourpaths.values())
    # Every source path appears exactly once. No implicit product of aggregate
    # marginal group, field or site factors: its actual scalar is retained.
    for old,new in paths:
        base=_source_scalar(model,old,new)
        prior=base
        for factor in (jmap[_repr_key(jkey(0,old))],
                       smap[_repr_key(skey(0,None,old))],
                       jmap[_repr_key(jkey(1,new))],
                       smap[_repr_key(skey(1,old,new))]):
            prior=prior*factor
        old_lo_integer+=prior.lo;old_hi_integer+=prior.hi
        pboxes=old_factors[old_sig(old)]
        cexpect=child_expect[new_sig(old,new)]
        weighted=D(0,0)
        for pm,j,e in zip(parent_mass_D,pboxes,cexpect):
            weighted=weighted+pm*j*e
        newpath=base*weighted
        ll=max(prior.lo,newpath.lo)
        uu=min(prior.hi,newpath.hi)
        if not 0<ll<=uu:
            raise Refusal('original source path new CDF integration contradicts inherited factor bounds')
        new_lo_integer+=ll;new_hi_integer+=uu
        improved_lower_count+=ll>prior.lo
        improved_upper_count+=uu<prior.hi
        pair=f'{old[0][0]},{new[0][0]}'
        field_groups[pair]['path_count']+=1
        field_groups[pair]['lower']+=ll
        field_groups[pair]['upper']+=uu
        if (old,new) in selected_worlds:
            representative[pair]={'new_grid_mass':asbounds((F(newpath.lo,SC),F(newpath.hi,SC))),
                                  'intersection':asbounds((F(ll,SC),F(uu,SC))),
                                  'old_path_mass':asbounds((F(prior.lo,SC),F(prior.hi,SC)))}
    old_total_lo,old_total_hi=F(old_lo_integer,SC),F(old_hi_integer,SC)
    new_total_lo,new_total_hi=F(new_lo_integer,SC),F(new_hi_integer,SC)
    expected_prior=(F(prior_mass.lo,SC),F(prior_mass.hi,SC))
    if (old_total_lo,old_total_hi)!=expected_prior:
        raise Refusal('original 4096 source path summation not byte-compatible with Phase7')
    if not (0<expected_prior[0]<=new_total_lo<=new_total_hi<=expected_prior[1]):
        raise Refusal('new complete 4096 source enclosure outside inherited bounds')
    if sum(x['path_count'] for x in field_groups.values())!=FULL_PATH_CAP or len(representative)!=4:
        raise Refusal('full structural history or field coverage missing')
    p7=root/'evidence/d24bt_phase7'/f'{case}.D24BT_PHASE7_CERT.json'
    cert7=json.loads(p7.read_text())
    inherited=cert7['intersection_with_inherited_history']
    oldmass=(F(inherited['lower_exact']),F(inherited['upper_exact']))
    intersection=(max(oldmass[0],new_total_lo),min(oldmass[1],new_total_hi))
    if not 0<intersection[0]<=intersection[1]:
        raise Refusal('source-compatible exact-real mass enclosures are disjoint')
    raw_group=sum((q(x) for x in model.group.base.group_event_weights),F(0))
    if raw_group!=F(2**54+1,2**54):raise Refusal('non-normalized source group row changed')
    return {'schema':FULL_SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
      'case':case,'history':'2_births_two_survive_no_late',
      'original_full_k2_s2_source_discrete_path_count':FULL_PATH_CAP,
      'new_full_parent_CDF_grid_integrated_paths':FULL_PATH_CAP,
      'parent_cell_count_per_path':MAX_PARENT_CELLS,
      'child_cell_count_per_parent':MAX_CHILD_CELLS,
      'parent_child_cell_pair_count_per_path':MAX_PARENT_CELLS*MAX_CHILD_CELLS,
      'total_conceptual_parent_child_path_cells':FULL_PATH_CAP*MAX_PARENT_CELLS*MAX_CHILD_CELLS,
      'reused_old_factor_signatures':len(initial_pairs),
      'reused_new_factor_signatures':len(final_pairs),
      'source_factor_enclosure_evaluations':len(initial_pairs)*MAX_PARENT_CELLS+len(final_pairs)*MAX_CHILD_CELLS,
      'source_Beta_probability_simplex_solutions':2*len(final_pairs)*MAX_PARENT_CELLS,
      'path_specific_structural_factors_retained':True,
      'parent_dependent_child_Beta_CDF_masses_retained':True,
      'Beta_child_cells_jointly_normalized_via_exact_simplex':True,
      'raw_group_row_sum_exact':str(raw_group),
      'Phase7_all_W_mass':asbounds(expected_prior),
      'Phase8_full_path_cell_integrated_mass':asbounds((new_total_lo,new_total_hi)),
      'Phase8_intersection_with_inherited_Phase1':asbounds(intersection),
      'Phase8_strict_lower_improvement':new_total_lo>expected_prior[0],
      'Phase8_strict_upper_improvement':new_total_hi<expected_prior[1],
      'number_paths_strictly_tightened_lower':improved_lower_count,
      'number_paths_strictly_tightened_upper':improved_upper_count,
      'field_pair_contributions':{k:{'path_count':v['path_count'],
          'mass':asbounds((F(v['lower'],SC),F(v['upper'],SC)))} for k,v in field_groups.items()},
      'four_representative_path_crosscheck':representative,
      'inherited_CDF_endpoint_monotonicity_and_density_lemmas_not_reproved':True,
      'native_math_fsum_libm_lgamma_betaincinv_numeric_error_proved':False,
      'full_original_ten_history_joint_posterior_certified':False,
      'source_native_numeric_gate':'NUMERIC_INCONCLUSIVE',
      'source_Wfree_count_TV_ceilings_unchanged':'0.14050131440316804' if case.startswith('C06') else '0.2997277341396577',
      'original_B001_B068_full_exits_newly_accepted':0,
      'no_real_world_causal_actor_operational_public_authority':True}
