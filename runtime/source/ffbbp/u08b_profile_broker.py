"""Typed local routing over the unchanged R8 and C/O posterior owners.

The catalog owns routes, NOT a posterior. There is no implicit fusion, conversion
of observations, distributed transaction, tenant isolation, or production grant.
Native requests retain their original idempotency and commit/recovery contracts.
"""
from __future__ import annotations
from contextlib import contextmanager, closing
from pathlib import Path
import fcntl, json, os, re, sqlite3
from .common import Refusal, canonical, digest
from .u04_service import CurrentService
from .u08_co_journal import COJournal, valid_key, verify_export, require_private_dir, private_file
from .u07_joint_reference import COModel, MODEL_ID as CO_PROFILE
from .p1p2_r80_contract import PROFILE_ID as R8_PROFILE

SCHEMA = 'FFBBP_U08B_TYPED_LOCAL_BROKER_V1'
PROFILES = (R8_PROFILE, CO_PROFILE)
ROUTE = re.compile(r'route-[0-9a-f]{40}\Z')
MAX_ROUTES = 64
RELEASE = 'DENY_FULL_RELEASE'


def strict_json(value):
    """Copy through JSON and refuse excessive, non-finite, non-object input."""
    if type(value) is not dict:
        raise Refusal('U08B_OBJECT_REQUIRED')
    try:
        raw = canonical(value)
    except (ValueError, TypeError, RecursionError) as exc:
        raise Refusal('U08B_INVALID_JSON') from exc
    if len(raw) > 1_000_000:
        raise Refusal('U08B_INPUT_BUDGET')
    return json.loads(raw)


def row_binding(key, profile, initial):
    return digest({'schema': SCHEMA, 'key': key, 'profile': profile, 'initial': initial})


