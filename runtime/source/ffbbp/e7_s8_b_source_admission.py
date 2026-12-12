"""E7-S8-B — role-separated signed calibration roster and complete-capture gate.

An Ed25519 signature authenticates bytes *relative to the externally supplied
public-key registry*; it does NOT establish physical stimulus correctness,
source independence, timestamp trust, independent trial sampling, or iid gain.
Only a separately pinned, precommitted plan, complete scheduled trial capture,
strict role separation and source/observation binding permit passage to S8-A's
CONDITIONAL binomial support falsifier. No positive sensor-certification claim.
"""
from __future__ import annotations
import base64
import binascii
import hashlib
import math
from datetime import datetime,timezone
from typing import Any
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .common import Refusal
from .e7_mechanism_reference import sha, canonical
from .e7_s5_reference_integrity import validate_s5
from .e7_s8_independent_calibration import compare_s8, SCHEMA as S8A_SCHEMA, SENSORS

SCHEMA='FFBBP_E7_S8_B_SIGNED_ROSTER_CALIBRATION_V1'
TRUST_SCHEMA='FFBBP_E7_S8_B_PINNED_TRUST_REGISTRY_V1'
ROLES=('scheduler','stimulus','collector')
DESIGN_KEYS=('iid_within_block_declared','known_stimulus_independently_declared',
             'nonselective_fixed_roster_declared','gain_constant_within_block_declared')
MAX_BLOCK_N=200000
MAX_BLOCKS=64
MAX_EVIDENCE_BYTES=4_000_000
DOMAIN=b'FFBBP.E7.S8B.ED25519.RECORD.V1\x00'


def _keys(x,expected,where):
    if type(x) is not dict or set(x)!=set(expected):
        raise Refusal('S8B invalid '+where+' strict schema')


def _bools(d,keys):
    _keys(d,keys,'design')
    if any(type(d[k]) is not bool for k in keys):raise Refusal('S8B design must use genuine booleans')


def _digest(x):
    return hashlib.sha256(canonical(x).encode('utf-8')).hexdigest()


def _signed_bytes(role,payload):
    return DOMAIN+role.encode('ascii')+b'\x00'+canonical(payload).encode('utf-8')


def _hex_digest(x):
    return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)


def _validate_registry(trust):
    _keys(trust,('schema','trust_id','expected_schedule_sha256','roles','synthetic_test_only'), 'trust registry')
    if trust['schema']!=TRUST_SCHEMA or type(trust['trust_id']) is not str or not trust['trust_id'].strip():
        raise Refusal('S8B invalid trust registry id')
    if not _hex_digest(trust['expected_schedule_sha256']):raise Refusal('S8B missing externally pinned plan digest')
    if type(trust['synthetic_test_only']) is not bool:raise Refusal('S8B trust tier type invalid')
    _keys(trust['roles'],ROLES,'registry role assignment')
    names=[];keys=[]
    for role in ROLES:
        rec=trust['roles'][role]
        _keys(rec,('key_id','public_key_hex'),'pinned signer')
        key_id=rec['key_id'];key_hex=rec['public_key_hex']
        if type(key_id) is not str or not key_id.strip() or len(key_id)>160:
            raise Refusal('S8B invalid signer identity')
        if type(key_hex) is not str or len(key_hex)!=64 or any(c not in '0123456789abcdef' for c in key_hex):
            raise Refusal('S8B invalid pinned Ed25519 key')
        names.append(key_id);keys.append(key_hex)
    if len(set(names))!=3 or len(set(keys))!=3:
        raise Refusal('S8B role signers must be distinct')
    return trust


def _verify_signature(role, data, signature, trust):
    if type(signature) is not str or len(signature)>160:raise Refusal('S8B invalid signature encoding')
    try:
        raw=base64.b64decode(signature,validate=True)
        if len(raw)!=64:raise ValueError('signature size')
        key=Ed25519PublicKey.from_public_bytes(bytes.fromhex(trust['roles'][role]['public_key_hex']))
        key.verify(raw,_signed_bytes(role,data))
    except (InvalidSignature,ValueError,binascii.Error) as e:
        raise Refusal('S8B source signature/role verification failed: '+role) from e


