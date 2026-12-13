"""Read-only P1 product-contract inspector, separate from the producing journal.

Checks the byte-pinned policy, admission source lineage, all clock parameters
and missingness semantics and invokes the pre-existing independently structured
signed-review/full-posterior verifier. Trust claims remain SYNTHETIC ONLY.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import json,sqlite3,urllib.parse,re

from ffbbp import d24bc_signed_journal as journal
from ffbbp import d24bc_source_authority as auth
from ffbbp import d24bc_continuous_clock as clock
from ffbbp import d24bd_admission as reviews
from ffbbp import p1_d24bd_reviewed_owner as parent
from ffbbp.p1_f001_contracts import digest as typed_digest
from tools.verify_p1_d24bd_independent import verify as verify_underlying

SCHEMA='FFBBP_P1_ATOMIC_PRODUCT_SOURCE_GATE_V1'
PROFILE_ID='P1_D24BD_PRODUCT_ADMISSION_SYNTHETIC_V1'
RECEIPT_SCHEMA='FFBBP_P1_PRODUCT_ADMISSION_CLOCK_CALIBRATION_V1_RECEIPT'
POLICY_SCHEMA='FFBBP_P1_PRODUCT_ADMISSION_CLOCK_CALIBRATION_V1_POLICY'

class Refusal(ValueError):pass

def fail(msg):raise Refusal(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(s):return sha256(s.encode()).hexdigest()

def _check_receipt(evt,record,policysha):
    if type(record)!=dict or set(record)!={
        'schema','profile_id','policy_sha256','source_revision_family','source_revision_number',
        'source_event_sha256','source_record','clock','observation_law_digest',
        'factor_role','source_admission','rights_verified_externally',
        'timestamp_calibration_measured','independent_custodian',
        'authorized_real_world_attribution','claim'}:fail('unexpected admitted receipt fields')
    if (record['schema']!=RECEIPT_SCHEMA or record['profile_id']!=PROFILE_ID or
        record['policy_sha256']!=policysha or
        record['source_revision_family']!=evt.family or
        record['source_revision_number']!=evt.revision or
        record['source_event_sha256']!=sha(canonical(evt.record())) or
        record['observation_law_digest']!=clock.MODEL_SHA['SHARED_CONTINUOUS_TIME'] or
        record['factor_role']!='DECLARED_SOURCE_INPUT_NOT_ADDITIONAL_INDEPENDENT_LIKELIHOOD' or
        record['source_admission']!='SYNTHETIC_REFERENCE_ONLY' or
        record['claim']!='PRIVATE_SOFT_ONLY_ABSTAIN' or
        any(record[k] is not False for k in (
            'rights_verified_externally','timestamp_calibration_measured',
            'independent_custodian','authorized_real_world_attribution'))):
        fail('receipt attempted unauthorized scientific/real admission')
    source=record['source_record']
    if type(source)!=dict or set(source)!={
        'source_id','revision_id','byte_root_sha256','source_class','partition',
        'rights_status','calibration_id','is_truth_bearing'}:fail('source record schema')
    if (source['source_id']!='D24BD_'+evt.family or
        source['revision_id']!=f'{evt.family}:{evt.revision}' or
        source['byte_root_sha256']!=auth.digest(evt.case) or
        source['source_class']!='SYNTHETIC' or source['partition']!='RESEARCH' or
        source['rights_status']!='UNASSESSED' or
        source['calibration_id']!=(auth.CALIBRATION_SCHEMA if evt.family=='CC' else None) or
        source['is_truth_bearing'] is not False):fail('source record identity/rights mismatch')
    t=record['clock']
    if type(t)!=dict:fail('clock contract missing')
    if evt.family!='CC':
        if t!={'status':'NOT_APPLICABLE_NATIVE_FACTOR','continuous_time_introduction':False,
              'physical_transition_added':False}:
            fail('native H/G/C/O factor introduced a clock observation')
        return
    if set(t)!={'status','calibration_source_sha256','calibration_model','clock_prior',
               'shared_time_across_sensors','time_sigma_A_float64_hex',
               'time_sigma_B_float64_hex','timestamp_units',
               'physical_transition_epoch_ids','event_time_observation_not_physical_transition',
               'integrate_shared_T_before_normalize','reporting',
               'calibrated_against_real_instrument'}:fail('calibration contract fields changed')
    payload=evt.case['unsigned_source']
    cal=payload['calibration']
    auth.validate_calibration(cal)
    if (t['status']!='DECLARED_SYNTHETIC_LAW_NOT_EMPIRICAL_CALIBRATION' or
        t['calibration_source_sha256']!=auth.digest(cal) or
        t['calibration_model']!=auth.CALIBRATION_SCHEMA or
        t['clock_prior']!='CONTINUOUS_UNIFORM_T_0_TO_2' or
        t['shared_time_across_sensors'] is not True or
        t['time_sigma_A_float64_hex']!=float(cal['sigma_A']).hex() or
        t['time_sigma_B_float64_hex']!=float(cal['sigma_B']).hex() or
        t['timestamp_units']!='SYNTHETIC_TIME' or
        t['physical_transition_epoch_ids']!=[0,1] or
        t['event_time_observation_not_physical_transition'] is not True or
        t['integrate_shared_T_before_normalize'] is not True or
        t['calibrated_against_real_instrument'] is not False):
        fail('continuous clock law changed without qualified revision')
    rows=payload['opportunities']
    if len(t['reporting'])!=len(rows):fail('missing clock report')
    for old,new in zip(rows,t['reporting']):
        st=old['status']
        expected={'sensor':old['sensor'],'status':st,'raw_origin_id':old['raw_origin_id'],
           'observed_timestamp_float64_hex':float(old['timestamp']).hex() if st=='ACTIVE' else None,
           'timestamp_factor_present':st=='ACTIVE',
           'missingness_reporting_factor':st=='SCHEDULED_MISSING',
           'unavailable_generates_no_measurement':st=='UNAVAILABLE',
           'exposure_float64_hex':float(old['exposure']).hex()}
        if new!=expected:fail('reporting/availability clock factor mismatch')


def verify(path,review_policy,review_sha,product_policy,product_sha,*,full=True):
    if type(product_sha)!=str or not re.fullmatch(r'[0-9a-f]{64}',product_sha):
        fail('product policy pin missing')
    if (type(product_policy)!=dict or product_policy.get('schema')!=POLICY_SCHEMA or
        typed_digest(product_policy)!=product_sha or product_policy.get('profile_id')!=PROFILE_ID or
        product_policy.get('allowed_data_class')!='SELF_GENERATED_SYNTHETIC_ONLY' or
        product_policy.get('real_source_admission') is not False or
        product_policy.get('external_source_key_enrollment') is not False or
        product_policy.get('empirical_calibration') is not False or
        product_policy.get('independently_administered_head') is not False or
        product_policy.get('reviewed_policy_digest')!=review_sha or
        product_policy.get('clock_model_digest')!=clock.MODEL_SHA['SHARED_CONTINUOUS_TIME'] or
        product_policy.get('underlying_profile_id')!=parent.PROFILE_ID):
        fail('product policy source/real acceptance changed')
    if type(review_policy)!=dict or reviews.digest(review_policy)!=review_sha:
        fail('review policy not independently pinned')
    path=Path(path)
    if not path.is_file() or path.is_symlink():fail('unsafe journal path')
    uri='file:'+urllib.parse.quote(str(path.resolve()))+'?mode=ro&immutable=1'
    try:
        with sqlite3.connect(uri,uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            a=db.execute('SELECT policy_json,policy_sha,profile_id,underlying_digest FROM p1_product_authority WHERE id=1').fetchone()
            count=db.execute('SELECT COUNT(*) FROM p1_product_authority').fetchone()[0]
            events=db.execute('SELECT generation,body,body_sha FROM events ORDER BY generation').fetchall()
            rows=db.execute('SELECT generation,event_body_sha,receipt_json,receipt_sha,policy_sha FROM p1_product_admission ORDER BY generation').fetchall()
            required_trigger={'p1_product_receipt_required','immutable_p1_product_authority_update',
                              'immutable_p1_product_authority_delete',
                              'immutable_p1_product_admission_update',
                              'immutable_p1_product_admission_delete'}
            actual_triggers={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
    except (sqlite3.Error,ValueError,TypeError) as ex:
        raise Refusal('P1 product journal missing or malformed') from ex
    if count!=1 or a!=(canonical(product_policy),sha(canonical(product_policy)),PROFILE_ID,
                        product_policy['underlying_profile_digest']):
        fail('P1 product admission authority changed')
    if not required_trigger.issubset(actual_triggers):fail('required historical product triggers removed')
    if len(rows)!=len(events):fail('source admission generation count mismatch')
    for (gen,body,bsha),(g,evtsha,receipt,receiptsha,policysha) in zip(events,rows):
        if (gen!=g or evtsha!=bsha or sha(body)!=bsha or
            policysha!=product_sha or sha(receipt)!=receiptsha):
            fail('source admission digest/crosslink mismatch')
        rev=journal.Revision.parse(json.loads(body),auth.test_trust_registry())
        obj=json.loads(receipt)
        _check_receipt(rev,obj,product_sha)
    underlying=verify_underlying(path,review_policy,review_sha,full=full)
    if underlying['generations']!=len(rows):fail('prior dual reviewer generations differ')
    return {**underlying,'status':'PASS_P1_PRODUCT_ADMISSION_SYNTHETIC_CONTRACT_ONLY',
        'product_schema':SCHEMA,'product_profile':PROFILE_ID,
        'source_admission_receipts_checked':len(rows),
        'clock_calibration_empirical':False,
        'real_sources_admitted':0,
        'external_authority_verified':False,
        'full_release_allowed':False}
