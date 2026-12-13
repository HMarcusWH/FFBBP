#!/usr/bin/env python3
"""Independent source-row and shared-nuisance final-mix reviewer for Build3F.

Re-enumerates original frozen source and reconstructs dyadic fractions by parsing
IEEE-754 bit fields. Does not import Build3F certificate-building functions.
No full exp/Gaussian/Poisson/inverse-Beta proof or real-world claim is implied.
"""
from __future__ import annotations
import argparse
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json
import math
import struct
import sys

from ffbbp.b017_build3_source_bounds import admitted_case, MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood, _sensor_density
from ffbbp.common import Refusal

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
SCHEMA='FFBBP_BUILD3F_EXHAUSTIVE_ROW_AND_NUISANCE_MIXTURE_V1'
PARENT='3298b034ea545c677f0cfec27f8d2166d5682a5e209b9e6fdeb8f473c60a33a6'
E_SHA='9a47dca503c37cb1468caeb02f48d5830f7e0269b72ab63be531edb4d8ca1caa'


def fail(msg):raise Refusal('independent Build3F: '+msg)


def float_rational(value):
    """Return exact dyadic using IEEE-754 bit layout, not float.as_integer_ratio."""
    if type(value) is not float or not math.isfinite(value):fail('nonfinite binary64 datum')
    bits=struct.unpack('>Q',struct.pack('>d',value))[0]
    negative=bool(bits>>63); power=(bits>>52)&0x7ff; suffix=bits&((1<<52)-1)
    if power==0x7ff:fail('infinite or nan binary64')
    if power==0:significand=suffix; shift=-1074
    else:significand=(1<<52)|suffix;shift=power-1075
    if negative:significand=-significand
    return Q(significand<<shift) if shift>=0 else Q(significand,1<<(-shift))


