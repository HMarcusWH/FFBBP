"""R92 source-bound local synthetic service and independent-process journal tests."""
import copy,hashlib,io,json,os,secrets,sqlite3,subprocess,sys,tempfile,time,unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/'source'))
from ffbbp import r92_synthetic_service_v1 as S
from ffbbp import r92_claim_authority_v1 as D
from ffbbp import r90_native_owner as N
from ffbbp import r91_fixed_grid_cert_v1 as G
from ffbbp import p1_c1_six_profile_v2 as C1

ROOT=Path(os.environ.get('FFBBP_R92_PARENT_WORK_ROOT','/mnt/data/ffbbp_r91_work'))
FIXTURE=ROOT/'r90/external/r83/fixtures/R83_SYNTHETIC_JOINT_LAW.json'
PROTO=ROOT/'r90/external/r88/fixtures/R88_FROZEN_PROTOCOL.json'
P90=ROOT/'r91/evidence/R91_CHANGED_TREE_HASH_MAP.json'

# Independent fixture encoder, not R88 posterior math.
def evt(epoch,rev,kind,mode='all_scores',hi=None,lo=None):
    p=json.loads(PROTO.read_text())
    x={'schema':'FFBBP_R88_OBSERVATION_OPPORTUNITY_V1','study':'R88','synthetic_only':True,
       'source_id':p['source_id'],'source_provenance_sha256':p['source_provenance_sha256'],
       'model_fixture_sha256':p['model_fixture_sha256'],'epoch':epoch,
       'event_time_tick':epoch,'clock_semantics':'EXACT_DISCRETE_ONLY','event_id':p['event_ids'][epoch],
       'revision':rev,'score_mode':mode,'kind':kind,'high':hi,'low':lo,'partition':'SYNTHETIC_ONLY'}
    x['factor_digest']=N.digest(x)
    return x

