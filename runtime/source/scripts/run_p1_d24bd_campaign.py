"""P1 D24BD: deterministic signed synthetic four-source + two-correction campaign."""
from __future__ import annotations
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp import d24bd_admission as adm,d24bc_signed_journal as jr,d24bc_source_authority as src
from ffbbp.p1_registered_profiles_v3 import open_owner
from ffbbp.p1_d24bd_reviewed_owner import PROFILE_ID,CLAIM
from tools.verify_p1_d24bd_independent import verify

def run(outdir):
    out=Path(outdir);out.mkdir(exist_ok=True,parents=True)
    db=out/'P1_D24BD_TWO_CORRECTIONS_REVIEWED.sqlite'
    if db.exists():raise RuntimeError('campaign output journal exists; never overwrite historical evidence')
    policy=adm.fixture_policy();sha=adm.digest(policy)
    owner=open_owner(PROFILE_ID,db,create=True,policy=policy,expected_policy_sha256=sha)
    events=[]
    steps=[('HG',1,{}),('C',1,{}),('O',1,{}),('CC',1,{}),
           ('CC',2,{'b_status':'SCHEDULED_MISSING','a_time':.62}),
           ('C',2,{'b_status':'UNAVAILABLE'})]
    for index,(fam,rev,opts) in enumerate(steps):
        r=jr.issue(fam,rev,signer=src.test_signer_only() if fam=='CC' else None,**opts)
        review=adm.fixture_reviews(r)
        receipt=owner.commit(r,review,expected_generation=index)
        events.append({'generation':index+1,'family':fam,'revision':rev,
                       'source_case_sha256':adm.digest(r.case),'signed_reviews_sha256':receipt['signed_reviews_sha256'],
                       'worker_guard_present':receipt['worker_guard_present'],
                       'full_joint_coordinates':receipt['independent_review']['full_joint_coordinates_recomputed']})
    audit=verify(db,policy,sha,full=True)
    if audit['generations']!=6 or audit['full_joint_coordinates_recomputed']!=30000 or \
       audit['source_review_signatures_checked']!=8 or audit['guarded_native_proposals_recomputed']!=3:
        raise RuntimeError('independent review scope count mismatch')
    summary={'schema':'FFBBP_P1_D24BD_CAMPAIGN_V1',
             'claim':CLAIM,'model_profile_id':PROFILE_ID,
             'underlying_math_model':'D24BC_SHARED_CONTINUOUS_TIME',
             'policy_sha256':sha,'source_key_rights_clock_keys_public_test_fixtures':True,
             'physical_epoch_count':2,'added_physical_transition_for_timestamp':False,
             'source_event_count':len(events),'full_posterior_generations':3,
             'signed_review_evidence':events,
             'real_source_admission':False,'real_clock_calibration':False,
             'worker_full_sandbox_qualified':False,
             'independent_external_custody':False,'operational_qualification':False,
             'independent_review':audit}
    (out/'CAMPAIGN_SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    (out/'INDEPENDENT_READONLY_REVIEW.json').write_text(json.dumps(audit,indent=2,sort_keys=True)+'\n')
    (out/'PINNED_PUBLIC_TEST_POLICY.json').write_text(json.dumps(policy,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':audit['status'],'coordinates':audit['full_joint_coordinates_recomputed'],
                     'events':audit['generations'],'max_abs_difference':audit['max_abs_coordinate_difference']}))
    return summary
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: script EMPTY_OUTPUT_DIRECTORY')
    run(sys.argv[1])
