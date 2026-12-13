"""Independent audit of the Build3E full-path binary64-product arithmetic.

Replays the *original source* B017 transition and selected-likelihood outputs,
then derives the exact dyadic integer products with a separate IEEE-754 bit
parser. Does NOT import the Build3E generator. Evidence is rechecked rather
than trusted. It does NOT certify source factor generation or continuous Beta.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import math
import struct
import sys

from ffbbp.b017_build3_source_bounds import admitted_case,CASE_SHAS,MODEL,PROFILE,PROTOCOL_SHA
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.e7_e3g_d11_mark_catalog import world_emission_signature
from ffbbp.common import Refusal

B=1200
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
SCHEMA='FFBBP_BUILD3E_EXHAUSTIVE_DYADIC_PATH_MULTIPLICATION_V1'
EXPECTED_PARENT='134891c16be5e264c57d0cf22a759a0e1767e3841abe44a916305490773b0ae8'


def fail(msg):raise Refusal('independent Build3E review: '+msg)


def integer_binary64(x):
    """Parse a positive binary64 without as_integer_ratio or builder routines."""
    if type(x) is not float or not math.isfinite(x) or x<=0:fail('nonpositive/nonfloat source datum')
    bits=struct.unpack('>Q',struct.pack('>d',x))[0]
    sign=bits>>63
    be=(bits>>52)&0x7ff
    frac=bits&((1<<52)-1)
    if sign or be==0x7ff:fail('invalid binary64 source bit pattern')
    if be==0:
        significand=frac
        exponent=-1074
    else:
        significand=(1<<52)|frac
        exponent=be-1075
    if significand==0:fail('zero significand')
    return significand,exponent


def dyadic_int(xs):
    num=1; e=B
    for x in xs:
        n,shift=integer_binary64(x)
        num*=n
        e+=shift
    if e<0:fail('binary64 factor exponent beyond frozen dyadic representation')
    return num<<e


def ceiling(num,den):
    if den<=0 or num<0:fail('rational bound invalid')
    v=(num*10**18+den-1)//den
    return f'{v//10**18}.{v%10**18:018d}'


def verify_structural(data,index):
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA or data.get('classification')!='PRIVATE' or data.get('claim')!='SOFT_ONLY':fail('bad evidence schema/claim')
    if data.get('parent_dev44_sha256')!=EXPECTED_PARENT or data.get('source_protocol_sha256')!=PROTOCOL_SHA:fail('wrong immutable parent/source identity')
    if data.get('path_count')!=1153156 or len(data.get('cases',[]))!=2 or [c.get('case_id') for c in data['cases']]!=list(CASES):fail('wrong indexed case coverage')
    for key in ('uniform_libm_error_established','continuous_beta_accuracy_established','complete_source_binary64_accuracy_established','general_joint_accuracy_established','github_or_lean_used'):
        if data.get(key) is not False:fail('forbidden global/source/operational promotion '+key)
    for c in data['cases']:
        if c.get('schema')!='FFBBP_BUILD3E_CASE_RESULT_V1' or c.get('model_sha256')!=MODEL or c.get('profile_sha256')!=PROFILE or c.get('observation_sha256')!=CASE_SHAS[c['case_id']] or c.get('protocol_sha256')!=PROTOCOL_SHA:fail('wrong case identity')
        if c.get('dyadic_integer_scale_bits')!=B or c.get('indexed_path_arcs')!=1153156 or c.get('initial_worlds')!=1058:fail('invalid finite path support')
        for key in ('floating_source_factor_generation_error_certified','original_source_libm_primitive_error_globally_certified','continuous_beta_quadrature_error_certified','complete_source_binary64_posterior_error_certified','real_sensor_calibration_established','operational_claim_authorized','github_or_lean_used'):
            if c.get(key) is not False:fail('forbidden per-case claim promotion '+key)
    if not isinstance(index,dict) or index.get('schema')!='FFBBP_BUILD3E_EVIDENCE_INDEX_V1' or index.get('claim')!='SOFT_ONLY' or index.get('source_factor_generation_error_certified') is not False or index.get('continuous_beta_error_certified') is not False or index.get('github_or_lean_used') is not False:fail('forged index flags')
    raw=(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()
    if index.get('sha256')!=sha256(raw).hexdigest():fail('mismatching evidence digest')


def certify_float_report(raw_totals,exact_totals,all_exact,source_Z,expected,field):
    expected_entries=expected[field]
    if len(raw_totals)!=len(expected_entries):fail('category dimension changed')
    exact_sum_raw=sum((Fraction.from_float(x) for x in raw_totals),Fraction(0))
    if exact_sum_raw<=0:fail('invalid raw denominator')
    half_l1=Fraction(0); tv=Fraction(0); reported_mass=Fraction(0)
    for j,(fval,abs_int,c) in enumerate(zip(raw_totals,exact_totals,expected_entries)):
        reference=Fraction(abs_int,all_exact)
        report=fval/source_Z
        stored=Fraction.from_float(report)
        normalized=Fraction.from_float(fval)/exact_sum_raw
        d=abs(stored-reference);dn=abs(normalized-reference)
        half_l1+=d/2;tv+=dn/2
        reported_mass+=stored
        if c.get('category_index')!=j or c.get('reference_exact_dyadic_factor_posterior')!=str(reference) or c.get('source_floating_report_hex')!=report.hex() or c.get('abs_difference_exact')!=str(d) or c.get('abs_difference_upper_outward_18dp')!=ceiling(d.numerator,d.denominator) or c.get('renormalized_source_category_probability_exact')!=str(normalized):fail('changed '+field+' category value')
    base='terminal_count' if field=='terminal_count' else 'terminal_group_field'
    if expected.get(base+'_raw_float_report_half_L1_discrepancy_exact')!=str(half_l1) or expected.get(base+'_raw_float_report_half_L1_discrepancy_upper_18dp')!=ceiling(half_l1.numerator,half_l1.denominator) or expected.get(base+'_raw_float_report_mass_defect_exact')!=str(abs(reported_mass-1)) or expected.get(base+'_renormalized_dyadic_float_TV_exact')!=str(tv) or expected.get(base+'_renormalized_dyadic_float_TV_upper_18dp')!=ceiling(tv.numerator,tv.denominator):fail('changed '+field+' normalized claim')


def replay(protocol,expected,progress=False):
    if sys.float_info.radix!=2 or sys.float_info.mant_dig!=53 or sys.float_info.rounds!=1:fail('requires binary64 nearest rounding')
    inputs={case:admitted_case(protocol,case)[1:] for case in CASES}
    m,p,eps=inputs[CASES[0]]
    if not (inputs[CASES[1]][0].model_digest==m.model_digest and inputs[CASES[1]][1].to_dict()==p.to_dict() and inputs[CASES[1]][2][0].to_dict()==eps[0].to_dict()):fail('non-common prior/source')
    prior=transition_row(m,None,2)
    if len(prior)!=1058:fail('source prior count mismatch')
    caches={case:[{},{}] for case in CASES}
    def emission(case,epoch,world):
        cache=caches[case][epoch]
        key=world_emission_signature(world,False)
        if key not in cache:
            _,pro,ep=inputs[case]
            cache[key]=selected_epoch_likelihood(m,world,ep[epoch],pro,'A')
            integer_binary64(cache[key])
        return cache[key]
    results={case:{'A':0,'B':0,'D':0,'n_count':[0,0,0],'n_group':[0,0,0,0],
            's_count':[0.,0.,0.],'s_group':[0.,0.,0.,0.],'parent_fsum':[]} for case in CASES}
    arcs=0
    max_row=0
    min_path=1.;min_trans=1.
    for idx,(old,po) in enumerate(prior):
        integer_binary64(po)
        ll0=emission(CASES[0],0,old)
        rows=transition_row(m,old,2)
        max_row=max(max_row,len(rows))
        chunks={c:[] for c in CASES}
        for new,tr in rows:
            arcs+=1
            integer_binary64(tr)
            min_trans=min(min_trans,tr)
            j=len(new[0][2]);k=int(any(len(g)==2 for g in new[0][3]))*2+int(new[0][0])
            for case in CASES:
                ll1=emission(case,1,new)
                ideal=dyadic_int((po,ll0,tr,ll1))
                executed=po*ll0*tr*ll1
                if not math.isfinite(executed) or executed<=0:fail('zero/nonfinite float path')
                min_path=min(min_path,executed)
                emitted=dyadic_int((executed,))
                rec=results[case]
                rec['A']+=ideal;rec['B']+=emitted;rec['D']+=abs(ideal-emitted)
                rec['n_count'][j]+=ideal;rec['n_group'][k]+=ideal
                rec['s_count'][j]+=executed;rec['s_group'][k]+=executed
                chunks[case].append(executed)
        for case in CASES:results[case]['parent_fsum'].append(math.fsum(chunks[case]))
        if progress and (idx+1)%250==0:print('independent review',idx+1,'/1058',flush=True)
    if arcs!=1153156:fail('all-arcs source replay incomplete')
    if expected.get('max_transition_row')!=max_row or expected.get('min_positive_source_transition_hex')!=min_trans.hex() or expected.get('min_positive_source_path_mass_hex')!=min_path.hex():fail('global source summary drift')
    for case,rec in results.items():
        entry=next(x for x in expected['cases'] if x['case_id']==case)
        A,Bint,D=rec['A'],rec['B'],rec['D']
        Z=math.fsum(rec['parent_fsum'])
        Ez=dyadic_int((Z,))
        if entry.get('source_reported_evidence_hex')!=Z.hex() or entry.get('exact_source_factor_product_evidence')!=str(Fraction(A,1<<B)) or entry.get('source_rounded_path_product_exact_sum')!=str(Fraction(Bint,1<<B)) or entry.get('source_fsum_evidence_abs_error_exact')!=str(Fraction(abs(Ez-Bint),1<<B)) or entry.get('source_fsum_evidence_abs_error_upper_outward_18dp')!=ceiling(abs(Ez-Bint),1<<B):fail('global evidence value mismatch')
        if D<abs(A-Bint) or sum(rec['n_count'])!=A or sum(rec['n_group'])!=A:fail('integer conservation failed')
        if entry.get('absolute_unrounded_vs_rounded_all_arc_mass_L1_exact')!=str(Fraction(D,1<<B)) or entry.get('all_indexed_paths_TV_upper_exact')!=str(Fraction(D,A)) or entry.get('all_indexed_paths_TV_upper_outward_18dp')!=ceiling(D,A):fail('all-path TV error changed')
        if entry.get('unique_emission_signatures_epoch0')!=len(caches[CASES[0]][0]) or entry.get('unique_emission_signatures_epoch1')!=len(caches[case][1]):fail('emission cache coverage changed')
        certify_float_report(rec['s_count'],rec['n_count'],A,Z,entry,'terminal_count')
        certify_float_report(rec['s_group'],rec['n_group'],A,Z,entry,'terminal_group_field')
    return {'status':'PASS','all_source_arcs':arcs,'cases':list(CASES),'factor_arithmetic_independently_replayed':True,
            'source_factor_generation_proven':False,'continuous_beta_error_proven':False}


def verify(protocol,evidence,index,*,replay_all=True,progress=False):
    proof_file=Path(evidence); index_file=Path(index)
    if sha256(Path(protocol).read_bytes()).hexdigest()!=PROTOCOL_SHA:fail('frozen protocol digest')
    data=json.loads(proof_file.read_bytes());ix=json.loads(index_file.read_bytes())
    verify_structural(data,ix)
    if replay_all:return replay(protocol,data,progress=progress)
    return {'status':'PASS_STRUCTURE_ONLY','all_path_replay':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--protocol',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--index',type=Path,required=True)
    parser.add_argument('--structure-only',action='store_true')
    parser.add_argument('--progress',action='store_true')
    args=parser.parse_args()
    print(json.dumps(verify(args.protocol,args.evidence,args.index,replay_all=not args.structure_only,progress=args.progress),sort_keys=True))
