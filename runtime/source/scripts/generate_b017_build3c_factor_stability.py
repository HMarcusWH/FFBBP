#!/usr/bin/env python3
"""Recreate exact-rational Build 3C evidence (not a floating-point certificate)."""
from __future__ import annotations
from pathlib import Path
import hashlib,json,sys
from ffbbp.b017_build3c_factor_stability import certified_factor_stability

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
def dump(path,obj):
    path.write_bytes((json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode())
def run(root:Path,output:Path):
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    output.mkdir(parents=True,exist_ok=True)
    records=[]
    for case in CASES:
        obj=certified_factor_stability(proto,case,replay_beta=True)
        name=case+'_build3c_quantile_to_factor_stability.json';target=output/name
        dump(target,obj)
        records.append({'case_id':case,'file':name,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
                        'indexed_path_TV_quantile_only_upper_exact':obj['indexed_finite_q2_posterior_TV_quantile_only_upper_exact']})
    idx={'schema':'FFBBP_B017_BUILD3C_EVIDENCE_INDEX_V1',
         'handling':'PRIVATE','claim':'SOFT_ONLY','source_dev42_archive_sha256':'58eb5bdebeff6d71bd5efa601f9bb6e34446f7642df5bec0ed3ba5c14af0cf12',
         'cases':records,'proof_scope':'ONLY_Q2_QUANTILE_TO_EXACT_REAL_FACTOR_STABILITY',
         'binary64_exp_softmax_and_gaussian_numeric_error_certified':False,
         'continuous_Beta_quadrature_error_certified':False,
         'global_joint_posterior_accuracy_established':False,
         'operational_authorization':False}
    dump(output/'BUILD3C_EVIDENCE_INDEX.json',idx)
    return records
if __name__=='__main__':
    base=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
    out=Path(sys.argv[2] if len(sys.argv)>2 else base/'evidence/b017_build3c_stage').resolve()
    print(json.dumps(run(base,out),sort_keys=True))
