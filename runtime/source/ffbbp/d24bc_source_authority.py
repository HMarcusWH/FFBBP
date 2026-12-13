"""D24BC source-admission boundary: cryptographically signed SYNTHETIC data only.

A signature proves that a holder of a configured public key signed these bytes;
this package's reproducible TEST signer is publicly known and is NOT a source
of identity, calibration, permission, or legal-rights assurance. Do not use it
for real evidence. Production keys/rights must be verified out of band.
"""
from __future__ import annotations
import copy, hashlib, json, math
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from . import d24ba_native_joint as base

SCHEMA='FFBBP_D24BC_SIGNED_SYNTHETIC_CONTINUOUS_TIME_SOURCE_V1'
ENVELOPE_SCHEMA='FFBBP_D24BC_DETACHED_ATTESTATION_V1'
CALIBRATION_SCHEMA='FFBBP_D24BC_DECLARED_GAUSSIAN_CLOCK_V1'
CLAIM='PRIVATE_SOFT_ONLY_SYNTHETIC_SOURCE_AUTHORITY_TEST_ONLY'
ROLE='GENERATED_SYNTHETIC_MARKED_COUNT_ONLY'
BASE_MEASURE='COUNTING_X_MARK_LEBESGUE_X_ACTIVE_TIMESTAMP_LEBESGUE'
TEST_KEY_ID='D24BC_PUBLICLY_REPRODUCIBLE_TEST_KEY_NOT_TRUSTED'

class Refusal(ValueError):pass

def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True)
def digest(x):return hashlib.sha256(stable(x).encode()).hexdigest()
def _reject(s):raise Refusal(s)
def _int(x,minimum=0):return type(x)==int and x>=minimum

def test_signer_only():
    """Deterministic publicly disclosed fixture secret; NEVER production credentials."""
    seed=hashlib.sha256(b'FFBBP-D24BC-public-synthetic-fixture-DO-NOT-TRUST').digest()
    return Ed25519PrivateKey.from_private_bytes(seed)

def public_key_hex(signer):
    return signer.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()

def test_trust_registry():
    return {TEST_KEY_ID:public_key_hex(test_signer_only())}

def make_calibration(sigma_a=.37,sigma_b=.49):
    x={'schema':CALIBRATION_SCHEMA,'basis':'DECLARED_SYNTHETIC_NOT_EMPIRICALLY_CALIBRATED',
       'timestamp_density':'GAUSSIAN_OBSERVED_TIME_GIVEN_TRUE_TIME',
       'true_time_prior':'UNIFORM_0_TO_2','piecewise_epoch_bins':[[0,1],[1,2]],
       'sigma_A':sigma_a,'sigma_B':sigma_b,
       'real_timestamp_calibration_claim':False}
    validate_calibration(x)
    return x

def validate_calibration(x):
    if type(x)!=dict or set(x)!={'schema','basis','timestamp_density','true_time_prior',
          'piecewise_epoch_bins','sigma_A','sigma_B','real_timestamp_calibration_claim'}:
        _reject('invalid calibration schema')
    if (x['schema']!=CALIBRATION_SCHEMA or x['basis']!='DECLARED_SYNTHETIC_NOT_EMPIRICALLY_CALIBRATED'
      or x['timestamp_density']!='GAUSSIAN_OBSERVED_TIME_GIVEN_TRUE_TIME'
      or x['true_time_prior']!='UNIFORM_0_TO_2' or x['piecewise_epoch_bins']!=[[0,1],[1,2]]
      or x['real_timestamp_calibration_claim'] is not False):_reject('unregistered timestamp calibration')
    for key in ('sigma_A','sigma_B'):
        v=x[key]
        if type(v) not in (float,int) or not math.isfinite(v) or not (.15<=v<=1.5):
            _reject('unsupported Gaussian timestamp uncertainty')
    return True

def create_unsigned_source(*, b_status='ACTIVE',revision=1,a_time=.45,b_time=1.12,
              exposure_a=.9,exposure_b=1.3,count_a=1,count_b=1,mark_a=.2,mark_b=-.1,
              calibration=None,roots=('synthetic-D24BC-A','synthetic-D24BC-B')):
    if calibration is None:calibration=make_calibration()
    a={'sensor':'A','status':'ACTIVE','exposure':exposure_a,'count':count_a,
       'marks':[mark_a]*count_a,'timestamp':a_time,'raw_origin_id':roots[0]}
    b={'sensor':'B','status':b_status,
       'exposure':0 if b_status=='UNAVAILABLE' else exposure_b,
       'count':count_b if b_status=='ACTIVE' else None,
       'marks':[mark_b]*count_b if b_status=='ACTIVE' else [],
       'timestamp':b_time if b_status=='ACTIVE' else None,
       'raw_origin_id':None if b_status=='UNAVAILABLE' else roots[1]}
    item={'schema':SCHEMA,'role':ROLE,'partition':'DEVELOPMENT_SYNTHETIC',
          'rights_claim':'SELF_GENERATED_SYNTHETIC_NOT_EXTERNAL_SOURCE',
          'source_revision':revision,'physical_time_window':[0,2],
          'base_measure':BASE_MEASURE,'calibration':copy.deepcopy(calibration),
          'opportunities':[a,b],'real_world_source_admitted':False}
    item['source_sha256']=digest(item)
    validate_unsigned(item)
    return item

