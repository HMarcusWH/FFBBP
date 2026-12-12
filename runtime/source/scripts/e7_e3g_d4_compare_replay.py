"""Compare D4 full numeric q2 replay scientific fields without metadata sleight.

`research_runtime_seconds` is excluded as nondeterministic timing. A single
historical label-only development transition from Q2 to Q1_Q2 is declared
explicitly; everything else, including all model/observation identifiers,
state counts, probabilities, source flags, numbers and decisions must match.
"""
from __future__ import annotations
import json,sys,hashlib
from pathlib import Path

OLD='FFBBP_E7_E3G_D4_TWO_EPOCH_STREAMED_Q2_RESEARCH_V1'
NEW='FFBBP_E7_E3G_D4_TWO_EPOCH_STREAMED_Q1_Q2_RESEARCH_V1'

def canonical(r):
    if not isinstance(r,dict) or r.get('schema')!='FFBBP_E7_E3G_D4_RESEARCH_RESULT_V1':
        raise ValueError('D4 research report required')
    a=json.loads(json.dumps(r))
    if a.get('claim')!='SOFT_ONLY' or a.get('decision')!='ABSTAIN':
        raise ValueError('scientific claim unexpectedly promoted')
    a.pop('research_runtime_seconds',None)
    q=a.get('numeric_T2')
    if not isinstance(q,dict):raise ValueError('complete forward result required')
    if q.get('q')!=2 or q.get('schema') not in (OLD,NEW):
        raise ValueError('unrecognized numeric q2 schema')
    q['schema']=NEW
    return a

def compare(a,b):
    left=canonical(a);right=canonical(b)
    ls=json.dumps(left,sort_keys=True,separators=(',',':'))
    rs=json.dumps(right,sort_keys=True,separators=(',',':'))
    if ls!=rs:
        raise ValueError('scientific D4 source/cold result mismatch; no tolerant metrics or retuning')
    return hashlib.sha256(ls.encode()).hexdigest()

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: compare frozen_source.json cold_replay.json')
    x=json.loads(Path(sys.argv[1]).read_text());y=json.loads(Path(sys.argv[2]).read_text())
    print('PASS scientific field parity; timing omitted, one declared schema-label alias:',compare(x,y))
