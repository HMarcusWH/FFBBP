"""D24AS source-scoped sealed certificate generator. PRIVATE / SOFT_ONLY."""
from pathlib import Path
import argparse,json
from ffbbp.d24as_field_site_envelope import compute,ALLOWED

def main():
 p=argparse.ArgumentParser();p.add_argument('--protocol',type=Path,default=Path('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'))
 p.add_argument('--d24ar-dir',type=Path,default=Path('evidence/d24ar_global_envelope'))
 p.add_argument('--indexed-dir',type=Path,default=Path('evidence/b017_build3i3_indexed_q2'))
 p.add_argument('--pointwise',type=Path,default=Path('evidence/d24aq_continuous_beta_pointwise/D24AQ_C06_C08_ORIGINAL_SOURCE_POINTWISE_WITNESS.json'))
 p.add_argument('--out',type=Path,required=True);args=p.parse_args()
 args.out.mkdir(parents=True,exist_ok=True)
 for case in ALLOWED:
  c=compute(args.protocol,case,args.d24ar_dir,args.indexed_dir,args.pointwise)
  dest=args.out/(case+'.D24AS_CONDITIONAL.json')
  dest.write_text(json.dumps(c,sort_keys=True,indent=2)+'\n')
  print(case,'global_evidence',float(__import__('fractions').Fraction(c['source_evidence_lower_exact'])),float(__import__('fractions').Fraction(c['source_evidence_upper_exact'])), 'count_TV',c['D24AS_source_count_TV_upper_outward_12dp'],'->',dest)
if __name__=='__main__':main()
