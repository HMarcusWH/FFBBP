"""Synthetic-only OFFLINE triply signed S8-B calibration fixture generator.

All private keys in this file are public TEST-ONLY seeds and MUST NOT be used
for an actual source. This generator does not import FFBBP inference code.
The test roots are locally created together with data; there is no external
physical authentication or third-party preregistration.
"""
from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone,timedelta
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

DOM=b'FFBBP.E7.S8B.ED25519.RECORD.V1\x00'
ROLES=('scheduler','stimulus','collector')
SENSORS=('physical_probe','environment_probe')


def can(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def h(o):return hashlib.sha256(can(o).encode()).hexdigest()
def pack(bits):
    data=bytearray((len(bits)+7)//8)
    for i,b in enumerate(bits):
        if b:data[i>>3]|=1<<(i&7)
    return base64.b64encode(data).decode('ascii')


def build_synthetic_signed(records,*,run_id='TEST_SOURCE_FIXTURE_V1',n=4000,
                           correct_numerator=8,correct_denominator=10,
                           missing_style='complete'):
    """Return (external-looking trust registry,dossier) for test-only sources.

    Selection can drop failed or arbitrary readings to test complete-roster
    refusal. No oracle mechanism or hidden gain truth is put into the dossier.
    """
    assert type(n) is int and 1000<=n<=200000
    assert 0<=correct_numerator<=correct_denominator and correct_denominator>=1
    assert missing_style in ('complete','drop_failures','drop_every_seventh')
    priv={role:Ed25519PrivateKey.from_private_bytes(hashlib.sha256((run_id+'/'+role+'/TEST_ONLY').encode()).digest())
          for role in ROLES}
    pub={role:priv[role].public_key().public_bytes(
        encoding=serialization.Encoding.Raw,format=serialization.PublicFormat.Raw).hex() for role in ROLES}
    role_ids={role:'SYNTHETIC_TEST_'+role.upper() for role in ROLES}
    dev={'physical_probe':'SYNTHETIC_PHYSICAL_DEVICE',
         'environment_probe':'SYNTHETIC_ENVIRONMENT_DEVICE'}
    block_specs=[{'epoch':t,'sensor':sensor,'trials':n,
                   'window_start_utc':(datetime(2026,10,14,12,0,tzinfo=timezone.utc)+timedelta(minutes=10*t)).isoformat().replace('+00:00','Z'),
                   'window_end_utc':(datetime(2026,10,14,12,5,tzinfo=timezone.utc)+timedelta(minutes=10*t)).isoformat().replace('+00:00','Z')}
       for t in range(len(records)) for sensor in SENSORS]
    sched={'schema':'E7_S8_B_SCHEDULE_V1','run_id':run_id,
           'observations_sha256':h(records),'epoch_count':len(records),
           'source_role_ids':role_ids,'sensor_device_ids':dev,
           'design':{'iid_within_block_declared':True,
                     'known_stimulus_independently_declared':True,
                     'nonselective_fixed_roster_declared':True,
                     'gain_constant_within_block_declared':True},
           'blocks':block_specs}
    stim_blocks=[];captures=[]
    for t in range(len(records)):
        for si,sensor in enumerate(SENSORS):
            truth=[(i+t+si)&1 for i in range(n)]
            correct=[(i*7+t+si)%correct_denominator<correct_numerator for i in range(n)]
            observed=[True]*n
            if missing_style=='drop_failures':observed=correct[:]
            if missing_style=='drop_every_seventh':
                observed=[i%7!=0 for i in range(n)]
            responses=[(truth[i] if correct[i] else 1-truth[i]) if observed[i] else 0 for i in range(n)]
            stim_blocks.append({'epoch':t,'sensor':sensor,'trials':n,'stimulus_b64':pack(truth)})
            captures.append({'epoch':t,'sensor':sensor,'trials':n,
                             'captured_start_utc':block_specs[t*2+si]['window_start_utc'],
                             'captured_end_utc':(datetime(2026,10,14,12,1,tzinfo=timezone.utc)+timedelta(minutes=10*t)).isoformat().replace('+00:00','Z'),
                             'observed_b64':pack(observed),'response_b64':pack(responses)})
    stimulus={'schema':'E7_S8_B_STIMULI_V1','run_id':run_id,'schedule_sha256':h(sched),
              'blocks':stim_blocks}
    capture={'schema':'E7_S8_B_CAPTURES_V1','run_id':run_id,'schedule_sha256':h(sched),
             'stimuli_sha256':h(stimulus),'blocks':captures}
    signatures={}
    for role,obj in [('scheduler',sched),('stimulus',stimulus),('collector',capture)]:
        sig=priv[role].sign(DOM+role.encode()+b'\x00'+can(obj).encode())
        signatures[role]=base64.b64encode(sig).decode()
    trust={'schema':'FFBBP_E7_S8_B_PINNED_TRUST_REGISTRY_V1',
           'trust_id':'TEST_ONLY_PINNED_REGISTRY_'+run_id,
           'expected_schedule_sha256':h(sched),'synthetic_test_only':True,
           'roles':{role:{'key_id':role_ids[role],'public_key_hex':pub[role]} for role in ROLES}}
    dossier={'schema':'FFBBP_E7_S8_B_SIGNED_ROSTER_CALIBRATION_V1',
             'trust_id':trust['trust_id'],'observations_sha256':h(records),
             'schedule':sched,'stimuli':stimulus,'measurements':capture,
             'signatures':signatures}
    return trust,dossier


def all_unavailable_records(epochs=2):
    return [{'epoch':t,'channels':[None,None],'physical_probes':[None,None],
             'environment_probe':None,
             'calibration_checks':{'physical_probe':[None,None], 'environment_probe':[None,None]},
             'reference_audits':{'physical_probe':[None,None],'environment_probe':[None,None]}}
            for t in range(epochs)]
