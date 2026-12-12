"""R90 separate, exact-rational synthetic three-epoch native posterior owner.

Not N29, R81, D24 or a real-world H/G/C/O model. Source R88 event messages
are admitted as typed synthetic observations and evaluated under a distinct
R83-equivalent likelihood implemented here without R83/R88 math calls.
No identity, tracking, surveillance, externally authenticated custody, or real input.
"""
from __future__ import annotations
from contextlib import closing
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
from hashlib import sha256
import json, os, sqlite3, re, tempfile

SCHEMA='FFBBP_R90_NATIVE_THREE_EPOCH_OWNER_V1'
PROFILE_ID='R90_THREE_EPOCH_MARKED_OPPORTUNITY_SYNTHETIC_V1'
TYPED_SCHEMA='FFBBP_R90_TYPED_SYNTHETIC_OPPORTUNITY_V1'
RELEASE='PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'
CONTRACT_SHA='7d8ea20dc7364658f65f332fb008d5e7fa2711bf3a9370ed382a6d3fbdaab26a'
GENESIS='0'*64
EVENT_FIELDS={'schema','study','synthetic_only','source_id','source_provenance_sha256','model_fixture_sha256',
              'epoch','event_time_tick','clock_semantics','event_id','revision','score_mode','kind','high','low','partition','factor_digest'}

class Refusal(ValueError):pass

class RevisionBudgetExceeded(Refusal):
    """A new revision would exceed the caller's frozen journal limit."""

def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
def digest(x):return sha256(canonical(x)).hexdigest()
def hash_raw(x):return sha256(x).hexdigest()
def rational(x):
    if type(x) not in (int,str) or type(x) is bool:raise Refusal('R90_NON_EXACT_PROBABILITY')
    try:q=Q(x)
    except (ValueError,TypeError,ZeroDivisionError) as e:raise Refusal('R90_INVALID_RATIONAL') from e
    if not 0<=q<=1:raise Refusal('R90_PROBABILITY_OUT_OF_RANGE')
    return q

def model_from_fixture(fixture):
    required={'schema','synthetic_only','epochs','types','clutter_slots','initial_z','k_z',
              'initial_available','available_given_prev','detection','score_high','clutter_detection','clutter_high'}
    if type(fixture) is not dict or set(fixture)!=required or fixture.get('schema')!='FFBBP_R83_JOINT_OPPORTUNITY_TOY_V1' or fixture['synthetic_only'] is not True:
        raise Refusal('R90_NOT_FROZEN_SYNTHETIC_MODEL')
    if fixture['epochs']!=3 or fixture['types']!=['abstract_small','abstract_large'] or fixture['clutter_slots']!=1:
        raise Refusal('R90_UNSUPPORTED_MODEL_CARDINALITY')
    for key in ('initial_z','initial_available','clutter_detection','clutter_high'):
        if type(fixture[key]) is not list or len(fixture[key])!=2:
            raise Refusal('R90_BAD_MODEL_VECTOR')
        for x in fixture[key]:rational(x)
    for key in ('k_z','available_given_prev'):
        if type(fixture[key]) is not list or len(fixture[key])!=2 or any(type(row) is not list or len(row)!=2 for row in fixture[key]):
            raise Refusal('R90_BAD_MODEL_MATRIX')
        for row in fixture[key]:
            for x in row:rational(x)
    for key in ('detection','score_high'):
        if type(fixture[key]) is not dict or set(fixture[key])!=set(fixture['types']):raise Refusal('R90_BAD_MODEL_SOURCE_TYPES')
        for row in fixture[key].values():
            if type(row) is not list or len(row)!=2:raise Refusal('R90_BAD_MODEL_SOURCE_VECTOR')
            for x in row:rational(x)
    if sum(map(rational,fixture['initial_z']))!=1 or any(sum(map(rational,row))!=1 for row in fixture['k_z']):
        raise Refusal('R90_BAD_MARKOV_NORMALIZATION')
    return fixture

