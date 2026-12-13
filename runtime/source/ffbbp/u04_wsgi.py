"""Loopback bearer-authenticated U04 WSGI surface; no production TLS/tenancy."""
import hmac,json
from .u04_service import CurrentService,Refusal,SCHEMA

def strict_json(data):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise Refusal('U04_DUPLICATE_JSON_KEY')
            out[k]=v
        return out
    def bad(x):raise Refusal('U04_NONFINITE_JSON')
    return json.loads(data,object_pairs_hook=pairs,parse_constant=bad)

class App:
    def __init__(self,service:CurrentService,token:str):
        if type(token) is not str or len(token)<32:raise Refusal('U04_LOCAL_AUTH_TOKEN_TOO_SHORT')
        self.service=service;self._bearer='Bearer '+token
    def __call__(self,env,start_response):
        try:
            if env.get('REMOTE_ADDR') not in ('127.0.0.1','::1') or not hmac.compare_digest(env.get('HTTP_AUTHORIZATION',''),self._bearer):
                status='401 Unauthorized';result={'error':'U04_LOCAL_AUTH_REQUIRED'}
            else:
                method=env.get('REQUEST_METHOD');parts=env.get('PATH_INFO','').strip('/').split('/')
                if method=='GET' and parts==['capabilities']:result=self.service.capabilities()
                elif method=='GET' and len(parts)==3 and parts[0]=='jobs' and parts[2] in ('token','inspect'):
                    result=getattr(self.service,parts[2])(parts[1])
                elif method=='POST':
                    n=int(env.get('CONTENT_LENGTH','-1'))
                    if not 0<n<=1_000_000 or env.get('CONTENT_TYPE')!='application/json':raise Refusal('U04_BODY_LIMIT_OR_TYPE')
                    raw=env['wsgi.input'].read(n)
                    if len(raw)!=n:raise Refusal('U04_SHORT_BODY')
                    body=strict_json(raw)
                    if type(body) is not dict:raise Refusal('U04_BODY_OBJECT_REQUIRED')
                    if parts==['jobs'] and set(body)=={'case','key'}:result=self.service.submit(body['case'],body['key'])
                    elif len(parts)==3 and parts[0]=='jobs':
                        jid,action=parts[1:]
                        if action=='run' and set(body)=={'key','expected'}:result=self.service.execute(jid,body['key'],body['expected'])
                        elif action=='edit' and set(body)=={'key','expected','action','slot','payload'}:
                            result=self.service.execute(jid,body['key'],body['expected'],body['action'],body['slot'],body['payload'])
                        elif action in ('cancel','recover','verify','export') and not body:result=getattr(self.service,action)(jid)
                        else:raise Refusal('U04_ROUTE_OR_BODY_NOT_ADMITTED')
                    else:raise Refusal('U04_ROUTE_OR_BODY_NOT_ADMITTED')
                else:raise Refusal('U04_ROUTE_OR_METHOD_NOT_ADMITTED')
                status='200 OK'
        except (ValueError,KeyError,TypeError) as exc:
            status='409 Conflict';result={'schema':SCHEMA,'error':str(exc),'programme_release':'DENY_FULL_RELEASE'}
        data=json.dumps(result,sort_keys=True,allow_nan=False).encode()
        start_response(status,[('Content-Type','application/json'),('Content-Length',str(len(data))),('Cache-Control','no-store')])
        return [data]
