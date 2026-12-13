"""Emit D24AR source-locked C06/C08 global analytic interval witnesses."""
import argparse,json,hashlib
from pathlib import Path
from ffbbp.d24ar_global_envelope import compute,apply_exact_q2_count_comparison

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

def run(protocol,output,q2dir=None):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        result=compute(protocol,case)
        if q2dir is not None:
            result=apply_exact_q2_count_comparison(result,Path(q2dir)/(case+'.indexed_q2_manifest.json'))
        p=out/(case+'.D24AR_GLOBAL.json')
        p.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
        print(case,'global evidence',*[result[k] for k in ('global_continuous_evidence_lower_exact','global_continuous_evidence_upper_exact')],p)
    return [str(out/(x+'.D24AR_GLOBAL.json')) for x in CASES]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--protocol',required=True);ap.add_argument('--output',required=True);ap.add_argument('--q2dir');arg=ap.parse_args();run(arg.protocol,arg.output,arg.q2dir)
