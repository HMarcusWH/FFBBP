"""Authenticated loopback-only API for the separately typed U07 durable owner."""
from __future__ import annotations
import hmac, json, re
from .common import Refusal, canonical
from .u08_co_journal import COJournal, SCHEMA, MAX_GENERATIONS
from .u07_joint_reference import MODEL_ID

class COApplication:
    def __init__(self, root, bearer_token):
        if type(bearer_token)is not str or not 32<=len(bearer_token)<=512 or any(ord(c)<33 or ord(c)>126 for c in bearer_token):
            raise Refusal('U08_INVALID_LOCAL_BEARER_TOKEN')
        self.root=root;self.bearer=bearer_token;COJournal(root)

    @staticmethod
    def capabilities():
        return {'schema':SCHEMA,'profile_id':MODEL_ID,'source_class':'SYNTHETIC_REFERENCE_ONLY',
            'one_posterior_owner':True,'full_functional_targets_retained':True,'maximum_generations':MAX_GENERATIONS,
            'durable_single_sqlite_transaction':True,'worker_output_recomputed_by_coordinator':True,
            'physical_epochs_added':False,'r8_owner_migrated':False,'real_source_calibration':False,
            'malicious_worker_isolation':False,'external_administration':False,
            'production_authorized':False,'programme_release':'DENY_FULL_RELEASE'}

    def __call__(self,env,start_response):
        def reply(status,obj):
            b=canonical(obj);start_response(status,[('Content-Type','application/json'),('Content-Length',str(len(b))),('Cache-Control','no-store')]);return [b]
        if env.get('REMOTE_ADDR') not in ('127.0.0.1','::1'):return reply('403 Forbidden',{'error':'LOOPBACK_ONLY'})
        auth=env.get('HTTP_AUTHORIZATION','')
        if type(auth)is not str or len(auth)>2048:return reply('401 Unauthorized',{'error':'UNAUTHORIZED'})
        try:authorized=hmac.compare_digest(auth.encode('utf-8'),('Bearer '+self.bearer).encode('ascii'))
        except UnicodeError:authorized=False
        if not authorized:return reply('401 Unauthorized',{'error':'UNAUTHORIZED'})
        try:
            verb=env.get('REQUEST_METHOD');path=env.get('PATH_INFO','');body={}
            if verb=='POST':
                size=env.get('CONTENT_LENGTH','')
                if not size.isdigit() or not 0<int(size)<=1_000_000:raise Refusal('U08_BODY_BUDGET')
                if env.get('CONTENT_TYPE','').split(';')[0]!='application/json':raise Refusal('U08_CONTENT_TYPE')
                raw=env['wsgi.input'].read(int(size))
                if len(raw)!=int(size):raise Refusal('U08_BODY_LENGTH')
                body=json.loads(raw,parse_constant=lambda v:(_ for _ in ()).throw(Refusal('U08_NONFINITE_JSON')))
                if type(body)is not dict:raise Refusal('U08_OBJECT_BODY_REQUIRED')
            owner=COJournal(self.root)
            if verb=='GET' and path=='/capabilities':return reply('200 OK',self.capabilities())
            if verb=='GET' and path=='/current':return reply('200 OK',{'token':owner.token(),'snapshot':owner.inspect()})
            if verb=='GET' and path=='/export':return reply('200 OK',owner.export())
            if verb=='GET' and re.fullmatch(r'/generations/[0-9]+',path):return reply('200 OK',owner.inspect(int(path.rsplit('/',1)[-1])))
            if verb=='POST' and path=='/requests' and set(body)=={'key','expected','target_spec'}:
                return reply('200 OK',owner.reserve(body['key'],body['expected'],body['target_spec']))
            if verb=='POST' and path=='/prepare' and set(body)=={'key'}:return reply('200 OK',owner.prepare(body['key']))
            if verb=='POST' and path=='/commit' and set(body)=={'prepared'}:return reply('200 OK',owner.commit(body['prepared']))
            if verb=='POST' and path=='/cancel' and set(body)=={'key'}:return reply('200 OK',owner.cancel(body['key']))
            return reply('404 Not Found',{'error':'UNKNOWN_ROUTE_OR_FIELDS'})
        except (Refusal,ValueError,KeyError,TypeError) as exc:
            return reply('409 Conflict',{'error':str(exc),'programme_release':'DENY_FULL_RELEASE'})
        except Exception:
            return reply('500 Internal Server Error',{'error':'LOCAL_OWNER_FAILURE','programme_release':'DENY_FULL_RELEASE'})