def weight_available(law,t,z,available,prev_available):
    a=rational(law['initial_available'][z] if t==0 else law['available_given_prev'][int(prev_available)][z])
    return a if available else 1-a

def mark_probability(law,z,obs,mode):
    if obs is None:return Q(1)
    slots=[]
    for name in law['types']:
        slots.append((rational(law['detection'][name][z]),rational(law['score_high'][name][z])))
    slots.append((rational(law['clutter_detection'][z]),rational(law['clutter_high'][z])))
    coefficients={(0,0):Q(1)}
    for p,hp in slots:
        factors=[((0,0),1-p),((1,0),p*hp),((0,1),p*(1-hp))]
        new={}
        for (h,l),v in coefficients.items():
            for (dh,dl),w in factors:
                k=(h+dh,l+dl);new[k]=new.get(k,Q(0))+v*w
        coefficients=new
    if mode=='all_scores':return coefficients.get(tuple(obs),Q(0))
    return sum((v for (h,l),v in coefficients.items() if h==obs),Q(0))

def native_path_masses(law,obs,mode):
    if mode not in ('all_scores','high_only') or type(obs) not in (tuple,list) or len(obs)!=3:
        raise Refusal('R90_UNSUPPORTED_OBSERVATION_SEQUENCE')
    for item in obs:
        if item is None:continue
        if mode=='all_scores':
            if type(item) not in (tuple,list) or len(item)!=2 or any(type(x) is not int or x<0 for x in item) or sum(item)>3:
                raise Refusal('R90_BAD_COMPLETE_MARKS')
        elif type(item) is not int or not 0<=item<=3:raise Refusal('R90_BAD_CENSORED_COUNT')
    emissions={(t,z):mark_probability(law,z,obs[t],mode) for t in range(3) for z in (0,1)}
    masses={}
    for zs in product((0,1),repeat=3):
        mass=rational(law['initial_z'][zs[0]])
        for t,z in enumerate(zs):
            if t:mass*=rational(law['k_z'][zs[t-1]][z])
            av=obs[t] is not None
            mass*=weight_available(law,t,z,av,obs[t-1] is not None if t else None)
            mass*=emissions[t,z]
        masses[zs]=mass
    return masses

def event_observation(event):
    kind=event['kind']
    if kind=='UNAVAILABLE':return None
    if kind=='AVAILABLE_EMPTY':return (0,0)
    if kind=='FULL_MARKS':return (event['high'],event['low'])
    if kind=='CENSORED_HIGH_ONLY':return event['high']
    raise Refusal('R90_RETRACTION_IS_ABSENT_FACTOR')

def typed_event(event):
    kinds={'UNAVAILABLE':'UNAVAILABLE_INFORMATIVE', 'AVAILABLE_EMPTY':'AVAILABLE_EMPTY_FULL',
           'FULL_MARKS':'FULL_HIGH_LOW', 'CENSORED_HIGH_ONLY':'AVAILABLE_CENSORED_HIGH_ONLY',
           'RETRACT':'TOMBSTONE_ABSENT'}
    status=kinds[event['kind']]
    if event['kind']=='CENSORED_HIGH_ONLY' and event['high']==0:
        status='AVAILABLE_CENSORED_ZERO_HIGH'
    return {'schema':TYPED_SCHEMA,'synthetic_only':True,
            'source_id':event['source_id'],'event_id':event['event_id'],
            'epoch':event['epoch'],'event_time_tick':event['event_time_tick'],
            'source_revision':event['revision'],'score_mode':event['score_mode'],
            'status':status,'high':event['high'],'low':event['low'],
            'factor_digest':event['factor_digest'],
            'not_f001':True,'not_physical':True}

