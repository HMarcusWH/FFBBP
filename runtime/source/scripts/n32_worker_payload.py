"""Unprivileged N32 N29 posterior computation from a PUBLIC synthetic case snapshot.
Does not open the N31 journal, source keys or evaluator truth. Parent audits result.
"""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as n30
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit(2)
    case=json.loads(Path(sys.argv[1]).read_text())
    report,joint=n29.run(case)
    print(json.dumps({'schema':'N32_UNPRIVILEGED_N29_POSTERIOR_V1','case_sha256':case['case_sha256'],
        'joint_sha256':n30.RevisionJournal._joint_digest(joint),'report_sha256':n30.digest(report),
        'entries':len(joint),'claim':'SOFT_ONLY'},sort_keys=True))
