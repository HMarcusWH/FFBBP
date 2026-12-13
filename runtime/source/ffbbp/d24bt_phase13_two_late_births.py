"""FFBBP D24BT Phase 13: exact-real two-epoch no-ancestor/two-late-births enclosure.

Immutable original B017 C06/C08 source. At epoch zero there are no
physical entities; at epoch one exactly two newborns arise. Their initial
Beta W coordinates are independent birth draws, NOT survivor Beta draws.
One common co-timed shared-nuisance Janossy likelihood is evaluated AFTER
mixing a single common sign over the sensors. Raw group coefficient row
sums are preserved (1+2^-54), not renormalized.

Source factor interval primitives are INHERITED mathematical premises.
No assertion about original IEEE/libm/SciPy/PPF rounding, field identification,
or operational claims. PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import json

from ffbbp.d24bj_survivor_origin_audit import source_inputs
from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
from ffbbp.d24av_survivor_parent_quarter import quarter_parent_cells,quarter_parent_box,parent_joint_birth_mass
from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site
from ffbbp.d24ar_global_envelope import f,_source_pop_first_bounds
from ffbbp.d24bg_joint_child_simplex import I,SC,ZERO
from ffbbp.d24bt_phase9_history_normalizer import HISTORY, count_mass, tight_box_tv, outward_decimal_upper,Refusal
from ffbbp.b017_build3_source_bounds import PROTOCOL_SHA

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
TARGET='0_births_2_late'
SCHEMA='FFBBP_D24BT_PHASE13_TWO_LATE_INITIAL_BETA_CELLS_V1'
PREDECESSOR_DIGEST={
'C06_B1_unavailable_unscheduled':'306c7e177cb77827ac193d5264157fc9909b7af2fd95cd7e627271dec2cc682a',
'C08_B1_shift_minus025':'194eb60514c5d3f39ab11fb02e85c26cdba6b9ceb5e7b21b2a9031cb78c2a07f'}
SOURCE_GUARDS={
'ffbbp/d24at_birth_cell_envelopes.py':'0b239a79dd15ad5965ab2a2f5309d7098e3983db51a96dac0b60166804f89e2c',
'ffbbp/d24av_survivor_parent_quarter.py':'f351ba7a07960ef4b3210d8b9f66fc9060ca767be4abc940666b3e37b23ccf10',
'ffbbp/d24as_field_site_envelope.py':'e2f2c39b28f0b1bec5aac1a1db28b82b2b08d1d3d14629ec48840cd2d415bca8',
'ffbbp/d24ar_global_envelope.py':'5c37784c120957093c87943da74359adb77857247b9410ba58d8c7d247061314',
'ffbbp/d24bt_phase12_k2_one_survivor.py':'c1392e2d6f3b2cf6e1907ceb7781803a015439a83a9a66d451b2d5e89d7d060c',
}

def frozen(root,case):
    root=Path(root)
    if case not in CASES:raise Refusal('unadmitted B017 source case')
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if proto.is_symlink() or not proto.is_file() or sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('D24R original pre-execution protocol changed')
    for rel,digest in SOURCE_GUARDS.items():
        if not digest:raise Refusal('source SHA guard not pinned')
        p=root/rel
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=digest:
            raise Refusal('immutable source module modified: '+rel)
    p=root/'evidence/d24bt_phase12'/f'{case}.D24BT_PHASE12_CERT.json'
    if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=PREDECESSOR_DIGEST[case]:
        raise Refusal('Phase 12 certificate identity changed')
    old=json.loads(p.read_bytes())
    if (old.get('case')!=case or old.get('classification')!='PRIVATE' or old.get('claim')!='SOFT_ONLY' or
        old.get('native_full_history_numeric_gate')!='NUMERIC_INCONCLUSIVE' or
        old.get('original_B001_B068_new_full_acceptances')!=0):
        raise Refusal('unadmitted original scientific/status claim')
    model,profile,epochs=source_inputs(root,case)
    if len(epochs)!=2:raise Refusal('original two physical epochs changed')
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch,base.site_count)!=(2,2,2,2):
        raise Refusal('original max-two-source population contract changed')
    raw=sum((f(v) for v in base.group_event_weights),Q(0))
    if raw!=Q(2**54+1,2**54):raise Refusal('raw nonnormalized source group row altered')
    return model,profile,epochs,old


def enclosed_history(root,case):
    model,profile,epochs,_=frozen(root,case)
    base=model.group.base
    group_weights=tuple(map(f,base.group_event_weights))
    raw=sum(group_weights,Q(0))
    group2=((False,group_weights[0]+group_weights[1]),(True,group_weights[2]))
    if sum((v for _,v in group2),Q(0))!=raw or min(group_weights)<=0:
        raise Refusal('missing original STAY/MERGE event alternatives')
    birth0=I.enc(*_source_pop_first_bounds(base)[0])
    late2=I.enc(*_source_pop_first_bounds(base)[2])
    # Epoch-zero empty opportunity likelihood does not depend on any W.
    empty0=I.enc(*cell_epoch_emission(model,profile,epochs[0],(),(),()))
    @lru_cache(maxsize=256)
    def second(field,codes,joined):
        site_probs,gains=cell_sites(base,field,quarter_parent_box(codes),joined)
        if len(site_probs)!=4:raise Refusal('original two-newborn spatial support altered')
        site_like={}
        for sites in site_probs:
            low=high=Q(0)
            for ext in product((0,1),repeat=2):
                pw=extent_weight(model,sites,ext)
                ell,upper=cell_epoch_emission(model,profile,epochs[1],gains,sites,ext)
                low+=pw*ell;high+=pw*upper
            site_like[sites]=(low,high)
        return I.enc(*bounded_expectation_by_site(site_probs,site_like))
    fields={};all_terms=ZERO
    parent_lo=parent_hi=Q(0)
    for codes in quarter_parent_cells(2):
        lo,hi=parent_joint_birth_mass(tuple(codes))
        parent_lo+=lo;parent_hi+=hi
    if not 0<parent_lo<=1<=parent_hi:raise Refusal('newborn Beta partition not normalized')
    for f0,f1 in product((0,1),repeat=2):
        child=ZERO
        for codes in quarter_parent_cells(2):
            codes=tuple(codes)
            cell=I.enc(*parent_joint_birth_mass(codes))
            for together,groupw in group2:
                child+=cell*I.enc(groupw)*second(f1,codes,together)
        coeff=I.enc(f(base.field_initial[f0])*f(base.field_transition[f0][f1])*raw)
        mass=birth0*late2*empty0*coeff*child
        if mass.l<=0 or mass.h<mass.l:raise Refusal('nonpositive original source two-late mass')
        fields[f'{f0},{f1}']=[str(Q(mass.l,SC)),str(Q(mass.h,SC))]
        all_terms+=mass
    if set(fields)!={'0,0','0,1','1,0','1,1'}:raise Refusal('missing original field transition pair')
    return {
        'case':case,'history':TARGET,'field_pair_intervals_exact':fields,
        'mass_lower_exact':str(Q(all_terms.l,SC)),'mass_upper_exact':str(Q(all_terms.h,SC)),
        'initial_newborn_beta_cells':64,'group_states_at_t1':2,'two_epoch_field_pairs':4,
        'raw_group_row_exact':str(raw),
        'newborn_W_only_at_second_epoch':True,'no_survivor_beta_transition_used':True,
        'both_original_active_unavailable_sensor_statuses_retained':True,
        'inherited_exact_real_factor_primitives_not_reproved':True,
        'native_libm_SciPy_fsum_betaincinv_error_proved':False,
    }


def certify(root,case):
    model,profile,epochs,prior=frozen(root,case)
    source=enclosed_history(root,case)
    masses=[tuple(map(Q,x)) for x in prior['ten_history_mass_intervals_exact']]
    if len(masses)!=10 or HISTORY[2]!=(TARGET,2):raise Refusal('original ten-history partition altered')
    old=masses[2]
    source_bounds=(Q(source['mass_lower_exact']),Q(source['mass_upper_exact']))
    new=(max(old[0],source_bounds[0]),min(old[1],source_bounds[1]))
    if not (0<old[0]<new[0]<new[1]<old[1]):raise Refusal('no compatible strict two-sided source-history tightening')
    masses[2]=new
    bq_path=Path(root)/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json'
    q2=tuple(map(Q,json.loads(bq_path.read_bytes())['q2_count_comparator_exact']))
    if len(q2)!=3 or sum(q2)!=1 or min(q2)<=0:raise Refusal('original ideal-q2 comparator invalid')
    tv,active,endpoint=tight_box_tv(count_mass(masses),q2)
    old_tv=Q(prior['new_source_conditional_count_TV_upper_exact'])
    if not (tv<old_tv and active==2 and endpoint=='UPPER'):
        raise Refusal('original box-derived count-TV bound not tightened')
    denom=(sum((v[0] for v in masses),Q(0)),sum((v[1] for v in masses),Q(0)))
    if denom[0]<=0 or denom[0]>denom[1]:raise Refusal('no positive compatible original evidence mass')
    return {
        'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'target_history':TARGET,'frozen_phase12_cert_sha256':PREDECESSOR_DIGEST[case],
        'source_cell_integral':source,
        'previous_target_interval_exact':[str(v) for v in old],
        'intersected_target_interval_exact':[str(v) for v in new],
        'prior_source_conditional_count_TV_upper_exact':str(old_tv),
        'new_source_conditional_count_TV_upper_exact':str(tv),
        'strict_outward_17dp_count_TV_upper':outward_decimal_upper(tv),
        'active_count':active,'active_endpoint':endpoint,
        'ten_history_mass_intervals_exact':[[str(a),str(b)] for a,b in masses],
        'common_evidence_lower_exact':str(denom[0]),'common_evidence_upper_exact':str(denom[1]),
        'source_history_not_native_rounding_certificate':True,
        'independent_box_maximizer_source_realizability_proved':False,
        'native_full_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
        'original_all_B001_B068_full_task_exit_new_acceptances':0,
        'native_SciPy_libm_fsum_betaincinv_rounding_proved':False,
        'real_world_source_trust_causality_actor_privacy_or_operational_authority':False,
        'github_lean_or_publication':False,
    }
