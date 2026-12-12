#!/usr/bin/env python3
"""Synthetic-only signed-source D24BC P1 owner/correction replay campaign."""
from __future__ import annotations
import argparse,json,os
from pathlib import Path
from ffbbp.p1_d24bc_continuous_owner import P1D24BCContinuousOwner,KIND,model_profile
from ffbbp.d24bc_source_authority import test_signer_only,test_trust_registry
from ffbbp.d24bc_signed_journal import issue
from tools.verify_p1_d24bc_independent import verify

p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
if any(out.iterdir()):raise SystemExit('REFUSE: campaign output must be an empty new directory')
trust=test_trust_registry();db=out/'P1_D24BC_THREE_FULL_GENERATIONS.sqlite'
o=P1D24BCContinuousOwner(db,trust_registry=trust)
receipts=[]
for i,f in enumerate(('HG','C','O','CC')):
    evt=issue(f,1,signer=test_signer_only() if f=='CC' else None)
    q=o.commit(evt,expected_generation=i)
    receipts.append({'generation':q['generation'],'family':f,'revision':1,
                     'status':q['independent_review']['status'],
                     'complete_coordinates_so_far':q['independent_review']['full_joint_coordinates_recomputed']})
for i,(f,kw) in enumerate([('CC',{'b_status':'SCHEDULED_MISSING','a_time':.61}),
                            ('C',{'b_status':'UNAVAILABLE'})],4):
    evt=issue(f,2,signer=test_signer_only() if f=='CC' else None,**kw)
    q=o.commit(evt,expected_generation=i)
    receipts.append({'generation':q['generation'],'family':f,'revision':2,
                     'status':q['independent_review']['status'],
                     'complete_coordinates_so_far':q['independent_review']['full_joint_coordinates_recomputed']})
indep=verify(db,KIND,trust)
assert indep['generations']==6 and indep['complete_generations']==3 and indep['full_joint_coordinates_recomputed']==30000
(out/'INDEPENDENT_FULL_COORDINATE_REPLAY.json').write_text(json.dumps(indep,indent=2,sort_keys=True)+'\n')
summary={'status':'PASS_P1_D24BC_SYNTHETIC_ONLY','kind':KIND,
        'profile_id':model_profile().profile_id,'model_identity_sha256':model_profile().identity,
        'source_test_public_keys':trust,'source_test_key_is_publicly_reproducible':True,
        'source_receipts':receipts,'independent_audit':indep,
        'private_signing_keys_exported':False,
        'claim_boundary':'NO_REAL_WORLD_CLOCK_CALIBRATION_OR_INDEPENDENT_TRUST_CUSTODY'}
(out/'CAMPAIGN_SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
print(json.dumps({'status':summary['status'],'generations':indep['generations'],
                  'full_posteriors':indep['complete_generations'],
                  'coordinates':indep['full_joint_coordinates_recomputed'],
                  'max_abs_diff':indep['max_abs_coordinate_difference']}))
