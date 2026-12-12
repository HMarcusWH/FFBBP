#!/usr/bin/env python3
"""S8-D locally frozen synthetic fault records (NOT external calibration)."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from scripts.e7_s8_d_generator import REGIMES,synthetic_case
from ffbbp.e7_s8_d_selection_identifiability import audit_s8d,indistinguishable_selection_pair
from ffbbp.common import Refusal
REPS=4
SOURCES=('ffbbp/e7_s8_d_selection_identifiability.py',
         'ffbbp/e7_s8_b_source_admission.py','ffbbp/cli.py',
         'scripts/e7_s8_d_generator.py','scripts/e7_s8_d_study.py')
FILENAMES=('FROZEN_PROTOCOL.json','GENERATION_RECEIPT.json','PUBLIC_CASES.json',
           'ORACLE_ONLY.json','SEALED_INFERENCE.json','INFERENCE_SEAL.json',
           'SEALED_SYNTHETIC_SCORE.json')
ENC=lambda d:(json.dumps(d,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n').encode()
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(ENC(obj));return digest(p)
def sources():return {n:digest(ROOT/n) for n in SOURCES}
def locked(out):
    p=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    if p['source_sha256']!=sources() or p['schema']!='FFBBP_E7_S8_D_FROZEN_FAULT_V1':
        raise RuntimeError('frozen source or protocol mismatch')
    return p

def freeze(out):
    if (out/'FROZEN_PROTOCOL.json').exists():raise RuntimeError('refusing to overwrite frozen protocol')
    save(out/'FROZEN_PROTOCOL.json',{'schema':'FFBBP_E7_S8_D_FROZEN_FAULT_V1',
       'claim':'SOFT_ONLY','source_sha256':sources(),
       'regimes':list(REGIMES),'replicates':REPS,'signed_test_key_roots_only':True,
       'source_truth_externally_validated':False,'population_IID_science':False,
       'predeclared_reference':'EXACT_THREE_OUTCOME_SELECTION_MODEL',
       'sequence':'freeze->generate->infer public-only->seal->score oracle-only'})

def generate(out):
    p=locked(out)
    if (out/'PUBLIC_CASES.json').exists():raise RuntimeError('refusing to regenerate existing public cases')
    pub=[];priv=[];i=0
    for regime in p['regimes']:
        for _ in range(p['replicates']):
            a,b=synthetic_case(i,regime);i+=1;pub.append(a);priv.append(b)
    u=save(out/'PUBLIC_CASES.json',pub)
    v=save(out/'ORACLE_ONLY.json',priv)
    save(out/'GENERATION_RECEIPT.json',{'schema':'FFBBP_E7_S8_D_GENERATION_V1',
        'cases':i,'public_sha256':u,'private_oracle_sha256':v,
        'not_real_physical_ground_truth':True})

def infer(out):
    locked(out)
    if (out/'SEALED_INFERENCE.json').exists():raise RuntimeError('inference already sealed')
    pub=json.loads((out/'PUBLIC_CASES.json').read_text());results=[]
    for c in pub:
        try:
            r=audit_s8d(c['records'],c['signed_source'],c['source_trust'])
            results.append({'case_id':c['case_id'],'status':r['decision'],
                'mathematical_status':r['mathematical_status'],
                'admission':r['source_s8b_status'],'source_signed':r['source_signature_verified'],
                'missing_total':sum(x['missing'] for x in r['blocks']),
                'blocks':r['blocks'],'physical_truth_certified':False})
        except Refusal as exc:
            results.append({'case_id':c['case_id'],'status':'REFUSED_INVALID_SIGNED_SOURCE',
                'reason':str(exc),'admission':'SOURCE_INVALID','source_signed':False,
                'missing_total':None,'blocks':[], 'physical_truth_certified':False})
    x=save(out/'SEALED_INFERENCE.json',results)
    save(out/'INFERENCE_SEAL.json',{'schema':'FFBBP_E7_S8_D_INFERENCE_SEAL_V1',
         'public_sha256':digest(out/'PUBLIC_CASES.json'),
         'inference_sha256':x,'private_oracle_not_read_before_sealing':True})

def score(out):
    locked(out)
    if (out/'SEALED_SYNTHETIC_SCORE.json').exists():raise RuntimeError('refusing to rescore frozen results')
    seal=json.loads((out/'INFERENCE_SEAL.json').read_text())
    if seal['public_sha256']!=digest(out/'PUBLIC_CASES.json') or seal['inference_sha256']!=digest(out/'SEALED_INFERENCE.json'):
        raise RuntimeError('sealed inference changed')
    inf=json.loads((out/'SEALED_INFERENCE.json').read_text());hidden=json.loads((out/'ORACLE_ONLY.json').read_text())
    assert len(inf)==len(hidden)==REPS*len(REGIMES)
    table={}
    for x,o in zip(inf,hidden):
        assert x['case_id']==o['case_id']
        name=o['regime'];r=table.setdefault(name,{'cases':0,'signed_byte_admitted':0,
             'missingness_abstained':0,'invalid_source_refused':0,
             'nonqualifying_complete':0,'physical_truth_certified':0})
        r['cases']+=1
        if x['source_signed']:r['signed_byte_admitted']+=1
        if x['status']=='ABSTAIN_S8B_MISSING_OR_SELECTED_CALIBRATION_TRIALS':r['missingness_abstained']+=1
        if x['status']=='REFUSED_INVALID_SIGNED_SOURCE':r['invalid_source_refused']+=1
        if x['status']=='REFER_TO_UNCHANGED_S8B_AND_S8C_GATES':r['nonqualifying_complete']+=1
    save(out/'SEALED_SYNTHETIC_SCORE.json',{'schema':'FFBBP_E7_S8_D_FROZEN_SOFTWARE_FALSIFICATION_V1',
       'cases':len(inf),'by_regime':table,'claim':'SOFT_ONLY',
       'signed_collusive_false_records_not_detected':table['SIGNED_COLLUSIVE_FALSE_PHYSICAL']['nonqualifying_complete'],
       'exact_selection_pair':indistinguishable_selection_pair(),
       'no_credible_physical_source_truth_or_population_inference':True,
       'source_protocol_sha256':digest(out/'FROZEN_PROTOCOL.json'),
       'inference_sha256':digest(out/'SEALED_INFERENCE.json')})

def replay(out):
    locked(out)
    with tempfile.TemporaryDirectory(prefix='ffbbp_s8d_replay_') as t:
        temp=Path(t)
        freeze(temp);generate(temp);infer(temp);score(temp)
        matches={n:digest(out/n)==digest(temp/n) for n in FILENAMES}
        if not all(matches.values()):raise RuntimeError('frozen replay is not byte identical '+str(matches))
        return matches

def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',choices=['freeze','generate','infer','score','replay','all'],default='all');p.add_argument('--out',required=True)
    args=p.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    if args.stage=='all':
        if (out/'FROZEN_PROTOCOL.json').exists():raise RuntimeError('never silently overwrite existing scientific stages')
        for f in (freeze,generate,infer,score):f(out)
        print('PASS S8D',len(json.loads((out/'SEALED_INFERENCE.json').read_text())),'locally frozen synthetic cases; no real physical science')
    elif args.stage=='replay':
        m=replay(out);print('PASS',len(m),'frozen stage files byte-identical')
    else:
        globals()[args.stage](out);print('PASS',args.stage)
if __name__=='__main__':main()
