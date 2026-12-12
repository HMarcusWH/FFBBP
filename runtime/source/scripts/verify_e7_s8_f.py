#!/usr/bin/env python3
"""Run the exact, scope-limited S8-F envelope examples; no physical inference."""
import json,argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_s8_f_parameter_envelope import emit_report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--scenario',required=True);parser.add_argument('--out',required=True)
    args=parser.parse_args()
    payload=json.loads(Path(args.scenario).read_text())
    result=emit_report(payload)
    dest=Path(args.out);dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print('PASS',result['schema'],result['robust_evidence_order_only'],result['number_of_subboxes'])
if __name__=='__main__':main()