def validate_unsigned(item,existing_roots=()):
    if type(item)!=dict or set(item)!={'schema','role','partition','rights_claim','source_revision',
       'physical_time_window','base_measure','calibration','opportunities','real_world_source_admitted','source_sha256'}:
        _reject('source schema not registered')
    if (item['schema']!=SCHEMA or item['role']!=ROLE or item['partition']!='DEVELOPMENT_SYNTHETIC'
        or item['rights_claim']!='SELF_GENERATED_SYNTHETIC_NOT_EXTERNAL_SOURCE'
        or item['physical_time_window']!=[0,2] or item['base_measure']!=BASE_MEASURE
        or item['real_world_source_admitted'] is not False or not _int(item['source_revision'],1)):
        _reject('unqualified source/rights/partition/measure')
    validate_calibration(item['calibration'])
    try:actual=digest({k:v for k,v in item.items() if k!='source_sha256'})
    except (TypeError,ValueError,OverflowError) as exc:raise Refusal('noncanonical data') from exc
    if type(item['source_sha256'])!=str or item['source_sha256']!=actual:
        _reject('source digest mismatch')
    ops=item['opportunities'];roots=set(existing_roots)
    if type(ops)!=list or len(ops)!=2 or any(type(p)!=dict for p in ops):_reject('two registered sensors needed')
    if [p.get('sensor') for p in ops]!=['A','B']:_reject('A/B source ordering required')
    for p in ops:
        if set(p)!={'sensor','status','exposure','count','marks','timestamp','raw_origin_id'}:
            _reject('source opportunity schema wrong')
        if p['status'] not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
            _reject('unknown report status')
        if p['sensor']=='A' and p['status']!='ACTIVE':_reject('A timestamp anchor required')
        if type(p['exposure']) not in (int,float) or not math.isfinite(p['exposure']):
            _reject('nonfinite exposure')
        if p['status']=='UNAVAILABLE':
            if not (p['exposure']==0 and p['count'] is None and p['marks']==[] and
                    p['raw_origin_id'] is None and p['timestamp'] is None):
                _reject('unavailable cannot generate observation')
            continue
        if not (0<p['exposure']<=4):_reject('exposure out of model support')
        root=p['raw_origin_id']
        if type(root)!=str or not root.startswith('synthetic-D24BC-') or root in roots or len(root)>128:
            _reject('unauthorized or duplicated physical origin')
        roots.add(root)
        if p['status']=='SCHEDULED_MISSING':
            if p['count'] is not None or p['marks']!=[] or p['timestamp'] is not None:
                _reject('scheduled missing carries no observed measurement/timestamp')
        else:
            if not _int(p['count']) or p['count']>8 or type(p['marks'])!=list or len(p['marks'])!=p['count']:
                _reject('invalid observed count')
            for mark in p['marks']:
                if type(mark) not in (float,int) or not math.isfinite(mark) or abs(mark)>8:
                    _reject('invalid mark')
            v=p['timestamp']
            if type(v) not in (float,int) or not math.isfinite(v) or not (-.5<=v<=2.5):
                _reject('unqualified observed timestamp')
    return {'A':ops[0],'B':ops[1]}

def sign_source(unsigned,signer=None,key_id=TEST_KEY_ID):
    if signer is None:raise Refusal('signing key must be provided explicitly')
    validate_unsigned(unsigned)
    if type(key_id)!=str or not key_id:raise Refusal('invalid key ID')
    signature=signer.sign(stable(unsigned).encode()).hex()
    return {'schema':ENVELOPE_SCHEMA,'unsigned_source':copy.deepcopy(unsigned),
            'attestation':{'algorithm':'Ed25519','key_id':key_id,'signature_hex':signature}}

def validate_envelope(envelope,trust_registry,existing_roots=()):
    if type(envelope)!=dict or set(envelope)!={'schema','unsigned_source','attestation'} or envelope['schema']!=ENVELOPE_SCHEMA:
        _reject('attested source envelope schema mismatch')
    att=envelope['attestation']
    if type(att)!=dict or set(att)!={'algorithm','key_id','signature_hex'} or att['algorithm']!='Ed25519':
        _reject('signature type not supported')
    if type(trust_registry)!=dict or type(att['key_id'])!=str or att['key_id'] not in trust_registry:
        _reject('source signing key not pinned')
    hx=trust_registry[att['key_id']]
    if type(hx)!=str or type(att['signature_hex'])!=str:_reject('signature/public key encoding')
    try:
        raw=bytes.fromhex(hx);sig=bytes.fromhex(att['signature_hex'])
        if len(raw)!=32 or len(sig)!=64:raise ValueError('bad key length')
        Ed25519PublicKey.from_public_bytes(raw).verify(sig,stable(envelope['unsigned_source']).encode())
    except (InvalidSignature,ValueError,TypeError) as exc:raise Refusal('signature invalid or trust anchor mismatch') from exc
    return validate_unsigned(envelope['unsigned_source'],existing_roots)
