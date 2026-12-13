"""Build 3G-1: exhaustive categorical population/group primitive audit.

The frozen 1,058 B017 q2 parents exercise 11 structural parent types. For
*every* parent, reconstruct source-issued population and group-event factors
against a rational, normalized exact-real Gibbs reference. The reference uses
Bernoulli products, truncated Poisson powers (the common exponential cancels),
and a certified rational Taylor envelope of the coupling potential.

Any optional two-epoch perturbation bound refers ONLY to a hypothetical path
law made from exact multiplication of source-issued primitive factors with all
other primitives fixed. The actual transition_row assembly is rounded and is
NOT bridged by this audit. Not C06/C08 source likelihood, spatial, continuous
Beta, operational, or Lean verification. PRIVATE / SOFT_ONLY.
"""
from __future__ import annotations

from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from math import factorial, isfinite
from pathlib import Path
import json

from .b017_build3_source_bounds import admitted_case, MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS
from .b017_build3d_binary64_witness import exp_interval  # established exact rational envelope
from .e7_e3g_population_quadrature import transition_row
from .common import Refusal

SCHEMA = 'FFBBP_B017_BUILD3G_POPULATION_GROUP_COMPLETE_PARENT_AUDIT_V1'
PARENT_SHA = '2c73f3f29c4b08a0c2b07d24097943eef0033071b1ad1d7a0be6c32a32ec3bb0'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
N_PARENTS=1058
N_ARCS=1153156
DISPLAY=18


def q(x):
    if type(x) not in (float,int) or not isfinite(x):
        raise Refusal('nonfinite/fake source scalar')
    return Q.from_float(float(x))