def check_event(event,source_protocol,mode):
    if type(event) is not dict or set(event)!=EVENT_FIELDS:raise Refusal('R90_SOURCE_EVENT_SCHEMA_MISMATCH')
    if (event['schema'],event['study'],event['synthetic_only'],event['partition'])!=('FFBBP_R88_OBSERVATION_OPPORTUNITY_V1','R88',True,'SYNTHETIC_ONLY') or type(event['synthetic_only']) is not bool:
        raise Refusal('R90_NON_SYNTHETIC_SOURCE_REFUSED')
    if mode not in ('all_scores','high_only') or event['score_mode']!=mode:raise Refusal('R90_CROSS_SCORE_MODE_REFUSED')
    if event['source_id']!=source_protocol['source_id'] or event['source_provenance_sha256']!=source_protocol['source_provenance_sha256'] or event['model_fixture_sha256']!=source_protocol['model_fixture_sha256']:
        raise Refusal('R90_SOURCE_OR_MODEL_MISMATCH')
    t=event['epoch']
    if type(t) is not int or not 0<=t<3 or event['event_id']!=source_protocol['event_ids'][t]:raise Refusal('R90_EPOCH_OR_SOURCE_ID')
    if type(event['event_time_tick']) is not int or event['event_time_tick']!=source_protocol['event_time_ticks'][t] or event['clock_semantics']!='EXACT_DISCRETE_ONLY':
        raise Refusal('R90_UNSUPPORTED_CLOCK')
    if type(event['revision']) is not int or event['revision']<1:raise Refusal('R90_REVISION_INVALID')
    kind=event['kind']; hi=event['high'];lo=event['low']
    if kind in ('UNAVAILABLE','RETRACT'):
        if hi is not None or lo is not None:raise Refusal('R90_ABSENT_OR_RETRACTED_CARRIES_MARKS')
    elif kind=='AVAILABLE_EMPTY':
        if mode!='all_scores' or hi!=0 or lo!=0 or type(hi) is not int or type(lo) is not int:raise Refusal('R90_BAD_ACTIVE_EMPTY')
    elif kind=='FULL_MARKS':
        if mode!='all_scores' or type(hi) is not int or type(lo) is not int or min(hi,lo)<0 or hi+lo>3 or hi+lo==0:raise Refusal('R90_BAD_FULL_MARKS')
    elif kind=='CENSORED_HIGH_ONLY':
        if mode!='high_only' or type(hi) is not int or not 0<=hi<=3 or lo is not None:raise Refusal('R90_BAD_CENSORING')
    else:raise Refusal('R90_UNKNOWN_STATUS')
    if type(event['factor_digest']) is not str or not re.fullmatch('[0-9a-f]{64}',event['factor_digest']) or event['factor_digest']!=digest({k:v for k,v in event.items() if k!='factor_digest'}):
        raise Refusal('R90_SOURCE_EVENT_DIGEST_INVALID')
    return event

