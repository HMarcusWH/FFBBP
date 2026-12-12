"""P1-C3 development-only authenticated loopback WSGI surface.

A bearer token over cleartext loopback is *not* an internet-facing transport,
mutual TLS, tenant isolation, or external identity enrollment. Inference remains
restricted to a fixed synthetic public-test fixture and its local native journal.
"""
from __future__ import annotations
import hashlib, hmac, io, json, re, sqlite3
from .p1_c3_service import SyntheticService, STEPS, Refusal, CLAIM

MAX_REQUEST=8192
HOST=re.compile(r'(localhost|127\.0\.0\.1)(:[0-9]{1,5})?\Z')
JOB=re.compile(r'job-[0-9a-f]{32}\Z')
TOKEN=re.compile(r'[A-Za-z0-9_\-]{40,160}\Z')


def strict_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise Refusal('C3_DUPLICATE_JSON_KEY')
        d[k]=v
    return d


def forbidden_constant(c):
    raise Refusal('C3_NONFINITE_JSON')


def parse_json(environ):
    media=environ.get('CONTENT_TYPE','').split(';')[0].strip().lower()
    if media!='application/json':raise Refusal('C3_JSON_CONTENT_TYPE_REQUIRED')
    v=environ.get('CONTENT_LENGTH','')
    if not v.isdecimal() or len(v)>6 or not 0<int(v)<=MAX_REQUEST:
        raise Refusal('C3_BOUNDED_CONTENT_LENGTH_REQUIRED')
    try:
        data=environ['wsgi.input'].read(int(v))
        if len(data)!=int(v):raise Refusal('C3_TRUNCATED_BODY')
        obj=json.loads(data.decode('utf8'),object_pairs_hook=strict_pairs,parse_constant=forbidden_constant)
    except (UnicodeDecodeError,ValueError,TypeError) as ex:
        raise Refusal('C3_INVALID_JSON') from ex
    if type(obj) is not dict:raise Refusal('C3_JSON_OBJECT_REQUIRED')
    return obj


