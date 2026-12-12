#!/usr/bin/env python3
"""Create a six-event PUBLIC TEST FIXTURE synthetic-only source admission campaign.

Requires --explicit-public-test-fixture; cannot ingest real input or external
signing keys. Output is not operational certification.
"""
from __future__ import annotations
import argparse,hashlib,json,sqlite3
from pathlib import Path
from ffbbp import d24bc_source_authority as auth
from ffbbp import d24bc_signed_journal as journal
from ffbbp import d24bd_admission as review
from ffbbp import p1_product_admission_v1 as product
from ffbbp.p1_product_admitted_owner import P1ProductAdmittedOwner
from tools.verify_p1_product_admission_independent import verify


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--outdir',type=Path,required=True)
    ap.add_argument('--explicit-public-test-fixture',action='store_true',required=True)
    args=ap.parse_args()
    if args.outdir.exists():ap.error('output path must not already exist')
    args.outdir.mkdir(parents=True)
    pol=product.policy_fixture();pdig=product.policy_digest(pol)
    rp=review.fixture_policy();rdig=review.digest(rp)
    path=args.outdir/'P1_PRODUCT_SIX_REVISIONS_SYNTHETIC.sqlite'
    owner=P1ProductAdmittedOwner(path,rp,pol,review_sha=rdig,product_sha=pdig)
    event_specs=[('HG',1,{}),('C',1,{}),('O',1,{}),('CC',1,{}),
        ('CC',2,{'b_status':'SCHEDULED_MISSING','a_time':.62}),
        ('C',2,{'b_status':'UNAVAILABLE'})]
    responses=[]
    for i,(fam,num,opts) in enumerate(event_specs):
        rev=journal.issue(fam,num,signer=auth.test_signer_only() if fam=='CC' else None,**opts)
        ans=owner.commit(rev,review.fixture_reviews(rev),
                  admission_receipt=product.make_receipt(rev,pol,pdig),expected_generation=i)
        responses.append({'generation':ans['generation'],'family':fam,
                          'revision':num,'tip_sha256':ans['tip_sha256'],
                          'admission_receipt_sha256':ans['admission_receipt_sha256']})
    result=verify(path,rp,rdig,pol,pdig,full=True)
    with sqlite3.connect(path) as db:
        n={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0]
           for t in ('events','checkpoints','p1_d24bc_binding',
                'p1_d24bd_reviews','p1_product_admission')}
    deny=product.evaluate_real_source_request({
        'source_class':'REAL','rights_grant_reference':'asserted-only',
        'calibration_reference':'asserted-only','clock_reference':'asserted-only',
        'custodian_reference':'asserted-only','source_public_key_reference':'asserted-only',
        'consent_or_legal_basis_reference':'asserted-only',
        'source_bytes_sha256':'0'*64,'requested_profile_id':product.PROFILE_ID})
    report={
        'schema':'FFBBP_P1_PRODUCT_SIX_REVISION_CAMPAIGN_V1',
        'status':'PASS_SCOPED_SYNTHETIC_REFERENCE_ONLY',
        'source_profile_id':product.PROFILE_ID,
        'synthetic_fixture_public_keys_not_real_authority':True,
        'real_admission_decision':deny['decision'],
        'real_sources_admitted':0,
        'review_policy_digest':rdig,
        'product_policy_digest':pdig,
        'journal_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'journal_size_bytes':path.stat().st_size,
        'journal_counts':n,
        'events':responses,
        'independent_readonly_review':result,
        'disposition':'PRIVATE_SOFT_ONLY_ABSTAIN_NOT_EXTERNAL_QUALIFICATION',
    }
    (args.outdir/'CAMPAIGN_SUMMARY.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    (args.outdir/'INDEPENDENT_READONLY_REVIEW.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    (args.outdir/'POLICY_SHA256.json').write_text(json.dumps({
        'review_policy_digest':rdig,'product_policy_digest':pdig,
        'source_profile':product.PROFILE_ID,'real_source_eligibility':False,
        'independent_custody':False},sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'generations':result['generations'],
       'full_coordinates':result['full_joint_coordinates_recomputed'],
       'real_sources_admitted':0,'max_abs_difference':result['max_abs_coordinate_difference']}))

if __name__=='__main__':main()
