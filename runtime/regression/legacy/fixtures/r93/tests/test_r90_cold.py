"""R90 native mathematical, revision, source and router tests (synthetic only)."""
import copy,hashlib,json,sqlite3,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction as Q
from itertools import product

ROOT=Path(__file__).resolve().parents[1]
SELECTED=ROOT/'source'
EXTERNAL=ROOT.parent/'r90/external'
sys.path.insert(0,str(SELECTED));sys.path.insert(0,str(EXTERNAL/'r83/code'));sys.path.insert(0,str(EXTERNAL/'r88/code'))
from ffbbp import r90_native_owner as N
from ffbbp import p1_synthetic_r90_gateway_v5 as GW
from ffbbp import p1_product_gateway_v4 as V4
import r83_joint_law as R83
import r88_bridge as R88

PROTO=ROOT.parent/'r90/protocol/R90_FROZEN_PROTOCOL.json'
FIXTURE=EXTERNAL/'r83/fixtures/R83_SYNTHETIC_JOINT_LAW.json'
R88PROTO=EXTERNAL/'r88/fixtures/R88_FROZEN_PROTOCOL.json'

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract=json.loads(PROTO.read_bytes());cls.fixture=json.loads(FIXTURE.read_bytes());cls.law=R83.R83Law.from_dict(cls.fixture)
        cls.source=json.loads(R88PROTO.read_bytes());cls.mode='all_scores'
    def owner(self,tmp,mode='all_scores',create=True):
        path=Path(tmp)/'r90.sqlite3'
        return GW.open_owner(N.PROFILE_ID,path,create=create,fixture_path=FIXTURE,source_protocol_path=R88PROTO,
            expected_fixture_sha256=self.contract['fixture_sha256'],expected_source_protocol_sha256=self.contract['source_protocol_sha256'],mode=mode)
    def event(self,epoch,revision,kind,high=None,low=None,mode='all_scores'):
        return R88.event_payload(self.source,epoch,revision,mode,kind,high,low)
    def populate(self,o,mode='all_scores'):
        rows=[self.event(0,1,'UNAVAILABLE',mode=mode),
              self.event(1,1,'AVAILABLE_EMPTY',0,0) if mode=='all_scores' else self.event(1,1,'CENSORED_HIGH_ONLY',0,mode=mode),
              self.event(2,1,'FULL_MARKS',1,0) if mode=='all_scores' else self.event(2,1,'CENSORED_HIGH_ONLY',1,mode=mode)]
        for e in rows:o.apply(e,o.verify()['head'])
        return rows
    def test_01_product_registry_five_unchanged_six_candidate(self):
        original=V4.register();candidate=GW.register()
        self.assertEqual(len(original),5);self.assertEqual(len(candidate),6)
        self.assertEqual({k:candidate[k] for k in original},original)
        self.assertFalse(candidate[N.PROFILE_ID]['real_source_accepted'])
        self.assertNotIn(N.PROFILE_ID,original)
    def test_02_model_protocol_pinned(self):
        self.assertEqual(hashlib.sha256(PROTO.read_bytes()).hexdigest(),N.CONTRACT_SHA)
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),self.contract['fixture_sha256'])
        self.assertEqual(hashlib.sha256(R88PROTO.read_bytes()).hexdigest(),self.contract['source_protocol_sha256'])
    def test_03_exact_reference_full_and_high_one_case(self):
        for mode,obs in [('all_scores',(None,(0,0),(1,0))),('high_only',(None,0,1))]:
            own=N.native_path_masses(self.fixture,obs,mode);den=sum(own.values(),Q())
            self.assertEqual(den,R83.reference_a(self.law,obs,mode));self.assertEqual(den,R83.reference_b(self.law,obs,mode))
    def test_04_marker_zero_high_not_empty(self):
        evt=self.event(1,1,'CENSORED_HIGH_ONLY',0,mode='high_only')
        self.assertEqual(N.event_observation(evt),0)
        self.assertEqual(N.typed_event(evt)['status'],'AVAILABLE_CENSORED_ZERO_HIGH')
        with self.assertRaises(N.Refusal):N.check_event(evt,self.source,'all_scores')
    def test_05_unavailable_distinct_empty(self):
        u=N.native_path_masses(self.fixture,(None,None,None),'all_scores')
        e=N.native_path_masses(self.fixture,((0,0),None,None),'all_scores')
        self.assertNotEqual(sum(u.values()),sum(e.values()))
    def test_06_duplicate_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);self.populate(o);bef=o.snapshot();head=o.verify()['head']
            x=o.apply(self.event(1,1,'AVAILABLE_EMPTY',0,0),head)
            self.assertEqual(x['status'],'IDEMPOTENT_DUPLICATE');self.assertEqual(o.snapshot(),bef)
    def test_07_correction_retraction_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);self.populate(o);original=o.snapshot()
            o.apply(self.event(1,2,'FULL_MARKS',1,0),o.verify()['head'])
            self.assertNotEqual(o.snapshot()['joint_evidence'],original['joint_evidence'])
            o.apply(self.event(1,3,'RETRACT'),o.verify()['head'])
            self.assertIsNone(o.snapshot()['joint_evidence'])
            o.apply(self.event(1,4,'AVAILABLE_EMPTY',0,0),o.verify()['head'])
            restored=o.snapshot();self.assertEqual(restored['joint_evidence'],original['joint_evidence'])
            self.assertEqual(restored['path_posterior'],original['path_posterior'])
            self.assertNotEqual(restored['journal_head'],original['journal_head']);self.assertEqual(restored['journal_length'],6)
    def test_08_reopen_and_reconstruct(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=self.owner(tmp);self.populate(a);v=a.snapshot();b=self.owner(tmp,create=False)
            self.assertEqual(v,b.snapshot())
    def test_09_stale_head_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);head=o.verify()['head'];o.apply(self.event(0,1,'UNAVAILABLE'),head)
            with self.assertRaises(N.Refusal):o.apply(self.event(1,1,'AVAILABLE_EMPTY',0,0),head)
            self.assertEqual(o.verify()['total_revisions'],1)
    def test_10_revision_gap_and_conflict_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);o.apply(self.event(0,1,'UNAVAILABLE'),o.verify()['head'])
            with self.assertRaises(N.Refusal):o.apply(self.event(0,3,'UNAVAILABLE'),o.verify()['head'])
            with self.assertRaises(N.Refusal):o.apply(self.event(0,1,'AVAILABLE_EMPTY',0,0),o.verify()['head'])
            self.assertEqual(o.verify()['total_revisions'],1)
    def test_11_real_source_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);evt=self.event(0,1,'UNAVAILABLE');evt['synthetic_only']=False
            evt['factor_digest']=N.digest({k:v for k,v in evt.items() if k!='factor_digest'})
            with self.assertRaises(N.Refusal):o.apply(evt,o.verify()['head'])
    def test_12_source_change_digest_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);evt=self.event(0,1,'UNAVAILABLE');evt['source_id']='WRONG';evt['factor_digest']=N.digest({k:v for k,v in evt.items() if k!='factor_digest'})
            with self.assertRaises(N.Refusal):o.apply(evt,o.verify()['head'])
    def test_13_input_digest_tamper_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);evt=self.event(0,1,'UNAVAILABLE');evt['event_time_tick']=1
            with self.assertRaises(N.Refusal):o.apply(evt,o.verify()['head'])
    def test_14_immutable_revision_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);o.apply(self.event(0,1,'UNAVAILABLE'),o.verify()['head'])
            with sqlite3.connect(o.path) as db:
                with self.assertRaises(sqlite3.IntegrityError):db.execute('DELETE FROM revisions')
                with self.assertRaises(sqlite3.IntegrityError):db.execute('UPDATE revisions SET rev=99')
    def test_15_metadata_tamper_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);o.apply(self.event(0,1,'UNAVAILABLE'),o.verify()['head'])
            with sqlite3.connect(o.path) as db:db.execute("UPDATE identity SET head='"+'a'*64+"' WHERE id=1")
            with self.assertRaises(N.Refusal):o.verify()
    def test_16_partial_epochs_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            o=self.owner(tmp);o.apply(self.event(0,1,'UNAVAILABLE'),o.verify()['head']);self.assertEqual(o.snapshot()['status'],'REFUSE_INCOMPLETE_OR_RETRACTED_FACTOR_SET')
    def test_17_cross_profile_args_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(N.Refusal):GW.open_owner('N29_TWO_EPOCH',Path(tmp)/'x.sqlite3',mode='all_scores')
            with self.assertRaises(N.Refusal):GW.open_owner(N.PROFILE_ID,Path(tmp)/'x.sqlite3',create=True,fixture_path=FIXTURE,source_protocol_path=R88PROTO,expected_fixture_sha256=self.contract['fixture_sha256'],expected_source_protocol_sha256=self.contract['source_protocol_sha256'],mode='all_scores',trust_root={})
    def test_18_wrong_fixture_hash_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(N.Refusal):GW.open_owner(N.PROFILE_ID,Path(tmp)/'x.sqlite3',create=True,fixture_path=FIXTURE,source_protocol_path=R88PROTO,expected_fixture_sha256='f'*64,expected_source_protocol_sha256=self.contract['source_protocol_sha256'],mode='all_scores')
    def test_19_fullmath_crosscheck_1456(self):
        full_total=Q(0);hi_total=Q(0);counts={}
        for mode in ('all_scores','high_only'):
            count=0;total=Q(0)
            for obs in product(R83.support(self.law,mode),repeat=3):
                w=N.native_path_masses(self.fixture,obs,mode);own=sum(w.values(),Q())
                ref_a=R83.reference_a(self.law,obs,mode)
                ref_b=R83.reference_b(self.law,obs,mode)
                self.assertEqual(own,ref_a)
                self.assertEqual(own,ref_b)
                total+=own;count+=1
            counts[mode]=count
            self.assertEqual(total,Q(1))
        self.assertEqual(counts,{'all_scores':1331,'high_only':125})

if __name__=='__main__':unittest.main()