def _bitmap(value,n,field):
    if type(n) is not int or not 1<=n<=MAX_BLOCK_N or type(value) is not str:
        raise Refusal('S8B invalid bitmap '+field)
    try:raw=base64.b64decode(value,validate=True)
    except (ValueError,binascii.Error) as e:raise Refusal('S8B malformed base64 '+field) from e
    if len(raw)!=(n+7)//8:raise Refusal('S8B bitmap length mismatch '+field)
    bits=int.from_bytes(raw,'little')
    if bits>>n:raise Refusal('S8B nonzero unused bitmap padding '+field)
    return bits


def _utc_timestamp(x, label):
    # Signed source-clock claim, NOT trusted timestamp or real acquisition proof.
    if type(x) is not str or not x.endswith('Z') or len(x)>40:
        raise Refusal('S8B timestamp must be explicit UTC Z for '+label)
    try:
        dt=datetime.fromisoformat(x.replace('Z','+00:00'))
    except ValueError as e:
        raise Refusal('S8B invalid timestamp '+label) from e
    if dt.utcoffset().total_seconds()!=0:
        raise Refusal('S8B unsupported non-UTC clock claim')
    return dt


def _block_key(rec,fields,epoch_count):
    _keys(rec,fields,'per-block payload')
    t,s,n=(rec['epoch'],rec['sensor'],rec['trials'])
    if type(t) is not int or not 0<=t<epoch_count or s not in SENSORS:
        raise Refusal('S8B unsupported trial block coordinates')
    if type(n) is not int or not 1<=n<=MAX_BLOCK_N:
        raise Refusal('S8B unsupported trials per block')
    return (t,s),n


