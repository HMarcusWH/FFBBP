"""Produce D24BO exact-real interval witnesses from pinned original source."""
from pathlib import Path
import argparse,hashlib,json
from ffbbp.d24bo_uniform_beta_gamma import CASES,execute_case,save,SCHEMA,TV

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    digests={}
    for case in CASES:
        f=out/(case+'.D24BO_CERT.json');save(f,execute_case(a.source,case));digests[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
    summary={'schema':'FFBBP_D24BO_UNIFORM_GAMMA_SCOPED_SUMMARY_V1',
       'claim':'SOFT_ONLY','classification':'PRIVATE','case_count':2,'cells_per_case':64,
       'uniform_mathematical_cell_proof':True,'uniform_native_lgamma_log1p_accuracy_proof':False,
       'exact_real_normalizer_method':'SHIFTED_STIRLING_LOGGAMMA_PLUS_LOG_BETA_CONCAVITY',
       'child_window':'INTERIOR_QUARTERS_ONLY','parent_grid':'SIXTEENTHS',
       'original_C06_C08_TV_unchanged':TV,'whole_history_numeric_rounding_certified':False,
       'original_B001_B068_new_full_acceptances':0,'native_gamma_probe_shape_samples_per_case':35,
       'finite_diagnostic_ulp_not_global_bound':True,
       'real_source_rights_calibration_operational_authority':False,
       'witness_sha256':digests}
    save(out/'D24BO_SCOPED_SUMMARY.json',summary)
    print(json.dumps({'case_count':2,'cell_count':128,'witness_sha256':digests},sort_keys=True))
if __name__=='__main__':main()
