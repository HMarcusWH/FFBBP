"""Reproduce scoped original D24R k2/two-survivor certificate one case at a time.

Usage: PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python -B scripts/run_d24ax_tensor.py --source . --output /tmp/d24ax --case C08_B1_shift_minus025
"""
import argparse,hashlib,json,subprocess,sys,os
from pathlib import Path
from ffbbp.d24ax_two_survivor_tensor import certify,CASES
from tools.verify_d24ax_independent import review

def save(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
    p.write_bytes(data)
    return hashlib.sha256(data).hexdigest()

def run(source,output,cases):
    source,output=Path(source),Path(output)
    protocol=source/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    for case in cases:
        print('BEGIN D24AX',case,flush=True)
        cert=certify(protocol,case,source)
        from fractions import Fraction as Q
        reviewer=review(cert,protocol,source)
        c=save(output/(case+'.D24AX_CERT.json'),cert)
        r=save(output/(case+'.INDEPENDENT_REVIEW.json'),reviewer)
        print('PASS D24AX',case,'TV upper old',float(Q(cert['D24AW_count_TV_upper_exact'])),
          'new',float(Q(cert['D24AX_count_TV_upper_exact'])),
          'two-survivor history refined',cert['two_survivor_history_refinement'][0]['strictly_improved'],
          'cert_sha',c,'review_sha',r,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--case',choices=CASES,default=None)
    args=p.parse_args()
    if args.case:
        run(args.source,args.output,(args.case,))
    else:
        for case in CASES:
            subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),
               '--source',str(args.source),'--output',str(args.output),'--case',case],check=True,
               env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
