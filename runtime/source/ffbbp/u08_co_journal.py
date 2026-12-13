"""Single-DB durable owner for the unchanged U07 synthetic C/O target.

This is a separate profile, not an implicit migration of the R8/U04 owner. The
coordinator recomputes prepared results; source, distribution and idempotency
receipt commit in one SQLite transaction. Same-owner hash chains are not external
custody. No physical epochs, real-source authority or certified error are added.
"""
from __future__ import annotations
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path
import copy, json, os, re, sqlite3, tempfile
from .common import canonical, digest, Refusal
from .u07_joint_reference import COModel, QuadraturePolicy, parameters, solve, MODEL_ID
from .p1_c3_store import require_private_dir as _legacy_private_dir
from .u04_service import private_file as _legacy_private_file

SCHEMA='FFBBP_U08_DURABLE_CO_OWNER_V1'
MAX_GENERATIONS=16
MAX_REQUESTS=128
KEY=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z')


def require_private_dir(root):
    try:return _legacy_private_dir(root)
    except ValueError as exc:raise Refusal(str(exc)) from exc

def private_file(path):
    try:return _legacy_private_file(path)
    except ValueError as exc:raise Refusal(str(exc)) from exc



def _bootstrap_checkpoint(stage):
    """Fault injection hook for tests. The command interface cannot set it."""


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | getattr(os, 'O_NOFOLLOW', 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _journal_directory(root):
    """Create missing path components and persist each new directory entry."""
    root = Path(root)
    if root.is_symlink() or root.resolve() != root.absolute():
        raise Refusal('C3_PRIVATE_DIRECTORY_REQUIRED')
    missing = []
    for path in (root, *root.parents):
        if path.exists() or path.is_symlink():
            break
        missing.append(path)
    for path in reversed(missing):
        path.mkdir(mode=0o700, exist_ok=True)
        _sync_directory(path.parent)
    return require_private_dir(root)


@contextmanager
def _initial_database(path, prefix):
    """Publish a closed, verified rollback-mode database without replacing a peer.

    Only the final name is authoritative. A dead creator can leave a private
    staging folder, which later opens and initializations never consult.
    """
    def unused():
        if os.path.lexists(path):
            raise Refusal(prefix + '_ALREADY_INITIALIZED')
        if any(os.path.lexists(str(path) + suffix) for suffix in ('-wal','-shm','-journal')):
            raise Refusal(prefix + '_ORPHAN_SIDECAR')

    unused()
    with tempfile.TemporaryDirectory(dir=path.parent, prefix='.co-init-') as name:
        staged = Path(name) / path.name
        fd = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                     getattr(os, 'O_NOFOLLOW', 0), 0o600)
        os.close(fd)
        _bootstrap_checkpoint('before_setup')
        yield staged
        if set(staged.parent.iterdir()) != {staged}:
            raise Refusal(prefix + '_STAGED_SIDECAR')
        with private_file(staged).open('rb') as f:
            os.fsync(f.fileno())
        unused()
        _bootstrap_checkpoint('before_publish')
        try:
            # Linking on the same filesystem fails atomically on name collision.
            os.link(staged, path, follow_symlinks=False)
        except FileExistsError as exc:
            raise Refusal(prefix + '_ALREADY_INITIALIZED') from exc
        staged.unlink()
        _sync_directory(path.parent)
        _bootstrap_checkpoint('after_publish')


def owner_identity():
    import hashlib
    root=Path(__file__).parent
    names=('u08_co_journal.py','u07_joint_reference.py','u07_count_laws.py','u07_operator_laws.py',
           'advance_bounds.py','advance_bounds_pair.py','common.py')
    return digest({n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in names})


def valid_key(key):
    if type(key) is not str or not KEY.fullmatch(key):raise Refusal('U08_BAD_REQUEST_KEY')


