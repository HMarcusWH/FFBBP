"""Real loopback WSGI HTTP smoke, only synthetic data and ephemeral tokens."""
import json,os,select,socket,subprocess,sys,tempfile,time,unittest,urllib.error,urllib.request
from pathlib import Path
from test_r92 import HERE,FIXTURE,PROTO,C1,S,evt
CLI=HERE/'source/scripts/p1_r92_local_synthetic_service.py'

class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='r92-http-')
        cls.private=Path(cls.tmp.name);cls.private.chmod(0o700)
        cls.runtime=cls.private/'runtime';cls.runtime.mkdir(mode=0o700)
        cls.tokens=cls.private/'tokens.json';cls.env={**os.environ,'PYTHONPATH':str(HERE/'source'),'PYTHONDONTWRITEBYTECODE':'1'}
        cls.cmd=[sys.executable,str(CLI)]
        for op,args in [('init-tokens',['--token-file',str(cls.tokens)]),
                        ('init-owner',['--root',str(cls.runtime),'--fixture',str(FIXTURE),'--protocol',str(PROTO)])]:
            r=subprocess.run(cls.cmd+[op]+args,env=cls.env,capture_output=True,text=True,timeout=15)
            if r.returncode:raise AssertionError((op,r.stdout,r.stderr))
        cls.t=json.loads(cls.tokens.read_text())
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));cls.port=s.getsockname()[1]
        cls.proc=subprocess.Popen(cls.cmd+['serve','--root',str(cls.runtime),'--fixture',str(FIXTURE),
                              '--protocol',str(PROTO),'--token-file',str(cls.tokens),'--port',str(cls.port)],
                              env=cls.env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        ready,_,_=select.select([cls.proc.stdout],[],[],12)
        if not ready:raise AssertionError('loopback server did not signal readiness')
        line=cls.proc.stdout.readline()
        if cls.proc.poll() is not None or json.loads(line).get('status')!='LOCAL_LOOPBACK_SYNTHETIC_RESEARCH_ONLY':
            raise AssertionError('loopback server readiness refused')
    @classmethod
    def tearDownClass(cls):
        if hasattr(cls,'proc') and cls.proc.poll() is None:
            cls.proc.terminate();cls.proc.communicate(timeout=8)
        if hasattr(cls,'tmp'):cls.tmp.cleanup()
    def http(self,role,path,body=None):
        url=f'http://127.0.0.1:{self.port}'+path
        headers={'Content-Type':'application/json'}
        if role:headers['Authorization']='Bearer '+self.t[role]
        msg=json.dumps(body,sort_keys=True).encode() if body is not None else None
        req=urllib.request.Request(url,data=msg,headers=headers,method='POST' if body is not None else 'GET')
        try:
            with urllib.request.urlopen(req,timeout=5) as f:return f.status,json.loads(f.read())
        except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
    def test_01_no_authorization_denied(self):
        status,obj=self.http(None,'/r92/v1/profiles');self.assertEqual(status,403)
    def test_02_read_real_loopback(self):
        status,obj=self.http('reader','/r92/v1/profiles');self.assertEqual(status,200);self.assertEqual(obj['registered_profile_count'],6)
    def test_03_role_denies_numeric(self):
        status,obj=self.http('operator','/r92/v1/certificate');self.assertEqual(status,403)
    def test_04_true_http_post_source_event(self):
        # Shared class-local persistent journal; check idempotent read-after-write.
        s=S.SyntheticResearchService(self.runtime,fixture_path=FIXTURE,source_protocol_path=PROTO,mode='all_scores',create=False)
        e=evt(0,1,'UNAVAILABLE')
        p={'schema':S.MUTATION,'shape_request':C1.synthetic_request('INSPECT_SYNTHETIC_SOFT_POSTERIOR'),
           'event':e,'expected_head':s._open_owner().verify()['head']}
        status,obj=self.http('operator','/r92/v1/revisions',p);self.assertEqual(status,200,obj)
        self.assertEqual(obj['status'],'ACCEPTED_UNAVAILABLE')
        status,obj=self.http('reader','/r92/v1/state');self.assertEqual(status,200)
        self.assertEqual(obj['journal_length'],1)
    def test_05_http_claim_refusal_stays(self):
        status,obj=self.http('reader','/r92/v1/claims');self.assertEqual(status,200)
        self.assertEqual(obj['status'],'SOFT_ONLY_ABSTAIN');self.assertFalse(obj['full_release_authorized'])
    def test_06_token_not_echoed(self):
        status,obj=self.http('reader','/r92/v1/profiles');raw=json.dumps(obj)
        for val in self.t.values():self.assertNotIn(val,raw)

if __name__=='__main__':unittest.main()
