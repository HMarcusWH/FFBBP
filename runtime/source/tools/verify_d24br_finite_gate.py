"""Independent D24BR finite two-survivor masks and group reviewer.

Uses a distinct 192-bit positive-series exponential enclosure, a different
normalization factorization and direct signed-subset sums. Does not import
D24BR producer or its arithmetic functions.  Original source call outputs
are compared bitwise, but no global libm claim is inferred.
"""
from __future__ import annotations
from fractions import Fraction as R
from pathlib import Path
from itertools import product
from hashlib import sha256
import json,math
from ffbbp.d24bj_survivor_origin_audit import source_inputs,CASES
from ffbbp.d24bh_zero_birth_factor_audit import exp_positive

class Rejected(ValueError):pass
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804',
    'C08_B1_shift_minus025':'0.2997277341396577'}
MASKS=((),(0,),(1,),(0,1))

def f(x):
    if type(x) is float and math.isfinite(x):return R.from_float(x)
    if type(x) is int:return R(x)
    raise Rejected('not a source binary64 input')

def expected_groups(base,which,connected):
    weights=list(map(f,base.group_event_weights));full=sum(weights,R(0))
    if which!=(0,1):return {('STAY',tuple((j,) for j in which)):full}
    if connected:return {('SPLIT',((0,),(1,))):weights[1],('STAY',((0,1),)):weights[0]+weights[2]}
    return {('MERGE',((0,1),)):weights[2],('STAY',((0,),(1,))):weights[0]+weights[1]}

def submax(native,intervals):
    """No half-L1 approximation or implicit unit-mass normalization."""
    m=len(native)
    if not m or m>8:raise Rejected('finite support changed')
    maximum=R(0)
    for bits in product((False,True),repeat=m):
        b=sum((R.from_float(v) for v,k in zip(native,bits) if k),R(0))
        lo=sum((r[0] for r,k in zip(intervals,bits) if k),R(0))
        hi=sum((r[1] for r,k in zip(intervals,bits) if k),R(0))
        maximum=max(maximum,abs(b-lo),abs(b-hi))
    return maximum

