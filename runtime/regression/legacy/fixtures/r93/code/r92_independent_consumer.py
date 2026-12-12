"""Independent read-only R92/R90 finite synthetic journal and exact posterior checker.

Never imports FFBBP owner, service, R83 or R85 modules; only standard Python.
No claims about external authenticity or operational identity are made.
"""
from __future__ import annotations
import argparse,hashlib,itertools,json,sqlite3,re
from pathlib import Path
from fractions import Fraction as F

POLICY_SHA='9e36f8b5ffb3beadd5d52cae7b7e2be821c5eb27b373aa1241c353e45cc4e175'
CONTRACT_SHA='7d8ea20dc7364658f65f332fb008d5e7fa2711bf3a9370ed382a6d3fbdaab26a'
PROFILE='R90_THREE_EPOCH_MARKED_OPPORTUNITY_SYNTHETIC_V1'
GENESIS='0'*64

def canonical(obj):return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
def digest(obj):return hashlib.sha256(canonical(obj)).hexdigest()
def filehash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def formatq(x):return f'{x.numerator}/{x.denominator}'
def require(b,why):
    if not b:raise ValueError('R92_CONSUMER_'+why)

def mark_probability(law,z,marks,mode):
    if marks is None:return F(1)
    cells={(0,0):F(1)}
    types=law['types']
    slots=[(F(law['detection'][name][z]),F(law['score_high'][name][z])) for name in types]
    slots.append((F(law['clutter_detection'][z]),F(law['clutter_high'][z])))
    for p,h in slots:
        nxt={}
        for (hi,lo),w in cells.items():
            for (dh,dl),q in (((0,0),1-p),((1,0),p*h),((0,1),p*(1-h))):
                key=(hi+dh,lo+dl);nxt[key]=nxt.get(key,F(0))+w*q
        cells=nxt
    if mode=='all_scores':return cells.get(tuple(marks),F(0))
    return sum((v for (hi,lo),v in cells.items() if hi==marks),F())

def posterior(law,observations,mode):
    masses={}
    for path in itertools.product((0,1),repeat=3):
        mass=F(law['initial_z'][path[0]])
        for t,z in enumerate(path):
            if t:mass*=F(law['k_z'][path[t-1]][z])
            a=F(law['initial_available'][z] if t==0 else law['available_given_prev'][int(observations[t-1] is not None)][z])
            mass*=a if observations[t] is not None else 1-a
            mass*=mark_probability(law,z,observations[t],mode)
        masses[''.join(map(str,path))]=mass
    total=sum(masses.values(),F())
    return formatq(total),{k:formatq(v/total) for k,v in masses.items()} if total>0 else None