def json_response(start_response,code,data):
    body=(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf8')
    start_response(code,[('Content-Type','application/json; charset=utf-8'),
        ('Content-Length',str(len(body))),('Cache-Control','no-store'),
        ('X-Content-Type-Options','nosniff'),('Content-Security-Policy',"default-src 'none'"),
        ('Referrer-Policy','no-referrer')])
    return [body]


class LocalAuthenticatedApp:
    def __init__(self,service:SyntheticService,token:str):
        if type(token) is not str or TOKEN.fullmatch(token) is None:
            raise Refusal('C3_STRONG_LOCAL_BEARER_REQUIRED')
        self.service=service
        self._digest=hashlib.sha256(token.encode('ascii')).digest()

    def _authenticate(self,environ):
        if environ.get('REMOTE_ADDR') not in ('127.0.0.1','::1'):
            raise Refusal('C3_LOOPBACK_ONLY')
        if 'HTTP_X_FORWARDED_FOR' in environ or 'HTTP_FORWARDED' in environ:
            raise Refusal('C3_REVERSE_PROXY_NOT_SUPPORTED')
        if HOST.fullmatch(environ.get('HTTP_HOST','')) is None:
            raise Refusal('C3_LOOPBACK_HOST_REQUIRED')
        hdr=environ.get('HTTP_AUTHORIZATION','')
        if not hdr.startswith('Bearer ') or hdr.count(' ')!=1 or len(hdr)>200:
            raise Refusal('C3_AUTH_REQUIRED')
        token=hdr[7:]
        if TOKEN.fullmatch(token) is None or not hmac.compare_digest(
            hashlib.sha256(token.encode('ascii')).digest(),self._digest):
            raise Refusal('C3_AUTH_REQUIRED')

    def __call__(self,environ,start_response):
        try:
            self._authenticate(environ)
        except Refusal as ex:
            return json_response(start_response,'403 Forbidden',{
                'status':'DENIED','reason':str(ex),'claim_ceiling':CLAIM})
        method=environ.get('REQUEST_METHOD','')
        path=environ.get('PATH_INFO','')
        if environ.get('QUERY_STRING') or '%' in path or '\\' in path or '..' in path or '//' in path:
            return json_response(start_response,'400 Bad Request',{
                'status':'REFUSED','reason':'C3_UNSUPPORTED_OR_UNSAFE_PATH','claim_ceiling':CLAIM})
        try:
            body=parse_json(environ) if method=='POST' else None
            if method=='POST' and path=='/v1/jobs':
                result=self.service.submit(body)
                return json_response(start_response,'201 Created' if result['new'] else '200 OK',result)
            if method=='GET' and path=='/v1/profiles':
                result=self.service.profiles()
            elif method=='POST' and path=='/v1/sources/CC/corrections':
                result=self.service.step(body.get('job_id',''),body,'CORRECT_CC')
            elif method=='POST' and path=='/v1/sources/C/withdraw':
                result=self.service.step(body.get('job_id',''),body,'WITHDRAW_C')
            elif method=='POST' and path=='/v1/sources/C/return':
                result=self.service.step(body.get('job_id',''),body,'RETURN_C')
            else:
                parts=path.strip('/').split('/')
                if len(parts)<3 or parts[:2]!=['v1','jobs'] or JOB.fullmatch(parts[2]) is None:
                    raise Refusal('C3_ROUTE_NOT_IMPLEMENTED')
                job_id=parts[2];tail=parts[3:]
                if method=='GET' and not tail:result=self.service.status(job_id)
                elif method=='POST' and tail==['advance']:
                    s=body.get('step')
                    if s not in STEPS[:4]:raise Refusal('C3_ADVANCE_ONLY_INITIAL_FAMILIES')
                    result=self.service.step(job_id,body,s)
                elif method=='POST' and tail==['cancel']:
                    result=self.service.cancel(job_id,body)
                elif method=='POST' and tail==['recover']:
                    if type(body) is not dict or set(body)!={'schema','job_id'} or body.get('schema')!='FFBBP_P1_C3_RECOVER_V1' or body.get('job_id')!=job_id:
                        raise Refusal('C3_RECOVER_REQUEST_INVALID')
                    result=self.service.recover(job_id)
                elif method=='GET' and tail==['posterior']:
                    result=self.service.posterior(job_id)
                elif method=='GET' and len(tail)==2 and tail[0]=='posterior' and tail[1].isdecimal() and len(tail[1])<=2:
                    result=self.service.posterior(job_id,generation=int(tail[1]))
                elif method=='GET' and tail==['replay']:result=self.service.replay(job_id)
                elif method=='GET' and tail==['claims']:result=self.service.claims(job_id)
                elif method=='GET' and tail==['evidence']:result=self.service.evidence(job_id)
                else:raise Refusal('C3_ROUTE_NOT_IMPLEMENTED')
            return json_response(start_response,'200 OK',result)
        except Refusal as ex:
            msg=str(ex)
            code='404 Not Found' if msg in ('C3_UNKNOWN_JOB','C3_ROUTE_NOT_IMPLEMENTED') else '409 Conflict'
            return json_response(start_response,code,{'status':'REFUSED','reason':msg,'claim_ceiling':CLAIM})
        except (ValueError,TypeError,KeyError,sqlite3.Error) as ex: # Unexpected native failure: never claim success
            return json_response(start_response,'409 Conflict',{'status':'REFUSED',
                'reason':'C3_NATIVE_OR_CONTRACT_ERROR','claim_ceiling':CLAIM})
        except Exception:
            return json_response(start_response,'500 Internal Server Error',{'status':'FAILED',
                'reason':'C3_UNEXPECTED_SERVER_FAILURE','claim_ceiling':CLAIM})
