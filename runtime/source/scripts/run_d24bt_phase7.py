"""Deterministic original k2/s2 joint-measure enclosure and independent review."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.d24bt_phase7_two_survivor_measure import CASES,canon,certify
from tools.verify_d24bt_phase7_independent import independent_audit

def build(root,out):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    cases={}
    for case in CASES:
        cert=certify(root,case)
        cpath=out/f'{case}.D24BT_PHASE7_CERT.json'
        cpath.write_bytes(canon(cert))
        review=independent_audit(root,case,cert)
        if review['status']!='PASS_SCOPED_ONLY':raise ValueError('mathematics review did not pass')
        rpath=out/f'{case}.D24BT_PHASE7_INDEPENDENT_REVIEW.json'
        rpath.write_bytes(canon(review))
        cases[case]={'history_bounds':cert['all_W_integrated_history_mass'],
                     'paths':cert['history_k2_s2_discrete_paths'],
                     'subevent_positive_lower':cert['source_dependent_selected_Beta_sub_event']['joint_positive_subevent_mass']['lower_exact'],
                     'review':review['status']}
    summary={'schema':'FFBBP_D24BT_PHASE7_SCOPED_SUMMARY_V1',
             'date':'2026-10-26','classification':'PRIVATE','claim':'SOFT_ONLY',
             'original_native_history_gate':'NUMERIC_INCONCLUSIVE',
             'all_W_k2_s2_history_discrete_path_integration':True,
             'full_dependent_Beta_CDF_quadrature_for_all_paths':False,
             'complete_ten_history_posterior_or_native_error_certified':False,
             'original_B001_B068_full_acceptances':0,
             'case_evidence':cases}
    (out/'D24BT_PHASE7_SCOPED_SUMMARY.json').write_bytes(canon(summary))
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
    a=p.parse_args()
    print(json.dumps(build(a.root,a.out),sort_keys=True,indent=2))
