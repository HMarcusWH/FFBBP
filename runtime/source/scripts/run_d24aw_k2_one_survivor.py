"""D24AW separate source-conditional C06/C08 k2 one-survivor reproduction."""
from pathlib import Path
import argparse,hashlib,json,sys,subprocess,os
from fractions import Fraction as Q
from ffbbp.d24aw_k2_one_survivor import certify,CASES
from tools.verify_d24aw_independent import review

def save(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
 data=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
 p.write_bytes(data)
 return hashlib.sha256(data).hexdigest()

def run(source,output,cases=CASES):
 root=Path(source);out=Path(output)
 protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 for case in cases:
  print('START',case,flush=True)
  cert=certify(protocol,case,root)
  sha=save(out/(case+'.D24AW_CERT.json'),cert)
  independent=review(cert,protocol,root)
  review_sha=save(out/(case+'.INDEPENDENT_REVIEW.json'),independent)
  print('DONE',case,'old',float(Q(cert['D24AV_count_TV_upper_exact'])),
        'new',float(Q(cert['D24AW_count_TV_upper_exact'])),
        'cert_sha',sha,'review_sha',review_sha,flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
 parser.add_argument('--output',type=Path,required=True)
 parser.add_argument('--case',choices=CASES,default=None,
                     help='Single case in one isolated Python process')
 args=parser.parse_args()
 if args.case:
  run(args.source,args.output,(args.case,))
 else:
  # Avoid cross-case memory/cache accumulation from thousand-bit rational
  # bounds. Each original frozen observation runs in a fresh child process.
  for case in CASES:
   subprocess.run([sys.executable,str(Path(__file__).resolve()),
     '--source',str(args.source),'--output',str(args.output),'--case',case],check=True,
     env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})

