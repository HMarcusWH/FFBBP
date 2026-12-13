"""B017 Build 3H: a typed, source-pinned q2 indexed-law telescoping certificate.

PRIVATE / SOFT_ONLY. A mathematical comparison of *indexed two-epoch path
skeletons*, not the sequential floating filtering routine, continuous W TV,
or real-world physical inference. ALL error bounds are exact rational.

The endpoint retains the inherited frozen dyadic field and extent coefficients;
those coefficients are not claimed exactly generated from a more fundamental
continuous physical model. The entire calculation applies only to C06/C08.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json

from .common import Refusal

SCHEMA = 'FFBBP_B017_BUILD3H_TYPED_COMMON_INDEX_LAW_V1'
PARENT_SHA = 'd403abcdb37baacb6864baffcf95f91def76ba2d2bb06b34dd998ca9c24b1abf'
PROTOCOL = 'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
MODEL = 'cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE = '4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
OBS = {
 'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
 'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161',
}
EVIDENCE_HASHES = {
 'evidence/b017_build3c_stage/C06_B1_unavailable_unscheduled_build3c_quantile_to_factor_stability.json':'7017c91c1413f922a6d05e0b54b3266bce36a7424fb2342707b4cf0d07360d2c',
 'evidence/b017_build3c_stage/C08_B1_shift_minus025_build3c_quantile_to_factor_stability.json':'5751d0037e0c0da16efd28333ad3485c0d718f46871bc9fb544135f6dbf0887e',
 'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json':'9a47dca503c37cb1468caeb02f48d5830f7e0269b72ab63be531edb4d8ca1caa',
 'evidence/b017_build3g_stage/BUILD3G_POP_GROUP_PRIMITIVES.json':'f3a78c9bc8486842d1ea2c8430911ced7eb775a4a051dd8989c382a2d5d8e3b1',
 'evidence/b017_build3g2_stage/BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json':'e076ee65e61a0c8a83a46d9cacb5234ba056eb0df71810aa88d1b1d16eca71ae',
 'evidence/b017_build3g3_stage/BUILD3G3_FULL_SPATIAL_AND_ASSEMBLY.json':'51c35b3d396509d8f86bfbea9ee0b487ed042aa0726b9920d007f2ed88f6b7e2',
 'evidence/b017_build3b_stage/BUILD3B_EVIDENCE_INDEX.json':'03ca1f9fb21515b4683062cd052675ab18acc342d184ebae94a2fc5998c663ab',
}
STRUCTURE_HASHES = {
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
}
PATH_COUNT=1153156
PARENTS=1058
INDEX_SPACE='FROZEN_B017_TWO_EPOCH_Q2_BRANCH_INDEX_PATHS'
MEASURE='COUNTING_MEASURE_ON_FIXED_DISCRETE_BRANCH_INDICES'
METRIC='TOTAL_VARIATION_OF_NORMALIZED_POSITIVE_MASS_ON_COMMON_BRANCH_INDEX_SPACE'


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')


def rat(v):
    if not isinstance(v,str) or len(v)>5000:
        raise Refusal('expected bounded rational text')
    try: x=F(v)
    except (ValueError,ZeroDivisionError,OverflowError) as exc:
        raise Refusal('invalid rational') from exc
    if x.numerator.bit_length()>24000 or x.denominator.bit_length()>24000:
        raise Refusal('unbounded rational input')
    return x


def upward(x,digits=18):
    if x<0:raise Refusal('negative TV budget')
    n=(-(-(x.numerator*10**digits)//x.denominator))
    return f'{n//10**digits}.{n%10**digits:0{digits}d}'


def _read(root,relative,expected):
    p=Path(root)/relative
    if not p.is_file():raise Refusal('missing certified inherited source '+relative)
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise Refusal('source or evidence digest drift '+relative)
    try:
        def unique(pairs):
            out={}
            for k,v in pairs:
                if k in out:raise Refusal('duplicate upstream evidence JSON key')
                out[k]=v
            return out
        doc=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(Refusal('nonfinite JSON')))
    except (UnicodeDecodeError,json.JSONDecodeError) as exc:
        raise Refusal('invalid upstream JSON') from exc
    if raw!=canonical(doc):raise Refusal('noncanonical anchored JSON')
    return doc


def _check(cond,reason):
    if not cond: raise Refusal(reason)


def normalized_ratio_tv(lower:F,upper:F)->F:
    """For positive unnormalized Q/P in [lower,upper], normalized TV ≤ (U-L)/(2L)."""
    if not (F(0)<lower<=upper):raise Refusal('inconsistent positive common support')
    return (upper-lower)/(2*lower)


def produce(root:Path|str)->dict:
    """Compute a conservative *typed* posterior bound, not a runtime result."""
    root=Path(root)
    for name,hash_value in STRUCTURE_HASHES.items():
        src=root/name
        if not src.is_file() or sha256(src.read_bytes()).hexdigest()!=hash_value:
            raise Refusal('frozen mathematical source law changed '+name)
    _check(sha256((root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()).hexdigest()==PROTOCOL,'protocol change')
    cert={name:_read(root,name,sha) for name,sha in EVIDENCE_HASHES.items()}
    get=lambda stage: next(v for k,v in cert.items() if f'/{stage}/' in k)
    dyad=get('b017_build3e_stage'); pg=get('b017_build3g_stage');em=get('b017_build3g2_stage'); spatial=get('b017_build3g3_stage')
    _check(dyad.get('path_count')==PATH_COUNT and dyad.get('claim')=='SOFT_ONLY' and not dyad.get('complete_source_binary64_accuracy_established',True),'source path audit not identical')
    _check(spatial.get('full_support_covered') is True and spatial.get('source_conditional_arcs_covered')==PATH_COUNT and spatial.get('source_conditional_parent_rows_covered')==PARENTS and spatial.get('source_initial_and_conditional_rows_covered')==PARENTS+1 and spatial.get('distinct_spatial_contexts_all_support')==4818, 'incomplete spatial support')
    _check(pg.get('reviewed_population_parent_rows')==PARENTS+1 and pg.get('reviewed_population_events')==4233 and pg.get('reviewed_group_event_outcomes')==5292,'population/group support drift')
    _check(pg.get('hybrid_intermediate_is_actual_source_K_p0') is False,'PG source comparison illegally promoted')
    _check(em.get('complete_emission_signature_support_checked') is True and em.get('all_spatial_source_rows_certified_by_this_build') is False,'emission certification scope drift')
    _check(spatial.get('emission_source_factor_error_included') is False,'overlapping spatial/emission certificate')
    _check(dyad.get('source_protocol_sha256')==PROTOCOL and pg.get('source_protocol_sha256')==PROTOCOL and spatial.get('protocol_sha256')==PROTOCOL and em.get('protocol_sha256')==PROTOCOL,'upstream protocol mismatch')
    for doc in (pg,em,spatial):
        _check(doc.get('model_sha256')==MODEL and doc.get('profile_sha256')==PROFILE,'model/profile identity conflict')
        _check(doc.get('claim')=='SOFT_ONLY' and doc.get('github_or_lean_used') is False,'unsupported provenance claim')
    _check(pg.get('case_observation_sha256')==OBS and spatial.get('cases_sha256')==OBS and em.get('case_observations_sha256')==OBS,'C06/C08 observation mismatch')
    _check(spatial.get('frozen_dev48_sha256')=='43c5dd4d692d76bc11da53a41a3fea85710debe96c76d9a269dc68703eb19c43','dev49 antecedent changed')
    for case in dyad.get('cases',[]):
        _check(case.get('observation_sha256')==OBS.get(case.get('case_id')) and case.get('indexed_path_arcs')==PATH_COUNT,'source emitted-factor case altered')
    _check(len(dyad.get('cases',[]))==2 and len(em.get('emission_rows',[]))==3,'inconsistent case/signature coverage')

    # Build 3G-3: already proven positive common-index path ratios of
    # issued initial/conditional rows to exact-factor assembly+real spatial.
    spatial_low=rat(spatial['two_epoch_hybrid_unnormalized_mass_ratio_lower_exact'])
    spatial_high=rat(spatial['two_epoch_hybrid_unnormalized_mass_ratio_upper_exact'])
    a=rat(spatial['exact_assembly_ratio_min']);b=rat(spatial['exact_assembly_ratio_max'])
    c=rat(spatial['spatial_exact_real_ratio_min']);d=rat(spatial['spatial_exact_real_ratio_max'])
    _check(spatial_low==(a*c)**2 and spatial_high==(b*d)**2 and spatial_low>0,'spatial path ratio proof broken')
    _check(normalized_ratio_tv(spatial_low,spatial_high)<=rat(spatial['two_epoch_hybrid_normalized_path_TV_upper_18dp']),'spatial previous bound false')

    # Build 3G: replacement of W-independent positive PG source primitives
    # INSIDE this exact factor sum preserves these termwise ratio endpoints.
    p_low=rat(pg['population_exact_real_to_issued_min_ratio'])
    p_high=rat(pg['population_exact_real_to_issued_max_ratio'])
    g_low=rat(pg['group_exact_real_to_issued_min_ratio'])
    g_high=rat(pg['group_exact_real_to_issued_max_ratio'])
    _check(0<p_low<=1<=p_high and 0<g_low<=1<=g_high,'primitive ratio invalid')
    pg_low=(p_low*g_low)**2; pg_high=(p_high*g_high)**2
    _check(normalized_ratio_tv(pg_low,pg_high)<=rat(pg['two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp']),'PG previous bound false')

    rows=em['emission_rows']
    _check(set((x.get('case_id'),x.get('epoch')) for x in rows)=={('C06_B1_unavailable_unscheduled',0),('C06_B1_unavailable_unscheduled',1),('C08_B1_shift_minus025',1)},'missing/extraneous signature stratum')
    for item in rows:
        _check(item.get('issued_source_signatures')==(546 if item['epoch']==0 else 10914) and item.get('entire_epoch_source_order_covered') is True,'incomplete source-order signature index')
        _check(item.get('includes_marks') is (item['case_id']=='C08_B1_shift_minus025' and item['epoch']==1),'marked sensor semantics mismatched')
    results=[]
    for case_id in sorted(OBS):
        qpath=f'evidence/b017_build3c_stage/{case_id}_build3c_quantile_to_factor_stability.json'
        quantum=cert[qpath]
        _check(quantum.get('comparison_space')=='SAME_Q2_INDEX_HISTORY_WITH_EXACT_REAL_DOWNSTREAM_FACTORS' and quantum.get('case_id')==case_id and quantum.get('observation_sha256')==OBS[case_id] and quantum.get('model_sha256')==MODEL and quantum.get('profile_sha256')==PROFILE and quantum.get('protocol_sha256')==PROTOCOL,'quantile case/metric mismatch')
        _check(quantum.get('original_source_binary64_exp_softmax_gaussian_poisson_error_bounded') is False and quantum.get('full_continuous_vs_atomized_W_TV_small') is False,'quantile proof scope promoted')
        E=rat(quantum['full_indexed_path_log_mass_ratio_abs_bound_exact'])
        _check(0<E<F(1,2),'quantile positive log budget invalid')
        quant_tv=E/(1-2*E)
        _check(quant_tv==rat(quantum['indexed_finite_q2_posterior_TV_quantile_only_upper_exact']),'quantile index-TV formula not identical')
        path=next(x for x in dyad['cases'] if x['case_id']==case_id)
        path_tv=rat(path['all_indexed_paths_TV_upper_exact'])
        _check(0<=path_tv<1 and path.get('source_emitted_factors_treated_as_exact_dyadic_inputs') is True,'path multiplication certificate does not match')
        # Source-issued observations -> exact-real Janossy/Gaussian/Poisson at
        # source-issued W. The bounds are UNIFORM on the source-order signatures,
        # hence valid after changing positive physical-state priors and K.
        emit_low=emit_high=F(1)
        epoch_edges=[]
        for t in (0,1):
            item=next(x for x in rows if x['epoch']==t and (t!=1 or x['case_id']==case_id))
            minimum=rat(item['min_ideal_emission_lower_up_to_grid'])
            eps=rat(item['max_issued_vs_ideal_real_abs_error_exact'])
            _check(0<eps<minimum and minimum<=rat(item['max_ideal_emission_upper_up_to_grid']),'no positive emission ratio bound')
            lo=minimum/(minimum+eps)
            hi=minimum/(minimum-eps)
            emit_low*=lo;emit_high*=hi
            epoch_edges.append({'epoch':t,'case_signature_id':item['case_id'],
                'min_ideal_likelihood_exact':str(minimum),'absolute_error_exact':str(eps),
                'ratio_lower_exact':str(lo),'ratio_upper_exact':str(hi)})
        emit_tv=normalized_ratio_tv(emit_low,emit_high)
        eps_spatial=normalized_ratio_tv(spatial_low,spatial_high)
        eps_pg=normalized_ratio_tv(pg_low,pg_high)
        edges=[
          {'from':'L0_SOURCE_ROUNDED_PATH_SKELETON','to':'L1_EXACT_PRODUCT_OF_SOURCE_ISSUED_FACTORS',
           'method':'DEV45_ALL_PATH_EXACT_DYADIC_PRODUCT_AUDIT','TV_upper_exact':str(path_tv)},
          {'from':'L1_EXACT_PRODUCT_OF_SOURCE_ISSUED_FACTORS','to':'L2_EXACT_FACTOR_ASSEMBLY_REAL_SPATIAL',
           'method':'DEV49_COMPLETE_SPATIAL_AND_ROW_ASSEMBLY_UNNORMALIZED_RATIO',
           'unnormalized_ratio_lower_exact':str(spatial_low),'unnormalized_ratio_upper_exact':str(spatial_high),
           'TV_upper_exact':str(eps_spatial)},
          {'from':'L2_EXACT_FACTOR_ASSEMBLY_REAL_SPATIAL','to':'L3_EXACT_REAL_POPULATION_GROUP',
           'method':'DEV47_ALL_PARENT_PRIMITIVE_POSITIVE_SUM_RATIO_TRANSFER',
           'unnormalized_ratio_lower_exact':str(pg_low),'unnormalized_ratio_upper_exact':str(pg_high),
           'TV_upper_exact':str(eps_pg)},
          {'from':'L3_EXACT_REAL_POPULATION_GROUP','to':'L4_EXACT_REAL_SELECTED_EMISSIONS',
           'method':'DEV48_ALL_SOURCE_ORDER_SIGNATURE_ABSOLUTE_TO_RELATIVE_TRANSPORT',
           'epochs':epoch_edges,
           'unnormalized_ratio_lower_exact':str(emit_low),'unnormalized_ratio_upper_exact':str(emit_high),
           'TV_upper_exact':str(emit_tv)},
          {'from':'L4_EXACT_REAL_SELECTED_EMISSIONS','to':'L5_IDEAL_Q2_BETA_NODES_EXACT_REAL_W_DEPENDENT_OPERATORS',
           'method':'DEV43_UNIFORM_W_LIPSCHITZ_LOG_MASS_AND_DEV42_PARENT_NODE_BRACKETS',
           'TV_upper_exact':str(quant_tv)},
        ]
        total=sum((rat(x['TV_upper_exact']) for x in edges), F(0))
        # Optional composite bound for L1->L4 uses one joint pathwise ratio,
        # avoids assuming an unproved actual-source filtering normalizer.
        combined_low=spatial_low*pg_low*emit_low
        combined_high=spatial_high*pg_high*emit_high
        joint=normalized_ratio_tv(combined_low,combined_high)
        # The interval-derived joint TV ceiling need not be less than the
        # *sum of the separately loose ceilings*, even though the true TVs
        # obey the triangle inequality. Do not mistake bound slack for a
        # violation; the certified end-to-end bound uses the edge sum.
        _check(total<1,'vacuous posterior TV bound')
        results.append({
            'case_id':case_id,'observation_sha256':OBS[case_id],
            'indexed_paths':PATH_COUNT,'five_adjacent_edges':edges,
            'combined_L1_through_L4_ratio_lower_exact':str(combined_low),
            'combined_L1_through_L4_ratio_upper_exact':str(combined_high),
            'combined_L1_through_L4_TV_upper_exact':str(joint),
            'combined_L1_through_L4_TV_upper_outward_18dp':upward(joint),
            'L0_to_L5_indexed_path_TV_upper_exact':str(total),
            'L0_to_L5_indexed_path_TV_upper_outward_18dp':upward(total),
            'normalizer_positive_for_all_intermediate_laws':True,
            'full_W_continuous_TV_bound':False,
            'actual_sequential_float_filter_output_TV_bound':False,
        })
    return {
        'schema':SCHEMA,'claim':'SOFT_ONLY','classification':'PRIVATE',
        'frozen_parent_dev49_sha256':PARENT_SHA,
        'protocol_sha256':PROTOCOL,'model_sha256':MODEL,'profile_sha256':PROFILE,
        'observations_sha256':OBS,'indexed_path_support':INDEX_SPACE,'base_measure':MEASURE,'metric':METRIC,
        'paths':PATH_COUNT,'initial_states':PARENTS,'physical_epochs':2,
        'source_dependency_sha256':{**EVIDENCE_HASHES,**STRUCTURE_HASHES},
        'law_labels':[
          'L0_SOURCE_ROUNDED_PATH_SKELETON','L1_EXACT_PRODUCT_OF_SOURCE_ISSUED_FACTORS',
          'L2_EXACT_FACTOR_ASSEMBLY_REAL_SPATIAL','L3_EXACT_REAL_POPULATION_GROUP',
          'L4_EXACT_REAL_SELECTED_EMISSIONS','L5_IDEAL_Q2_BETA_NODES_EXACT_REAL_W_DEPENDENT_OPERATORS'],
        'positive_branch_support_both_cases':True,
        'issued_field_extent_factors_held_fixed_as_exact_dyadics':True,
        'q2_quadrature_index_weights_fixed':True,
        'response_beta_nodes_replaced_only_in_last_edge':True,
        'final_comparison_is_actual_sequential_binary64_filter':False,
        'source_Gibbs_field_extent_generation_fully_certified':False,
        'continuous_beta_quadrature_accuracy_certified':False,
        'continuous_W_total_variation_accuracy_certified':False,
        'operational_or_source_attribution_authorized':False,
        'github_or_lean_used':False,
        'case_results':results,
        'not_added_as_independent_TV_terms':['DEV44_LOCAL_BINARY64_SAMPLE_ONLY',
            'DEV46_ROW_AND_NUISANCE_CORRECTION_OVERLAPS_SPATIAL_OR_SENSOR_REPLACEMENTS',
            'DEV48_FIXED_K_EMISSION_POSTERIOR_TV_REPLACED_BY_UNIFORM_SIGNATURE_RATIO',
            'DEV47_SOURCE_K_DIRECT_BOUND_NOT_ASSERTED'],
        'remaining_gates':['SOURCE_SEQUENTIAL_FILTER_OUTPUT_TO_INDEXED_SKELETON',
            'FROZEN_FIELD_EXTENT_UPSTREAM_GENERATION_VERSUS_MATHEMATICAL_COEFFICIENTS',
            'CONTINUOUS_BETA_Q2_TRUNCATION_ERROR',
            'REAL_WORLD_CALIBRATION_PRIVACY_SECURITY_AND_OPERATIONAL_QUALIFICATION',
            'H_G_C_O_ENGINE_AND_WORKER_INTEGRATION',
            'FINAL_GITHUB_AND_LEAN_AFTER_FULL_SOFTWARE_TESTING'],
    }