def audit_s8b(records,dossier:Any,trust:Any):
    """Check external PINNED signatures+roster; output conditional S8-A input.

    Does not claim cryptographic signature or trial bitmaps demonstrate a
    physical experiment or valid sampling. The plan SHA must be independently
    obtained/pinned in the registry. A result never asserts real authenticity.
    """
    rows,_,_=validate_s5(records)
    if dossier is None or trust is None:
        return {'status':'ABSTAIN_MISSING_PINNED_SOURCE_EVIDENCE','claim':'SOFT_ONLY',
                'source_signature_verified':False,'physical_truth_certified':False,
                'calibration_evidence':None}
    if len(canonical(dossier))>MAX_EVIDENCE_BYTES:
        raise Refusal('S8B source evidence exceeds budget')
    trust=_validate_registry(trust)
    _keys(dossier,('schema','trust_id','observations_sha256','schedule',
                   'stimuli','measurements','signatures'), 'source dossier')
    if dossier['schema']!=SCHEMA or dossier['trust_id']!=trust['trust_id']:
        raise Refusal('S8B source dossier wrong profile/root')
    obs_sha=sha(records)
    if dossier['observations_sha256']!=obs_sha:
        raise Refusal('S8B observation/source digest does not match')
    s,m,c=dossier['schedule'],dossier['stimuli'],dossier['measurements']
    _keys(dossier['signatures'],ROLES,'signature collection')
    _verify_signature('scheduler',s,dossier['signatures']['scheduler'],trust)
    _verify_signature('stimulus',m,dossier['signatures']['stimulus'],trust)
    _verify_signature('collector',c,dossier['signatures']['collector'],trust)
    schedule_hash=_digest(s)
    if schedule_hash!=trust['expected_schedule_sha256']:
        raise Refusal('S8B signed schedule differs from independent precommit')
    _keys(s,('schema','run_id','observations_sha256','epoch_count','sensor_device_ids',
             'source_role_ids','design','blocks'),'trial roster')
    if s['schema']!='E7_S8_B_SCHEDULE_V1' or s['observations_sha256']!=obs_sha or \
       type(s['run_id']) is not str or not 1<=len(s['run_id'])<=128:
        raise Refusal('S8B invalid schedule/observation binding')
    if type(s['epoch_count']) is not int or s['epoch_count']!=len(rows):
        raise Refusal('S8B schedule epochs mismatch')
    device_ids=s['sensor_device_ids'];role_ids=s['source_role_ids']
    _keys(device_ids,SENSORS,'sensor device identities');_keys(role_ids,ROLES,'source role identities')
    if any(type(v) is not str or not v.strip() for v in list(device_ids.values())+list(role_ids.values())):
        raise Refusal('S8B invalid device/source identities')
    if any(role_ids[role]!=trust['roles'][role]['key_id'] for role in ROLES):
        raise Refusal('S8B signer identities mismatch independently pinned trust')
    if len(set(device_ids.values())|set(role_ids.values()))!=5:
        raise Refusal('S8B source/device role separation invalid')
    _bools(s['design'],DESIGN_KEYS)
    if not isinstance(s['blocks'],list) or len(s['blocks'])!=2*len(rows) or len(s['blocks'])>MAX_BLOCKS:
        raise Refusal('S8B incomplete/oversized precommitted roster')
    planned={}
    for block in s['blocks']:
        key,n=_block_key(block,('epoch','sensor','trials','window_start_utc','window_end_utc'),len(rows))
        start=_utc_timestamp(block['window_start_utc'],'planned start')
        end=_utc_timestamp(block['window_end_utc'],'planned end')
        if not start<end:raise Refusal('S8B invalid planned capture window')
        if key in planned:raise Refusal('S8B duplicate precommitted block')
        planned[key]={'trials':n,'window_start':start,'window_end':end}
    expected={(t,sen) for t in range(len(rows)) for sen in SENSORS}
    if set(planned)!=expected:raise Refusal('S8B incomplete planned sensor-epoch roster')
    _keys(m,('schema','run_id','schedule_sha256','blocks'),'stimulus receipts')
    _keys(c,('schema','run_id','schedule_sha256','stimuli_sha256','blocks'),'capture receipts')
    if m['schema']!='E7_S8_B_STIMULI_V1' or c['schema']!='E7_S8_B_CAPTURES_V1':
        raise Refusal('S8B incompatible source evidence schemas')
    if m['run_id']!=s['run_id'] or c['run_id']!=s['run_id'] or \
       m['schedule_sha256']!=schedule_hash or c['schedule_sha256']!=schedule_hash or \
       c['stimuli_sha256']!=_digest(m):
        raise Refusal('S8B cross-role receipt chain mismatch')
    bits_by_key={}
    for stage,section,fields in (
        ('stimulus',m,('epoch','sensor','trials','stimulus_b64')),
        ('capture',c,('epoch','sensor','trials','captured_start_utc','captured_end_utc','observed_b64','response_b64')),
    ):
        if not isinstance(section['blocks'],list) or len(section['blocks'])!=len(planned):
            raise Refusal('S8B incomplete '+stage+' source records')
        for block in section['blocks']:
            key,n=_block_key(block,fields,len(rows))
            if key not in planned or n!=planned[key]['trials'] or (stage,key) in bits_by_key:
                raise Refusal('S8B missing/duplicate/unplanned '+stage+' trial records')
            if stage=='stimulus':
                bits_by_key[(stage,key)]=_bitmap(block['stimulus_b64'],n,'stimulus')
            else:
                tstart=_utc_timestamp(block['captured_start_utc'],'captured start')
                tend=_utc_timestamp(block['captured_end_utc'],'captured end')
                if not planned[key]['window_start']<=tstart<tend<=planned[key]['window_end']:
                    raise Refusal('S8B signed collection timestamp outside precommitted window')
                obs=_bitmap(block['observed_b64'],n,'observed')
                ret=_bitmap(block['response_b64'],n,'response')
                if ret & ~obs:raise Refusal('S8B response bit recorded where opportunity missing')
                bits_by_key[(stage,key)]=(obs,ret)
        if set(k for st,k in bits_by_key if st==stage)!=set(planned):
            raise Refusal('S8B missing '+stage+' blocks')
    evidence=[];missing=[];bad_balance=[]
    for (t,sensor),spec in sorted(planned.items()):
        n=spec['trials']
        stim=bits_by_key[('stimulus',(t,sensor))]
        mask,ret=bits_by_key[('capture',(t,sensor))]
        unavailable=n-mask.bit_count()
        if unavailable:missing.append({'epoch':t,'sensor':sensor,'missing_trials':unavailable,'planned_trials':n})
        count_ones=stim.bit_count()
        if count_ones*5<n or count_ones*5>n*4:
            bad_balance.append({'epoch':t,'sensor':sensor,'ones':count_ones,'trials':n})
        if unavailable==0:
            evidence.append({'epoch':t,'sensor':sensor,'trials':n,
                             'correct':n-(stim^ret).bit_count()})
    meta={'claim':'SOFT_ONLY','trust_id':trust['trust_id'],
          'plan_sha256':schedule_hash,'observations_sha256':obs_sha,
          'source_signature_verified':True,'independently_pinned_key_check':True,
          'physical_truth_certified':False,'selection_assumptions_certified':False,
          'externally_trusted_precommit_time_certified':False,
          'signed_window_and_capture_time_consistency_checked':True,
          'physical_capture_clock_trust_certified':False,
          'real_sensor_source_authenticated':False,
          'test_keys':trust['synthetic_test_only'],
          'validating_signature_does_not_prove_honest_sampling':True,
          'calibration_evidence':None}
    if not all(s['design'].values()):
        return {**meta,'status':'ABSTAIN_UNSUPPORTED_SOURCE_SAMPLING_ASSUMPTIONS'}
    if missing:
        return {**meta,'status':'ABSTAIN_MISSING_OR_SELECTED_CALIBRATION_TRIALS',
                'missing_blocks':missing}
    if bad_balance:
        return {**meta,'status':'ABSTAIN_UNBALANCED_KNOWN_STIMULI',
                'bad_stimulus_blocks':bad_balance}
    s8a={'schema':S8A_SCHEMA,
         'mode':'SIMULATED_SEPARATE_KNOWN_STIMULUS' if trust['synthetic_test_only'] else 'DECLARED_EXTERNAL_UNVERIFIED',
         'observations_sha256':obs_sha,
         'calibration_source_id':role_ids['stimulus'],
         'observation_sensor_ids':device_ids,
         'design':{'known_true_stimulus_independently_declared':True,
                   'fixed_trial_schedule':True,
                   'iid_within_epoch_blocks_declared':True,
                   'constant_gain_within_epoch_block_declared':True,
                   'calibration_selection_known':True},
         'blocks':evidence}
    return {**meta,'status':'CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER',
            'blocks':len(evidence),'trials':sum(r['trials'] for r in evidence),
            'calibration_evidence':s8a}