def new_target(old:COModel,spec:dict):
    new=COModel.from_spec(spec)
    if new.model_digest!=old.model_digest or len(new.factors)!=len(old.factors):
        raise Refusal('U08_MODEL_CALIBRATION_CHANGE_REQUIRES_NEW_OWNER')
    changed=[]
    for a,b in zip(old.factors,new.factors):
        if a!=b:
            if type(a) is not type(b) or a.source_id!=b.source_id or b.revision!=a.revision+1 or parameters(a)!=parameters(b):
                raise Refusal('U08_INVALID_SOURCE_REVISION')
            changed.append(a.source_id)
    if len(changed)!=1:raise Refusal('U08_ONE_SOURCE_REVISION_PER_COMMIT')
    return new


def snapshot_head(previous,generation,key,payload,result,policy_id,owner_id):
    return digest({'schema':SCHEMA,'previous':previous,'generation':generation,'request_key':key,
                   'payload_digest':payload,'result_digest':digest(result),'policy_digest':policy_id,'owner_identity':owner_id})


class COJournal:
    def __init__(self,root):
        self.root=require_private_dir(root);self.path=private_file(self.root/'u08_co.sqlite')
        with self._db(readonly=True) as d:
            try:
                meta=dict(d.execute('SELECT k,v FROM meta'))
                names={r[0] for r in d.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            except sqlite3.DatabaseError as exc:raise Refusal('U08_FOREIGN_OR_CORRUPT_DB') from exc
        if meta.get('schema')!=SCHEMA or meta.get('owner_identity')!=owner_identity() or names!={'meta','state','snapshots','requests'}:
            raise Refusal('U08_SCHEMA_OR_SOURCE_IDENTITY_NO_AUTOMATIC_MIGRATION')
        self.owner_id=meta['owner_identity'];self.policy=QuadraturePolicy(**json.loads(meta['policy']))
        self.policy_id=digest(asdict(self.policy))
        if meta.get('policy_digest')!=self.policy_id:raise Refusal('U08_POLICY_MISMATCH')
        self.initial_model_digest=meta['initial_model_digest']
        self.inspect()  # validate retained chain before accepting requests

    @classmethod
    def initialize(cls,root,model:COModel,policy:QuadraturePolicy=QuadraturePolicy()):
        root=_journal_directory(root)
        path=root/'u08_co.sqlite'
        if path.exists() or path.is_symlink():raise Refusal('U08_ALREADY_INITIALIZED')
        # The original reference owns the likelihood and numerical result.
        result=solve(model,policy);oid=owner_identity();pid=digest(asdict(policy))
        payload=digest({'initial':model.spec(),'policy':asdict(policy)})
        head=snapshot_head('GENESIS',0,'INITIALIZE',payload,result,pid,oid)
        with _initial_database(path, 'U08') as staged:
            with closing(sqlite3.connect(staged,isolation_level=None)) as d:
                d.execute('PRAGMA journal_mode=DELETE');d.execute('PRAGMA synchronous=FULL')
                d.executescript('''BEGIN IMMEDIATE;
                CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
                CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),generation INTEGER NOT NULL,head TEXT NOT NULL);
                CREATE TABLE snapshots(generation INTEGER PRIMARY KEY,request_key TEXT UNIQUE NOT NULL,payload_digest TEXT NOT NULL,
                    result_json TEXT NOT NULL,previous_head TEXT NOT NULL,head TEXT NOT NULL);
                CREATE TABLE requests(request_key TEXT PRIMARY KEY,payload_digest TEXT NOT NULL,expected_json TEXT NOT NULL,
                    target_json TEXT NOT NULL,status TEXT NOT NULL,response_json TEXT);
                ''')
                meta={'schema':SCHEMA,'owner_identity':oid,'policy':canonical(asdict(policy)).decode(),'policy_digest':pid,
                      'initial_model_digest':model.model_digest,'programme_release':'DENY_FULL_RELEASE'}
                d.executemany('INSERT INTO meta VALUES (?,?)',meta.items())
                d.execute('INSERT INTO state VALUES (1,0,?)',(head,))
                d.execute('INSERT INTO snapshots VALUES (?,?,?,?,?,?)',(0,'INITIALIZE',payload,canonical(result).decode(),'GENESIS',head))
                d.execute('COMMIT')
            created = cls(staged.parent)
            if created.token()['head'] != head or canonical(created.inspect()['result']) != canonical(result):
                raise Refusal('U08_STAGED_INITIAL_STATE')
        return cls(root)

    @contextmanager
    def _db(self,readonly=False):
        private_file(self.path)
        uri=self.path.resolve().as_uri()+'?mode='+('ro' if readonly else 'rw')
        d=sqlite3.connect(uri,uri=True,isolation_level=None,timeout=10)
        d.row_factory=sqlite3.Row;d.execute('PRAGMA trusted_schema=OFF')
        try:
            if readonly:
                d.execute('BEGIN')  # Keep chain and head on the same snapshot.
            else:
                d.execute('PRAGMA synchronous=FULL')
            yield d
        finally:
            if d.in_transaction:d.rollback()
            d.close()

    def _rows_checked(self,d):
        rows=list(d.execute('SELECT * FROM snapshots ORDER BY generation'));state=d.execute('SELECT * FROM state WHERE id=1').fetchone()
        if not rows or state is None or len(rows)>MAX_GENERATIONS+1:raise Refusal('U08_CORRUPT_HISTORY')
        previous='GENESIS'
        for generation,row in enumerate(rows):
            r=json.loads(row['result_json']);model=COModel.from_spec(r['functional_target'])
            if generation!=row['generation'] or model.model_digest!=self.initial_model_digest or r['source_digest']!=model.source_digest or r['model_digest']!=model.model_digest:
                raise Refusal('U08_SNAPSHOT_MODEL_OR_SOURCE_MISMATCH')
            actual=snapshot_head(previous,generation,row['request_key'],row['payload_digest'],r,self.policy_id,self.owner_id)
            if row['previous_head']!=previous or row['head']!=actual:raise Refusal('U08_HISTORY_INTEGRITY_FAILURE')
            previous=actual
        if state['generation']!=len(rows)-1 or state['head']!=previous:raise Refusal('U08_STATE_HEAD_MISMATCH')
        return rows

    def _token_for(self, row, result):
        return {'generation':row['generation'],'head':row['head'],'source_digest':result['source_digest'],
                'owner_identity':self.owner_id,'policy_digest':self.policy_id}

    def _token(self,d):
        row = self._rows_checked(d)[-1]
        return self._token_for(row, json.loads(row['result_json']))

    def current(self):
        """Return a token and the checked snapshot it describes in a single read."""
        snapshot = self.inspect()
        return {'snapshot': snapshot, 'token': self._token_for(snapshot, snapshot['result'])}

    def token(self):
        with self._db(readonly=True) as d:return self._token(d)

    def inspect(self,generation=None):
        with self._db(readonly=True) as d:
            rows=self._rows_checked(d)
            if generation is None:generation=len(rows)-1
            if type(generation)is not int or not 0<=generation<len(rows):raise Refusal('U08_UNKNOWN_GENERATION')
            r=rows[generation]
            return {'schema':SCHEMA,'generation':generation,'head':r['head'],'result':json.loads(r['result_json']),
                    'scope':{'synthetic_only':True,'physical_epochs_added':0,'durable_single_database':True,
                             'external_custody':False,'production_authorized':False,'programme_release':'DENY_FULL_RELEASE'}}

    def reserve(self,key,expected,target_spec):
        valid_key(key)
        payload=digest({'expected':expected,'target':target_spec})
        with self._db() as d:
            d.execute('BEGIN IMMEDIATE')
            old=d.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
            if old:
                if old['payload_digest']!=payload:raise Refusal('U08_IDEMPOTENCY_KEY_SUBSTITUTION')
                response={'request_key':key,'status':old['status']};d.commit();return response
            row = self._rows_checked(d)[-1]
            result = json.loads(row['result_json'])
            token = self._token_for(row, result)
            if canonical(expected) != canonical(token):
                raise Refusal('U08_STALE_SOURCE_TOKEN')
            if token['generation']>=MAX_GENERATIONS:raise Refusal('U08_GENERATION_BUDGET')
            if d.execute('SELECT COUNT(*) FROM requests').fetchone()[0]>=MAX_REQUESTS:raise Refusal('U08_REQUEST_BUDGET')
            if d.execute("SELECT 1 FROM requests WHERE status='PENDING'").fetchone():raise Refusal('U08_PENDING_REQUEST_FENCE')
            target=new_target(COModel.from_spec(result['functional_target']),target_spec)
            d.execute('INSERT INTO requests VALUES (?,?,?,?,?,NULL)',(key,payload,canonical(expected).decode(),canonical(target.spec()).decode(),'PENDING'))
            d.commit();return {'request_key':key,'status':'PENDING'}

    def request(self,key):
        valid_key(key)
        with self._db(readonly=True) as d:
            row=d.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
            if row is None:raise Refusal('U08_UNKNOWN_REQUEST')
            return dict(row)

    def prepare(self,key):
        req=self.request(key)
        if req['status']!='PENDING':raise Refusal('U08_REQUEST_NOT_PENDING')
        if canonical(json.loads(req['expected_json'])) != canonical(self.token()):raise Refusal('U08_STALE_SOURCE_TOKEN')
        target=COModel.from_spec(json.loads(req['target_json']));result=solve(target,self.policy)
        return {'schema':'U08_PREPARED_CO_V1','request_key':key,'payload_digest':req['payload_digest'],
                'owner_identity':self.owner_id,'policy_digest':self.policy_id,'result':result,'result_digest':digest(result)}

    def _checkpoint(self,name):
        """No-op hook for actual-process-death tests; not exposed through HTTP."""

    def commit(self,prepared):
        required={'schema','request_key','payload_digest','owner_identity','policy_digest','result','result_digest'}
        if type(prepared)is not dict or set(prepared)!=required or prepared['schema']!='U08_PREPARED_CO_V1':raise Refusal('U08_PREPARED_SCHEMA')
        key=prepared['request_key'];req=self.request(key)
        if prepared['owner_identity']!=self.owner_id or prepared['policy_digest']!=self.policy_id or prepared['payload_digest']!=req['payload_digest']:
            raise Refusal('U08_PREPARED_BINDING')
        if prepared['result_digest']!=digest(prepared['result']):raise Refusal('U08_PREPARED_RESULT_DIGEST')
        if req['status']=='COMMITTED':
            with self._db(readonly=True) as d:
                self._rows_checked(d);row=d.execute('SELECT result_json FROM snapshots WHERE request_key=?',(key,)).fetchone()
                if row is None or digest(json.loads(row[0]))!=prepared['result_digest']:raise Refusal('U08_COMMITTED_RESULT_SUBSTITUTION')
            return json.loads(req['response_json'])
        if req['status']!='PENDING':raise Refusal('U08_REQUEST_NOT_PENDING')
        # Workers/clients cannot give themselves posterior authority.
        reference=solve(COModel.from_spec(json.loads(req['target_json'])),self.policy)
        if canonical(reference)!=canonical(prepared['result']):raise Refusal('U08_PREPARED_POSTERIOR_SUBSTITUTION')
        with self._db() as d:
            d.execute('BEGIN IMMEDIATE')
            live=d.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
            if live['status']!='PENDING' or live['payload_digest']!=req['payload_digest']:raise Refusal('U08_CANCELLED_OR_CHANGED_DURING_PREPARE')
            expected=json.loads(live['expected_json'])
            if canonical(self._token(d)) != canonical(expected):raise Refusal('U08_STALE_SOURCE_TOKEN')
            gen=expected['generation']+1
            head=snapshot_head(expected['head'],gen,key,req['payload_digest'],reference,self.policy_id,self.owner_id)
            response={'request_key':key,'generation':gen,'head':head,'source_digest':reference['source_digest'],'programme_release':'DENY_FULL_RELEASE'}
            d.execute('INSERT INTO snapshots VALUES (?,?,?,?,?,?)',(gen,key,req['payload_digest'],canonical(reference).decode(),expected['head'],head))
            d.execute('UPDATE state SET generation=?,head=? WHERE id=1',(gen,head))
            d.execute("UPDATE requests SET status='COMMITTED',response_json=? WHERE request_key=?",(canonical(response).decode(),key))
            self._checkpoint('before_commit');d.commit();self._checkpoint('after_commit')
            return response

    def cancel(self,key):
        valid_key(key)
        with self._db() as d:
            d.execute('BEGIN IMMEDIATE');self._rows_checked(d)
            r=d.execute('SELECT status FROM requests WHERE request_key=?',(key,)).fetchone()
            if r is None:raise Refusal('U08_UNKNOWN_REQUEST')
            if r[0]=='COMMITTED':raise Refusal('U08_ALREADY_COMMITTED_NOT_CANCELLABLE')
            d.execute("UPDATE requests SET status='CANCELLED' WHERE request_key=?",(key,));d.commit()
        return {'request_key':key,'status':'CANCELLED'}

    def export(self):
        with self._db(readonly=True) as d:
            rows=self._rows_checked(d)
            return {'schema':'U08_CO_FULL_DURABLE_EXPORT_V1','owner_identity':self.owner_id,'policy':asdict(self.policy),
                    'model_digest':self.initial_model_digest,
                    'anchor':self._token_for(rows[-1], json.loads(rows[-1]['result_json'])),
                    'snapshots':[dict(r) for r in rows],'programme_release':'DENY_FULL_RELEASE'}


def verify_export(document,expected_anchor):
    if type(document)is not dict or document.get('schema')!='U08_CO_FULL_DURABLE_EXPORT_V1' or document.get('anchor')!=expected_anchor:
        raise Refusal('U08_EXPORT_ANCHOR')
    if document['owner_identity']!=owner_identity() or document.get('programme_release')!='DENY_FULL_RELEASE':raise Refusal('U08_EXPORT_AUTHORITY')
    policy=QuadraturePolicy(**document['policy']);pid=digest(asdict(policy));prev='GENESIS';last_model=None
    rows=document['snapshots']
    if not rows or len(rows)>MAX_GENERATIONS+1:raise Refusal('U08_EXPORT_HISTORY')
    for gen,r in enumerate(rows):
        result=json.loads(r['result_json']);model=COModel.from_spec(result['functional_target'])
        if r['generation']!=gen or model.model_digest!=document['model_digest']:raise Refusal('U08_EXPORT_SOURCE_MODEL')
        if last_model is not None:new_target(last_model,model.spec())
        fresh=solve(model,policy)
        if canonical(result)!=canonical(fresh):raise Refusal('U08_EXPORT_RECOMPUTATION_MISMATCH')
        head=snapshot_head(prev,gen,r['request_key'],r['payload_digest'],result,pid,document['owner_identity'])
        if r['previous_head']!=prev or r['head']!=head:raise Refusal('U08_EXPORT_CHAIN')
        prev=head;last_model=model
    token={'generation':len(rows)-1,'head':prev,'source_digest':last_model.source_digest,'owner_identity':document['owner_identity'],'policy_digest':pid}
    if token!=expected_anchor:raise Refusal('U08_EXPORT_FINAL_TOKEN')
    return {'verified_generations':len(rows),'anchor':token,'full_targets_recomputed':True,'external_independence':False,'programme_release':'DENY_FULL_RELEASE'}