def check(root,case,certificate):
    root=Path(root)
    if case not in CASES or case not in TV:raise Rejected('unsupported case')
    doc=json.loads(Path(certificate).read_bytes())
    if doc.get('schema')!='FFBBP_D24BR_K2_ALL_DISCRETE_SURVIVAL_MASKS_AND_GROUP_ROWS_V1' or doc.get('claim')!='PRIVATE_SOFT_ONLY_SOURCE_EXACT_REAL_FINITE_K2_GATE_AND_LOCAL_NATIVE_ERROR' or doc.get('classification')!='PRIVATE' or doc.get('case')!=case:
        raise Rejected('claim/source mismatch')
    flags={'conditional_population_independent_of_all_continuous_W':True,
        'source_group_raw_row_not_normalized_by_assumption':True,
        'original_k2_two_survivor_group_and_mask_source_factor_partial_exact_real':True,
        'full_original_k2_history_with_Janossy_integrated':False,
        'uniform_original_native_libm_weight_cell_certified':False,
        'original_complete_history_native_rounding_proved':False,
        'no_real_source_actor_security_or_operational_authority':True}
    if any(doc.get(k) is not v for k,v in flags.items()) or doc.get('original_B001_B068_new_full_acceptances')!=0 or doc.get('source_conditional_Wfree_count_TV_bound_unchanged')!=TV[case]:
        raise Rejected('scope upgrade refused')
    m,pr,eps=source_inputs(root,case);b=m.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count)!=(2,2,2,2):raise Rejected('source cap')
    for name in ('ffbbp/variable_group.py','ffbbp/continuous_influence.py'):
        pp=root/name
        if pp.is_symlink() or not pp.is_file() or doc['frozen_source_owners_SHA256'].get(name)!=sha256(pp.read_bytes()).hexdigest():raise Rejected('source owner')
    E={k:exp_positive(f(b.population_coupling)*k,192).rational() for k in (1,2)}
    for k in E:
        a,d=map(R,doc['gamma_exp_interval'] if k==1 else doc['two_gamma_exp_interval'])
        if not 0<a<=E[k][0]<=E[k][1]<=d:raise Rejected('producer exponent excluded independent reference')
    if len(doc.get('rows',[]))!=16 or doc.get('complete_site_pair_group_field_contexts')!=16 or doc.get('distinct_site_group_contexts')!=8:raise Rejected('coverage incomplete')
    population_max=joint_max=R(0);contexts=set()
    for row in doc['rows']:
        field=int(row['field']);s0,s1=row['site_pair'];together=row['old_group_together']
        if type(together) is not bool or any(type(z) is not int or z not in (0,1) for z in (field,s0,s1)) or (field,s0,s1,together) in contexts:raise Rejected('repeated/fake context')
        contexts.add((field,s0,s1,together))
        old=(field,2,((0,s0,0),(1,s1,0)),((0,1),) if together else ((0,),(1,)))
        natives={(tuple(s),k):p for s,k,p in b.population_kernel(old)}
        if set(natives)!={(mask,0) for mask in MASKS}:raise Rejected('missing original survival mask or unexpected late birth')
        pa,pb=f(b.survival_by_site[s0]),f(b.survival_by_site[s1]);e=E[1+int(together)]
        # Different exact-real normalization expression from producer.
        zlo=(1-pa)*(1-pb)+pa*(1-pb)+(1-pa)*pb+pa*pb*e[0]
        zhi=(1-pa)*(1-pb)+pa*(1-pb)+(1-pa)*pb+pa*pb*e[1]
        d0,d1=map(R,row['normalizer_interval'])
        if not 0<d0<=zlo<=zhi<=d1:raise Rejected('normalizer enclosure')
        weights={(): (1-pa)*(1-pb), (0,):pa*(1-pb), (1,):(1-pa)*pb}
        out=[];nv=[]
        mask_entries=row.get('physical_masks')
        if len(mask_entries)!=4:raise Rejected('missing physical event')
        for ix,mask in enumerate(MASKS):
            item=mask_entries[ix]
            if item['mask']!=list(mask) or item['native_mask_hex']!=natives[(mask,0)].hex():raise Rejected('source mask native bits altered')
            nlo,nhi=((pa*pb*e[0],pa*pb*e[1]) if mask==(0,1) else (weights[mask],weights[mask]))
            l,h=nlo/zhi,nhi/zlo
            a,bound=map(R,item['exactreal_interval'])
            if not 0<=a<=l<=h<=bound or bound-a>R(1,10**20):raise Rejected('producer failed tight finite mask enclosure')
            abs_err=max(abs(R.from_float(natives[(mask,0)])-z) for z in (a,bound))
            if item['native_absolute_discrepancy_upper']!=str(abs_err):raise Rejected('native exact error modified')
            out.append((l,h));nv.append(natives[(mask,0)])
        total=sum(z[0] for z in out);top=sum(z[1] for z in out)
        if not 0<total<=1<=top:raise Rejected('finite mask normalization')
        ss=list(map(R,row['mask_probability_sum_interval']))
        if not ss[0]<=total<=top<=ss[1]:raise Rejected('finite group mass enclosure')
        poperr=submax(nv,out)
        if poperr>R(row['native_mask_sup_subset_error_upper_exact']):raise Rejected('native pop uniform finite discrepancy exceeds producer')
        population_max=max(population_max,poperr)
        group_entries=row.get('group_rows');native_events=row.get('joint_outcomes')
        if len(group_entries)!=4 or len(native_events)!=5:raise Rejected('group/mark support incomplete')
        y=[];ny=[];event_pos=0;g=sum(map(f,b.group_event_weights),R(0))
        by_source_key={}
        for entry in native_events:
            key=(tuple(entry['mask']),entry['event'],tuple(tuple(a) for a in entry['partition']))
            if key in by_source_key:raise Rejected('duplicated group event in cert')
            by_source_key[key]=entry
        if len(by_source_key)!=5:raise Rejected('joint source event labels not exhaustive')
        for j,mask in enumerate(MASKS):
            expected=expected_groups(b,mask,together)
            old_group=b.group_kernel(old,mask);nmap={(evt,part):pr for evt,part,pr in old_group}
            if set(expected)!=set(nmap):raise Rejected('source group alternatives changed')
            item=group_entries[j]
            if item['mask']!=list(mask) or R(item['raw_group_row_sum_exact'])!=g or item['outcomes']!=len(expected):raise Rejected('raw group row defect erased')
            if R(item['native_row_sum_exact'])!=sum((R.from_float(v) for v in nmap.values()),R(0)):raise Rejected('source group native row fabricated')
            for key,weight in expected.items():
                one=by_source_key.get((mask,key[0],key[1]));event_pos+=1
                if one is None:raise Rejected('missing source group event')
                if R(one['mathematical_group_weight'])!=weight or one['native_group_hex']!=nmap[key].hex():raise Rejected('source group coefficient changed')
                if one['native_joint_hex']!=(natives[(mask,0)]*nmap[key]).hex():raise Rejected('source joint floating result edited')
                a,bnd=map(R,one['joint_exactreal_interval']);l,h=out[j][0]*weight,out[j][1]*weight
                if not 0<=a<=l<=h<=bnd or bnd-a>R(1,10**20):raise Rejected('joint kernel interval missing or unbounded')
                y.append((l,h));ny.append(natives[(mask,0)]*nmap[key])
        if event_pos!=5:raise Rejected('joint event coverage mismatch')
        if not sum(z[0] for z in y)<=g<=sum(z[1] for z in y):raise Rejected('full combined group row source mass missing')
        er=submax(ny,y)
        if er>R(row['native_mask_group_sup_subset_error_upper_exact']):raise Rejected('combined finite kernel native discrepancy')
        joint_max=max(joint_max,er)
    if contexts!=set(product((0,1),(0,1),(0,1),(False,True))):raise Rejected('not all source site-group-field configurations')
    if population_max>R(doc['max_native_mask_finite_subset_deviation_upper_exact']) or joint_max>R(doc['max_native_joint_finite_subset_deviation_upper_exact']):raise Rejected('source maximum insufficient')
    return {'schema':'FFBBP_D24BR_INDEPENDENT_FINITE_MASK_GROUP_REVIEW_V1','case':case,
      'claim':'SOFT_ONLY','classification':'PRIVATE','contexts':16,'masked_cases':64,'joint_mask_group_cases':80,
      'review_method':'192_BIT_ALTERNATE_POSITIVE_SERIES_AND_EXACT_ALL_SUBSETS_REVERSE_SOURCE_GROUP_ENUMERATION',
      'independent_intervals_within_producer':True,
      'max_independent_native_mask_subset_discrepancy_upper_exact':str(population_max),
      'max_independent_native_joint_subset_discrepancy_upper_exact':str(joint_max),
      'source_exact_real_discrete_population_independent_of_continuous_weight':True,
      'all_remaining_spatial_beta_janossy_native_arithmetic_certified':False,
      'new_count_TV_bound':False,'original_B001_B068_new_full_acceptances':0}

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--certificates',required=True);p.add_argument('--output',required=True)
 a=p.parse_args();dest=Path(a.output);dest.mkdir(parents=True,exist_ok=True)
 for case in TV:
  z=check(Path(a.source),case,Path(a.certificates)/(case+'.D24BR_CERT.json'))
  (dest/(case+'.D24BR_INDEPENDENT_REVIEW.json')).write_text(json.dumps(z,sort_keys=True,indent=2)+'\n')
  print('INDEPENDENT_PASS',case,flush=True)
