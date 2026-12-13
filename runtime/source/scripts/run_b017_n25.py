"""Produce or independently verify the private N25 continuum-normalization witness."""
from pathlib import Path
import argparse,json
from ffbbp.b017_n25_normalized_continuum import produce,canonical
from tools.verify_b017_n25_independent import review

def main():
 a=argparse.ArgumentParser()
 a.add_argument('--root',required=True)
 a.add_argument('--cert',required=True)
 a.add_argument('--review',required=True)
 args=a.parse_args()
 root=Path(args.root)
 c=Path(args.cert); r=Path(args.review)
 c.write_bytes(canonical(produce(root)))
 r.write_bytes(canonical(review(root,c)))
 print(json.dumps({'result':'PASS_SCOPED_ONLY','certificate':str(c),'independent_review':str(r)},sort_keys=True))
if __name__=='__main__':main()
