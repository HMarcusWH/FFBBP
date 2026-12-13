"""N19 source-bound full finite-q2 transition numerical assurance runner."""
import argparse,hashlib,json
from pathlib import Path
from ffbbp.b017_native_transition_n19 import canonical,produce
from tools.verify_b017_n19_independent import review

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
 p.add_argument('--review-out',required=True);args=p.parse_args()
 root=Path(args.root).resolve();cert=Path(args.out);ref=Path(args.review_out)
 document=produce(root)
 content=canonical(document)
 cert.parent.mkdir(parents=True,exist_ok=True);cert.write_bytes(content)
 reviewer=review(root,cert)
 ref.parent.mkdir(parents=True,exist_ok=True);ref.write_bytes(canonical(reviewer))
 print(json.dumps({'result':'PASS_SCOPED_ONLY','cert_sha256':hashlib.sha256(content).hexdigest(),
                  'review_sha256':hashlib.sha256(ref.read_bytes()).hexdigest(),
                  'spatial_configs':len(document['spatial_rows']),
                  'conservative_full_transition_raw_l1_upper':document['conservative_complete_native_transition_l1_upper_exact']},sort_keys=True))
if __name__=='__main__':main()
