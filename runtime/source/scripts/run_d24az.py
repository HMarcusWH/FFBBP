"""Deterministic D24AZ fixture producer (tiny synthetic world only)."""
from __future__ import annotations
import hashlib,json,sys,tempfile
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.d24az_revisioned_ledger import DurablePosteriorOwner,issue_synthetic_revision,CLAIM

PARENT_SHA='24fe4c73cdbd1f9ca2afc9e75e76e61c10d78ff67ea24e88e01a566326773aae'


def build():
    cases=[]
    with tempfile.TemporaryDirectory() as folder:
        for start in ('ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'):
            db=DurablePosteriorOwner(Path(folder)/(start+'.sqlite'))
            versions=[issue_synthetic_revision('AB0',1,b_status=start),
                issue_synthetic_revision('C1',1),issue_synthetic_revision('O1',1),
                issue_synthetic_revision('AB0',2,b_status='UNAVAILABLE' if start!='UNAVAILABLE' else 'ACTIVE'),
                issue_synthetic_revision('AB0',3,b_status=start)]
            results=[]
            for i,x in enumerate(versions):
                result=db.commit(x,expected_generation=i)
                results.append({'generation':result['generation'],'journal_tip':result['journal_tip'],
                    'revision':x.record(),'snapshot':result['snapshot']})
            final=db.verify()
            cases.append({'initial_B_status':start,'events':results,'final_generation':final['generation'],
                'tip':final['journal_tip']})
    return {'schema':'FFBBP_D24AZ_SOURCE_SCOPED_INDEPENDENT_WITNESS_V1',
            'classification':'PRIVATE','claim':CLAIM,'model_role':'SYNTHETIC_TEST_ONLY',
            'parent_D24AY_sha256':PARENT_SHA,'independent_native_W3W4_port_parity':False,
            'real_actor_attribution':False,'continuous_Beta_precision_certified':False,
            'cases':cases}


def dump(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True)+'\n').encode()

if __name__=='__main__':
    target=Path(sys.argv[1]);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(dump(build()))
    print(target,hashlib.sha256(target.read_bytes()).hexdigest())
