"""Complete private synthetic P1/D24BB source-correction/reference campaign.

Example: PYTHONPATH=. python scripts/run_p1_d24bb_integration_campaign.py /tmp/p1_d24bb_run
Only local synthetic source fixture and plain hash-chain are used; NO real source
signing identity or off-host independently controlled root is asserted.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
from time import time
import json,os,sys,sqlite3
from ffbbp.p1_d24bb_clock_owner import P1D24BBClockOwner,PROFILE_ID,SCHEMA
from ffbbp.d24bb_clock_journal import issue
from tools.verify_p1_d24bb_cold import verify

def write_json(path,obj):path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf8')
def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    db=out/'P1_D24BB_TWO_CORRECTIONS_JOURNAL.sqlite'
    owner=P1D24BBClockOwner(db)
    steps=[]
    events=[('HG',1,'ACTIVE'),('C',1,'ACTIVE'),('O',1,'ACTIVE'),('CC',1,'ACTIVE'),
            ('CC',2,'SCHEDULED_MISSING'),('C',2,'UNAVAILABLE')]
    for expected,(fam,rev,mode) in enumerate(events):
        result=owner.commit(issue(fam,rev,mode),expected_generation=expected)
        steps.append({'generation':result['generation'],'family':fam,'revision':rev,'mode':mode,
                      'tip_sha256':result['tip_sha256'],
                      'verified_coordinate_count':result['verification']['coordinates'],
                      'full_joint_sha256':result['full_joint_sha256'],
                      'claim':'PRIVATE_SOFT_ONLY'})
    with sqlite3.connect(db) as c:
        qc=c.execute('PRAGMA quick_check').fetchone()[0]
        counts={table:c.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
                for table in ('events','checkpoints','active','p1_d24bb_binding')}
    if qc!='ok' or counts!={'events':6,'checkpoints':7,'active':4,'p1_d24bb_binding':6}:
        raise RuntimeError('campaign SQLite invariants failed')
    review=verify(db)
    if review['complete_generations']!=3 or review['complete_coordinates_checked']!=30000:
        raise RuntimeError('not a complete independent posterior campaign')
    write_json(out/'INDEPENDENT_READONLY_FULL_COORDINATE_REPLAY.json',review)
    write_json(out/'SOURCE_REVISIONS_AND_MODEL_CAP.json',{'schema':SCHEMA+'_CAMPAIGN_V1',
        'status':'PASS_SCOPED_SYNTHETIC_ONLY','model_profile':PROFILE_ID,
        'model_has_one_shared_clock':True,'model_not_equivalent_to_N29':True,
        'real_source_rights_calibration':False,'source_authentication':'LOCAL_HASH_CHAIN_ONLY',
        'claim':'PRIVATE_SOFT_ONLY','sequence':steps,'sqlite_quick_check':qc,
        'record_counts':counts,'database_sha256':sha256(db.read_bytes()).hexdigest()})
    return {'status':'PASS_SCOPED_SYNTHETIC_ONLY','events':6,'coordinates':30000,
            'model':PROFILE_ID,'db_sha256':sha256(db.read_bytes()).hexdigest()}

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: python scripts/run_p1_d24bb_integration_campaign.py NEW_OUTPUT_DIRECTORY')
    print(json.dumps(run(sys.argv[1]),sort_keys=True))
