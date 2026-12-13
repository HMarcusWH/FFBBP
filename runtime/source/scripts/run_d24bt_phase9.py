"""Deterministically regenerate exact original source-conditional history ledger."""
from pathlib import Path
import argparse,json
from ffbbp.d24bt_phase9_history_normalizer import certify,CASES,canonical
from tools.verify_d24bt_phase9_independent import independent_review

def generate(root,out):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rec=[]
    for case in CASES:
        c=certify(root,case)
        r=independent_review(root,case,c)
        for suffix,obj in [('CERT',c),('INDEPENDENT_REVIEW',r)]:
            path=out/(case+'.D24BT_PHASE9_'+suffix+'.json')
            path.write_bytes(canonical(obj))
        rec.append({'case':case,'evidence_floor':c['common_evidence_lower_decimal'],
          'evidence_upper':c['common_evidence_upper_decimal'],
          'historical_count_TV_nearest_display':c['historical_nominal_TV_decimal_display'],
          'corrected_outward_17dp_TV_upper':c['corrected_outward_17dp_TV_decimal_upper'],
          'exact_history_partition_10':True,'independent_vertices':r['independently_enumerated_history_box_vertices'],
          'tightening':False})
    summary={'schema':'FFBBP_D24BT_PHASE9_PRIVATE_RECOMPOSITION_SUMMARY_V1',
       'classification':'PRIVATE','claim':'SOFT_ONLY',
       'original_source_cases':len(CASES),
       'positive_source_conditional_common_evidence_for_both_cases':True,
       'inherited_original_history_factor_inclusion_reproved':False,
       'source_model_history_count_per_case':10,
       'number_independent_history_interval_vertices_per_case':1024,
       'sharp_box_relaxation_upper_rederived_not_improved':True,
       'historical_nominal_decimal_lower_than_exact_upper_for_both_cases':True,
       'corrected_decimal_display_uses_exact_rational_ceiling':True,
       'newly_integrated_ten_source_history_factors':False,
       'original_full_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
       'native_libm_SciPy_fsum_betaincinv_certified':False,
       'claim_promotions':0,'public_or_operational_release':False,'cases':rec}
    (out/'D24BT_PHASE9_SCOPED_SUMMARY.json').write_bytes(canonical(summary))
    return rec
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    arg=p.parse_args();print(json.dumps(generate(arg.root,arg.output),indent=2))
