"""PUBLIC TEST KEYS ONLY: paired witness fault-injection sources for E7-S8-C.

The generator has no imports from FFBBP inference. Witness 'independence'
is a simulation assumption, not external physical independence.
"""
from __future__ import annotations
import base64,copy,hashlib,json,random
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from scripts.e7_s8_b_synthetic_generator import build_synthetic_signed,all_unavailable_records,pack,can,h

DOMAIN=b'FFBBP.E7.S8C.WITNESS.RECORD.V1\x00'
REGIMES=('INDEPENDENT_COMPLETE','CORRELATED_WITNESS','WITHIN_EPOCH_DRIFT',
         'MISSING_WITNESS','TAMPERED_WITNESS_SIGNATURE','SIGNED_COLLUDING_FALSE',
         'SELECTED_OUTCOME_MISSING')

def unpack(v,n):
    raw=base64.b64decode(v,validate=True)
    assert len(raw)==(n+7)//8
    return [(raw[i>>3]>>(i&7))&1 for i in range(n)]


def _resign_capture(dossier,run_id):
    key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256((run_id+'/collector/TEST_ONLY').encode()).digest())
    sig=key.sign(b'FFBBP.E7.S8B.ED25519.RECORD.V1\x00collector\x00'+can(dossier['measurements']).encode())
    dossier['signatures']['collector']=base64.b64encode(sig).decode()


def synthetic_case(case_id, regime, *, trials=4000,epochs=2):
    assert regime in REGIMES
    assert trials>=2000 and trials%2==0
    records=all_unavailable_records(epochs)
    run_id='S8C_LOCAL_ONLY_'+case_id
    tr,d=build_synthetic_signed(records,run_id=run_id,n=trials,
                 correct_numerator=4 if regime=='SELECTED_OUTCOME_MISSING' else 8,
                 missing_style='drop_failures' if regime=='SELECTED_OUTCOME_MISSING' else 'complete')
    rng=random.Random(int(hashlib.sha256((run_id+'/GENERATOR_FIXED').encode()).hexdigest(),16))
    if regime=='WITHIN_EPOCH_DRIFT':
        for stimuli,capture in zip(d['stimuli']['blocks'],d['measurements']['blocks']):
            n=capture['trials'];truth=unpack(stimuli['stimulus_b64'],n)
            pcorrect=[(rng.random()<(0.95 if i<n//2 else 0.45)) for i in range(n)]
            capture['response_b64']=pack([truth[i] if pcorrect[i] else 1-truth[i] for i in range(n)])
        _resign_capture(d,run_id)
    # Witness key is a separate, local, publicly reproducible TEST-ONLY role.
    priv=Ed25519PrivateKey.from_private_bytes(hashlib.sha256((run_id+'/witness/TEST_ONLY').encode()).digest())
    pub=priv.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()
    wt={
        'schema':'FFBBP_E7_S8_C_PINNED_WITNESS_ROOT_V1',
        's8b_trust_sha256':h(tr),'schedule_sha256':h(d['schedule']),
        'witness_key_id':'S8C_PUBLIC_TEST_WITNESS_'+case_id,
        'witness_public_key_hex':pub,'synthetic_test_only':True,
    }
    wb=[]
    for stimuli,capture in zip(d['stimuli']['blocks'],d['measurements']['blocks']):
        n=capture['trials'];truth=unpack(stimuli['stimulus_b64'],n)
        response=unpack(capture['response_b64'],n)
        if regime=='CORRELATED_WITNESS':
            # Constructed correlated correctness, even AFTER conditioning on known truth.
            is_good=[(response[i]==truth[i]) if rng.random()<.97 else (rng.random()<.8) for i in range(n)]
        else:
            is_good=[rng.random()<.8 for _ in range(n)]
        wresp=[truth[i] if is_good[i] else 1-truth[i] for i in range(n)]
        observed=[True]*n
        if regime=='MISSING_WITNESS' and capture['epoch']==0 and capture['sensor']=='physical_probe':
            observed[19]=False;wresp[19]=0
        wb.append({'epoch':capture['epoch'],'sensor':capture['sensor'],'trials':n,
                   'observed_b64':pack(observed),'witness_response_b64':pack(wresp)})
    witness={
        'schema':'FFBBP_E7_S8_C_PAIRED_WITNESS_V1',
        'run_id':run_id,
        'observations_sha256':d['observations_sha256'],
        'schedule_sha256':h(d['schedule']),
        'stimuli_sha256':h(d['stimuli']),
        'captures_sha256':h(d['measurements']),
        'design':{'correct_stimulus_truth_declared':True,
                  'independent_physical_witness_declared':True,
                  'fixed_paired_roster_declared':True,
                  'fixed_two_half_epoch_schedule_declared':True},
        'blocks':wb,
    }
    witness['signature']=base64.b64encode(priv.sign(DOMAIN+can(witness).encode())).decode()
    if regime=='TAMPERED_WITNESS_SIGNATURE':
        witness['blocks'][0]['witness_response_b64']='AA'+witness['blocks'][0]['witness_response_b64'][2:]
    return {'case_id':case_id,'records':records,'source_trust':tr,'signed_source':d,
            'witness_trust':wt,'signed_witness':witness}, {
       'case_id':case_id,'regime':regime,'physical_truth_externally_verified':False,
       'actual_sensor_correctness':'0.4_FAKE_RECORD_ORACLE_ONLY' if regime=='SIGNED_COLLUDING_FALSE' else 'SIMULATED_NO_EXTERNAL_TRUTH',
       'witness_role_physically_independent_verified':False,
       'known_witness_error_correlation_generated':regime=='CORRELATED_WITNESS',
       'within_epoch_gain_drift_generated':regime=='WITHIN_EPOCH_DRIFT',
    }
