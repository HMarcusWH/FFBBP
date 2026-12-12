"""Produce D24BP controlled numerical reference certificates from pinned source."""
import argparse
from pathlib import Path
from ffbbp.d24bp_controlled_beta import CASES,controlled_case,write

def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--output',required=True);args=a.parse_args()
    for case in CASES:
        record=controlled_case(Path(args.source),case)
        path=Path(args.output)/(case+'.D24BP_CERT.json')
        write(path,record)
        print(case,record['source_pointwise_survivor_samples'])
if __name__=='__main__':main()