def row_mass(source):
    acc=0
    for _,val in source:
        if not isinstance(val,float) or val<=0:fail('source row factor not strictly positive')
        frac=float_rational(val)
        if frac.denominator>(1<<300):fail('source row exponent beyond fixed cap')
        acc+=frac.numerator*((1<<300)//frac.denominator)
    if acc<=0:fail('empty source row')
    return Q(acc,1<<300)


def indexed_key(state):
    """Independent ordered emission-signature decomposition."""
    core,extent=state
    ex=dict(extent)
    return (int(core[0]),tuple((int(site),tuple(float(x) for x in w),int(ex[i])) for i,site,w in core[2]))


def fresh_mixture(model,profile,epoch,state):
    rho=float_rational(float(profile.shared_state_probability))
    states=((0,1-rho),(-1,rho/2),(1,rho/2))
    ideals=[];rounded=[]
    r=float(profile.shared_state_probability)
    for sign,weight in states:
        if weight<=0:continue
        source_weight=float((1-r) if sign==0 else (r/2))
        partial=source_weight
        values=[]
        for opportunity in epoch.epoch.opportunities:
            issued=_sensor_density(model,state,opportunity,epoch.status(opportunity.sensor_id),
                                    profile.sensors[opportunity.sensor_id],sign,'A')
            issued=float(issued)
            if not math.isfinite(issued) or issued<=0:fail('nonpositive conditional source density')
            values.append(float_rational(issued))
            partial*=issued  # reproduce source's left-associative binary64 operations
        if len(values)!=2:fail('sensor count drift')
        rounded.append(partial)
        ideals.append(weight*values[0]*values[1])
    exact=sum(ideals,Q(0))
    emitted=math.fsum(rounded)
    if emitted<=0:fail('nonpositive source final emission')
    return exact/float_rational(emitted)


def ceil_dp(val,places=18):
    if val<0:fail('negative error')
    scale=10**places
    v=(val.numerator*scale+val.denominator-1)//val.denominator
    return f'{v//scale}.{v%scale:0{places}d}'


def _enforce(data,ix):
    if type(data) is not dict or data.get('schema')!=SCHEMA or data.get('classification')!='PRIVATE' or data.get('claim')!='SOFT_ONLY':fail('missing source claim contract')
    if data.get('protocol_sha256')!=PROTOCOL_SHA or data.get('model_sha256')!=MODEL or data.get('profile_sha256')!=PROFILE or data.get('immutable_parent_dev45_sha256')!=PARENT or data.get('source_dev45_full_path_certificate_sha256')!=E_SHA:fail('changed source identity')
    if (data.get('initial_source_worlds'),data.get('conditional_transition_rows'),data.get('indexed_path_arcs'))!=(1058,1058,1153156):fail('incomplete physical support')
    if data.get('audited_operation_scope')!='ALL_SOURCE_EMITTED_ROW_NORMALIZERS_AND_SHARED_NUISANCE_FINAL_MIXTURE_STAGES':fail('wrong numeric statement')
    flags=('per_sensor_poisson_gaussian_and_target_rate_internal_arithmetic_certified','population_group_spatial_internal_softmax_libm_error_certified','quantile_error_combined_with_this_numeric_bound','complete_source_binary64_error_certified','continuous_beta_quadrature_error_certified','operational_or_person_identification_authorized','github_or_lean_used')
    if any(data.get(x) is not False for x in flags):fail('forbidden scientific/operational/formal promotion')
    if len(data.get('cases',[]))!=2 or [x.get('case_id') for x in data['cases']]!=list(CASES):fail('wrong frozen case set')
    prior=Q(data['emitted_initial_row_mass_as_exact_dyadic'])
    lo=Q(data['emitted_conditional_row_mass_min_exact']);hi=Q(data['emitted_conditional_row_mass_max_exact'])
    if not Q(0)<lo<=hi or not Q(0)<prior:fail('bad parent/transition row masses')
    for rec in data['cases']:
        case=rec['case_id']
        if rec.get('observation_sha256')!=CASE_SHAS[case] or rec.get('distinct_epoch0_emission_signatures')!=546 or rec.get('distinct_epoch1_emission_signatures')!=10914:fail('changed emission support')
        if any(rec.get(x) is not False for x in ('upstream_internal_spatial_population_gaussian_poisson_libm_error_certified','beta_inverse_and_continuous_quadrature_error_certified','real_world_field_identification_authorized')):fail('forbidden per-case promotion')
        l0=Q(rec['source_to_exact_mixture_ratio_min_epoch0']);u0=Q(rec['source_to_exact_mixture_ratio_max_epoch0']);l1=Q(rec['source_to_exact_mixture_ratio_min_epoch1']);u1=Q(rec['source_to_exact_mixture_ratio_max_epoch1'])
        if not (0<l0<=u0 and 0<l1<=u1):fail('invalid mixture ratio support')
        # Independent recomposition: exact ratio change is bounded by product
        # of worst emission mixes divided by source row masses.
        low=l0*l1/(prior*hi);high=u0*u1/(prior*lo)
        d=max(abs(1-low),abs(high-1))
        p=Q(rec['inherited_dev45_final_path_multiplication_TV_upper_exact'])
        if p<=0 or p>Q(1,10**12) or d>Q(1,10**12):fail('not a scoped low-error source arithmetic witness')
        if Q(rec['pathwise_correction_ratio_lower_exact'])!=low or Q(rec['pathwise_correction_ratio_upper_exact'])!=high or Q(rec['emitted_to_row_normalized_and_exact_shared_mixture_TV_upper_exact'])!=d or rec['emitted_to_row_normalized_and_exact_shared_mixture_TV_upper_18dp']!=ceil_dp(d):fail('mathematical bound recomposition mismatch')
        if Q(rec['composed_path_multiplication_and_row_mixture_TV_upper_exact'])!=d+p or rec['composed_path_multiplication_and_row_mixture_TV_upper_18dp']!=ceil_dp(d+p):fail('invalid triangle inequality composition')
    if type(ix) is not dict or ix.get('schema')!='FFBBP_BUILD3F_SOURCE_EVIDENCE_INDEX_V1' or ix.get('claim')!='SOFT_ONLY' or ix.get('case_ids')!=list(CASES):fail('evidence index claim mismatch')
    if any(ix.get(k) is not False for k in ('complete_source_binary64_error_certified','continuous_beta_quadrature_error_certified','github_or_lean_used')):fail('index science promotion')
    encoded=(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
    if ix.get('sha256')!=sha256(encoded).hexdigest():fail('evidence index digest mismatch')
    return {'status':'PASS_STRUCTURE_ONLY','cases':[x['case_id'] for x in data['cases']],'indexed_paths':data['indexed_path_arcs']}


def replay(protocol,data,root,progress=False):
    from ffbbp.b017_build3e_path_accumulation import SCHEMA as prior_schema
    parent=Path(root)/'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json'
    if sha256(parent.read_bytes()).hexdigest()!=E_SHA:fail('changed dev45 parent evidence')
    older=json.loads(parent.read_bytes())
    if older.get('schema')!=prior_schema or older.get('path_count')!=1153156:fail('wrong parent evidence schema')
    first=admitted_case(protocol,CASES[0])[1:];second=admitted_case(protocol,CASES[1])[1:]
    m,p,eps=first
    if m.model_digest!=second[0].model_digest or p.to_dict()!=second[1].to_dict() or eps[0].to_dict()!=second[2][0].to_dict():fail('nonidentical source prior')
    init=transition_row(m,None,2)
    if len(init)!=1058:fail('wrong initial count')
    prior_mass=row_mass(init)
    low=None;high=None;arc_count=0
    caches={('common',0):{}}
    for c in CASES:caches[(c,1)]={}
    extrema={k:[None,None] for k in caches}
    def track(label,epoch,state):
        key=indexed_key(state)
        cache=caches[label]
        if key not in cache:
            ratio=fresh_mixture(m,p,epoch,state)
            cache[key]=ratio
            val=extrema[label]
            val[0]=ratio if val[0] is None else min(val[0],ratio)
            val[1]=ratio if val[1] is None else max(val[1],ratio)
    for j,(state,p0) in enumerate(init):
        track(('common',0),eps[0],state)
        successors=transition_row(m,state,2)
        weight=row_mass(successors)
        low=weight if low is None else min(low,weight)
        high=weight if high is None else max(high,weight)
        for new,k in successors:
            arc_count+=1
            for c in CASES:
                track((c,1),(eps if c==CASES[0] else second[2])[1],new)
        if progress and (j+1)%200==0:print('Build3F independent:',j+1,'rows',arc_count,'arcs',flush=True)
    if arc_count!=1153156:fail('unreproduced original index-path coverage')
    if data['emitted_initial_row_mass_as_exact_dyadic']!=str(prior_mass) or data['emitted_conditional_row_mass_min_exact']!=str(low) or data['emitted_conditional_row_mass_max_exact']!=str(high):fail('changed complete-source row masses')
    for case,old in zip(CASES,older['cases']):
        rec=next(r for r in data['cases'] if r['case_id']==case)
        e0=extrema[('common',0)];e1=extrema[(case,1)]
        if len(caches[('common',0)])!=rec['distinct_epoch0_emission_signatures'] or len(caches[(case,1)])!=rec['distinct_epoch1_emission_signatures']:fail('source signature count mismatch')
        for field,val in zip(('source_to_exact_mixture_ratio_min_epoch0','source_to_exact_mixture_ratio_max_epoch0','source_to_exact_mixture_ratio_min_epoch1','source_to_exact_mixture_ratio_max_epoch1'),e0+e1):
            if rec[field]!=str(val):fail('source mixture term changed: '+field)
        if rec['inherited_dev45_final_path_multiplication_TV_upper_exact']!=old['all_indexed_paths_TV_upper_exact']:fail('changed parent arithmetic claim')
    return {'status':'PASS_FULL_SOURCE_REPLAY','indexed_paths':arc_count,'initial_states':len(init),'signature_counts':{str(k):len(v) for k,v in caches.items()}}


def verify(protocol,evidence,index,*,full=False,root=None,progress=False):
    if not(sys.float_info.radix==2 and sys.float_info.mant_dig==53 and sys.float_info.rounds==1):fail('binary64 nearest environment required')
    raw=Path(evidence).read_text();data=json.loads(raw,parse_constant=lambda _:fail('nonfinite JSON'),object_pairs_hook=lambda pairs:dict_strict(pairs))
    ix=json.loads(Path(index).read_text(),parse_constant=lambda _:fail('nonfinite index JSON'),object_pairs_hook=lambda pairs:dict_strict(pairs))
    if source_digest(protocol)!=PROTOCOL_SHA:fail('wrong D24R source bytes')
    _enforce(data,ix)
    return replay(protocol,data,root,progress=progress) if full else _enforce(data,ix)


def source_digest(p):return sha256(Path(p).read_bytes()).hexdigest()


def dict_strict(pairs):
    out={}
    for k,v in pairs:
        if k in out:fail('duplicate JSON property')
        out[k]=v
    return out


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
    a.add_argument('--full',action='store_true');a.add_argument('--progress',action='store_true')
    x=a.parse_args();r=x.root
    print(json.dumps(verify(r/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',
                            r/'evidence/b017_build3f_stage/BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json',
                            r/'evidence/b017_build3f_stage/BUILD3F_EVIDENCE_INDEX.json',
                            full=x.full,root=r,progress=x.progress),sort_keys=True))
