"""D24BR original-source k=2 finite Gibbs survival/group gate.

PRIVATE, SOFT_ONLY. Rigorously encloses the four capped survival masks, and
native finite-row deviations, for ALL source site/group contexts. This is a
complete finite/discrete *subkernel*, independent of continuous W, NOT a full
k=2 history integral or certified libm/IEEE arithmetic for other paths.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from itertools import product,combinations
import json, math
from ffbbp.d24bj_survivor_origin_audit import source_inputs,CASES,Refusal
from ffbbp.d24ar_global_envelope import exp_bounds

SCHEMA='FFBBP_D24BR_K2_ALL_DISCRETE_SURVIVAL_MASKS_AND_GROUP_ROWS_V1'
CLAIM='PRIVATE_SOFT_ONLY_SOURCE_EXACT_REAL_FINITE_K2_GATE_AND_LOCAL_NATIVE_ERROR'
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804',
    'C08_B1_shift_minus025':'0.2997277341396577'}
BASE_OWNER='ffbbp/variable_group.py'
SOURCE_OWNER='ffbbp/continuous_influence.py'
BASE_OWNER_HASH=sha256((Path(__file__).resolve().parents[1]/BASE_OWNER).read_bytes()).hexdigest() if False else None
MASKS=((),(0,),(1,),(0,1))

def f(x):
    if type(x) is float and math.isfinite(x):return F.from_float(x)
    if type(x) is int:return F(x)
    if isinstance(x,F):return x
    raise Refusal('nonfinite, non-source-rational input')

def interval_div(numlo,numhi,denlo,denhi):
    if not 0<=numlo<=numhi or not 0<denlo<=denhi:raise Refusal('nonpositive denominator')
    return numlo/denhi,numhi/denlo

def interval_mul(a,b):
    if not(0<=a[0]<=a[1] and 0<=b[0]<=b[1]):raise Refusal('negative factor')
    return a[0]*b[0],a[1]*b[1]

def finite_subset_deviation(native,limits):
    """Exact sup over every subset, even when binary64 masses do not sum to 1.

    This is the finite-measure discrepancy, *not* half L1 without a mass check.
    """
    if len(native)!=len(limits) or len(native)>8:raise Refusal('unbounded finite support')
    z=F(0)
    for k in range(len(native)+1):
        for selected in combinations(range(len(native)),k):
            b=sum((f(native[i]) for i in selected),F(0))
            lo=sum((limits[i][0] for i in selected),F(0))
            hi=sum((limits[i][1] for i in selected),F(0))
            z=max(z,abs(b-lo),abs(b-hi))
    return z

def validate_root(root,case):
    root=Path(root)
    if case not in CASES:raise Refusal('not original frozen source case')
    model,pr,epochs=source_inputs(root,case)
    b=model.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count)!=(2,2,2,2):
        raise Refusal('original source cardinality/site cap changed')
    if len(epochs)!=2:raise Refusal('frozen physical epochs changed')
    if min(b.survival_by_site)<=0 or max(b.survival_by_site)>=1:raise Refusal('survival domain')
    if not 0<b.population_coupling<1:raise Refusal('unproved interaction parameter')
    if not all(x>0 for x in b.group_event_weights):raise Refusal('nonpositive source group events')
    owners={}
    for name in (BASE_OWNER,SOURCE_OWNER):
        p=root/name
        if not p.is_file() or p.is_symlink():raise Refusal('original source owner missing or symlink')
        owners[name]=sha256(p.read_bytes()).hexdigest()
    return b, owners

def old_world(field,site0,site1,together):
    return (field,2,((0,site0,0),(1,site1,0)),((0,1),) if together else ((0,),(1,)))

def expected_group(b,survivors,together):
    a,sp,mg=map(f,b.group_event_weights)
    full=a+sp+mg
    if survivors!= (0,1):return {('STAY',tuple((x,) for x in survivors)):full}
    if together:return {('STAY',((0,1),)):a+mg, ('SPLIT',((0,),(1,))):sp}
    return {('STAY',((0,),(1,))):a+sp, ('MERGE',((0,1),)):mg}

def produce(root:Path,case:str):
    b,pins=validate_root(root,case)
    gamma=f(b.population_coupling)
    exp_values={str(k):tuple(exp_bounds(gamma*k)) for k in (1,2)}
    # All k2 at epoch zero use the identical population cap; late births
    # are impossible once next_id=2 (max_ever_born=2).
    rows=[];max_native_population=F(0);max_native_joint=F(0)
    for site0,site1,together,field in product((0,1),(0,1),(False,True),(0,1)):
        old=old_world(field,site0,site1,together)
        native_pop=b.population_kernel(old)
        if len(native_pop)!=4 or any(k!=0 for _,k,_ in native_pop):
            raise Refusal('source cap permitted late births or wrong survival masks')
        nativemap={(tuple(s),k):p for s,k,p in native_pop}
        if set(nativemap)!={(s,0) for s in MASKS}:raise Refusal('source population support mutated')
        pa,pb=f(b.survival_by_site[site0]),f(b.survival_by_site[site1])
        num={(): (1-pa)*(1-pb), (0,):pa*(1-pb), (1,):(1-pa)*pb}
        el,eh=exp_values[str(1+int(together))]
        dlow=1-pa*pb+pa*pb*el;dhigh=1-pa*pb+pa*pb*eh
        if not 0<dlow<=dhigh:raise Refusal('source Gibbs normalization failed')
        nums={key:(v,v) for key,v in num.items()}
        nums[(0,1)]=(pa*pb*el,pa*pb*eh)
        intervals={k:interval_div(*nums[k],dlow,dhigh) for k in MASKS}
        if not sum(x[0] for x in intervals.values())<=1<=sum(x[1] for x in intervals.values()):
            raise Refusal('source finite mask normalization missing')
        native=[nativemap[(k,0)] for k in MASKS]
        pop_dev=finite_subset_deviation(native,[intervals[k] for k in MASKS])
        joint_labels=[];joint_ranges=[];joint_native=[]
        groups=[]
        for s in MASKS:
            reference=expected_group(b,s,together)
            actual=b.group_kernel(old,s)
            amap={(ev,part):weight for ev,part,weight in actual}
            if set(amap)!=set(reference):raise Refusal('source group STAY/SPLIT/MERGE support altered')
            for label,weight in reference.items():
                pair=interval_mul(intervals[s],(weight,weight))
                gn=amap[label]
                if not gn>0:raise Refusal('nonpositive native group weight')
                joint_labels.append({'mask':list(s),'event':label[0],'partition':[list(y) for y in label[1]],
                  'mathematical_group_weight':str(weight),'native_group_hex':gn.hex(),
                  'joint_exactreal_interval':[str(v) for v in pair],
                  'native_joint_hex':(nativemap[(s,0)]*gn).hex()})
                joint_ranges.append(pair);joint_native.append(nativemap[(s,0)]*gn)
            groups.append({'mask':list(s),'raw_group_row_sum_exact':str(sum(reference.values(),F(0))),
                'native_row_sum_exact':str(sum((f(x) for x in amap.values()),F(0))),
                'outcomes':len(reference)})
        exact_raw_group_sum=sum(map(f,b.group_event_weights),F(0))
        if any(F(x['raw_group_row_sum_exact'])!=exact_raw_group_sum for x in groups):
            raise Refusal('source unnormalized raw group row altered')
        if not (sum(z[0] for z in joint_ranges)<=exact_raw_group_sum<=sum(z[1] for z in joint_ranges)):
            raise Refusal('group weighted mass outside source full support')
        joint_dev=finite_subset_deviation(joint_native,joint_ranges)
        max_native_population=max(max_native_population,pop_dev)
        max_native_joint=max(max_native_joint,joint_dev)
        rows.append({'field':field,'site_pair':[site0,site1],'old_group_together':together,
            'normalizer_interval':[str(dlow),str(dhigh)],'physical_masks':[{
                'mask':list(k),'exactreal_interval':[str(x) for x in intervals[k]],
                'native_mask_hex':nativemap[(k,0)].hex(),
                'native_absolute_discrepancy_upper':str(max(abs(f(nativemap[(k,0)])-x) for x in intervals[k]))}
                for k in MASKS],
            'mask_probability_sum_interval':[str(sum(x[0] for x in intervals.values())),str(sum(x[1] for x in intervals.values()))],
            'group_rows':groups,'joint_outcomes':joint_labels,
            'native_mask_sup_subset_error_upper_exact':str(pop_dev),
            'native_mask_group_sup_subset_error_upper_exact':str(joint_dev),
            'original_native_group_row_not_falsely_normalized':True})
    if len(rows)!=16 or any(len(row['physical_masks'])!=4 or len(row['joint_outcomes'])!=5 for row in rows):
        raise Refusal('not exhaustive finite source support')
    return {'schema':SCHEMA,'claim':CLAIM,'classification':'PRIVATE','case':case,
       'frozen_source_owners_SHA256':pins,
       'complete_site_pair_group_field_contexts':16,
       'distinct_site_group_contexts':8,
       'physical_survival_masks_per_context':4,
       'native_joint_mask_group_outcomes_per_context':5,
       'gamma_exp_interval':[str(x) for x in exp_values['1']],
       'two_gamma_exp_interval':[str(x) for x in exp_values['2']],
       'max_native_mask_finite_subset_deviation_upper_exact':str(max_native_population),
       'max_native_joint_finite_subset_deviation_upper_exact':str(max_native_joint),
       'conditional_population_independent_of_all_continuous_W':True,
       'source_group_raw_row_not_normalized_by_assumption':True,
       'original_k2_two_survivor_group_and_mask_source_factor_partial_exact_real':True,
       'full_original_k2_history_with_Janossy_integrated':False,
       'uniform_original_native_libm_weight_cell_certified':False,
       'original_complete_history_native_rounding_proved':False,
       'source_conditional_Wfree_count_TV_bound_unchanged':TV[case],
       'original_B001_B068_new_full_acceptances':0,
       'no_real_source_actor_security_or_operational_authority':True,
       'rows':rows}
