import json,sqlite3,sys,tempfile,unittest
from pathlib import Path
from test_r92 import S,N,C1,evt,FIXTURE,PROTO,HERE
sys.path.insert(0,str(HERE/'code'))
import r92_independent_consumer as IND
POL=HERE/'source/release/P1_R92_AUTHENTICATED_SYNTHETIC_SERVICE_POLICY_V1.json'

class Independent(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='r92ind-');self.root=Path(self.tmp.name);self.root.chmod(0o700)
        self.s=S.SyntheticResearchService(self.root,fixture_path=FIXTURE,source_protocol_path=PROTO,mode='all_scores',create=True)
    def tearDown(self):self.tmp.cleanup()
    def post(self,event):
        self.s.submit_revision({'schema':S.MUTATION,'shape_request':C1.synthetic_request('INSPECT_SYNTHETIC_SOFT_POSTERIOR'),
            'event':event,'expected_head':self.s._open_owner().verify()['head']})
    def independent(self):return IND.replay(self.s.path,FIXTURE,PROTO,POL)
    def test_01_independent_empty_refuses_hard_posterior(self):
        a=self.independent();self.assertEqual(a['status'],'REFUSE_INCOMPLETE_OR_RETRACTED');self.assertTrue(a['source_and_chain_verified'])
    def test_02_independent_three_epoch_exact(self):
        for e in (evt(0,1,'UNAVAILABLE'),evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),evt(2,1,'FULL_MARKS',hi=1,lo=0)):self.post(e)
        a=self.independent();b=self.s.state();self.assertEqual(a['status'],'PASS_FINITE_SYNTHETIC_REPLAY')
        self.assertEqual(a['exact_evidence'],b['joint_evidence']);self.assertEqual(a['path_posterior'],b['path_posterior'])
    def test_03_independent_retracted_distinguished(self):
        for e in (evt(0,1,'UNAVAILABLE'),evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),evt(2,1,'FULL_MARKS',hi=1,lo=0),evt(1,2,'RETRACT')):self.post(e)
        self.assertEqual(self.independent()['status'],'REFUSE_INCOMPLETE_OR_RETRACTED')
        self.assertEqual(self.independent()['active_factor_count'],2)
    def test_04_independent_corruption_detected(self):
        self.post(evt(0,1,'UNAVAILABLE'))
        with sqlite3.connect(self.s.path) as db:db.execute("UPDATE identity SET head='"+'a'*64+"' WHERE id=1")
        with self.assertRaises(ValueError):self.independent()
    def test_05_independent_fixture_source_tamper_refused(self):
        p=self.root/'tamper.json';p.write_bytes(FIXTURE.read_bytes()+b' ')
        with self.assertRaises(ValueError):IND.replay(self.s.path,p,PROTO,POL)
    def test_06_independent_has_no_package_import(self):
        data=(HERE/'code/r92_independent_consumer.py').read_text()
        self.assertNotIn('from ffbbp',data);self.assertNotIn('import ffbbp',data)
    def test_07_independent_correct_restore_synthetic(self):
        for e in (evt(0,1,'UNAVAILABLE'),evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),evt(2,1,'FULL_MARKS',hi=1,lo=0)):self.post(e)
        original=self.independent()
        for e in (evt(1,2,'FULL_MARKS',hi=1,lo=0),evt(1,3,'RETRACT'),evt(1,4,'AVAILABLE_EMPTY',hi=0,lo=0)):self.post(e)
        restored=self.independent()
        self.assertEqual(original['path_posterior'],restored['path_posterior'])
        self.assertNotEqual(original['journal_head'],restored['journal_head'])

if __name__=='__main__':unittest.main()
