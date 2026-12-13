"""Deterministic D24BN producer entrypoint: no network or external data."""
import argparse,sys,json
from pathlib import Path
from ffbbp.d24bn_multi_origin_float_audit import execute_case,CASES
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
for case in CASES:
 d=execute_case(a.source,case)
 z=a.output/(case+'.D24BN_CERT.json');z.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
 print(case,'worlds',d['case_fixed_worlds'],'log_probes',len(d['math_log_log1p_lgamma_native_argument_probes']))
