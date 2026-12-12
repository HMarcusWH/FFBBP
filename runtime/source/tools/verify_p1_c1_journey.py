"""Independent P1-C1 *product journey* read-only cross-check.

Never imports the C1 operator writer. Delegates Bayesian arithmetic to the
already separate, source-pinned D24BD/product independent referee.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import urllib.parse

from ffbbp import d24bd_admission as review
from ffbbp import p1_product_admission_v1 as product
from tools.verify_p1_product_admission_independent import verify as verify_existing

class Refusal(ValueError): pass


def _json(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise Refusal('C1_EVIDENCE_MISSING_OR_SYMLINK')
    return json.loads(p.read_text(encoding='utf8'))


def _hash(path):return sha256(Path(path).read_bytes()).hexdigest()


def verify(directory, *, full=True):
    root=Path(directory)
    if root.is_symlink() or not root.is_dir():raise Refusal('C1_JOURNEY_DIRECTORY_INVALID')
    a=_json(root/'OPERATOR_JOURNEY_RECEIPT.json')
    before=_json(root/'BEFORE_CORRECTION_SOFT_POSTERIOR.json')
    after=_json(root/'AFTER_CORRECTION_SOFT_POSTERIOR.json')
    path=root/'P1_C1_SYNTHETIC_SOURCE_JOURNAL.sqlite'
    if not path.is_file() or path.is_symlink():raise Refusal('C1_SQLITE_MISSING_OR_SYMLINK')
    if a.get('schema')!='FFBBP_P1_C1_LOCAL_SYNTHETIC_OPERATOR_JOURNEY_V1' or a.get('generation')!=6:
        raise Refusal('C1_JOURNEY_SUMMARY_NOT_SIX_EVENT')
    if _hash(path)!=a.get('source_journal_sha256'):
        raise Refusal('C1_JOURNAL_BYTE_IDENTITY_CHANGED')
    forbidden={'rights_externally_verified':False,'physical_clock_measured':False,
               'independent_key_custody':False,'real_sources_admitted':0,
               'external_no_refit_validation':'NOT_PERFORMED',
               'scientific_claim':'NOT_QUALIFIED','complete_P1_acceptance':False,
               'full_programme_release':'DENY_FULL_RELEASE',
               'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'}
    for k,v in forbidden.items():
        if a.get(k)!=v:raise Refusal('C1_JOURNEY_CLAIM_PROMOTED')
    if len(a.get('events',[]))!=6 or [e.get('generation') for e in a['events']]!=list(range(1,7)):
        raise Refusal('C1_JOURNEY_EVENT_SEQUENCE_CHANGED')
    if [e.get('family') for e in a['events']]!=['HG','C','O','CC','CC','C']:
        raise Refusal('C1_JOURNEY_EVENT_FAMILY_CHANGED')
    if [e.get('source_revision') for e in a['events']]!=[1,1,1,1,2,2]:
        raise Refusal('C1_JOURNEY_EVENT_REVISIONS_CHANGED')
    if a.get('current_active_source_revisions')!={'HG':1,'C':2,'O':1,'CC':2}:
        raise Refusal('C1_CURRENT_SOURCE_REVISION_NOT_REPLACED')
    if a.get('source_factor_count_current')!=6 or a.get('source_family_count_current')!=4:
        raise Refusal('C1_DUPLICATED_CORRECTED_LIKELIHOOD')
    if before.get('generation')!=4 or after.get('generation')!=6:
        raise Refusal('C1_SNAPSHOT_GENERATIONS_WRONG')
    if before.get('full_joint_coordinates')!=10000 or after.get('full_joint_coordinates')!=10000:
        raise Refusal('C1_FULL_JOINT_NOT_RETAINED')
    if before.get('full_joint_content_sha256')==after.get('full_joint_content_sha256'):
        raise Refusal('C1_STALE_POSTERIOR_AFTER_CORRECTION')
    if a['before_revision_sha256']!=before['full_joint_content_sha256'] or a['current_revision_sha256']!=after['full_joint_content_sha256']:
        raise Refusal('C1_SNAPSHOT_RECEIPT_CROSSLINK_CHANGED')
    uri='file:'+urllib.parse.quote(str(path.resolve()))+'?mode=ro&immutable=1'
    with sqlite3.connect(uri,uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        count=db.execute('SELECT COUNT(*) FROM p1_product_admission').fetchone()[0]
        if count!=6:raise Refusal('C1_ADMISSION_RECEIPTS_MISSING')
        for generation,submitted in ((4,before),(6,after)):
            row=db.execute('SELECT full_joint_json,full_joint_sha,projection_json FROM p1_d24bc_binding WHERE generation=?', (generation,)).fetchone()
            if row is None:raise Refusal('C1_MISSING_FULL_JOINT_GENERATION')
            raw,h,proj=row
            if sha256(raw.encode()).hexdigest()!=h or h!=submitted['full_joint_content_sha256']:
                raise Refusal('C1_SAVED_POSTERIOR_SOURCE_IDENTITY_CHANGED')
            if json.loads(raw)!=submitted['posterior']:
                raise Refusal('C1_SAVED_POSTERIOR_BODIES_DIFFER')
            p=json.loads(proj)
            factors=p['factor_ledger']
            if len(factors)!=6 or p['model_complete'] is not True:
                raise Refusal('C1_NOT_ONE_JOINT_SIX_BLOCK_POSTERIOR')
            expected={'D24BC:HG:0','D24BC:HG:1','D24BC:C:0','D24BC:C:1',
                      'D24BC:O:1','D24BC_CC_SHARED_T_JOINT'}
            if {x['factor_id'] for x in factors}!=expected:
                raise Refusal('C1_INCORRECT_EPOCH_FACTOR_GEOMETRY')
            raw=[z for factor in factors for z in factor['raw_event_ids']]
            if len(raw)!=len(set(raw)):
                raise Refusal('C1_RAW_EVENT_MULTIPLIED_AS_INDEPENDENT_EVIDENCE')
            if generation==6:
                byid={x['factor_id']:x for x in factors}
                if 'raw-count-B1' in byid['D24BC:C:1']['raw_event_ids']:
                    raise Refusal('C1_C_UNAVAILABLE_SOURCE_STILL_CONTRIBUTES')
                if p.get('clock_source',{}).get('B_scheduled_missing_has_reporting_likelihood') is not True:
                    raise Refusal('C1_CC_SCHEDULED_MISSING_REPORTING_LOST')
                if p.get('no_derived_proposals_as_independent_evidence') is not True:
                    raise Refusal('C1_DERIVED_PROPOSAL_PROMOTED_TO_LIKELIHOOD')
    rp=review.fixture_policy();p=product.policy_fixture()
    referee=verify_existing(path,rp,review.digest(rp),p,product.policy_digest(p),full=full)
    if referee['generations']!=6 or referee.get('source_admission_receipts_checked')!=6 or referee['real_sources_admitted']!=0:
        raise Refusal('C1_PRIOR_INDEPENDENT_REVIEW_FAILED')
    if full and (referee.get('full_joint_coordinates_recomputed')!=30000 or
                 referee.get('max_abs_coordinate_difference',1)>3e-14):
        raise Refusal('C1_INDEPENDENT_POSTERIOR_RECOMPUTATION_FAILED')
    return {'schema':'FFBBP_P1_C1_INDEPENDENT_JOURNEY_RECEIPT_V1',
            'status':'PASS_SCOPED_SYNTHETIC_JOURNEY',
            'generations':referee['generations'],
            'full_joint_coordinates_recomputed':referee.get('full_joint_coordinates_recomputed'),
            'max_abs_coordinate_difference':referee.get('max_abs_coordinate_difference'),
            'real_source_authority':'DENIED',
            'model_law_changed':False,
            'original_68_task_exits':'NOT_CLOSED',
            'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('journey_directory',type=Path)
    ap.add_argument('--shallow',action='store_true')
    args=ap.parse_args()
    print(json.dumps(verify(args.journey_directory,full=not args.shallow),sort_keys=True,indent=2))

if __name__=='__main__':main()