class ProfileBroker:
    def __init__(self, root):
        root = Path(root)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.root = require_private_dir(root)
        self.owners = self.root / 'owners'
        self.owners.mkdir(mode=0o700, exist_ok=True)
        require_private_dir(self.owners)
        self.path = self.root / 'routes.sqlite'
        self.lock_path = self.root / 'routes.lock'
        for path in (self.path, self.lock_path):
            if not path.exists() and not path.is_symlink():
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0), 0o600)
                os.close(fd)
            private_file(path)
        with self._lock(), self._db() as db:
            if self.path.stat().st_size == 0:
                db.executescript('''BEGIN IMMEDIATE;
                CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
                CREATE TABLE routes(route_id TEXT PRIMARY KEY,create_key TEXT UNIQUE NOT NULL,
                    profile TEXT NOT NULL,initial_json TEXT NOT NULL,binding TEXT NOT NULL,
                    state TEXT NOT NULL,native_id TEXT);
                COMMIT;''')
                db.execute('BEGIN IMMEDIATE')
                db.executemany('INSERT INTO meta VALUES (?,?)',
                               [('schema', SCHEMA), ('programme_release', RELEASE)])
                db.commit()
            try:
                meta = dict(db.execute('SELECT k,v FROM meta'))
                tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            except sqlite3.DatabaseError as exc:
                raise Refusal('U08B_FOREIGN_CATALOG') from exc
            if meta != {'schema': SCHEMA, 'programme_release': RELEASE} or tables != {'meta', 'routes'}:
                raise Refusal('U08B_FOREIGN_CATALOG')

    @contextmanager
    def _db(self):
        private_file(self.path)
        db = sqlite3.connect(self.path, isolation_level=None, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA synchronous=FULL')
        try:
            yield db
        finally:
            if db.in_transaction:
                db.rollback()
            db.close()

    @contextmanager
    def _lock(self):
        private_file(self.lock_path)
        fd = os.open(self.lock_path, os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0))
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise Refusal('U08B_LOCAL_COORDINATOR_BUSY') from exc
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    @staticmethod
    def capabilities():
        return {'schema': SCHEMA, 'profiles': list(PROFILES),
                'single_owner_per_route': True, 'cross_profile_fusion': False,
                'profile_switching': False, 'accepts_worker_prepared_results': False,
                'synthetic_profiles_only': True, 'maximum_routes': MAX_ROUTES,
                'multi_tenant_security': False, 'external_custody': False,
                'production_authorized': False, 'programme_release': RELEASE}

    def _checkpoint(self, point):
        """No-op fault hook for process-death tests, never a request argument."""

    def _row(self, route_id, profile, *, ready=True):
        if type(route_id) is not str or not ROUTE.fullmatch(route_id):
            raise Refusal('U08B_BAD_ROUTE_ID')
        if profile not in PROFILES:
            raise Refusal('U08B_UNSUPPORTED_PROFILE')
        with self._db() as db:
            row = db.execute('SELECT * FROM routes WHERE route_id=?', (route_id,)).fetchone()
        if row is None:
            raise Refusal('U08B_UNKNOWN_ROUTE')
        row = dict(row)
        initial = json.loads(row['initial_json'])
        expected_route = 'route-' + digest({'schema': SCHEMA, 'key': row['create_key']})[:40]
        if (row['profile'] != profile or row['route_id'] != expected_route
                or row['binding'] != row_binding(row['create_key'], profile, initial)
                or row['state'] not in ('CREATING', 'READY')):
            raise Refusal('U08B_ROUTE_PROFILE_OR_BINDING_MISMATCH')
        if ready and row['state'] != 'READY':
            raise Refusal('U08B_ROUTE_ADMISSION_INCOMPLETE')
        return row

    def _directory(self, route_id):
        # route_id comes only from _row or the internal fixed-format derivation.
        path = self.owners / route_id
        path.mkdir(mode=0o700, exist_ok=True)
        return require_private_dir(path)

    def _owner(self, row):
        directory = self._directory(row['route_id'])
        if row['profile'] == R8_PROFILE:
            owner = CurrentService(directory)
            # submit is idempotent and binds the original native baseline.
            native = owner.submit(json.loads(row['initial_json']), 'broker-initialize')['job_id']
            if row['native_id'] != native:
                raise Refusal('U08B_NATIVE_OWNER_SUBSTITUTION')
            return owner
        owner = COJournal(directory)
        if owner.inspect(0)['result']['functional_target'] != json.loads(row['initial_json']):
            raise Refusal('U08B_NATIVE_BASELINE_SUBSTITUTION')
        if row['native_id'] != 'CO_SINGLE_OWNER':
            raise Refusal('U08B_NATIVE_OWNER_SUBSTITUTION')
        return owner

    def register(self, profile, initial, create_key):
        valid_key(create_key)
        if profile not in PROFILES:
            raise Refusal('U08B_UNSUPPORTED_PROFILE')
        initial = strict_json(initial)
        # Native validation occurs before durable intent; no broker model is invented.
        if profile == R8_PROFILE:
            initial = CurrentService._admit(initial)
        else:
            initial = COModel.from_spec(initial).spec()
        initial = strict_json(initial)
        binding = row_binding(create_key, profile, initial)
        route_id = 'route-' + digest({'schema': SCHEMA, 'key': create_key})[:40]
        with self._lock(), self._db() as db:
            row = db.execute('SELECT * FROM routes WHERE create_key=?', (create_key,)).fetchone()
            if row is not None:
                row = self._row(route_id, profile, ready=False)
                if row['binding'] != binding:
                    raise Refusal('U08B_CREATE_KEY_SUBSTITUTION')
                if row['state'] == 'READY':
                    self._owner(row)  # recheck native baseline, not just catalog presence
                    return self._registration(row)
            else:
                if db.execute('SELECT COUNT(*) FROM routes').fetchone()[0] >= MAX_ROUTES:
                    raise Refusal('U08B_ROUTE_BUDGET')
                db.execute('BEGIN IMMEDIATE')
                db.execute('INSERT INTO routes VALUES (?,?,?,?,?,?,NULL)',
                           (route_id, create_key, profile, canonical(initial).decode(), binding, 'CREATING'))
                db.commit()
            self._checkpoint('after_catalog_intent')
            directory = self._directory(route_id)
            if profile == R8_PROFILE:
                native_id = CurrentService(directory).submit(initial, 'broker-initialize')['job_id']
            else:
                if (directory / 'u08_co.sqlite').exists() or (directory / 'u08_co.sqlite').is_symlink():
                    co = COJournal(directory)
                    if co.inspect(0)['result']['functional_target'] != initial:
                        raise Refusal('U08B_NATIVE_BASELINE_SUBSTITUTION')
                else:
                    COJournal.initialize(directory, COModel.from_spec(initial))
                native_id = 'CO_SINGLE_OWNER'
            self._checkpoint('after_native_admission')
            db.execute('BEGIN IMMEDIATE')
            db.execute("UPDATE routes SET state='READY',native_id=? WHERE route_id=?", (native_id, route_id))
            db.commit()
            row = self._row(route_id, profile)
            return self._registration(row)

    @staticmethod
    def _registration(row):
        return {'schema': SCHEMA, 'route_id': row['route_id'], 'profile_id': row['profile'],
                'initial_binding': row['binding'], 'programme_release': RELEASE}

    @staticmethod
    def _wrap(row, kind, value):
        return {'schema': SCHEMA, 'route_id': row['route_id'], 'profile_id': row['profile'],
                'kind': kind, 'native': value, 'native_digest': digest(value),
                'cross_profile_fusion': False, 'production_authorized': False,
                'programme_release': RELEASE}

    def token(self, route_id, profile):
        row = self._row(route_id, profile)
        owner = self._owner(row)
        value = owner.token(row['native_id']) if profile == R8_PROFILE else owner.token()
        return self._wrap(row, 'SOURCE_TOKEN', value)

    def inspect(self, route_id, profile, generation=None):
        row = self._row(route_id, profile)
        owner = self._owner(row)
        value = owner.inspect(row['native_id'], generation) if profile == R8_PROFILE else owner.inspect(generation)
        return self._wrap(row, 'FUNCTIONAL_SNAPSHOT', value)

    def _unwrap_token(self, row, token):
        token = strict_json(token)
        if token != self._wrap(row, 'SOURCE_TOKEN', token.get('native')):
            raise Refusal('U08B_TOKEN_ROUTE_OR_PROFILE_MISMATCH')
        return token['native']

    def execute(self, route_id, profile, request):
        row = self._row(route_id, profile)
        request = strict_json(request)
        fields = {'key', 'expected', 'action', 'slot', 'payload'} if profile == R8_PROFILE else {'key', 'expected', 'target_spec'}
        if set(request) != fields:
            raise Refusal('U08B_TYPED_REQUEST_FIELDS')
        valid_key(request['key'])
        expected = self._unwrap_token(row, request['expected'])
        with self._lock():
            owner = self._owner(row)
            if profile == R8_PROFILE:
                response = owner.execute(row['native_id'], request['key'], expected,
                                         request['action'], request['slot'], request['payload'])
            else:
                state = owner.reserve(request['key'], expected, request['target_spec'])
                if state['status'] == 'COMMITTED':
                    # reserve verified exact expected/target idempotency binding.
                    owner.token()  # validates the retained source chain
                    response = json.loads(owner.request(request['key'])['response_json'])
                elif state['status'] == 'PENDING':
                    response = owner.commit(owner.prepare(request['key']))
                else:
                    raise Refusal('U08B_CANCELLED_NATIVE_REQUEST')
            self._checkpoint('after_native_commit')
            # No second broker posterior or settlement database. Retrying the same
            # request obtains the owner's original receipt after a lost response.
            return self._wrap(row, 'NATIVE_COMMIT_RECEIPT', response)

    def recover(self, route_id, profile):
        row = self._row(route_id, profile)
        with self._lock():
            owner = self._owner(row)
            if profile == R8_PROFILE:
                result = owner.recover(row['native_id'])
            else:
                # Read the native request state, do not infer progress from moments.
                with owner._db(readonly=True) as db:
                    keys = [r[0] for r in db.execute("SELECT request_key FROM requests WHERE status='PENDING'")]
                if len(keys) > 1:
                    raise Refusal('U08B_MULTIPLE_NATIVE_PENDING_REQUESTS')
                result = owner.commit(owner.prepare(keys[0])) if keys else owner.token()
            return self._wrap(row, 'RECOVERY_RECEIPT', result)

    def cancel(self, route_id, profile, request_key=None):
        row = self._row(route_id, profile)
        with self._lock():
            owner = self._owner(row)
            if profile == R8_PROFILE:
                if request_key is not None:
                    raise Refusal('U08B_R8_CANCELLATION_IS_JOB_LEVEL')
                result = owner.cancel(row['native_id'])
            else:
                valid_key(request_key)
                result = owner.cancel(request_key)
            return self._wrap(row, 'NATIVE_CANCELLATION', result)

    def verify(self, route_id, profile):
        row = self._row(route_id, profile)
        with self._lock():
            owner = self._owner(row)
            if profile == R8_PROFILE:
                result = owner.verify(row['native_id'])
            else:
                result = verify_export(owner.export(), owner.token())
            return self._wrap(row, 'OFFLINE_RECOMPUTATION', result)

    def export(self, route_id, profile):
        row = self._row(route_id, profile)
        with self._lock():
            owner = self._owner(row)
            if profile == R8_PROFILE:
                return self._wrap(row, 'R8_PRIVATE_SQLITE_EXPORT_DESCRIPTOR', owner.export(row['native_id']))
            return self._wrap(row, 'CO_FULL_TARGET_HISTORY_JSON', owner.export())
