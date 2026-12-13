"""Independent read-only journal chain and mathematical posterior comparison.

No journal/producer inference imports. Uses the separately coded full-law
reverse reference. SHA hashes prove internal byte consistency, NOT source
identity/authenticity or resistance to hostile rewrite of every row.
"""
import hashlib,json,sqlite3,sys
from pathlib import Path
from tools.verify_d24bb_independent import review as independent,stable,digest,CLAIM

SCHEMA='FFBBP_D24BB_4_SOURCE_CLOCKED_JOURNAL_V1'
PINS={'SHARED_CLOCK':'d2a4749942453c56b54719dec58f69d5ef88ffdda4f21ecb5b4358e34a937970',
      'INDEPENDENT_CLOCK':'bddb7df3b9f55b7693bac7c400d628270f8983a1c79e1d22cd08ff661fea7bf9'}
FAMILIES={'HG','C','O','CC'}

class Refusal(ValueError):pass

def hex_sha(text):return hashlib.sha256(text.encode()).hexdigest()

def _snapshot_refusal(sn,records,kind):
    if sn.get('schema')!=SCHEMA+'_SNAPSHOT' or sn.get('decision')!=CLAIM or sn.get('kind')!=kind:
        raise Refusal('journal snapshot claim/schema invalid')
    if set(records)!=FAMILIES:
        if sn.get('status')!='PARTIAL_SOFT_ONLY' or 'result' in sn or sn.get('present')!=sorted(records):
            raise Refusal('premature partial-posterior claim')
    else:
        if (sn.get('status')!='JOINT_SYNTHETIC_SOFT_ONLY' or
            sn.get('model_card_digest')!=PINS[kind] or
            sn.get('source_revisions')!={k:v['revision'] for k,v in records.items()}):
            raise Refusal('model/revision/source binding failed')
        source={fam:records[fam]['case'] for fam in FAMILIES}
        independent({k:source[k] for k in ('HG','C','O')},source['CC'],kind,sn['result'])
    return True

def verify(path):
    p=Path(path)
    with sqlite3.connect('file:'+p.resolve().as_posix()+'?mode=ro',uri=True) as db:
        meta=dict(db.execute('SELECT key,value FROM meta'))
        if meta.get('schema')!=SCHEMA or meta.get('kind') not in PINS or \
           meta.get('card_digest')!=PINS[meta['kind']] or meta.get('claim')!=CLAIM:
            raise Refusal('journal model authority invalid')
        kind=meta['kind'];max_lag=int(meta['max_lag_epochs'])
        if max_lag<0:raise Refusal('invalid replay lag policy')
        evs=db.execute('SELECT generation,family,revision,body,body_sha,prev_sha,tip_sha FROM events ORDER BY generation').fetchall()
        cp=db.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation').fetchall()
        live=db.execute('SELECT family,revision,generation,body,body_sha FROM active ORDER BY family').fetchall()
    if len(cp)!=len(evs)+1:raise Refusal('journal checkpoint count invalid')
    records={};tip='GENESIS';active={};highest=0;full_checkpoints=0
    for i,(gen,family,rev,body,bhash,prev,tipsha) in enumerate(evs,1):
        if gen!=i or bhash!=hex_sha(body) or prev!=tip:
            raise Refusal('event chain/source content mismatch')
        if tipsha!=digest({'schema':SCHEMA,'generation':gen,'prev':prev,'body_sha':bhash}):
            raise Refusal('journal chain tip mismatch')
        try:r=json.loads(body)
        except (json.JSONDecodeError,ValueError) as exc:raise Refusal('journal payload invalid') from exc
        if body!=stable(r) or r.get('schema')!=SCHEMA or set(r)!={'schema','family','revision','supersedes',
            'model_kind','model_card_digest','source_role','event_epoch','case','case_digest'}:
            raise Refusal('uncanonical/unknown journal fields')
        if family not in FAMILIES or rev!=r['revision'] or family!=r['family'] or r['model_kind']!=kind or \
           r['model_card_digest']!=PINS[kind] or type(r['event_epoch'])!=int or \
           r['event_epoch']!=(2 if family=='O' else 1):
            raise Refusal('wrong source law/family/epoch')
        old=records.get(family)
        if rev!=(old['revision']+1 if old else 1) or r['supersedes']!=(old['revision'] if old else None):
            raise Refusal('out-of-order revision')
        if highest and highest-r['event_epoch']>max_lag:raise Refusal('out-of-window revision')
        highest=max(highest,r['event_epoch'])
        case=r['case']
        if case.get('source_sha256' if family!='HG' else 'case_sha256')!=r['case_digest']:
            raise Refusal('source revision digest not bound')
        if family=='CC' and case.get('source_revision')!=rev:raise Refusal('clocked revision mismatch')
        records[family]=r;tip=tipsha
        active[family]=(family,rev,gen,body,bhash)
        n,s,h=cp[i]
        if n!=i or h!=hex_sha(s):raise Refusal('journal checkpoint hash mismatch')
        try:sn=json.loads(s)
        except (json.JSONDecodeError,ValueError) as exc:raise Refusal('bad checkpoint serialization') from exc
        if s!=stable(sn):raise Refusal('uncanonical checkpoint')
        _snapshot_refusal(sn,records,kind)
        if sn.get('status')=='JOINT_SYNTHETIC_SOFT_ONLY':full_checkpoints+=1
    if live!=sorted(active.values()):raise Refusal('incorrect active projection')
    n,s,h=cp[0]
    expected={'schema':SCHEMA+'_SNAPSHOT','status':'PARTIAL_SOFT_ONLY','decision':CLAIM,
              'kind':kind,'present':[],'missing':sorted(FAMILIES),'source_revisions':{}}
    if (n,s,h)!=(0,stable(expected),hex_sha(stable(expected))):raise Refusal('genesis checkpoint mismatch')
    return {'schema':'FFBBP_D24BB_INDEPENDENT_READONLY_JOURNAL_RECEIPT_V1',
            'status':'PASS_SCOPED_INTERNAL_JOURNAL_AND_MATH',
            'kind':kind,'events_independently_replayed':len(evs),
            'complete_posterior_checkpoint_count':full_checkpoints,
            'tip_sha256':tip,'claim':CLAIM,
            'not_authenticated_source_or_malicious_tamper_protection':True}

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: verify_d24bb_journal_readonly.py sqlite')
    print(stable(verify(sys.argv[1])))