def canon(x):
    return (json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def up(x, digits=DISPLAY):
    if x<0:raise Refusal('negative bound')
    k=(x.numerator*10**digits+x.denominator-1)//x.denominator
    return f'{k//10**digits}.{k%10**digits:0{digits}d}'


def structural(world):
    if world is None:return None
    core=world[0]
    return (int(core[1]),tuple((int(i),int(site)) for i,site,_ in core[2]),
            tuple(tuple(int(i) for i in grp) for grp in core[3]))


def stub(world):
    if world is None:return None
    field,next_id,entities,groups=world[0]
    return (field,next_id,tuple((i,site,0) for i,site,_ in entities),groups)


def event_specs(base,st):
    """Independent finite support and unnormalized mathematical weights."""
    nxt,entities,groups=(0,(),()) if st is None else st
    rate=q(base.birth_rate);coup=q(base.population_coupling)
    weights={}
    for mask in product((False,True),repeat=len(entities)):
        survivors=tuple(i for (i,_),alive in zip(entities,mask) if alive)
        survival=Q(1)
        for (_,site),alive in zip(entities,mask):
            p=q(base.survival_by_site[site]);survival*=p if alive else 1-p
        cap=min(base.max_births_per_epoch,base.max_live-len(survivors),base.max_ever_born-nxt)
        if cap<0:continue
        old_pairs=sum((sum(i in survivors for i in group)*(sum(i in survivors for i in group)-1))//2 for group in groups)
        for k in range(cap+1):
            if survival==0 or (rate==0 and k>0):continue
            n=len(survivors)+k
            pairs=n*(n-1)//2+old_pairs
            lo,hi=exp_interval(coup*pairs)
            rational_part=survival*rate**k/factorial(k)
            weights[(survivors,k)]=(rational_part*lo,rational_part*hi)
    if not weights:raise Refusal('empty population reference')
    lo_sum=sum((x[0] for x in weights.values()),Q());hi_sum=sum((x[1] for x in weights.values()),Q())
    if lo_sum<=0:raise Refusal('nonpositive population support')
    return {k:(lo/hi_sum,hi/lo_sum) for k,(lo,hi) in weights.items()}


def effective_part(st,ids):
    prior=() if st is None else st[2]
    kept=[tuple(i for i in grp if i in ids) for grp in prior]
    kept=[x for x in kept if x]
    present=set(i for grp in kept for i in grp)
    kept.extend((i,) for i in ids if i not in present)
    return tuple(sorted(kept))


def group_specs(base,part,ids):
    """Full original capped two-entity STAY/SPLIT/MERGE law."""
    a,b,c=map(q,base.group_event_weights)
    normalizer=a+b+c
    if normalizer<=0:raise Refusal('nonpositive group event probability')
    if len(ids)>2:raise Refusal('outside two-entity group regime')
    if len(ids)<2:
        raw={('STAY',part):a+b+c}
    else:
        separate=((ids[0],),(ids[1],));merged=((ids[0],ids[1]),)
        if part==separate:
            raw={('STAY',part):a+b,('MERGE',merged):c}
        elif part==merged:
            raw={('STAY',part):a+c,('SPLIT',separate):b}
        else:raise Refusal('unexpected group partition')
    return {k:v/normalizer for k,v in raw.items() if v>0}


def _source_row_digest(p_row):
    return [[list(surv),int(k),float(value).hex()] for surv,k,value in p_row]


def _group_row_digest(g_row,ids):
    return [list(ids), [[event,[list(v) for v in part],float(p).hex()] for event,part,p in g_row]]


def run(protocol):
    cases={c:admitted_case(protocol,c) for c in CASES}
    m=cases[CASES[0]][1]
    if cases[CASES[1]][1].model_digest!=m.model_digest or cases[CASES[1]][2].to_dict()!=cases[CASES[0]][2].to_dict():
        raise Refusal('frozen C06/C08 prior drift')
    base=m.group.base
    first=transition_row(m,None,2)
    if len(first)!=N_PARENTS:raise Refusal('source first-epoch support changed')
    source_digest=sha256();group_digest=sha256()
    keys_seen=set();parent_rows=0;pop_entries=0;group_rows=0;group_entries=0
    pop_lo=Q(1);pop_hi=Q(1);group_lo=Q(1);group_hi=Q(1)
    worst_pop=Q();worst_group=Q()
    for world in (None,*(w for w,p in first)):
        st=structural(world);t=stub(world)
        keys_seen.add(st)
        independent=event_specs(base,st)
        issued=base.population_kernel(t)
        actual={(tuple(surv),int(k)):q(p) for surv,k,p in issued}
        if len(issued)!=len(actual) or set(actual)!=set(independent):
            raise Refusal('population support mismatch')
        parent_rows+=1;pop_entries+=len(actual)
        source_digest.update(canon([st,_source_row_digest(issued)]))
        for event, issued_mass in actual.items():
            if issued_mass<=0:raise Refusal('nonpositive source probability')
            low,high=independent[event]
            if not 0<low<=high:raise Refusal('invalid mathematical population envelope')
            pop_lo=min(pop_lo,low/issued_mass);pop_hi=max(pop_hi,high/issued_mass)
            worst_pop=max(worst_pop,abs(low-issued_mass),abs(high-issued_mass))
            survivors,births=event
            nxt=0 if st is None else st[0]
            ids=tuple(sorted((*survivors,*range(nxt,nxt+births))))
            part=effective_part(st,ids)
            expected_groups=group_specs(base,part,ids)
            observed=base.group_kernel(t,ids)
            observed_groups={(name,tuple(tuple(i for i in grp) for grp in groups)):q(p) for name,groups,p in observed}
            if len(observed_groups)!=len(observed) or set(expected_groups)!=set(observed_groups):
                raise Refusal('group STAY/SPLIT/MERGE support mismatch')
            group_rows+=1;group_entries+=len(observed_groups)
            group_digest.update(canon([st, _group_row_digest(observed,ids)]))
            for grp_key,fp in observed_groups.items():
                ideal=expected_groups[grp_key]
                if fp<=0 or ideal<=0:raise Refusal('nonpositive group probability')
                group_lo=min(group_lo,ideal/fp);group_hi=max(group_hi,ideal/fp)
                worst_group=max(worst_group,abs(ideal-fp))
    if parent_rows!=N_PARENTS+1 or len(keys_seen)!=12:
        raise Refusal('incomplete structural source coverage')
    if pop_lo<=0 or group_lo<=0:raise Refusal('missing common positive support')
    # Analytic TWO-EPOCH TERM comparison for an explicitly DEFINED hybrid law:
    # same exact products of other *source-issued* nonnegative primitives, but
    # normalized exact-real population and group weights instead of issued ones.
    # NOT a source K/p0 comparison, since transition_row internally rounds.
    hybrid_lo=(pop_lo*group_lo)**2
    hybrid_hi=(pop_hi*group_hi)**2
    hybrid_tv=max(abs(Q(1)-hybrid_lo),abs(hybrid_hi-Q(1)))
    if hybrid_tv>=Q(1,10**6):raise Refusal('population/group source discrepancy too large for admitted scope')
    return {'schema':SCHEMA,'date':'2026-10-24','classification':'PRIVATE','claim':'SOFT_ONLY',
        'frozen_dev46_archive_sha256':PARENT_SHA,
        'source_protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
        'case_observation_sha256':{c:CASE_SHAS[c] for c in CASES},
        'first_epoch_states':len(first),'reviewed_population_parent_rows':parent_rows,
        'reviewed_population_events':pop_entries,'reviewed_group_event_rows':group_rows,
        'reviewed_group_event_outcomes':group_entries,
        'distinct_parent_structures':len(keys_seen),
        'population_source_issued_row_digest':source_digest.hexdigest(),
        'group_source_issued_row_digest':group_digest.hexdigest(),
        'population_exact_real_to_issued_min_ratio':str(pop_lo),
        'population_exact_real_to_issued_max_ratio':str(pop_hi),
        'group_exact_real_to_issued_min_ratio':str(group_lo),
        'group_exact_real_to_issued_max_ratio':str(group_hi),
        'population_abs_error_upper_18dp':up(worst_pop),
        'group_abs_error_upper_18dp':up(worst_group),
        'two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp':up(hybrid_tv),
        'hybrid_intermediate_is_actual_source_K_p0':False,
        'source_transition_assembly_rounding_certified':False,
        'spatial_softmax_numeric_error_certified':False,
        'source_gaussian_poisson_numeric_error_certified':False,
        'full_source_binary64_accuracy_established':False,
        'continuous_beta_quadrature_accuracy_established':False,
        'github_or_lean_used':False,'operational_authorization':False}


def generate(protocol, outdir):
    directory=Path(outdir);directory.mkdir(parents=True,exist_ok=True)
    obj=run(protocol)
    blob=canon(obj)
    (directory/'BUILD3G_POP_GROUP_PRIMITIVES.json').write_bytes(blob)
    (directory/'BUILD3G_EVIDENCE_INDEX.json').write_bytes(canon({
        'schema':'FFBBP_B017_BUILD3G_EVIDENCE_INDEX_V1','sha256':sha256(blob).hexdigest(),
        'claim':'SOFT_ONLY','frozen_parent_sha256':PARENT_SHA,
        'full_source_binary64_accuracy_established':False,
        'continuous_beta_quadrature_accuracy_established':False}))
    return obj
