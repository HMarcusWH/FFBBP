#!/usr/bin/env python3
"""Read-only independently structured S8-C signature and Fisher test audit.

NO FFBBP package imports. Re-implements signed byte construction, source
bitmaps, conditional contingency tables and decisions. Cryptographic signature
or p-value checks establish no physical experiment, truth, or independence.
"""
from __future__ import annotations
import argparse,base64,hashlib,json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from scipy.stats import fisher_exact

S8B_DOMAIN=b'FFBBP.E7.S8B.ED25519.RECORD.V1\x00'
S8C_DOMAIN=b'FFBBP.E7.S8C.WITNESS.RECORD.V1\x00'

def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return hashlib.sha256(encode(x)).hexdigest()
def filehash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def readbits(b64,n):
    raw=base64.b64decode(b64,validate=True)
    assert len(raw)==(n+7)//8
    val=int.from_bytes(raw,'little')
    assert val>>n==0
    return val

def verify_signature(pub,raw,signature):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(base64.b64decode(signature,validate=True),raw)
        return True
    except Exception:return False

def ptest(n,a,b,ab):
    # Distinct SciPy Fisher exact interface, not the production hypergeom-cdf call.
    table=[[ab,a-ab],[b-ab,n-a-b+ab]]
    lo=fisher_exact(table,alternative='less').pvalue
    hi=fisher_exact(table,alternative='greater').pvalue
    return min(1.,2*min(lo,hi))

def check(public,inference):
    assert len(public)==len(inference)
    evaluated=[];count_tests=0
    for case,res in zip(public,inference):
        assert case['case_id']==res['case_id']
        tr=case['source_trust'];d=case['signed_source'];wt=case['witness_trust'];w=case['signed_witness']
        roots_ok=tr['expected_schedule_sha256']==digest(d['schedule']) and wt['s8b_trust_sha256']==digest(tr)
        assert roots_ok
        base_signature=[]
        for role,payload in [('scheduler',d['schedule']),('stimulus',d['stimuli']),('collector',d['measurements'])]:
            msg=S8B_DOMAIN+role.encode()+b'\x00'+encode(payload)
            base_signature.append(verify_signature(tr['roles'][role]['public_key_hex'],msg,d['signatures'][role]))
        assert all(base_signature)
        raw_witness={k:v for k,v in w.items() if k!='signature'}
        w_ok=verify_signature(wt['witness_public_key_hex'],S8C_DOMAIN+encode(raw_witness),w['signature'])
        if not w_ok:
            assert res['status']=='REFUSED_INVALID_SIGNED_EVIDENCE'
            evaluated.append({'case_id':case['case_id'],'status':res['status'],'checked_tables':0})
            continue
        assert w['schedule_sha256']==digest(d['schedule'])
        assert w['captures_sha256']==digest(d['measurements'])
        complete=True
        for s,c,v in zip(d['stimuli']['blocks'],d['measurements']['blocks'],w['blocks']):
            n=s['trials'];mx=(1<<n)-1
            if readbits(c['observed_b64'],n)!=mx or readbits(v['observed_b64'],n)!=mx:
                complete=False
        if not complete:
            assert res['status'] in ('ABSTAIN_S8B_SOURCE_NOT_ADMITTED','ABSTAIN_UNSUPPORTED_PAIRED_COVERAGE')
            evaluated.append({'case_id':case['case_id'],'status':res['status'],'checked_tables':0})
            continue
        assert res['tests']==6*len(w['blocks'])
        alpha=.05/(6*len(w['blocks']));corr=0;drift=0
        for s,c,v in zip(d['stimuli']['blocks'],d['measurements']['blocks'],w['blocks']):
            n=s['trials'];mx=(1<<n)-1
            truth=readbits(s['stimulus_b64'],n)
            source=readbits(c['response_b64'],n)
            witness=readbits(v['witness_response_b64'],n)
            good_source=mx^(truth^source);good_witness=mx^(truth^witness)
            lo=(1<<(n//2))-1;hi=mx^lo
            for half in (lo,hi):
                for truthval in (0,1):
                    mask=half&(truth if truthval else mx^truth)
                    N=mask.bit_count();A=(mask&good_source).bit_count();B=(mask&good_witness).bit_count()
                    AB=(mask&good_source&good_witness).bit_count()
                    if ptest(N,A,B,AB)<alpha:corr+=1
            for stream in (good_source,good_witness):
                early=(lo&stream).bit_count();late=(hi&stream).bit_count()
                if ptest(n,early+late,n//2,early)<alpha:drift+=1
        assert corr==res['correlation_flags'],(case['case_id'],corr,res['correlation_flags'])
        assert drift==res['drift_flags'],(case['case_id'],drift,res['drift_flags'])
        status='ABSTAIN_CORRELATED_AND_DRIFT_EVIDENCE' if corr and drift else (
           'ABSTAIN_CORRELATED_WITNESS_EVIDENCE' if corr else (
           'ABSTAIN_WITHIN_EPOCH_DRIFT_EVIDENCE' if drift else 'NOT_REJECTED_CONDITIONAL'))
        assert status==res['status'],(case['case_id'],status,res['status'])
        count_tests+=len(w['blocks'])*6
        evaluated.append({'case_id':case['case_id'],'status':status,'checked_tables':len(w['blocks'])*6,
                          'correlation_flags':corr,'drift_flags':drift})
    return {'schema':'FFBBP_E7_S8_C_INDEPENDENT_WITNESS_RECALC_V1',
            'claim':'SOFT_ONLY','cases_checked':len(evaluated),'recomputed_conditional_tables':count_tests,
            'all_parity_checks_passed':True,'external_source_or_truth_authenticated':False,
            'support_falsifier_not_proof_of_source_independence':True,
            'negative_signed_false_record_retained':True,
            'cases':evaluated}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--study',required=True);p.add_argument('--out',required=True)
    args=p.parse_args();base=Path(args.study)
    pub=json.loads((base/'PUBLIC_CASES.json').read_text())
    inf=json.loads((base/'SEALED_INFERENCE.json').read_text())
    report=check(pub,inf);report['public_sha256']=filehash(base/'PUBLIC_CASES.json')
    report['sealed_inference_sha256']=filehash(base/'SEALED_INFERENCE.json')
    Path(args.out).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('PASS independent witness and drift audit',len(pub),'cases',report['recomputed_conditional_tables'],'conditional tables')
