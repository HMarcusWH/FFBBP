#!/usr/bin/env python3
"""Independent read-only S8B signed evidence and selected statistics audit.

NO ffbbp module import. Cryptographic consistency tests here are not real
stimulus authentication, environmental independence or external calibration.
"""
from __future__ import annotations
import argparse,base64,hashlib,json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import mpmath as mp
mp.mp.dps=65
PREFIX=b'FFBBP.E7.S8B.ED25519.RECORD.V1\x00'

def c(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(c(x)).hexdigest()
def filehash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def b(x,n):
    raw=base64.b64decode(x,validate=True)
    assert len(raw)==(n+7)//8
    q=int.from_bytes(raw,'little')
    assert q>>n==0
    return q

def check(public, inference):
    assert len(public)==len(inference)
    checks=[]
    for x,y in zip(public,inference):
        assert x['case_id']==y['case_id']
        trust=x['trust'];d=x['signed'];t=d['schedule'];stim=d['stimuli'];cap=d['measurements']
        assert trust['expected_schedule_sha256']==sha(t)
        assert sha(x['records'])==d['observations_sha256']
        for role,section in [('scheduler',t),('stimulus',stim),('collector',cap)]:
            signer=trust['roles'][role]['public_key_hex']
            msg=PREFIX+role.encode()+b'\x00'+c(section)
            sig=base64.b64decode(d['signatures'][role],validate=True)
            valid=True
            try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(signer)).verify(sig,msg)
            except Exception:valid=False
            if not valid:
                assert y['admission_status']=='REFUSED_SOURCE_INTEGRITY'
                checks.append({'case_id':x['case_id'],'outcome':'SIGNATURE_TAMPER_REFUSED'})
                break
        else:
            assert stim['schedule_sha256']==sha(t)
            assert cap['schedule_sha256']==sha(t) and cap['stimuli_sha256']==sha(stim)
            assert len(t['blocks'])==len(stim['blocks'])==len(cap['blocks'])
            block_checks=[]
            for p,truth,return_data in zip(t['blocks'],stim['blocks'],cap['blocks']):
                n=p['trials'];key=(p['epoch'],p['sensor'])
                assert (truth['epoch'],truth['sensor'])==key
                assert (return_data['epoch'],return_data['sensor'])==key
                q=b(truth['stimulus_b64'],n)
                mask=b(return_data['observed_b64'],n)
                measured=b(return_data['response_b64'],n)
                assert measured&~mask==0
                complete=mask.bit_count()==n
                errors=(q^measured).bit_count() if complete else None
                block_checks.append({'epoch':key[0],'sensor':key[1],
                  'scheduled':n,'observed':mask.bit_count(),'correct':n-errors if errors is not None else None})
            missing=any(row['observed']<row['scheduled'] for row in block_checks)
            if missing:
                assert y['admission_status']=='ABSTAIN_MISSING_OR_SELECTED_CALIBRATION_TRIALS'
                checks.append({'case_id':x['case_id'],'outcome':'SIGNED_MISSINGNESS_ABSTAIN'})
                continue
            assert y['admission_status']=='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER'
            # Independent high-precision one-sided null p-value for calibration support.
            # Under min supported gain, low-success counts are improbable.
            alpha=mp.mpf('0.05')/len(block_checks)
            would_reject=[]
            for row in block_checks:
                gain='0.15' if row['sensor']=='physical_probe' else '0.12'
                q=1/(1+mp.exp(-mp.mpf(gain)))
                n=row['scheduled'];k=row['correct']
                p_tail=mp.betainc(n-k,k+1,0,1-q,regularized=True) if k<n else mp.mpf(1)
                would_reject.append(p_tail<alpha)
            expected='ABSTAIN_BELOW_SUPPORTED_CALIBRATION' if any(would_reject) else 'NOT_REJECTED_CONDITIONAL'
            assert y['s8a_calibration_status']==expected
            checks.append({'case_id':x['case_id'],'outcome':'SIGNED_COMPLETE_CONDITIONAL_CHECK',
                           'independent_cp_status':expected,'block_counts':block_checks})
    return checks

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--out',required=True)
    opt=a.parse_args();src=Path(opt.source)
    protocol=src/'FROZEN_PROTOCOL.json';public=src/'PUBLIC_DOSSIERS.json';inf=src/'SEALED_OBSERVATION_ONLY_INFERENCE.json'
    report={'schema':'FFBBP_E7_S8_B_INDEPENDENT_RECALC_V1','claim':'SOFT_ONLY',
      'source_sha256':filehash(public),'inference_sha256':filehash(inf),
      'external_physical_authenticity_proved':False,
      'independent_of_ffbbp_modules':True,
      'checks':check(json.loads(public.read_text()),json.loads(inf.read_text()))}
    Path(opt.out).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('PASS',len(report['checks']),'signature, bitmap, completeness and independent binomial checks')