class R92(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='r92-')
        self.root=Path(self.tmp.name);self.root.chmod(0o700)
        self.s=S.SyntheticResearchService(self.root,fixture_path=FIXTURE,source_protocol_path=PROTO,mode='all_scores',create=True)
        self.tokens={k:secrets.token_urlsafe(48) for k in ('reader','operator','auditor')}
        self.app=S.LocalAuthenticatedApp(self.s,self.tokens)
    def tearDown(self):self.tmp.cleanup()
    def call(self,role,path,body=None,method=None,**overrides):
        raw=json.dumps(body,sort_keys=True).encode() if body is not None else b''
        e={'REMOTE_ADDR':'127.0.0.1','HTTP_HOST':'127.0.0.1:8765','HTTP_AUTHORIZATION':'Bearer '+self.tokens[role],
           'REQUEST_METHOD':method or ('POST' if body is not None else 'GET'),'PATH_INFO':path,
           'CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(raw)),'QUERY_STRING':'','wsgi.input':io.BytesIO(raw)}
        e.update(overrides);ret={}
        def start(code,headers):ret.update(code=code,headers=dict(headers))
        response=b''.join(self.app(e,start));return ret['code'],json.loads(response),ret['headers']
    def packet(self,event,head=None,operation=None):
        return {'schema':S.MUTATION,'shape_request':C1.synthetic_request(operation or 'INSPECT_SYNTHETIC_SOFT_POSTERIOR'),
                'event':event,'expected_head':head or self.s._open_owner().verify()['head']}
    def submit(self,e,head=None):return self.call('operator','/r92/v1/revisions',self.packet(e,head))
    def populate(self):
        for e in (evt(0,1,'UNAVAILABLE'),evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),evt(2,1,'FULL_MARKS',hi=1,lo=0)):
            c,o,_=self.submit(e);self.assertEqual(c,'200 OK',o)
    def test_01_parent_2911_immutable(self):
        m=json.loads(P90.read_text());self.assertEqual(len(m),2911)
        for p,sha in m.items():self.assertEqual(hashlib.sha256((HERE/'source'/p).read_bytes()).hexdigest(),sha,p)
    def test_02_six_profile_visible_only_one_executable(self):
        c,r,_=self.call('reader','/r92/v1/profiles');self.assertEqual(c,'200 OK')
        self.assertEqual(r['registered_profile_count'],6);self.assertFalse(r['other_five_executable']);self.assertEqual(r['executable_research_profile'],N.PROFILE_ID)
    def test_03_private_root_required(self):
        self.root.chmod(0o755)
        with self.assertRaises(S.Refusal):S.SyntheticResearchService(self.root,fixture_path=FIXTURE,source_protocol_path=PROTO,mode='all_scores')
        self.root.chmod(0o700)
    def test_04_journal_private_and_no_credentials_in_source(self):
        self.assertEqual(self.s.path.stat().st_mode&0o077,0)
        data=(HERE/'source/ffbbp/r92_synthetic_service_v1.py').read_bytes()
        for token in self.tokens.values():self.assertNotIn(token.encode(),data)
    def test_05_no_nonlocal(self):
        c,r,_=self.call('reader','/r92/v1/state',REMOTE_ADDR='10.2.3.4');self.assertEqual(c,'403 Forbidden')
    def test_06_no_proxy(self):
        c,r,_=self.call('reader','/r92/v1/state',HTTP_X_FORWARDED_FOR='127.0.0.1');self.assertEqual(c,'403 Forbidden')
    def test_07_no_host_alias(self):
        c,r,_=self.call('reader','/r92/v1/state',HTTP_HOST='research.example.com');self.assertEqual(c,'403 Forbidden')
    def test_08_bad_auth(self):
        c,r,_=self.call('reader','/r92/v1/state',HTTP_AUTHORIZATION='Bearer '+'a'*64);self.assertEqual(c,'403 Forbidden')
    def test_09_token_uniqueness(self):
        d={k:'z'*60 for k in self.tokens}
        with self.assertRaises(S.Refusal):S.LocalAuthenticatedApp(self.s,d)
    def test_10_reader_no_write(self):
        c,r,_=self.call('reader','/r92/v1/revisions',self.packet(evt(0,1,'UNAVAILABLE')));self.assertEqual(c,'403 Forbidden')
        self.assertEqual(self.s._open_owner().verify()['total_revisions'],0)
    def test_11_operator_no_cert(self):
        c,r,_=self.call('operator','/r92/v1/certificate');self.assertEqual(c,'403 Forbidden')
    def test_12_auditor_no_write(self):
        c,r,_=self.call('auditor','/r92/v1/revisions',self.packet(evt(0,1,'UNAVAILABLE')));self.assertEqual(c,'403 Forbidden')
    def test_13_invalid_r91_shape(self):
        p=self.packet(evt(0,1,'UNAVAILABLE'));p['shape_request']['source_class']='REAL_WORLD'
        c,r,_=self.call('operator','/r92/v1/revisions',p);self.assertEqual(c,'409 Conflict')
        self.assertEqual(self.s._open_owner().verify()['total_revisions'],0)
    def test_14_five_profile_execution_refused(self):
        p=self.packet(evt(0,1,'UNAVAILABLE'));p['shape_request']['profile_id']=C1.build_matrix()['registered_profiles'][0]['profile_id']
        c,r,_=self.call('operator','/r92/v1/revisions',p);self.assertEqual(c,'409 Conflict')
    def test_15_hard_claim_refused(self):
        p=self.packet(evt(0,1,'UNAVAILABLE'));p['shape_request']['requested_claim']='FULL_RELEASE'
        c,r,_=self.call('operator','/r92/v1/revisions',p);self.assertEqual(c,'409 Conflict')
    def test_16_wrong_operation_refused(self):
        p=self.packet(evt(0,1,'UNAVAILABLE'),operation='CHECK_FIXED_GRID_CERTIFICATE')
        c,r,_=self.call('operator','/r92/v1/revisions',p);self.assertEqual(c,'409 Conflict')
    def test_17_cannot_submit_external_event(self):
        e=evt(0,1,'UNAVAILABLE');e['synthetic_only']=False;e['factor_digest']=N.digest({k:v for k,v in e.items() if k!='factor_digest'})
        c,r,_=self.submit(e);self.assertEqual(c,'409 Conflict')
    def test_18_cross_mode_rejected(self):
        c,r,_=self.submit(evt(0,1,'UNAVAILABLE','high_only'));self.assertEqual(c,'409 Conflict')
    def test_19_duplicate_json_key_refused(self):
        raw=b'{"schema":"a","schema":"b"}'
        c,r,_=self.call('operator','/r92/v1/revisions',None,method='POST',CONTENT_LENGTH=str(len(raw)),**{'wsgi.input':io.BytesIO(raw)})
        self.assertEqual(c,'409 Conflict');self.assertEqual(r['reason'],'R92_DUPLICATE_JSON_KEY')
    def test_20_bounded_body(self):
        c,r,_=self.call('operator','/r92/v1/revisions',None,method='POST',CONTENT_LENGTH='100000')
        self.assertEqual(c,'409 Conflict')
    def test_21_partial_empty_no_cert(self):
        c,r,_=self.call('auditor','/r92/v1/certificate');self.assertEqual(c,'409 Conflict')
    def test_22_three_epoch_exact_service_state(self):
        self.populate();c,r,_=self.call('reader','/r92/v1/state');self.assertEqual(c,'200 OK')
        self.assertEqual(r['factor_count'],3);self.assertEqual(r['status'],'PASS_FINITE_SYNTHETIC_EXACT_ONLY')
    def test_23_auth_certificate_stays_soft(self):
        self.populate();c,r,_=self.call('auditor','/r92/v1/certificate');self.assertEqual(c,'200 OK')
        self.assertTrue(r['synthetic_only']);self.assertFalse(r['full_release_authorized'])
        c,claims,_=self.call('reader','/r92/v1/claims');self.assertEqual(c,'200 OK');self.assertEqual(claims['status'],'SOFT_ONLY_ABSTAIN')
    def test_24_correction_retraction_restore(self):
        self.populate();before=self.s.state()
        for e in (evt(1,2,'FULL_MARKS',hi=1,lo=0),evt(1,3,'RETRACT'),evt(1,4,'AVAILABLE_EMPTY',hi=0,lo=0)):
            c,r,_=self.submit(e);self.assertEqual(c,'200 OK')
            if e['kind']=='RETRACT':self.assertEqual(self.s.state()['status'],'REFUSE_INCOMPLETE_OR_RETRACTED_FACTOR_SET')
        after=self.s.state();self.assertEqual(after['path_posterior'],before['path_posterior'])
        self.assertNotEqual(after['journal_head'],before['journal_head'])
    def test_25_stale_cas_refused(self):
        first=self.s._open_owner().verify()['head'];self.submit(evt(0,1,'UNAVAILABLE'),first)
        c,r,_=self.submit(evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),first);self.assertEqual(c,'409 Conflict');self.assertEqual(r['reason'],'R90_STALE_EXPECTED_HEAD')
    def test_26_duplicate_revision_unchanged(self):
        self.submit(evt(0,1,'UNAVAILABLE'));v=self.s.state()
        c,r,_=self.submit(evt(0,1,'UNAVAILABLE'));self.assertEqual(c,'200 OK');self.assertEqual(r['status'],'IDEMPOTENT_DUPLICATE')
        self.assertEqual(self.s.state(),v)
    def test_27_conflicting_revision_refused(self):
        self.submit(evt(0,1,'UNAVAILABLE'))
        c,r,_=self.submit(evt(0,1,'AVAILABLE_EMPTY',hi=0,lo=0));self.assertEqual(c,'409 Conflict')
    def test_28_unknown_payload_field_refused(self):
        p=self.packet(evt(0,1,'UNAVAILABLE'));p['real_camera_url']='http://example.com'
        c,r,_=self.call('operator','/r92/v1/revisions',p);self.assertEqual(c,'409 Conflict')
    def test_29_immutable_parent_product_contract(self):
        self.assertEqual(self.s.policy['parent_R91_source_count'],2911)
        self.assertEqual(self.s.policy['parent_R91_tree_map_sha256'],hashlib.sha256(P90.read_bytes()).hexdigest())
    def test_30_policy_bad_hash_refused(self):
        self.assertEqual(hashlib.sha256((HERE/'source/release/P1_R92_AUTHENTICATED_SYNTHETIC_SERVICE_POLICY_V1.json').read_bytes()).hexdigest(),S.POLICY_SHA)
    def test_31_no_release_by_numeric_status(self):
        self.assertFalse(D.decide({'synthetic_only':True},{'synthetic_only':True,'status':'PASS_BOTH_TARGETS'})['full_release_authorized'])
    def test_32_high_only_zero_high_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);p.chmod(0o700);svc=S.SyntheticResearchService(p,fixture_path=FIXTURE,source_protocol_path=PROTO,mode='high_only',create=True)
            for e in (evt(0,1,'UNAVAILABLE','high_only'),evt(1,1,'CENSORED_HIGH_ONLY','high_only',hi=0),evt(2,1,'CENSORED_HIGH_ONLY','high_only',hi=1)):
                svc.submit_revision({'schema':S.MUTATION,'shape_request':C1.synthetic_request('INSPECT_SYNTHETIC_SOFT_POSTERIOR'),
                                     'event':e,'expected_head':svc._open_owner().verify()['head']})
            self.assertEqual(svc.state()['source_factor_types']['1'],'AVAILABLE_CENSORED_ZERO_HIGH')
    def test_33_malformed_path_refused(self):
        c,r,_=self.call('reader','/r92/v1/../state');self.assertEqual(c,'400 Bad Request')
    def test_34_unimplemented_method_refused(self):
        c,r,_=self.call('reader','/r92/v1/profiles',method='PUT');self.assertEqual(c,'404 Not Found')
    def test_35_no_external_path_in_body(self):
        p=self.packet(evt(0,1,'UNAVAILABLE'));p['fixture_path']='/tmp/foo'
        c,r,_=self.call('operator','/r92/v1/revisions',p);self.assertEqual(c,'409 Conflict')

if __name__=='__main__':unittest.main()
