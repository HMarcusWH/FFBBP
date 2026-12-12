#!/usr/bin/env python3
"""Independent source-to-B017 population/group math reviewer for Build3G.

Does not import the Build3G certificate generator or its exp helper. Generates
its own exact rational Taylor remainder brackets, its own finite case
enumerator and group event table, and reconstructs all source factors.
"""
from __future__ import annotations
import argparse
from fractions import Fraction as F
from itertools import product
from hashlib import sha256
from math import factorial
from pathlib import Path
import json

from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.common import Refusal

SCHEMA='FFBBP_B017_BUILD3G_POPULATION_GROUP_COMPLETE_PARENT_AUDIT_V1'
PARENT_SHA='2c73f3f29c4b08a0c2b07d24097943eef0033071b1ad1d7a0be6c32a32ec3bb0'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')


def qs(x):return F.from_float(float(x))


def identity(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()


def exp_bounds(t):
    """Different exact-real series method; tail after fixed N=90."""
    if t<0 or t>24:raise Refusal('reviewer exponent outside positive Gibbs budget')
    z=F(1);term=F(1)
    for n in range(1,91):
        term*=t/n
        z+=term
    first_excluded=term*t/91
    if t>=92:raise Refusal('uncontrolled reviewer Taylor remainder')
    return z,z+first_excluded/(1-t/92)


def original_state(world):
    if world is None:return 0,(),(),None
    field,nxt,entries,groups=world[0]
    return nxt,tuple((i,s) for i,s,_ in entries),groups,field


def independent_probabilities(base,world):
    nxt,entities,groups,field=original_state(world)
    items={}
    for flags in product((0,1),repeat=len(entities)):
        ids=tuple(i for (i,_),v in zip(entities,flags) if v==1)
        r=F(1)
        for (_,site),v in zip(entities,flags):
            p=qs(base.survival_by_site[site]);r*=p if v else 1-p
        upper=min(base.max_births_per_epoch,base.max_live-len(ids),base.max_ever_born-nxt)
        for k in range(upper+1):
            group_pairs=0
            for grp in groups:
                n=sum(i in ids for i in grp)
                group_pairs+=n*(n-1)//2
            size=len(ids)+k
            potential=qs(base.population_coupling)*(size*(size-1)//2+group_pairs)
            slo,shi=exp_bounds(potential)
            b=r*qs(base.birth_rate)**k/factorial(k)
            items[(ids,k)]=(slo*b,shi*b)
    low=sum((v[0] for v in items.values()),F());high=sum((v[1] for v in items.values()),F())
    if not 0<low<=high:raise Refusal('reference population total invalid')
    return {k:(v[0]/high,v[1]/low) for k,v in items.items()}


def groups_reference(base,world,surv,k):
    nxt,ent,old_groups,field=original_state(world)
    ids=tuple(sorted((*surv,*range(nxt,nxt+k))))
    old=[tuple(i for i in block if i in ids) for block in old_groups]
    old=[v for v in old if v]
    included={i for v in old for i in v}
    old.extend((i,) for i in ids if i not in included)
    part=tuple(sorted(old))
    a,b,c=(qs(x) for x in base.group_event_weights)
    total=a+b+c
    if len(ids)<2:return ids,{('STAY',part):F(1)}
    grouped=((ids[0],ids[1]),)
    ungrouped=((ids[0],),(ids[1],))
    if part==grouped:return ids,{('STAY',grouped):(a+c)/total,('SPLIT',ungrouped):b/total}
    if part==ungrouped:return ids,{('STAY',ungrouped):(a+b)/total,('MERGE',grouped):c/total}
    raise Refusal('not an admitted group event')


def to_18_up(v):
    if v<0:raise Refusal('negative derived bound')
    s=10**18;n=(v.numerator*s+v.denominator-1)//v.denominator
    return f'{n//s}.{n%s:018d}'


def audit(protocol,record):
    if not isinstance(record,dict) or record.get('schema')!=SCHEMA or record.get('claim')!='SOFT_ONLY' or record.get('classification')!='PRIVATE':
        raise Refusal('unexpected mathematical evidence type')
    for flag in ('hybrid_intermediate_is_actual_source_K_p0','source_transition_assembly_rounding_certified',
                 'spatial_softmax_numeric_error_certified','source_gaussian_poisson_numeric_error_certified',
                 'full_source_binary64_accuracy_established','continuous_beta_quadrature_accuracy_established',
                 'github_or_lean_used','operational_authorization'):
        if record.get(flag) is not False:raise Refusal('forged mathematical or release claim')
    if record.get('frozen_dev46_archive_sha256')!=PARENT_SHA:raise Refusal('parent mismatch')
    c0,m,p,e=admitted_case(protocol,CASES[0]);admitted_case(protocol,CASES[1])
    if record.get('model_sha256')!=m.model_digest or record.get('source_protocol_sha256')!='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0':
        raise Refusal('frozen source identity changed')
    expected_cases={
        'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
        'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161',
    }
    if record.get('profile_sha256')!='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32' or record.get('case_observation_sha256')!=expected_cases:
        raise Refusal('wrong C06/C08 observation or shared nuisance provenance')
    parent_prior=transition_row(m,None,2)
    if len(parent_prior)!=1058:raise Refusal('support changed')
    rows=pop=gr=outcomes=0;sig=set();p_lo=F(1);p_hi=F(1);g_lo=F(1);g_hi=F(1)
    poperr=F();gerr=F();hp=sha256();hg=sha256()
    base=m.group.base
    for world in (None,*(w for w,p0 in parent_prior)):
        nxt,entities,groups,field=original_state(world)
        signature=None if world is None else (nxt,entities,groups)
        sig.add(signature)
        proxy=None if world is None else (field,nxt,tuple((i,site,0) for i,site in entities),groups)
        raw=base.population_kernel(proxy)
        exp=independent_probabilities(base,world)
        got={(tuple(ids),int(k)):qs(v) for ids,k,v in raw}
        if len(got)!=len(raw) or set(got)!=set(exp):raise Refusal('source population terms differ')
        hp.update(identity([signature,[[list(ids),int(k),float(v).hex()] for ids,k,v in raw]]))
        rows+=1;pop+=len(raw)
        for key,f in got.items():
            lo,hi=exp[key]
            if f<=0 or lo<=0 or hi<lo:raise Refusal('population invalid')
            p_lo=min(p_lo,lo/f);p_hi=max(p_hi,hi/f)
            poperr=max(poperr,abs(lo-f),abs(hi-f))
            ids,g_ref=groups_reference(base,world,*key)
            rawgrp=base.group_kernel(proxy,ids)
            g_obs={(ev,tuple(tuple(i for i in group) for group in groups)):qs(v) for ev,groups,v in rawgrp}
            if len(g_obs)!=len(rawgrp) or set(g_obs)!=set(g_ref):raise Refusal('source group terms differ')
            hg.update(identity([signature,[list(ids),[[ev,[list(g) for g in grp],float(v).hex()] for ev,grp,v in rawgrp]]]))
            gr+=1;outcomes+=len(rawgrp)
            for k,z in g_obs.items():
                ideal=g_ref[k]
                if z<=0 or ideal<=0:raise Refusal('group stage probability not positive')
                g_lo=min(g_lo,ideal/z);g_hi=max(g_hi,ideal/z)
                gerr=max(gerr,abs(ideal-z))
    expected_ints={'first_epoch_states':1058,'reviewed_population_parent_rows':1059,'reviewed_population_events':pop,
                   'reviewed_group_event_rows':gr,'reviewed_group_event_outcomes':outcomes,'distinct_parent_structures':len(sig)}
    if rows!=1059 or len(sig)!=12:raise Refusal('incomplete structural coverage')
    for k,val in expected_ints.items():
        if record.get(k)!=val:raise Refusal('wrong complete-support count: '+k)
    if record.get('population_source_issued_row_digest')!=hp.hexdigest() or record.get('group_source_issued_row_digest')!=hg.hexdigest():
        raise Refusal('source-issued upstream kernel rows changed')
    # Deliberately stronger independent Taylor enclosures must fall INSIDE the
    # recorded conservative rational intervals, not necessarily share their
    # numerators, endpoints or construction method.
    for low,high,lo_key,hi_key in ((p_lo,p_hi,'population_exact_real_to_issued_min_ratio','population_exact_real_to_issued_max_ratio'),
                                   (g_lo,g_hi,'group_exact_real_to_issued_min_ratio','group_exact_real_to_issued_max_ratio')):
        if not 0<F(record[lo_key])<=low<=high<=F(record[hi_key]):
            raise Refusal('reported ratio bounds understate source error')
    if to_18_up(poperr)!=record.get('population_abs_error_upper_18dp') or to_18_up(gerr)!=record.get('group_abs_error_upper_18dp'):
        raise Refusal('incorrect outward absolute error display')
    hybrid=max(abs(1-(p_lo*g_lo)**2),abs((p_hi*g_hi)**2-1))
    if hybrid>F(record['two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp']):
        raise Refusal('understated conditional termwise hybrid bound')
    # Check no material overclaim: at most one 18-decimal rounding tick above
    # independent enclosure. A source change must not be disguised as a new
    # overly conservative bound.
    if F(record['two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp'])-hybrid>=F(1,10**18):
        raise Refusal('noncanonical inflated displayed bound')
    return {'schema':'FFBBP_BUILD3G_INDEPENDENT_REVIEW_V1','accepted':True,'source':'FROZEN_D24R',
            'independent_parent_rows':rows,'independent_population_terms':pop,
            'independent_group_event_outcomes':outcomes,
            'checked_source_sha256_rows':True,'checked_positive_real_probability_intervals':True,
            'source_transition_row_assembly_certified':False,'complete_source_binary64_accuracy_established':False,
            'claim':'SOFT_ONLY'}


def verify(protocol,filename,index):
    path=Path(filename);a=path.read_bytes();i=json.loads(Path(index).read_bytes())
    if i.get('schema')!='FFBBP_B017_BUILD3G_EVIDENCE_INDEX_V1' or i.get('sha256')!=sha256(a).hexdigest() or i.get('frozen_parent_sha256')!=PARENT_SHA or i.get('claim')!='SOFT_ONLY':
        raise Refusal('rehashed or altered evidence index')
    for k in ('full_source_binary64_accuracy_established','continuous_beta_quadrature_accuracy_established'):
        if i.get(k) is not False:raise Refusal('false science promotion')
    return audit(protocol,json.loads(a))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('protocol');ap.add_argument('evidence');ap.add_argument('index')
    args=ap.parse_args()
    print(json.dumps(verify(args.protocol,args.evidence,args.index),sort_keys=True))
