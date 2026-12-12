"""Reproduce D24AV restricted source-conditional C06/C08 certificates."""
from pathlib import Path
import argparse,hashlib,json
from ffbbp.d24av_survivor_parent_quarter import certify,CASES,survivor_axis0_half_cdf_at_parent_quarter
from tools.verify_d24av_independent import review

def save(path,obj):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 raw=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
 path.write_bytes(raw);return hashlib.sha256(raw).hexdigest()

def run(source,out):
 root=Path(source);out=Path(out)
 protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 witness={'parent_u_1_4':[str(x) for x in survivor_axis0_half_cdf_at_parent_quarter(1)],
          'parent_u_3_4':[str(x) for x in survivor_axis0_half_cdf_at_parent_quarter(3)]}
 save(out/'PARENT_BETA_CDF_1024_GRID.json',witness)
 for case in CASES:
  print('START',case,flush=True)
  cert=certify(protocol,case,root)
  sha=save(out/(case+'.D24AV_CERT.json'),cert)
  reviewed=review(cert,protocol,root,witness)
  rh=save(out/(case+'.INDEPENDENT_REVIEW.json'),reviewed)
  from fractions import Fraction as F
  print('DONE',case,'TV',float(F(cert['D24AV_count_TV_upper_exact'])),'cert',sha,'review',rh,flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output',type=Path,required=True)
 args=p.parse_args();run(args.source,args.output)
