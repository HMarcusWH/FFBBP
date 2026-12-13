"""Independent, pinned D24AS report verification; no importing new producer."""
from pathlib import Path
import argparse,json
from tools.verify_d24as_independent import review
from ffbbp.d24ar_global_envelope import PROTOCOL_SHA

def main():
 p=argparse.ArgumentParser();p.add_argument('--protocol',type=Path,default=Path('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'))
 p.add_argument('--d24ar-dir',type=Path,default=Path('evidence/d24ar_global_envelope'))
 p.add_argument('--indexed-dir',type=Path,default=Path('evidence/b017_build3i3_indexed_q2'))
 p.add_argument('--pointwise',type=Path,default=Path('evidence/d24aq_continuous_beta_pointwise/D24AQ_C06_C08_ORIGINAL_SOURCE_POINTWISE_WITNESS.json'))
 p.add_argument('--evidence',type=Path,default=Path('evidence/d24as_field_site'))
 p.add_argument('--out',type=Path,required=True);args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
 for case in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'):
  original=json.loads((args.evidence/(case+'.D24AS_CONDITIONAL.json')).read_text())
  v=review(original,args.protocol,args.d24ar_dir,args.indexed_dir,args.pointwise)
  (args.out/(case+'.INDEPENDENT_REVIEW.json')).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
  print(case,v['result'],float(__import__('fractions').Fraction(v['count_posterior_TV_upper_exact'])))
if __name__=='__main__':main()
