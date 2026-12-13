"""Build 3E: exhaustive, exact-dyadic *downstream accumulation only* audit.

This enumerates all 1,153,156 frozen B017 q2 indexed paths for C06 and C08.
For each source-issued binary64 (p0, l0, K, l1), compare the exact rational
product with the actual left-associated binary64 product of the same four
values, and accumulate errors without any floating-point arithmetic.

This establishes an all-path bound conditional ON SOURCE-ISSUED FACTORS. It does
not certify how those factors were computed (libm/Gibbs/Poisson/Gaussian,
normalizers or inverse Beta), or continuous-Beta quadrature, or real sensors.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import math
import sys

from .b017_build3_source_bounds import admitted_case, MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_selected_gaussian import selected_epoch_likelihood
from .e7_e3g_d11_mark_catalog import world_emission_signature
from .common import Refusal

SCHEMA = 'FFBBP_BUILD3E_EXHAUSTIVE_DYADIC_PATH_MULTIPLICATION_V1'
DEV44_SHA = '134891c16be5e264c57d0cf22a759a0e1767e3841abe44a916305490773b0ae8'
CASES = ('C06_B1_unavailable_unscheduled', 'C08_B1_shift_minus025')
BITS = 1200
ARCS = 1153156
PARENTS = 1058


def strict_factor(x: float) -> tuple[int, int]:
    if type(x) is not float or not math.isfinite(x) or x <= 0:
        raise Refusal('strictly positive finite original binary64 factor required')
    n, den = x.as_integer_ratio()
    if den & (den-1):
        raise Refusal('dyadic denominator required')
    exp = den.bit_length()-1
    if exp > 300:
        raise Refusal('source-issued factor outside existing 1200-bit dyadic contract')
    return n, exp


def exact_product_integer(factors) -> int:
    prod = 1
    expo = 0
    for f in factors:
        n,e = strict_factor(f)
        prod *= n
        expo += e
    if expo > BITS:
        raise Refusal('source-issued factor product exceeded frozen dyadic exponent budget')
    return prod << (BITS-expo)


def exact_float_integer(x: float) -> int:
    n,e = strict_factor(x)
    if e > BITS:
        raise Refusal('source-issued output not represented on the 1200-bit lattice')
    return n << (BITS-e)


def frac_string(num:int,den:int) -> str:
    return str(Fraction(num,den))


def rounded_up_decimal(num:int,den:int,places=18) -> str:
    if den<=0 or num<0:raise Refusal('invalid rational display')
    scale=10**places
    val=(num*scale+den-1)//den
    return f'{val//scale}.{val%scale:0{places}d}'


def _cache_source_likelihood(model, profile, epoch):
    cache={}
    def evaluated(world):
        key=world_emission_signature(world,False)
        if key not in cache:
            v=selected_epoch_likelihood(model,world,epoch,profile,'A')
            strict_factor(v)
            cache[key]=v
        return cache[key]
    return evaluated,cache


def _expected_observation(protocol,case):
    _,model,profile,epochs=admitted_case(protocol,case)
    return model,profile,epochs


def run(protocol: str|Path, *, progress=False) -> dict:
    if not (sys.float_info.radix==2 and sys.float_info.mant_dig==53 and sys.float_info.rounds==1):
        raise Refusal('requires IEEE-754 binary64 round to nearest')
    protocol=Path(protocol)
    src={case:_expected_observation(protocol,case) for case in CASES}
    m0,p0,eps0=src[CASES[0]]; m1,p1,eps1=src[CASES[1]]
    if m0.model_digest!=m1.model_digest or p0.to_dict()!=p1.to_dict() or eps0[0].to_dict()!=eps1[0].to_dict():
        raise Refusal('nonidentical common frozen model or first observation')
    first=transition_row(m0,None,2)
    if len(first)!=PARENTS:
        raise Refusal('initial finite-q2 support drift')
    like0,cache0=_cache_source_likelihood(m0,p0,eps0[0])
    like1={}; cache1={}
    for case in CASES:
        like1[case],cache1[case]=_cache_source_likelihood(*src[case][:2],src[case][2][1])
    accum={case:{'exact_sum':0,'float_sum':0,'abs_difference':0,'max_arc_difference':0,
            'count_exact':[0,0,0],'group_field_exact':[0,0,0,0],
            'count_float_naive':[0.,0.,0.],'group_field_float_naive':[0.,0.,0.,0.],
            'float_sum_by_parent':[],'num_multiply_underflow':0} for case in CASES}
    arc_count=0
    min_tr=1.;min_path=1.;max_row=0
    for parent_index,(old,prior_prob) in enumerate(first):
        strict_factor(prior_prob)
        l0=like0(old)
        parent_masses={case:[] for case in CASES}
        children=transition_row(m0,old,2)
        max_row=max(max_row,len(children))
        for child,tr in children:
            arc_count+=1
            if arc_count>ARCS:raise Refusal('source arc count exceeded')
            strict_factor(tr)
            min_tr=min(min_tr,tr)
            count=len(child[0][2]);field=child[0][0]
            paired=any(len(g)==2 for g in child[0][3])
            group_idx=2*int(paired)+field
            for case in CASES:
                ll=like1[case](child)
                factors=(prior_prob,l0,tr,ll)
                ideal=exact_product_integer(factors)
                source_mass=prior_prob*l0*tr*ll  # same association order as original W3
                if source_mass<=0 or not math.isfinite(source_mass):
                    raise Refusal('source positive path-mass underflow or non-finite result')
                source_exact=exact_float_integer(source_mass)
                err=abs(ideal-source_exact)
                out=accum[case]
                out['exact_sum']+=ideal
                out['float_sum']+=source_exact
                out['abs_difference']+=err
                out['max_arc_difference']=max(out['max_arc_difference'],err)
                out['count_exact'][count]+=ideal
                out['group_field_exact'][group_idx]+=ideal
                out['count_float_naive'][count]+=source_mass
                out['group_field_float_naive'][group_idx]+=source_mass
                parent_masses[case].append(source_mass)
                min_path=min(min_path,source_mass)
        for case in CASES:
            accum[case]['float_sum_by_parent'].append(math.fsum(parent_masses[case]))
        if progress and (parent_index+1)%200==0:
            print(f'Build3E {parent_index+1}/{PARENTS} initial worlds, {arc_count} arcs',flush=True)
    if arc_count!=ARCS:raise Refusal('incomplete finite-q2 source support')
    results=[]
    for case in CASES:
        row=accum[case]
        A=row['exact_sum']; B=row['float_sum'];D=row['abs_difference']
        if A<=0 or B<=0 or D<abs(A-B) or sum(row['count_exact'])!=A or sum(row['group_field_exact'])!=A:
            raise Refusal('invalid whole-support arithmetic closure')
        source_Z=math.fsum(row['float_sum_by_parent'])
        strict_factor(source_Z)
        source_Z_int=exact_float_integer(source_Z)
        B_rational=Fraction(B,1<<BITS)
        A_rational=Fraction(A,1<<BITS)
        # Inexact source mass evidence is explicitly reconciled with the EXACT
        # sum of its stored float arc masses: no unspecified fsum error premise.
        evidence_residual=abs(source_Z_int-B)
        def categorical(values_exact,values_source):
            out=[]; reported_half_l1=[]; normalized_tv=[]
            # The W3 output sums categories with += and divides by fsum
            # evidence. Its binary64 output vector need not sum to exactly 1.
            # TV is meaningful only after mathematical exact renormalization
            # of the FLOAT category sums (treated as exact dyadic values).
            report_exact=[Fraction.from_float(v) for v in values_source]
            report_total=sum(report_exact,Fraction(0))
            if report_total<=0:raise Refusal('nonpositive raw source category sum')
            for idx,(numerator,reported_total) in enumerate(zip(values_exact,values_source)):
                source_reported=reported_total/source_Z
                if not 0<=source_reported<=1+1e-10:raise Refusal('invalid reported categorical weight')
                reference=Fraction(numerator,A)
                displayed=Fraction.from_float(source_reported)
                normalized_float=report_exact[idx]/report_total
                e=abs(displayed-reference)
                e_normalized=abs(normalized_float-reference)
                reported_half_l1.append(e)
                normalized_tv.append(e_normalized)
                out.append({'category_index':idx,
                   'reference_exact_dyadic_factor_posterior':str(reference),
                   'source_floating_report_hex':source_reported.hex(),
                   'abs_difference_exact':str(e),
                   'abs_difference_upper_outward_18dp':rounded_up_decimal(e.numerator,e.denominator),
                   'renormalized_source_category_probability_exact':str(normalized_float)})
            half_l1=sum(reported_half_l1,Fraction(0))/2
            tv=sum(normalized_tv,Fraction(0))/2
            mass_deviation=abs(sum(Fraction.from_float(v/source_Z) for v in values_source)-1)
            return out,half_l1,tv,mass_deviation
        counts,count_half_l1,count_tv,count_deviation=categorical(row['count_exact'],row['count_float_naive'])
        gf,gf_half_l1,gf_tv,gf_deviation=categorical(row['group_field_exact'],row['group_field_float_naive'])
        posterior_tv_bound=Fraction(D,A)
        if posterior_tv_bound>=1:raise Refusal('non-useful path multiplication error bound')
        record={
          'schema':'FFBBP_BUILD3E_CASE_RESULT_V1','case_id':case,
          'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
          'observation_sha256':CASE_SHAS[case],
          'initial_worlds':PARENTS,'indexed_path_arcs':arc_count,
          'unique_emission_signatures_epoch0':len(cache0),
          'unique_emission_signatures_epoch1':len(cache1[case]),
          'dyadic_integer_scale_bits':BITS,
          'source_emitted_factors_treated_as_exact_dyadic_inputs':True,
          'source_reported_evidence_hex':source_Z.hex(),
          'exact_source_factor_product_evidence':str(A_rational),
          'source_rounded_path_product_exact_sum':str(B_rational),
          'source_fsum_evidence_abs_error_exact':frac_string(evidence_residual,1<<BITS),
          'source_fsum_evidence_abs_error_upper_outward_18dp':rounded_up_decimal(evidence_residual,1<<BITS),
          'absolute_unrounded_vs_rounded_all_arc_mass_L1_exact':frac_string(D,1<<BITS),
          'all_indexed_paths_TV_upper_exact':str(posterior_tv_bound),
          'all_indexed_paths_TV_upper_outward_18dp':rounded_up_decimal(D,A),
          'terminal_count':counts,
          'terminal_count_raw_float_report_half_L1_discrepancy_exact':str(count_half_l1),
          'terminal_count_raw_float_report_half_L1_discrepancy_upper_18dp':rounded_up_decimal(count_half_l1.numerator,count_half_l1.denominator),
          'terminal_count_raw_float_report_mass_defect_exact':str(count_deviation),
          'terminal_count_renormalized_dyadic_float_TV_exact':str(count_tv),
          'terminal_count_renormalized_dyadic_float_TV_upper_18dp':rounded_up_decimal(count_tv.numerator,count_tv.denominator),
          'terminal_group_field':gf,
          'terminal_group_field_raw_float_report_half_L1_discrepancy_exact':str(gf_half_l1),
          'terminal_group_field_raw_float_report_half_L1_discrepancy_upper_18dp':rounded_up_decimal(gf_half_l1.numerator,gf_half_l1.denominator),
          'terminal_group_field_raw_float_report_mass_defect_exact':str(gf_deviation),
          'terminal_group_field_renormalized_dyadic_float_TV_exact':str(gf_tv),
          'terminal_group_field_renormalized_dyadic_float_TV_upper_18dp':rounded_up_decimal(gf_tv.numerator,gf_tv.denominator),
          'path_multiplication_math_assurance':'EXACT_BINARY64_FACTOR_SKELETON_ALL_ARCS',
          'floating_source_factor_generation_error_certified':False,
          'original_source_libm_primitive_error_globally_certified':False,
          'continuous_beta_quadrature_error_certified':False,
          'complete_source_binary64_posterior_error_certified':False,
          'real_sensor_calibration_established':False,
          'operational_claim_authorized':False,
          'github_or_lean_used':False
        }
        results.append(record)
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'parent_dev44_sha256':DEV44_SHA,'source_protocol_sha256':PROTOCOL_SHA,
        'cases':results,'path_count':arc_count,'max_transition_row':max_row,
        'min_positive_source_transition_hex':min_tr.hex(),
        'min_positive_source_path_mass_hex':min_path.hex(),
        'uniform_libm_error_established':False,
        'continuous_beta_accuracy_established':False,
        'complete_source_binary64_accuracy_established':False,
        'general_joint_accuracy_established':False,
        'github_or_lean_used':False}


def canonical(obj)->bytes:
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')


def generate(protocol, output_dir, *, progress=False):
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    data=run(protocol,progress=progress)
    raw=canonical(data)
    (out/'BUILD3E_ALL_ARCS_DYADIC_PATH.json').write_bytes(raw)
    index={'schema':'FFBBP_BUILD3E_EVIDENCE_INDEX_V1','claim':'SOFT_ONLY',
       'artifact':'BUILD3E_ALL_ARCS_DYADIC_PATH.json','sha256':sha256(raw).hexdigest(),
       'cases':[{'case_id':c['case_id'],'path_count':c['indexed_path_arcs'],
           'all_path_TV_upper_18dp':c['all_indexed_paths_TV_upper_outward_18dp'],
           'terminal_count_renormalized_TV_upper_18dp':c['terminal_count_renormalized_dyadic_float_TV_upper_18dp']}
             for c in data['cases']],
       'source_factor_generation_error_certified':False,
       'continuous_beta_error_certified':False,
       'github_or_lean_used':False}
    (out/'BUILD3E_EVIDENCE_INDEX.json').write_bytes(canonical(index))
    return index
