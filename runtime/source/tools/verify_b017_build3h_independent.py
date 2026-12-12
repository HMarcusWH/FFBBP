#!/usr/bin/env python3
"""Independent stdlib-only reviewer of Build3H's typed B017 q2 law chain.

No ffbbp imports, no calls to certificate builder. Recomputes every rational
ratio and the telescoping upper bound, including source-pinned dependencies.
This is mathematical audit of frozen synthetic source laws, not Lean or physics.
"""
from __future__ import annotations
import hashlib,json,re,sys
from pathlib import Path
from fractions import Fraction as R

SCHEMA='FFBBP_B017_BUILD3H_TYPED_COMMON_INDEX_LAW_V1'
PARENT='d403abcdb37baacb6864baffcf95f91def76ba2d2bb06b34dd998ca9c24b1abf'
PROTOCOL='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
OBS={'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a','C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'}
# Immutable parent evidence anchor digests are duplicated here intentionally.
HASHES={
'evidence/b017_build3c_stage/C06_B1_unavailable_unscheduled_build3c_quantile_to_factor_stability.json':'7017c91c1413f922a6d05e0b54b3266bce36a7424fb2342707b4cf0d07360d2c',
'evidence/b017_build3c_stage/C08_B1_shift_minus025_build3c_quantile_to_factor_stability.json':'5751d0037e0c0da16efd28333ad3485c0d718f46871bc9fb544135f6dbf0887e',
'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json':'9a47dca503c37cb1468caeb02f48d5830f7e0269b72ab63be531edb4d8ca1caa',
'evidence/b017_build3g_stage/BUILD3G_POP_GROUP_PRIMITIVES.json':'f3a78c9bc8486842d1ea2c8430911ced7eb775a4a051dd8989c382a2d5d8e3b1',
'evidence/b017_build3g2_stage/BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json':'e076ee65e61a0c8a83a46d9cacb5234ba056eb0df71810aa88d1b1d16eca71ae',
'evidence/b017_build3g3_stage/BUILD3G3_FULL_SPATIAL_AND_ASSEMBLY.json':'51c35b3d396509d8f86bfbea9ee0b487ed042aa0726b9920d007f2ed88f6b7e2',
'evidence/b017_build3b_stage/BUILD3B_EVIDENCE_INDEX.json':'03ca1f9fb21515b4683062cd052675ab18acc342d184ebae94a2fc5998c663ab',
'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
}
LAW=[
'L0_SOURCE_ROUNDED_PATH_SKELETON',
'L1_EXACT_PRODUCT_OF_SOURCE_ISSUED_FACTORS',
'L2_EXACT_FACTOR_ASSEMBLY_REAL_SPATIAL',
'L3_EXACT_REAL_POPULATION_GROUP',
'L4_EXACT_REAL_SELECTED_EMISSIONS',
'L5_IDEAL_Q2_BETA_NODES_EXACT_REAL_W_DEPENDENT_OPERATORS',
]
METHOD=[
'DEV45_ALL_PATH_EXACT_DYADIC_PRODUCT_AUDIT',
'DEV49_COMPLETE_SPATIAL_AND_ROW_ASSEMBLY_UNNORMALIZED_RATIO',
'DEV47_ALL_PARENT_PRIMITIVE_POSITIVE_SUM_RATIO_TRANSFER',
'DEV48_ALL_SOURCE_ORDER_SIGNATURE_ABSOLUTE_TO_RELATIVE_TRANSPORT',
'DEV43_UNIFORM_W_LIPSCHITZ_LOG_MASS_AND_DEV42_PARENT_NODE_BRACKETS',
]
class ReviewRefusal(ValueError):pass

def ensure(ok,msg):
    if not ok:raise ReviewRefusal('BUILD3H_REVIEW_REFUSAL:'+msg)

def digest(data):return hashlib.sha256(data).hexdigest()