class R90NativeOwner:
    """Isolated SQLite owner, own R83-equivalent likelihood, no R88 posterior calls."""
    def __init__(self,path,*,fixture_path,source_protocol_path,mode,create=False,
                 expected_fixture_sha256,expected_source_protocol_sha256):
        root=Path(__file__).resolve().parent
        if hash_raw((root/'r90_native_contract.json').read_bytes())!=CONTRACT_SHA:raise Refusal('R90_CHANGED_MODEL_CONTRACT')
        self.contract=json.loads((root/'r90_native_contract.json').read_bytes())
        if self.contract['source_archives_sha256']['R04']!='b26a9f4af504330599981cac3042cfcd6aa22f6d953e49b4fd01203cf48cdc82':raise Refusal('R90_SOURCE_IDENTITY_CHANGED')
        self.path=Path(path)
        if self.path.is_symlink() or not self.path.parent.is_dir() or self.path.suffix!='.sqlite3':raise Refusal('R90_UNSAFE_JOURNAL_LOCATION')
        if self.path.exists() and (not self.path.is_file() or create):raise Refusal('R90_EXISTING_OR_NONFILE_JOURNAL')
        if not create and not self.path.is_file():raise Refusal('R90_MISSING_JOURNAL')
        if mode not in self.contract['modes']:raise Refusal('R90_UNSUPPORTED_SCORE_MODE')
        raw_fixture=Path(fixture_path).read_bytes();raw_source=Path(source_protocol_path).read_bytes()
        if hash_raw(raw_fixture)!=self.contract['fixture_sha256'] or hash_raw(raw_fixture)!=expected_fixture_sha256:
            raise Refusal('R90_FIXTURE_SOURCE_HASH_MISMATCH')
        if hash_raw(raw_source)!=self.contract['source_protocol_sha256'] or hash_raw(raw_source)!=expected_source_protocol_sha256:
            raise Refusal('R90_SOURCE_PROTOCOL_HASH_MISMATCH')
        self.model=model_from_fixture(json.loads(raw_fixture))
        self.source_protocol=json.loads(raw_source)
        if (self.source_protocol['schema']!='FFBBP_R88_SYNTHETIC_FACTOR_PROTOCOL_V1' or
            self.source_protocol['source_id']!='R88_ABSTRACT_SYNTHETIC_SOURCE' or
            self.source_protocol['model_fixture_sha256']!=expected_fixture_sha256 or
            self.source_protocol['study']!='R88' or self.source_protocol['synthetic_only'] is not True or
            self.source_protocol['programme']!=RELEASE):raise Refusal('R90_SOURCE_PROTOCOL_SEMANTIC_MISMATCH')
        self.mode=mode
        if create:self._initialize()
        self.verify()

    def _db(self, path=None):
        # A missing journal must never be recreated implicitly by a read or a write.
        db_path = self.path if path is None else path
        conn=sqlite3.connect(db_path.absolute().as_uri()+'?mode=rw',uri=True,timeout=6,isolation_level=None)
        conn.execute('PRAGMA foreign_keys=ON')
        return conn

    def _initialize(self):
        # Complete and sync the private database before publishing it. A hard
        # link on this same filesystem fails atomically if another creator won.
        with tempfile.TemporaryDirectory(dir=self.path.parent, prefix='.r90-') as tmp:
            staged = Path(tmp) / 'new.sqlite3'
            staged.touch(mode=0o600, exist_ok=False)
            self._bootstrap(staged)
            with staged.open('rb') as file:
                os.fsync(file.fileno())
            try:
                os.link(staged, self.path)
            except FileExistsError as exc:
                raise Refusal('R90_EXISTING_OR_NONFILE_JOURNAL') from exc
            directory = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)

    def _bootstrap(self, path):
        db=self._db(path)
        try:
            db.execute('PRAGMA journal_mode=DELETE')
            db.execute('PRAGMA synchronous=FULL')
            db.execute('BEGIN IMMEDIATE')
            db.execute('''CREATE TABLE identity(id INTEGER PRIMARY KEY CHECK(id=1), schema TEXT NOT NULL,
              profile TEXT NOT NULL,contract_sha TEXT NOT NULL,fixture_sha TEXT NOT NULL,
              source_sha TEXT NOT NULL,mode TEXT NOT NULL,head TEXT NOT NULL,count INTEGER NOT NULL)''')
            db.execute('''CREATE TABLE revisions(seq INTEGER PRIMARY KEY,epoch INTEGER NOT NULL,rev INTEGER NOT NULL,
              event_json TEXT NOT NULL,prev_head TEXT NOT NULL,head TEXT NOT NULL,
              UNIQUE(epoch,rev))''')
            for op in ('UPDATE','DELETE'):
                db.execute(f'''CREATE TRIGGER r90_no_{op.lower()} BEFORE {op} ON revisions
                BEGIN SELECT RAISE(ABORT,'R90_APPEND_ONLY'); END''')
            db.execute('INSERT INTO identity VALUES(1,?,?,?,?,?,?,?,?)',
                (SCHEMA,PROFILE_ID,CONTRACT_SHA,self.contract['fixture_sha256'],
                 self.contract['source_protocol_sha256'],self.mode,GENESIS,0))
            self._scan(db)
            db.execute('COMMIT')
        except Exception:
            if db.in_transaction:db.execute('ROLLBACK')
            raise
        finally:db.close()

    def _scan(self,db):
        ident=db.execute('SELECT schema,profile,contract_sha,fixture_sha,source_sha,mode,head,count FROM identity').fetchall()
        expected=(SCHEMA,PROFILE_ID,CONTRACT_SHA,self.contract['fixture_sha256'],self.contract['source_protocol_sha256'],self.mode)
        if len(ident)!=1 or tuple(ident[0][:6])!=expected:raise Refusal('R90_IDENTITY_CHANGED')
        current=GENESIS;latest={}
        rows=db.execute('SELECT seq,epoch,rev,event_json,prev_head,head FROM revisions ORDER BY seq').fetchall()
        for i,(seq,epoch,rev,txt,prev,head) in enumerate(rows,1):
            if seq!=i or prev!=current:raise Refusal('R90_REPLAY_SEQUENCE_OR_PARENT_MISMATCH')
            try:evt=json.loads(txt)
            except (ValueError,TypeError) as e:raise Refusal('R90_INVALID_JOURNAL_JSON') from e
            check_event(evt,self.source_protocol,self.mode)
            if epoch!=evt['epoch'] or rev!=evt['revision'] or txt!=canonical(evt).decode():raise Refusal('R90_JOURNAL_EVENT_BYTES_CHANGED')
            old=latest.get(epoch)
            if old is None:
                if rev!=1 or evt['kind']=='RETRACT':raise Refusal('R90_BAD_INITIAL_REVISION')
            elif rev!=old['revision']+1:raise Refusal('R90_REVISION_GAP_OR_DUPLICATE')
            h=digest({'seq':seq,'epoch':epoch,'revision':rev,'previous_head':current,'event_sha256':evt['factor_digest'],'model_id':PROFILE_ID})
            if head!=h:raise Refusal('R90_HASH_CHAIN_MISMATCH')
            current=head;latest[epoch]=evt
        if ident[0][6]!=current or ident[0][7]!=len(rows):raise Refusal('R90_COMMITTED_HEAD_OR_COUNT_MISMATCH')
        return current,latest,rows

    def _read(self):
        # With autocommit, the connection context alone does not start a
        # transaction for SELECT. Identity and revisions must share a snapshot.
        with closing(self._db()) as db, db:
            db.execute('BEGIN')
            return self._scan(db)

    def verify(self):
        head,latest,rows=self._read()
        return {'head':head,'total_revisions':len(rows),'active_factor_count':sum(e['kind']!='RETRACT' for e in latest.values()),
                'distinct_epochs':len(latest),'synthetic_only':True}

    def apply(self,event,expected_head,*,max_rows=None):
        """Append or recover an exact historical commit from its verified row.

        A receipt names its own prefix, which may have since been superseded.
        Call verify() for the current head before issuing a new mutation.
        """
        if type(event) is dict:
            event=event.copy()
        check_event(event,self.source_protocol,self.mode)
        if type(expected_head) is not str or not re.fullmatch('[0-9a-f]{64}',expected_head):raise Refusal('R90_BAD_CAS_TOKEN')
        if max_rows is not None and (type(max_rows) is not int or max_rows < 1):
            raise Refusal('R90_INVALID_REVISION_BUDGET')
        text=canonical(event).decode()
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE')
            current,latest,rows=self._scan(db)
            if expected_head!=current:
                # The verified row itself is the durable receipt. Recover only
                # the exact event committed against this exact parent. Never
                # append or resurrect an old revision when handling a retry.
                for seq,_,_,stored,parent,head in rows:
                    if parent==expected_head and stored==text:
                        db.execute('COMMIT')
                        return {'status':'IDEMPOTENT_DUPLICATE','head':head,'journal_length':seq}
                raise Refusal('R90_STALE_EXPECTED_HEAD')
            t=event['epoch'];old=latest.get(t);rev=event['revision']
            if old is None:
                if rev!=1 or event['kind']=='RETRACT':raise Refusal('R90_INITIAL_REVISION_INVALID')
            else:
                if rev==old['revision']:
                    if event!=old:raise Refusal('R90_CONFLICTING_DUPLICATE')
                    db.execute('COMMIT')
                    return {'status':'IDEMPOTENT_DUPLICATE','head':current,'journal_length':len(rows)}
                if rev<=old['revision']:raise Refusal('R90_STALE_REVISION')
                if rev!=old['revision']+1:raise Refusal('R90_REVISION_GAP')
            # A committed duplicate costs no extra slot. Limit testing and
            # insertion share the same writer transaction and verified rows.
            if max_rows is not None and len(rows)>=max_rows:
                raise RevisionBudgetExceeded('R90_REVISION_BUDGET_EXHAUSTED')
            seq=len(rows)+1
            h=digest({'seq':seq,'epoch':t,'revision':rev,'previous_head':current,
                      'event_sha256':event['factor_digest'],'model_id':PROFILE_ID})
            db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?)',(seq,t,rev,text,current,h))
            db.execute('UPDATE identity SET head=?,count=? WHERE id=1',(h,seq))
            self._scan(db)  # ensure exact mathematical-source/revision replay before commit
            db.execute('COMMIT')
            return {'status':'ACCEPTED_'+event['kind'],'head':h,'journal_length':seq}
        except Exception:
            if db.in_transaction:db.execute('ROLLBACK')
            raise
        finally:db.close()

    def snapshot(self):
        head,latest,rows=self._read()
        active={t:e for t,e in latest.items() if e['kind']!='RETRACT'}
        base={'schema':SCHEMA+'_SNAPSHOT_V1','profile_id':PROFILE_ID,'model_contract_sha256':CONTRACT_SHA,
              'source_fixture_sha256':self.contract['fixture_sha256'],'journal_head':head,
              'journal_length':len(rows),'source_revision_roster':{str(k):v['revision'] for k,v in sorted(latest.items())},
              'active_epoch_ids':sorted(active),'factor_count':len(active),
              'source_factor_types':{str(k):typed_event(v)['status'] for k,v in sorted(active.items())},
              'synthetic_only':True,'release':RELEASE,'native_original_profiles_changed':False,
              'cross_profile_likelihood_product':False,'physical_source_admitted':False,
              'numerical_approximation_admitted':False}
        if len(active)!=3:return {**base,'status':'REFUSE_INCOMPLETE_OR_RETRACTED_FACTOR_SET',
                                  'joint_evidence':None,'path_posterior':None,
                                  'approximate_path_posterior':None,'numeric_acceptance':False}
        obs=tuple(event_observation(active[t]) for t in range(3))
        weights=native_path_masses(self.model,obs,self.mode)
        den=sum(weights.values(),Q(0))
        if den==0:return {**base,'status':'REFUSE_ZERO_EVIDENCE',
                          'joint_evidence':'0/1','path_posterior':None,
                          'approximate_path_posterior':None,'numeric_acceptance':False}
        format_q=lambda q:f'{q.numerator}/{q.denominator}'
        posterior={''.join(map(str,z)):format_q(w/den) for z,w in sorted(weights.items())}
        return {**base,'status':'PASS_FINITE_SYNTHETIC_EXACT_ONLY',
                'observation':list(obs),'joint_evidence':format_q(den),
                'path_posterior':posterior,'approximate_path_posterior':None,
                'numeric_acceptance':False,'native_approximation':'NOT_IMPLEMENTED_REFERENCE_R85_ONLY'}
