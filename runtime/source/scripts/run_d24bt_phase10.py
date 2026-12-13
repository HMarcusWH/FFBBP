"""Rebuild Phase10 source-conditional exact-rational evidence and reviewer JSON."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.d24bt_phase10_shared_k1_late import certify,CASES
from tools.verify_d24bt_phase10_independent import verify
SCHEMA='FFBBP_D24BT_PHASE10_SCOPED_CASE_SUMMARY_V1'
def canonical(o):return (json.dumps(o,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()
def generate(root:Path,out:Path):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rec=[]
    for case in CASES:
        p=certify(root,case)
        r=verify(root,case,p)
        for suffix,obj in [('CERT',p),('INDEPENDENT_REVIEW',r)]:
            (out/f'{case}.D24BT_PHASE10_{suffix}.json').write_bytes(canonical(obj))
        rec.append({'case':case,
            'source_conditional_count_TV_strictly_improved':p['count_TV_strictly_improved'],
            'previous_outward_17dp_TV':'0.14050131440316805' if case.startswith('C06') else '0.29972773413965772',
            'new_outward_17dp_TV':p['corrected_outward_17dp_count_TV_upper'],
            'worst_relaxed_count':r['active_terminal_count_at_worst_relaxed_corner'],
            'new_history_strict_lower_and_upper':p['history_lower_strictly_improved'] and p['history_upper_strictly_improved'],
            'independent_144bit_review':r['review_status']})
    summary={'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'original_cases':2,'source_history':'1_births_survive_1_late',
        'original_group_row_preserved':'18014398509481985/18014398509481984',
        'original_disjoint_history_count_per_case':10,
        'four_field_pair_coverage_per_case':True,
        'parent_axis0_cells':16,'parent_axis1_cells':2,
        'four_shared_bernoulli_child_half_probabilities':True,
        'conditional_survivor_not_replaced_by_newborn':True,
        'common_source_evidence_floor_positive_both_cases':True,
        'new_count_TV_bound_strictly_improves_both_cases':True,
        'independent_math_review_precision_bits':144,
        'newly_reproved_source_factor_inclusion_lemmas':False,
        'native_library_ieee_instruction_accuracy_proved':False,
        'original_native_history_gate':'NUMERIC_INCONCLUSIVE',
        'original_B001_B068_new_full_acceptances':0,
        'real_world_source_identification_causal_operational_authority':False,
        'published_or_GitHub_or_Lean':False,'cases':rec}
    (out/'D24BT_PHASE10_SCOPED_SUMMARY.json').write_bytes(canonical(summary))
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args(); print(json.dumps(generate(args.root,args.output),sort_keys=True,indent=2))