def canon(v):return (json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')

def duplicate_refusal(pairs):
    out={}
    for k,v in pairs:
        ensure(k not in out,'duplicate JSON key')
        out[k]=v
    return out

def parse(data):
    try: obj=json.loads(data,object_pairs_hook=duplicate_refusal,parse_constant=lambda _: (_ for _ in ()).throw(ReviewRefusal('nonfinite input')))
    except (UnicodeError,json.JSONDecodeError) as exc:raise ReviewRefusal('unparsable input') from exc
    ensure(data==canon(obj),'noncanonical JSON bytes')
    return obj

def q(s):
    ensure(type(s)is str and len(s)<5000 and re.fullmatch(r'-?\d+(?:/\d+|\.\d+)?',s) is not None,'invalid exact rational syntax')
    try:return R(s)
    except ZeroDivisionError as exc:raise ReviewRefusal('zero rational denominator') from exc

def tv_ratio(a,b):
    ensure(0<a<=b,'positive interval required')
    return (b/a-1)/2  # deliberately different algebraic form from builder

def up(qval,places=18):
    n=(qval.numerator*10**places+qval.denominator-1)//qval.denominator
    return ('%d.%0*d'%(n//10**places,places,n%10**places))

def audit(root,evidence_path=None):
    root=Path(root)
    ev=Path(evidence_path) if evidence_path else root/'evidence/b017_build3h_stage/BUILD3H_COMMON_INDEX_LAW.json'
    current=parse(ev.read_bytes())
    ensure(current.get('schema')==SCHEMA and current.get('claim')=='SOFT_ONLY' and current.get('classification')=='PRIVATE','wrong source mathematical claim')
    ensure(current.get('frozen_parent_dev49_sha256')==PARENT and current.get('protocol_sha256')==PROTOCOL and current.get('model_sha256')==MODEL and current.get('profile_sha256')==PROFILE,'frozen lineage mismatch')
    ensure(current.get('observations_sha256')==OBS and current.get('law_labels')==LAW,'case and typed law mismatch')
    ensure(current.get('indexed_path_support')=='FROZEN_B017_TWO_EPOCH_Q2_BRANCH_INDEX_PATHS' and current.get('base_measure')=='COUNTING_MEASURE_ON_FIXED_DISCRETE_BRANCH_INDICES' and current.get('metric')=='TOTAL_VARIATION_OF_NORMALIZED_POSITIVE_MASS_ON_COMMON_BRANCH_INDEX_SPACE','noncomposable measure')
    ensure(current.get('paths')==1153156 and current.get('initial_states')==1058 and current.get('physical_epochs')==2,'incorrect full support')
    ensure(current.get('source_dependency_sha256')==HASHES,'source dependency ledger drift')
    for flag in ('final_comparison_is_actual_sequential_binary64_filter','source_Gibbs_field_extent_generation_fully_certified','continuous_beta_quadrature_accuracy_certified','continuous_W_total_variation_accuracy_certified','operational_or_source_attribution_authorized','github_or_lean_used'):
        ensure(current.get(flag) is False,'science claim promoted: '+flag)
    for flag in ('positive_branch_support_both_cases','issued_field_extent_factors_held_fixed_as_exact_dyadics','q2_quadrature_index_weights_fixed','response_beta_nodes_replaced_only_in_last_edge'):
        ensure(current.get(flag) is True,'missing common comparison premise: '+flag)
    src={}
    for path,expected in HASHES.items():
        raw=(root/path).read_bytes()
        ensure(digest(raw)==expected,'changed inherited source: '+path)
        if path.endswith('.json'):src[path]=parse(raw)
    ensure(digest((root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes())==PROTOCOL,'unfrozen preregistration')
    dy=src['evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json']
    pg=src['evidence/b017_build3g_stage/BUILD3G_POP_GROUP_PRIMITIVES.json']
    sp=src['evidence/b017_build3g3_stage/BUILD3G3_FULL_SPATIAL_AND_ASSEMBLY.json']
    em=src['evidence/b017_build3g2_stage/BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json']
    ensure(sp['source_conditional_arcs_covered']==1153156 and sp['source_conditional_parent_rows_covered']==1058 and sp['full_support_covered'] is True,'spatial coverage')
    ensure(pg['reviewed_population_parent_rows']==1059 and pg['reviewed_population_events']==4233 and pg['reviewed_group_event_outcomes']==5292,'population coverage')
    ensure(em['complete_emission_signature_support_checked'] is True and dy['path_count']==1153156,'emission/dyadic coverage')
    ensure(pg['case_observation_sha256']==OBS and em['case_observations_sha256']==OBS and sp['cases_sha256']==OBS,'observation identity')
    initial_rows=em['emission_rows']
    ensure(len(initial_rows)==3 and { (r['case_id'],r['epoch']) for r in initial_rows }=={(LAWCASE,epoch) for LAWCASE,epoch in [(list(OBS)[0],0),(list(OBS)[0],1),(list(OBS)[1],1)]},'emission signature index')
    for r in initial_rows:
        ensure(r['issued_source_signatures']==(546 if r['epoch']==0 else 10914),'bad emission signature count')
    a=q(sp['exact_assembly_ratio_min']);b=q(sp['exact_assembly_ratio_max']);c=q(sp['spatial_exact_real_ratio_min']);d=q(sp['spatial_exact_real_ratio_max'])
    slo=(a*c)**2;shi=(b*d)**2
    ensure(slo==q(sp['two_epoch_hybrid_unnormalized_mass_ratio_lower_exact']) and shi==q(sp['two_epoch_hybrid_unnormalized_mass_ratio_upper_exact']),'source spatial interval')
    gl=(q(pg['population_exact_real_to_issued_min_ratio'])*q(pg['group_exact_real_to_issued_min_ratio']))**2
    gh=(q(pg['population_exact_real_to_issued_max_ratio'])*q(pg['group_exact_real_to_issued_max_ratio']))**2
    ensure(0<gl<=gh and tv_ratio(gl,gh)<=q(pg['two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp']),'source group ratio')
    ensure(len(current.get('case_results',[]))==2,'wrong case count')
    summaries=[]
    for res in current['case_results']:
        case=res['case_id']
        ensure(case in OBS and case not in [s['case_id'] for s in summaries] and res['observation_sha256']==OBS[case],'case source mismatch')
        path=next(x for x in dy['cases'] if x['case_id']==case)
        qcert=src[f'evidence/b017_build3c_stage/{case}_build3c_quantile_to_factor_stability.json']
        ensure(qcert['comparison_space']=='SAME_Q2_INDEX_HISTORY_WITH_EXACT_REAL_DOWNSTREAM_FACTORS','cannot compose quantile support')
        ensure(qcert['case_id']==case and qcert['observation_sha256']==OBS[case] and qcert['full_continuous_vs_atomized_W_TV_small'] is False,'quantile source/measure mismatch')
        ensure(res['indexed_paths']==1153156 and len(res['five_adjacent_edges'])==5,'incomplete five-link chain')
        edges=res['five_adjacent_edges']
        for i,edge in enumerate(edges):
            ensure(edge.get('from')==LAW[i] and edge.get('to')==LAW[i+1] and edge.get('method')==METHOD[i],'out-of-order hybrid laws')
        E=q(qcert['full_indexed_path_log_mass_ratio_abs_bound_exact'])
        ensure(0<2*E<1,'quantile parent bound inapplicable')
        quant=E/(1-2*E)
        ensure(quant==q(qcert['indexed_finite_q2_posterior_TV_quantile_only_upper_exact']),'quantile equation')
        first=q(path['all_indexed_paths_TV_upper_exact'])
        ensure(first==q(edges[0]['TV_upper_exact']),'path rounding layer')
        ensure(slo==q(edges[1]['unnormalized_ratio_lower_exact']) and shi==q(edges[1]['unnormalized_ratio_upper_exact']) and q(edges[1]['TV_upper_exact'])==tv_ratio(slo,shi),'spatial assembly')
        ensure(gl==q(edges[2]['unnormalized_ratio_lower_exact']) and gh==q(edges[2]['unnormalized_ratio_upper_exact']) and q(edges[2]['TV_upper_exact'])==tv_ratio(gl,gh),'population/group')
        lo=hi=R(1)
        for epoch in (0,1):
            rec=next(x for x in initial_rows if x['epoch']==epoch and (epoch==0 or x['case_id']==case))
            seen=edges[3]['epochs'][epoch]
            ensure(seen['epoch']==epoch and seen['case_signature_id']==rec['case_id'],'signature scenario substitution')
            floor=q(rec['min_ideal_emission_lower_up_to_grid']);err=q(rec['max_issued_vs_ideal_real_abs_error_exact'])
            ensure(0<err<floor,'no positive emission quotient')
            # Rearrange via a dimensionless relative-error parameter, not the
            # builder's direct denominator construction.
            eta=err/floor
            one_lower=1/(1+eta);one_upper=1/(1-eta)
            ensure(q(seen['min_ideal_likelihood_exact'])==floor and q(seen['absolute_error_exact'])==err and q(seen['ratio_lower_exact'])==one_lower and q(seen['ratio_upper_exact'])==one_upper,'emission interval mismatch')
            lo*=one_lower;hi*=one_upper
        ensure(q(edges[3]['unnormalized_ratio_lower_exact'])==lo and q(edges[3]['unnormalized_ratio_upper_exact'])==hi and q(edges[3]['TV_upper_exact'])==tv_ratio(lo,hi),'emission transport wrong')
        ensure(q(edges[4]['TV_upper_exact'])==quant,'last hybrid quantile bound')
        together_low=slo*gl*lo;together_high=shi*gh*hi
        joint=tv_ratio(together_low,together_high)
        ensure(together_low==q(res['combined_L1_through_L4_ratio_lower_exact']) and together_high==q(res['combined_L1_through_L4_ratio_upper_exact']),'joint factor inequality')
        ensure(joint==q(res['combined_L1_through_L4_TV_upper_exact']) and up(joint)==res['combined_L1_through_L4_TV_upper_outward_18dp'],'joint display outward rounding')
        bound=sum((q(edge['TV_upper_exact']) for edge in edges),R(0))
        ensure(0<bound<1 and bound==q(res['L0_to_L5_indexed_path_TV_upper_exact']) and up(bound)==res['L0_to_L5_indexed_path_TV_upper_outward_18dp'],'five-edge telescoping sum')
        ensure(res['normalizer_positive_for_all_intermediate_laws'] is True and res['full_W_continuous_TV_bound'] is False and res['actual_sequential_float_filter_output_TV_bound'] is False,'false normalizer or runtime claim')
        summaries.append({'case_id':case,'upper_18dp':up(bound),'source_path_arcs':1153156,'review':'PASS_SCOPED_ONLY'})
    ensure({x['case_id'] for x in summaries}==set(OBS),'missing case')
    ensure('DEV46_ROW_AND_NUISANCE_CORRECTION_OVERLAPS_SPATIAL_OR_SENSOR_REPLACEMENTS' in current.get('not_added_as_independent_TV_terms',[]),'unjustified double count')
    ensure('SOURCE_SEQUENTIAL_FILTER_OUTPUT_TO_INDEXED_SKELETON' in current.get('remaining_gates',[]) and 'CONTINUOUS_BETA_Q2_TRUNCATION_ERROR' in current.get('remaining_gates',[]),'missing numerical caveat')
    return {'schema':'FFBBP_B017_BUILD3H_INDEPENDENT_REVIEW_V1','decision':'PASS_SCOPED_ONLY',
            'reviewed_cases':summaries,'source_evidence_digests_pinned':len(HASHES),
            'all_hybrid_laws_on_single_indexed_counting_measure':True,
            'continuous_beta_accuracy':False,'executable_sequential_filter_accuracy':False,
            'github_or_lean_used':False}

if __name__=='__main__':
    root=Path(sys.argv[1])
    review=audit(root,sys.argv[2] if len(sys.argv)>2 else None)
    print(json.dumps(review,sort_keys=True))
