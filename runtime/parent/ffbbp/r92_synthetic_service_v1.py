"""R92 isolated authenticated *local* synthetic three-epoch research WSGI endpoint.

Only the pinned R90/R91 toy posterior may execute. The five historical C1
profiles are discoverable but never executable via this endpoint. No external
identity, real-world observation, production auth, or action authority exists.
Secrets, runtime SQLite, and independently administered trust keys are NOT shipped.
"""
from __future__ import annotations
import hashlib,hmac,io,json,os,re,stat
from pathlib import Path
from . import p1_c1_six_profile_v2 as C1V2
from . import p1_c1_contracts as C1
from . import r90_native_owner as N
from . import r91_fixed_grid_cert_v1 as NUM
from . import r92_claim_authority_v1 as CLAIMS

SCHEMA='FFBBP_R92_LOCAL_SYNTHETIC_SERVICE_V1'
MUTATION='FFBBP_R92_SOURCE_REVISION_REQUEST_V1'
POLICY_SHA='9e36f8b5ffb3beadd5d52cae7b7e2be821c5eb27b373aa1241c353e45cc4e175'
MATRIX_SHA='PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'
MAX_BODY=16384
TOKEN=re.compile(r'[A-Za-z0-9_\-]{40,160}\Z')
LOCAL_HOST=re.compile(r'(localhost|127\.0\.0\.1)(:[0-9]{1,5})?\Z')
HEX=re.compile(r'[a-f0-9]{64}\Z')

class Refusal(ValueError):pass

def _private_directory(p):
    p=Path(p)
    if not p.is_absolute() or p.is_symlink() or not p.is_dir() or p.resolve()!=p:
        raise Refusal('R92_PRIVATE_ABSOLUTE_DIRECTORY_REQUIRED')
    if stat.S_IMODE(p.stat().st_mode)&0o077:raise Refusal('R92_DIRECTORY_PERMISSIONS_UNSAFE')
    return p

