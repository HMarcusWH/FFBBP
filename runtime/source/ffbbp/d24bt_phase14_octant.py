"""FFBBP D24BT Phase 14: frozen B017 two-survivor parent-octant source enclosure.

Source-conditional only. The inherited B017/D24AT/AV/AX/BG/BT1/BT13
factor enclosures and exact-real model interpretation are mathematical premises;
not a native IEEE/libm or empirical field/actor correctness certificate.
No historical parent code or original observation law may be changed.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from pathlib import Path
from hashlib import sha256
import json

from ffbbp.d24ax_two_survivor_tensor import setup, second_tensor
from ffbbp.d24bg_joint_child_simplex import I, SC, ZERO, p0_ranges
from ffbbp.d24bt_shared_parameter_vertex import vertex_exact
from ffbbp.d24aw_k2_one_survivor import (
    Refusal, CASES, PROTOCOL_SHA, f, source_masks, source_group_weights,
    cell_epoch_emission,
)
from ffbbp.d24av_survivor_parent_quarter import parent_joint_birth_mass
from ffbbp.d24at_birth_cell_envelopes import cell_sites, birth_cell_mass
from ffbbp.d24ar_global_envelope import _source_pop_first_bounds
from ffbbp.d24bt_phase9_history_normalizer import HISTORY, count_mass, tight_box_tv, outward_decimal_upper
from ffbbp.d24bt_phase13_two_late_births import PREDECESSOR_DIGEST as PHASE12_DIGESTS, SOURCE_GUARDS as PHASE13_SOURCE_GUARDS

HISTORY_K2='2_births_two_survive_no_late'
# Additional original inherited source modules used by the Phase14 contraction.
CRITICAL_SOURCE_GUARDS={'ffbbp/d24ax_two_survivor_tensor.py': '8fadc6b08405502e835aeed81b9b89a1097368c41cac169ee1e2ba5dae3f088d', 'ffbbp/d24bg_joint_child_simplex.py': '5ce1c48e5481f76b19a387d09d1ef15dbd11af73e23cec30faf155564f67cb07', 'ffbbp/d24bt_shared_parameter_vertex.py': '887042edb791d8c55959a1739cf0e517714ed61c41351c67265264642d43f9c6', 'ffbbp/d24aw_k2_one_survivor.py': '7eb7b5e0e2ac6f7cc6c4c3a3235574424bc4b666035590affe939b58114a5833', 'ffbbp/d24av_survivor_parent_quarter.py': 'f351ba7a07960ef4b3210d8b9f66fc9060ca767be4abc940666b3e37b23ccf10', 'ffbbp/d24au_survivor_beta_cells.py': '5c7576aa169f6ad958055d6a0289ed0604658873fc750ca4fd9bcb48c9997bce', 'ffbbp/d24bt_phase9_history_normalizer.py': '06a33a2cf8683ac8e0d32c90945807bfe6b0fccd16072bcf08f586099093c2e2', 'ffbbp/d24bj_survivor_origin_audit.py': 'c312069e087d3d62fcac83549f2393e29efc47e5e33235aa972bd6496811f751', 'ffbbp/b017_build3_source_bounds.py': '3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e'}
TARGET_INDEX=9
CASES_14=tuple(sorted(CASES))
# Exact latest Phase 13 add-only evidence identity from the hardened parent.
PHASE13_CERT_SHA={
 'C06_B1_unavailable_unscheduled': 'd2ac8bef155378f01522e36e9018127d1ae259b672cd86ac97781cc37cfb6a76',
 'C08_B1_shift_minus025': '7de602d769816cb70ed861a8331d690cff34d1ae151c3c70e6e1b9eda287a19c',
}
# Exact frozen original Phase 1 certificate identity; not a new source theorem.
PHASE1_CERT_SHA={
 'C06_B1_unavailable_unscheduled': '460307b6ebbfb3acd4b83c31e611955c5b91f50c056b8e6a15befdd24eb010d2',
 'C08_B1_shift_minus025': 'fac03509c81065c0e558ca98971d8ceedad79d773446035e055046823fb708cf',
}


def octant_codes():
    """256 disjoint cells: (eight axis-0, two axis-1) for each old entity."""
    return product(product(range(8),range(2)), repeat=2)


def octant_box(codes):
    if len(codes)!=2 or any(not (0<=i<8 and 0<=j<2) for i,j in codes):
        raise Refusal('parent octant support invalid')
    return tuple(((Q(i,8),Q(i+1,8)),(Q(j,2),Q(j+1,2))) for i,j in codes)


def octant_birth_mass(codes):
    """Exact Beta(2,2) polynomial CDF on axis0; inherited Beta(5/2,2) half CDF."""
    lo=hi=Q(1)
    def cdf(x):return 3*x*x-2*x*x*x
    for i,j in codes:
        a=cdf(Q(i+1,8))-cdf(Q(i,8))
        b,c=birth_cell_mass(1,j)
        if not 0<a<=1 or not 0<b<=c<1:raise Refusal('invalid source octant Beta mass')
        lo*=a*b;hi*=a*c
    return lo,hi


def outer_quarter(codes):
    return tuple((i//2,j) for i,j in codes)


def frozen(root,case):
    root=Path(root)
    if case not in PHASE13_CERT_SHA or case not in CASES:raise Refusal('case not admitted')
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if not proto.is_file() or proto.is_symlink() or sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('source protocol hash mismatch')
    for pth,digest in {**PHASE13_SOURCE_GUARDS,**CRITICAL_SOURCE_GUARDS}.items():
        p=root/pth
        if not p.is_file() or p.is_symlink() or sha256(p.read_bytes()).hexdigest()!=digest:
            raise Refusal('inherited original mathematical source modified: '+pth)
    p13=root/'evidence/d24bt_phase13'/f'{case}.D24BT_PHASE13_CERT.json'
    p1=root/'evidence/d24bt_vertex'/f'{case}.D24BT_PHASE1_CERT.json'
    for path,digest in ((p13,PHASE13_CERT_SHA[case]),(p1,PHASE1_CERT_SHA[case])):
        if not path.is_file() or path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=digest:
            raise Refusal('original mathematical evidence identity changed')
    prior=json.loads(p13.read_bytes());orig=json.loads(p1.read_bytes())
    if (prior.get('case')!=case or orig.get('case')!=case or prior.get('classification')!='PRIVATE'
        or prior.get('claim')!='SOFT_ONLY' or prior.get('native_full_history_numeric_gate')!='NUMERIC_INCONCLUSIVE'
        or prior.get('target_history')!='0_births_2_late'
        or orig.get('schema')!='FFBBP_D24BT_K2_SOURCE_VERTEX_PHASE1_V1'):
        raise Refusal('frozen original result/claim scope changed')
    model,profile,epochs,base=setup(proto,case)
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch,base.site_count)!=(2,2,2,2):
        raise Refusal('original B017 cardinality changed')
    return model,profile,epochs,base,prior,orig


def build_octant(root,case, status=None, limit=None):
    model,profile,epochs,base,prior,orig=frozen(root,case)
    groups=((False,f(base.group_event_weights[0])+f(base.group_event_weights[1])),
            (True,f(base.group_event_weights[2])))
    if sum((g for _,g in groups),Q(0))!=Q(2**54+1,2**54):
        raise Refusal('original nonnormalized group row changed')
    oldstates=[]
    for raw in octant_codes():
        codes=tuple(raw)
        oldstates.append((codes,I.enc(*octant_birth_mass(codes)),p0_ranges(outer_quarter(codes))))
    assert len(oldstates)==256
    # Integrating a source Beta distribution: all quarter parent cells are
    # exactly partitioned, not multiplied as if octants were new observations.
    prior_lo=sum((octant_birth_mass(x)[0] for x,_,_ in oldstates),Q(0))
    prior_hi=sum((octant_birth_mass(x)[1] for x,_,_ in oldstates),Q(0))
    if not 0<prior_lo<=1<=prior_hi:raise Refusal('octant cells do not enclose the full Beta measure')
    # Original quarter parent probability partition is a union of its two octants.
    for raw in product(product(range(4),range(2)),repeat=2):
        quarter=tuple(raw)
        sub=[]
        for left,right in product((0,1),repeat=2):
            sub.append(octant_birth_mass(((2*quarter[0][0]+left,quarter[0][1]),
                                         (2*quarter[1][0]+right,quarter[1][1]))))
        original=parent_joint_birth_mass(quarter)
        new_quarter=(sum((row[0] for row in sub),Q(0)),
                     sum((row[1] for row in sub),Q(0)))
        # The inherited parent mass was outward widened: its rational
        # endpoints need not equal the tighter sum of the four subcells.
        if not original[0]<=new_quarter[0]<=new_quarter[1]<=original[1]:
            raise Refusal('octant subcells not nested in inherited prior')
    tensors={}
    for f1,s0,e0,g1 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True)):
        tensors[f1,s0,e0,g1]=tuple(I.enc(*w) for w in second_tensor(model,profile,epochs[1],base,f1,s0,e0,g1))
    if len(tensors)!=64:raise Refusal('full original second-epoch tensor not built')
    mixed={}
    for f1,s0,e0,g0 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True)):
        transitions=source_group_weights(base,g0,2)
        if len(transitions)!=2:raise Refusal('original group transition omitted')
        mixed[f1,s0,e0,g0]=tuple(sum((I.enc(g)*tensors[f1,s0,e0,g1][j]
                                  for g1,g in transitions),ZERO) for j in range(16))
    @lru_cache(maxsize=16000)
    def site0(f0,codes,g0):return cell_sites(base,f0,octant_box(codes),g0)
    @lru_cache(maxsize=30000)
    def emit0(f0,codes,g0,sites,extents):
        return I.enc(*cell_epoch_emission(model,profile,epochs[0],site0(f0,codes,g0)[1],sites,extents))
    @lru_cache(maxsize=50000)
    def child(ranges,f1,sites,extents,g0):
        return vertex_exact(mixed[f1,sites,extents,g0],ranges)
    fields={};all_mass=ZERO
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for idx,(codes,pprior,ranges) in enumerate(oldstates):
            for g0,groupw in groups:
                sitep,_=site0(f0,codes,g0)
                group=I.enc(groupw)
                for s0 in product((0,1),repeat=2):
                    s=I.enc(*sitep[s0])
                    mask=source_masks(base,s0,g0,2)
                    if len(mask)!=1 or mask[0][0]!=(0,1):raise Refusal('original both-survivor mask changed')
                    pm=I.enc(*mask[0][1])
                    for e0 in product((0,1),repeat=2):
                        ex=I.enc(f(model.extent_initial_by_site[s0[0]][e0[0]])*
                                 f(model.extent_initial_by_site[s0[1]][e0[1]]))
                        subtotal+=pprior*group*s*ex*pm*emit0(f0,codes,g0,s0,e0)*child(ranges,f1,s0,e0,g0)
            if limit is not None and idx+1>=limit:break
        coeff=I.enc(f(base.field_initial[f0])*f(base.field_transition[f0][f1]))*I.enc(*_source_pop_first_bounds(base)[2])
        term=coeff*subtotal
        if term.l<=0 or term.h<term.l:raise Refusal('nonpositive original field-pair bound')
        fields[f'{f0},{f1}']=[str(Q(term.l,SC)),str(Q(term.h,SC))]
        all_mass+=term
        if status:status(case,f0,f1)
    if limit is not None:return {'partial_octants':limit,'fields':fields}
    if len(fields)!=4 or all_mass.l<=0:raise Refusal('missing field-pair enclosure')
    return {'case':case,'history':HISTORY_K2,'fields':fields,'raw_lower_exact':str(Q(all_mass.l,SC)),
        'raw_upper_exact':str(Q(all_mass.h,SC)), 'source_parent_octants':256,'source_old_parent_quarters':64,
        'source_second_context_tensors':64,'independent_survivor_child_axes':4,
        'original_group_row_exact':str(sum((v for _,v in groups),Q(0))),
        'prior_mass_lower_exact':str(prior_lo),'prior_mass_upper_exact':str(prior_hi),
        'shared_child_probability_box_enclosed_by_inherited_quarter_limits':True,
        'octant_source_factor_envelopes_inherited_not_reproved':True}


def certify(root,case,status=None):
    _,_,_,_,prior,orig=frozen(root,case)
    source=build_octant(root,case,status=status)
    lo,hi=Q(source['raw_lower_exact']),Q(source['raw_upper_exact'])
    oldp=tuple(map(Q,prior['ten_history_mass_intervals_exact'][TARGET_INDEX]))
    origp=(Q(orig['intersected_history_lower_exact']),Q(orig['intersected_history_upper_exact']))
    if oldp!=origp:raise Refusal('Phase 13 changed frozen both-survivor ancestor unexpectedly')
    new=(max(lo,oldp[0]),min(hi,oldp[1]))
    if not 0<new[0]<=new[1]:raise Refusal('octant bounds disjoint from earlier source evidence')
    masses=[tuple(map(Q,p)) for p in prior['ten_history_mass_intervals_exact']]
    if len(masses)!=10 or HISTORY[TARGET_INDEX]!=(HISTORY_K2,2):raise Refusal('changed ten-history partition')
    masses[TARGET_INDEX]=new
    bq=Path(root)/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json'
    if not bq.is_file() or bq.is_symlink():raise Refusal('missing original ideal-q2 comparison law')
    q2=tuple(map(Q,json.loads(bq.read_bytes())['q2_count_comparator_exact']))
    if len(q2)!=3 or sum(q2)!=1 or min(q2)<=0:raise Refusal('original q2 law invalid')
    best,active,endpoint=tight_box_tv(count_mass(masses),q2)
    prior_tv=Q(prior['new_source_conditional_count_TV_upper_exact'])
    if best>prior_tv:raise Refusal('new candidate cannot increase inherited rigorous box bound')
    denom=(sum((v[0] for v in masses),Q(0)),sum((v[1] for v in masses),Q(0)))
    if not 0<denom[0]<=denom[1]:raise Refusal('missing original positive evidence')
    return {'schema':'FFBBP_D24BT_PHASE14_PARENT_OCTANT_V1','case':case,
        'classification':'PRIVATE','claim':'SOFT_ONLY','target_history':HISTORY_K2,
        'frozen_phase13_sha256':PHASE13_CERT_SHA[case],'frozen_phase1_sha256':PHASE1_CERT_SHA[case],
        'source_octant_integral':source,'old_history_interval_exact':[str(v) for v in oldp],
        'new_history_interval_exact':[str(v) for v in new],
        'strictly_better_history_enclosure':new[0]>oldp[0] or new[1]<oldp[1],
        'prior_count_TV_upper_exact':str(prior_tv),'new_count_TV_upper_exact':str(best),
        'improved_count_TV_strict':best<prior_tv,
        'strict_outward_17dp_count_TV_upper':outward_decimal_upper(best),
        'active_count':active,'active_endpoint':endpoint,
        'ten_history_mass_intervals_exact':[[str(v) for v in row] for row in masses],
        'common_evidence_lower_exact':str(denom[0]),'common_evidence_upper_exact':str(denom[1]),
        'full_native_fsum_lgamma_exp_log1p_gaussian_betaincinv_certificate':False,
        'source_factor_primitives_inherited_not_reproved':True,
        'original_physical_joint_correlation_of_box_extrema_proved':False,
        'original_B001_B068_new_full_acceptances':0,'native_numeric_status':'NUMERIC_INCONCLUSIVE',
        'real_world_identification_causal_or_operational_status':'NOT_QUALIFIED',
        'github_lean_or_publication':False}