def compare_s8b(records,dossier,trust,*,candidate_id='BASE_80'):
    """Make a *conditional* S8-A refusal only after S8-B source admission.

    Unknown/truncated/maliciously modified source records never become field
    classifications. Even positive signatures are not external real calibration.
    """
    admission=audit_s8b(records,dossier,trust)
    status=admission['status']
    if status!='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER':
        return {'status':'E7_S8_B_CALIBRATION_SOURCE_ADMISSION','claim':'SOFT_ONLY',
                'admission':{k:v for k,v in admission.items() if k!='calibration_evidence'},
                's8_conditional_decision':status,
                'physical_field_class_probability':None,
                'source_authenticity_realworld':'NOT_ESTABLISHED',
                'E3G_Gaussian_mechanism_claim':'NOT_QUALIFIED'}
    result=compare_s8(records,admission['calibration_evidence'],candidate_id=candidate_id)
    result['status']='E7_S8_B_SIGNED_SOURCE_ADMITTED_CONDITIONAL_S8_A_REFUSAL'
    result['admission']={k:v for k,v in admission.items() if k!='calibration_evidence'}
    result['source_authenticity_realworld']='NOT_ESTABLISHED'
    result['external_stimulus_truth_certified']=False
    result['no_selection_or_iid_realworld_guarantee']=True
    return result
