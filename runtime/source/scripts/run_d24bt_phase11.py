"""Produce exact D24BT Phase11 source certificates and independent 144bit reviews."""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from ffbbp.d24bt_phase11_shared_survivor import certify
from tools.verify_d24bt_phase11_independent import verify

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

def canonical(d):return (json.dumps(d,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()

def generate(root:Path,out:Path):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    digests={};results={}
    for case in CASES:
        result=certify(root,case,16)
        review=verify(root,case,result)
        if review['review_status']!='PASS_SCOPED_ONLY' or review['independent_count_TV_upper_exact']!=result['new_source_conditional_count_TV_upper_exact']:
            raise ValueError('independent case review disagreement')
        results[case]={
            'new_TV_upper_strict_decimal':result['corrected_outward_17dp_TV_upper'],
            'prior_TV_upper_exact':result['prior_phase10_count_TV_upper_exact'],
            'new_TV_upper_exact':result['new_source_conditional_count_TV_upper_exact'],
            'history_mass_intersection_exact':result['intersected_mass_interval_exact'],
            'active_count':result['active_count'],'active_endpoint':result['active_endpoint'],
            'parent_grid_16x16':True,'source_history_target':'1_births_survive_no_late',
            'source_history_both_ends_strictly_tightened':result['lower_strictly_improved'] and result['upper_strictly_improved'],
            'source_TV_strictly_tightened':result['count_TV_strictly_improved'],
        }
        for suffix,data in (('CERT',result),('INDEPENDENT_REVIEW',review)):
            name=f'{case}.D24BT_PHASE11_{suffix}.json'
            blob=canonical(data)
            (out/name).write_bytes(blob)
            digests[name]=hashlib.sha256(blob).hexdigest()
    summary={
       'schema':'FFBBP_D24BT_PHASE11_SCOPED_SUMMARY_V1',
       'classification':'PRIVATE','claim':'SOFT_ONLY',
       'original_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
       'target_history':'1_births_survive_no_late',
       'original_cases':results,'independent_reviews_passed':2,
       'shared_conditional_child_axes':2,'global_probability_vertices':4,
       'parent_grid_per_axis':16,'parent_grid_joint_cells':256,
       'original_raw_group_row_exact':'18014398509481985/18014398509481984',
       'source_factor_lemmas_inherited_without_full_executable_semantic_proof':True,
       'entire_source_ten_history_W_joint_posterior_proved':False,
       'original_native_SciPy_betaincinv_math_fsum_libm_rounding_proved':False,
       'old_B001_B068_new_full_acceptances':0,
       'real_world_security_causality_actor_or_operational_authority':False,
       'no_github_lean_or_publication':True,
       'per_case_certificate_sha256':digests,
    }
    (out/'D24BT_PHASE11_SCOPED_SUMMARY.json').write_bytes(canonical(summary))
    for name,d in results.items():print(name,d['new_TV_upper_strict_decimal'],'history',*[float(__import__('fractions').Fraction(x)) for x in d['history_mass_intersection_exact']])
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',default='.')
    p.add_argument('--out',default='evidence/d24bt_phase11')
    a=p.parse_args();generate(Path(a.root),Path(a.out))