def _strict_pairs(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise Refusal('R92_DUPLICATE_JSON_KEY')
        obj[k]=v
    return obj

def _no_constant(_):raise Refusal('R92_NONFINITE_JSON_REFUSED')

def parse_json(environ):
    if environ.get('CONTENT_TYPE','').split(';',1)[0].strip().lower()!='application/json':
        raise Refusal('R92_CONTENT_TYPE_REFUSED')
    count=environ.get('CONTENT_LENGTH','')
    if not count.isascii() or not count.isdecimal() or len(count)>6 or not 0<int(count)<=MAX_BODY:
        raise Refusal('R92_BOUNDED_REQUEST_LENGTH_REQUIRED')
    raw=environ['wsgi.input'].read(int(count))
    if len(raw)!=int(count):raise Refusal('R92_BODY_TRUNCATED')
    try:obj=json.loads(raw.decode('utf8'),object_pairs_hook=_strict_pairs,parse_constant=_no_constant)
    except Refusal:raise
    except (UnicodeError,ValueError,TypeError) as exc:raise Refusal('R92_INVALID_JSON') from exc
    if type(obj) is not dict:raise Refusal('R92_OBJECT_REQUIRED')
    return obj

class SyntheticResearchService:
    """One source-pinned journal per operator-controlled private research directory."""
    def __init__(self,root,*,fixture_path,source_protocol_path,mode,create=False):
        self.root=_private_directory(root)
        policy_path=Path(__file__).resolve().parents[1]/'release/P1_R92_AUTHENTICATED_SYNTHETIC_SERVICE_POLICY_V1.json'
        if policy_path.is_symlink() or hashlib.sha256(policy_path.read_bytes()).hexdigest()!=POLICY_SHA:
            raise Refusal('R92_POLICY_SOURCE_HASH_MISMATCH')
        self.policy=json.loads(policy_path.read_bytes())
        self.matrix=C1V2.build_matrix()
        self.matrix_sha=C1.digest(self.matrix)
        old_matrix=Path(__file__).resolve().parents[1]/'release/P1_C1_CAPABILITY_MATRIX_R91_V2.json'
        if hashlib.sha256(old_matrix.read_bytes()).hexdigest()!=self.policy['parent_R91_matrix_raw_sha256'] or json.loads(old_matrix.read_bytes())!=self.matrix:
            raise Refusal('R92_PARENT_MATRIX_MISMATCH')
        if self.policy['executable_profile_count']!=1 or self.policy['discoverable_profile_count']!=6:
            raise Refusal('R92_PROFILE_POLICY_CHANGED')
        self.fixture=Path(fixture_path)
        self.protocol=Path(source_protocol_path)
        if self.fixture.is_symlink() or self.protocol.is_symlink():raise Refusal('R92_SOURCE_SYMLINK_REFUSED')
        if hashlib.sha256(self.fixture.read_bytes()).hexdigest()!=self.policy['fixture_sha256'] or hashlib.sha256(self.protocol.read_bytes()).hexdigest()!=self.policy['source_protocol_sha256']:
            raise Refusal('R92_SYNTHETIC_SOURCE_NOT_PINNED')
        if mode not in self.policy['supported_score_modes']:raise Refusal('R92_UNSUPPORTED_MODE')
        self.mode=mode
        self.path=self.root/'r92_exact_r90_owner.sqlite3'
        if self.path.is_symlink():raise Refusal('R92_JOURNAL_SYMLINK_REFUSED')
        if create and self.path.exists():raise Refusal('R92_EXISTING_DB_NOT_CREATABLE')
        if not create and not self.path.is_file():raise Refusal('R92_MISSING_RESEARCH_DB')
        if create:
            # Initialization must be explicit on a fresh one-process local host.
            # Root is private; existing R90 journal creation is not modified.
            prior=os.umask(0o077)
            try:self._open_owner(create=True)
            finally:os.umask(prior)
            os.chmod(self.path,0o600)
        if self.path.stat().st_mode&0o077:raise Refusal('R92_JOURNAL_FILE_NOT_PRIVATE')
        self._open_owner(create=False)

    def _open_owner(self,*,create=False):
        return N.R90NativeOwner(self.path,fixture_path=self.fixture,
            source_protocol_path=self.protocol,mode=self.mode,create=create,
            expected_fixture_sha256=self.policy['fixture_sha256'],
            expected_source_protocol_sha256=self.policy['source_protocol_sha256'])

    def profiles(self):
        # Surface for discovery only; five original model cards are not served.
        return {'schema':SCHEMA+'_PROFILES', 'registered_profile_count':6,
                'profile_ids':[p['profile_id'] for p in self.matrix['registered_profiles']],
                'executable_research_profile':N.PROFILE_ID,
                'other_five_executable':False,
                'matrix_sha256':self.matrix_sha,'source_class':'SYNTHETIC_ONLY',
                'full_release_authorized':False}

    def state(self):
        x=self._open_owner().snapshot()
        return {**x,'schema':SCHEMA+'_STATE','service_scope':'LOCAL_AUTHENTICATED_SYNTHETIC_ONLY',
                'full_release_authorized':False}

    def certificate(self):
        return {**NUM.certify_replayed_owner(self._open_owner()),
            'service_scope':'LOCAL_AUTHENTICATED_SYNTHETIC_ONLY','full_release_authorized':False}

    def submit_revision(self,packet):
        if type(packet) is not dict or set(packet)!={'schema','shape_request','event','expected_head'} or packet['schema']!=MUTATION:
            raise Refusal('R92_MUTATION_SCHEMA_REFUSED')
        C1V2.validate_request(packet['shape_request'],self.matrix,self.matrix_sha)
        if packet['shape_request']['operation']!='INSPECT_SYNTHETIC_SOFT_POSTERIOR':
            raise Refusal('R92_OPERATION_NOT_MUTATION_ELIGIBLE')
        expected=packet['expected_head']
        if type(expected) is not str or HEX.fullmatch(expected) is None:raise Refusal('R92_CAS_HEAD_REQUIRED')
        if type(packet['event']) is not dict or packet['event'].get('score_mode')!=self.mode:
            raise Refusal('R92_CROSS_MODE_EVENT_REFUSED')
        owner=self._open_owner()
        # This is a software authorization for a frozen synthetic law, not a
        # cryptographic source signature or an external claim permission.
        N.check_event(packet['event'],owner.source_protocol,self.mode)
        head=owner.verify()
        if head['total_revisions']>=self.policy['max_committed_revision_rows']:
            raise Refusal('R92_REVISION_BUDGET_EXHAUSTED')
        ret=owner.apply(packet['event'],expected)
        return {'schema':SCHEMA+'_REVISION_RESULT','status':ret['status'],
                'head':ret['head'],'journal_length':ret['journal_length'],
                'source_class':'SYNTHETIC_ONLY','execution_scope':'LOCAL_SYNTHETIC_EVENT_ONLY',
                'full_release_authorized':False}

    def claims(self):
        return CLAIMS.decide(self._open_owner().snapshot())


def respond(start_response,status,data):
    raw=(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    start_response(status,[('Content-Type','application/json; charset=utf-8'),('Content-Length',str(len(raw))),
       ('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),
       ('Content-Security-Policy',"default-src 'none'"),('Referrer-Policy','no-referrer')])
    return [raw]

class LocalAuthenticatedApp:
    def __init__(self,service,role_tokens):
        if type(service) is not SyntheticResearchService or type(role_tokens) is not dict or set(role_tokens)!={'operator','reader','auditor'}:
            raise Refusal('R92_ROLES_AND_SERVICE_REQUIRED')
        if any(type(v) is not str or TOKEN.fullmatch(v) is None for v in role_tokens.values()) or len(set(role_tokens.values()))!=3:
            raise Refusal('R92_DISTINCT_LONG_LOCAL_TOKENS_REQUIRED')
        self.service=service
        self._hashes={role:hashlib.sha256(token.encode()).digest() for role,token in role_tokens.items()}

    def _role(self,environ):
        if environ.get('REMOTE_ADDR') not in ('127.0.0.1','::1') or 'HTTP_X_FORWARDED_FOR' in environ or 'HTTP_FORWARDED' in environ:
            raise Refusal('R92_LOOPBACK_NO_PROXY_ONLY')
        if LOCAL_HOST.fullmatch(environ.get('HTTP_HOST','')) is None:raise Refusal('R92_LOCAL_HOST_REQUIRED')
        hdr=environ.get('HTTP_AUTHORIZATION','')
        if not isinstance(hdr,str) or not hdr.startswith('Bearer ') or hdr.count(' ')!=1:
            raise Refusal('R92_AUTH_REQUIRED')
        tok=hdr[7:]
        if TOKEN.fullmatch(tok) is None:raise Refusal('R92_AUTH_REQUIRED')
        got=hashlib.sha256(tok.encode()).digest()
        matches=[role for role,target in self._hashes.items() if hmac.compare_digest(got,target)]
        if len(matches)!=1:raise Refusal('R92_AUTH_REQUIRED')
        return matches[0]

    def __call__(self,environ,start_response):
        try:role=self._role(environ)
        except Refusal as exc:return respond(start_response,'403 Forbidden',{'status':'DENIED','reason':str(exc),'full_release_authorized':False})
        path=environ.get('PATH_INFO','');method=environ.get('REQUEST_METHOD','')
        if not isinstance(path,str) or environ.get('QUERY_STRING') or any(x in path for x in ('%','\\','..','//')):
            return respond(start_response,'400 Bad Request',{'status':'REFUSED','reason':'R92_BAD_ROUTE','full_release_authorized':False})
        endpoints={('GET','/r92/v1/profiles'):('READ_SYNTHETIC_PROFILE_MATRIX',self.service.profiles),
           ('GET','/r92/v1/state'):('READ_SYNTHETIC_JOURNAL',self.service.state),
           ('GET','/r92/v1/certificate'):('READ_SYNTHETIC_NUMERICAL_CERTIFICATE',self.service.certificate),
           ('GET','/r92/v1/claims'):('READ_RESEARCH_CLAIM_DENIAL',self.service.claims),
           ('POST','/r92/v1/revisions'):('SUBMIT_SYNTHETIC_SOURCE_REVISION',None)}
        row=endpoints.get((method,path))
        if row is None:return respond(start_response,'404 Not Found',{'status':'REFUSED','reason':'R92_ROUTE_NOT_IMPLEMENTED','full_release_authorized':False})
        activity,fn=row
        if activity not in self.service.policy['roles'][role]:
            return respond(start_response,'403 Forbidden',{'status':'DENIED','reason':'R92_ROLE_NOT_AUTHORIZED','full_release_authorized':False})
        try:
            result=self.service.submit_revision(parse_json(environ)) if method=='POST' else fn()
            return respond(start_response,'200 OK',result)
        except (Refusal,N.Refusal,C1V2.Refusal,NUM.Refusal) as exc:
            return respond(start_response,'409 Conflict',{'status':'REFUSED','reason':str(exc),'full_release_authorized':False})
        except Exception:
            return respond(start_response,'500 Internal Server Error',{'status':'FAILED','reason':'R92_INTERNAL_REFUSAL','full_release_authorized':False})