def replay(db_path,fixture_path,protocol_path,policy_path):
    require(filehash(policy_path)==POLICY_SHA,'POLICY_PIN')
    pol=json.loads(Path(policy_path).read_bytes())
    require(filehash(fixture_path)==pol['fixture_sha256'],'MODEL_FIXTURE_PIN')
    require(filehash(protocol_path)==pol['source_protocol_sha256'],'SOURCE_PROTOCOL_PIN')
    law=json.loads(Path(fixture_path).read_bytes());proto=json.loads(Path(protocol_path).read_bytes())
    require(law['synthetic_only'] is True and law['epochs']==3 and law['clutter_slots']==1,'SYNTHETIC_LAW')
    require(proto['synthetic_only'] is True and proto['source_id']=='R88_ABSTRACT_SYNTHETIC_SOURCE','SYNTHETIC_PROTOCOL')
    p=Path(db_path);require(p.is_file() and not p.is_symlink(),'DB_PATH')
    try:db=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True,timeout=6)
    except sqlite3.Error as exc:raise ValueError('R92_CONSUMER_DB_OPEN') from exc
    try:
        rec=db.execute('SELECT schema,profile,contract_sha,fixture_sha,source_sha,mode,head,count FROM identity').fetchall()
        require(len(rec)==1,'DB_IDENTITY_ROWS');row=rec[0]
        require(row[:5]==('FFBBP_R90_NATIVE_THREE_EPOCH_OWNER_V1',PROFILE,CONTRACT_SHA,pol['fixture_sha256'],pol['source_protocol_sha256']),'DB_IDENTITY')
        mode=row[5];require(mode in ('all_scores','high_only'),'DB_MODE')
        rows=db.execute('SELECT seq,epoch,rev,event_json,prev_head,head FROM revisions ORDER BY seq').fetchall()
        names={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall()}
        require({'r90_no_update','r90_no_delete'}.issubset(names),'IMMUTABLE_TRIGGER')
    finally:db.close()
    current=GENESIS;latest={}
    for i,(seq,t,rev,raw,prev,h) in enumerate(rows,1):
        require(seq==i and prev==current,'SEQUENCE_OR_PARENT')
        evt=json.loads(raw);require(raw==canonical(evt).decode(),'CANONICAL_EVENT')
        require(set(evt)=={'schema','study','synthetic_only','source_id','source_provenance_sha256','model_fixture_sha256','epoch','event_time_tick','clock_semantics','event_id','revision','score_mode','kind','high','low','partition','factor_digest'},'EVENT_KEYS')
        require(evt['synthetic_only'] is True and evt['partition']=='SYNTHETIC_ONLY' and evt['schema']=='FFBBP_R88_OBSERVATION_OPPORTUNITY_V1','SOURCE_ONLY')
        require(evt['source_id']==proto['source_id'] and evt['source_provenance_sha256']==proto['source_provenance_sha256'] and evt['model_fixture_sha256']==pol['fixture_sha256'],'SOURCE_PIN')
        require(t==evt['epoch'] and 0<=t<3 and rev==evt['revision'] and type(rev)==int and evt['event_id']==proto['event_ids'][t] and evt['event_time_tick']==t and evt['clock_semantics']=='EXACT_DISCRETE_ONLY','EPOCH')
        require(evt['score_mode']==mode and evt['factor_digest']==digest({k:v for k,v in evt.items() if k!='factor_digest'}),'FACTOR_DIGEST')
        old=latest.get(t);require(rev==(old['revision']+1 if old else 1),'REVISION_ORDER')
        require(old is not None or evt['kind']!='RETRACT','INITIAL_RETRACTION')
        event_hash=digest({'seq':i,'epoch':t,'revision':rev,'previous_head':current,'event_sha256':evt['factor_digest'],'model_id':PROFILE})
        require(h==event_hash,'HASH_CHAIN')
        if evt['kind'] in ('UNAVAILABLE','RETRACT'):
            require(evt['high'] is None and evt['low'] is None,'ABSENCE_MARKS')
        elif evt['kind']=='AVAILABLE_EMPTY':
            require(mode=='all_scores' and evt['high']==0 and evt['low']==0,'EMPTY_MARKS')
        elif evt['kind']=='FULL_MARKS':
            require(mode=='all_scores' and type(evt['high'])==int and type(evt['low'])==int and 1<=evt['high']+evt['low']<=3,'FULL_MARKS')
        elif evt['kind']=='CENSORED_HIGH_ONLY':
            require(mode=='high_only' and type(evt['high'])==int and 0<=evt['high']<=3 and evt['low'] is None,'CENSORED_MARKS')
        else:raise ValueError('R92_CONSUMER_UNKNOWN_KIND')
        latest[t]=evt;current=h
    require(row[6]==current and row[7]==len(rows),'COMMITTED_HEAD')
    active={t:v for t,v in latest.items() if v['kind']!='RETRACT'}
    out={'schema':'FFBBP_R92_INDEPENDENT_CONSUMER_REPLAY_V1','status':'REFUSE_INCOMPLETE_OR_RETRACTED',
         'journal_head':current,'journal_length':len(rows),'active_factor_count':len(active),
         'source_revision_roster':{str(t):v['revision'] for t,v in sorted(latest.items())},
         'mode':mode,'exact_evidence':None,'path_posterior':None,
         'source_and_chain_verified':True,'no_ffbbp_import':True,
         'real_source_admitted':False,'full_release_authorized':False}
    if len(active)!=3:return out
    obs=[]
    for t in range(3):
        e=active[t];kind=e['kind']
        obs.append(None if kind=='UNAVAILABLE' else (0,0) if kind=='AVAILABLE_EMPTY' else (e['high'],e['low']) if kind=='FULL_MARKS' else e['high'])
    ev,post=posterior(law,obs,mode)
    return {**out,'status':'PASS_FINITE_SYNTHETIC_REPLAY' if post is not None else 'REFUSE_ZERO_EVIDENCE',
            'exact_evidence':ev,'path_posterior':post}

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for name in ('db','fixture','protocol','policy'):ap.add_argument('--'+name,required=True)
    args=ap.parse_args()
    try:print(json.dumps(replay(args.db,args.fixture,args.protocol,args.policy),sort_keys=True))
    except Exception as e:
        print(json.dumps({'status':'REFUSED','reason':str(e),'full_release_authorized':False},sort_keys=True));raise SystemExit(2)
