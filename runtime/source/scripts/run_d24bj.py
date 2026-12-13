"""Regenerate D24BJ bounded evidence; private, deterministic, add-only."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from ffbbp.d24bj_survivor_origin_audit import CASES,run

def write(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',required=True);ap.add_argument('--output',required=True)
    args=ap.parse_args();src=Path(args.source);out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    for name in CASES:
        obj=run(src,name)
        write(out/(name+'.D24BJ_CERT.json'),obj)
        print(name,'survivor paths',len(obj['survivor_point_paths']),'synthetic origin rows',len(obj['synthetic_two_target_two_return']))
if __name__=='__main__':main()
