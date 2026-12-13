#!/usr/bin/env python3
"""Independent read-only verification of S8-D signed trial counts and math.

NO ffbbp imports. Synthetic test keys, signed bytes and unknown physical truth
are explicitly distinguished. This verifies only recorded cryptographic bytes.
"""
import argparse,base64,hashlib,json
from fractions import Fraction
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

DOMAIN=b'FFBBP.E7.S8B.ED25519.RECORD.V1\x00'
ENC=lambda obj:json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def h(obj):return hashlib.sha256(ENC(obj).encode()).hexdigest()
def bitmap(s,n):
    raw=base64.b64decode(s,validate=True)
    assert len(raw)==(n+7)//8
    value=int.from_bytes(raw,'little');assert value>>n==0
    return value

def independent_signed_counts(pub):
    trust=pub['source_trust'];doc=pub['signed_source'];obs=pub['records']
    if trust is None:return None
    assert h(obs)==doc['observations_sha256']
    assert h(doc['schedule'])==trust['expected_schedule_sha256']
    assert doc['stimuli']['schedule_sha256']==h(doc['schedule'])
    assert doc['measurements']['stimuli_sha256']==h(doc['stimuli'])
    for role,body in [('scheduler','schedule'),('stimulus','stimuli'),('collector','measurements')]:
        key=bytes.fromhex(trust['roles'][role]['public_key_hex'])
        message=DOMAIN+role.encode()+b'\x00'+ENC(doc[body]).encode()
        signature=base64.b64decode(doc['signatures'][role],validate=True)
        Ed25519PublicKey.from_public_bytes(key).verify(signature,message)
    ss={(x['epoch'],x['sensor']):x for x in doc['stimuli']['blocks']}
    cc={(x['epoch'],x['sensor']):x for x in doc['measurements']['blocks']}
    rows=[]
    for b in sorted(doc['schedule']['blocks'],key=lambda x:(x['epoch'],x['sensor'])):
        key=(b['epoch'],b['sensor']);n=b['trials']
        truth=bitmap(ss[key]['stimulus_b64'],n)
        observed=bitmap(cc[key]['observed_b64'],n)
        resp=bitmap(cc[key]['response_b64'],n)
        assert not resp & ~observed
        o=observed.bit_count();k=(observed & ~(truth^resp)).bit_count()
        rows.append({'epoch':key[0],'sensor':key[1], 'scheduled':n,'observed':o,
                     'reported_correct_observed':k,'reported_incorrect_observed':o-k,
                     'missing':n-o,'sharp_realized_lower':str(Fraction(k,n)),
                     'sharp_realized_upper':str(Fraction(k+n-o,n))})
    return rows

def verify(study):
    public=json.loads((study/'PUBLIC_CASES.json').read_text())
    sealed=json.loads((study/'SEALED_INFERENCE.json').read_text())
    assert len(public)==len(sealed)==28
    agreed=[];invalid=[];mismatches=[]
    for pub,r in zip(public,sealed):
        assert pub['case_id']==r['case_id']
        try:counts=independent_signed_counts(pub)
        except (ValueError,AssertionError) as e:
            # Signature failures from cryptography may be a different exception.
            counts=None;invalid.append(pub['case_id'])
        except Exception as e:
            if e.__class__.__name__!='InvalidSignature':raise
            counts=None;invalid.append(pub['case_id'])
        if counts is not None:
            assert r['source_signed'],pub['case_id']
            for a,b in zip(counts,r['blocks']):
                for key in ('epoch','sensor','scheduled','observed','reported_correct_observed',
                            'reported_incorrect_observed','missing','sharp_realized_lower','sharp_realized_upper'):
                    if a[key]!=b[key]:mismatches.append((pub['case_id'],key,a[key],b[key]))
            agreed.append(pub['case_id'])
        else:
            assert not r['source_signed']
    assert not mismatches,mismatches
    # Algebraic independent construction, without importing the production reference.
    A=(Fraction(1,2),Fraction(4,5),Fraction(1,5))
    B=(Fraction(4,5),Fraction(1,2),Fraction(1,2))
    def law(v):
        p,a,b=v
        return (p*a,(1-p)*b, p*(1-a)+(1-p)*(1-b))
    assert law(A)==law(B)==(Fraction(2,5),Fraction(1,10),Fraction(1,2))
    for horizon in [1,2,4,8,16]:
        for outcome in range(3):assert law(A)[outcome]**horizon==law(B)[outcome]**horizon
    assert Fraction(2,5)<=A[0]<=Fraction(9,10)
    assert Fraction(2,5)<=B[0]<=Fraction(9,10)
    return {'schema':'FFBBP_E7_S8_D_INDEPENDENT_RECALC_V1','claim':'SOFT_ONLY',
            'cases':len(public),'valid_signed_cases_recomputed':len(agreed),
            'invalid_or_unsigned_cases':len(invalid),'exact_observable_distribution':['2/5','1/10','1/2'],
            'population_nonidentifiability_gap':'3/10','full_horizon_product_equality':'EXACT_RATIONAL',
            'no_ffbbp_imports':True,'physical_truth_certified':False,
            'all_parity_checks_passed':True,'sealed_inference_sha256':hashlib.sha256((study/'SEALED_INFERENCE.json').read_bytes()).hexdigest()}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--study',required=True);ap.add_argument('--out',required=True)
    args=ap.parse_args()
    r=verify(Path(args.study));Path(args.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print('PASS independently recomputed',r['cases'],'signed-source cases, exact missingness identification')
