"""D24BG two-case source-conditional producer (run cases as separate processes).

Do not claim combined output until both case-specific invocations complete.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.d24bg_joint_child_simplex import certify,PARENT_CERTS,Refusal

def run(source:Path,case:str,output:Path):
    if case not in PARENT_CERTS:raise Refusal('unapproved case')
    doc=certify(source,case)
    output.mkdir(parents=True,exist_ok=True)
    path=output/(case+'.D24BG_CERT.json')
    path.write_text(json.dumps(doc,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(path,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--case',choices=tuple(PARENT_CERTS),required=True)
    a=p.parse_args();run(a.source,a.case,a.output)
