"""Source-bound synthetic R91 product/numerical acceptance (never real-world)."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import copy, hashlib, json, os, sqlite3, sys, tempfile, unittest

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'source'; PARENT=ROOT.parent/'r90'
E83=PARENT/'external/r83'
E88=PARENT/'external/r88'
E85=ROOT.parent/'r85'
for p in (SRC,E83/'code',E88/'code',E85/'code'):
    sys.path.insert(0,str(p))
from ffbbp import p1_c1_contracts as C1
from ffbbp import p1_c1_six_profile_v2 as V2
from ffbbp import p1_product_gateway_v4 as V4
from ffbbp import p1_synthetic_r90_gateway_v5 as V5
from ffbbp import r90_native_owner as N
from ffbbp import r91_fixed_grid_cert_v1 as NUM
import r83_joint_law as R83
import r85_path_cert as R85
import r88_bridge as R88

FIXTURE=E83/'fixtures/R83_SYNTHETIC_JOINT_LAW.json'
R88PROTO=E88/'fixtures/R88_FROZEN_PROTOCOL.json'
FROZEN=SRC/'release/P1_C1_CAPABILITY_MATRIX_R91_V2.json'
ORIGINAL=SRC/'release/P1_C1_CAPABILITY_MATRIX.json'

class R91(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads(FIXTURE.read_bytes())
        cls.law=R83.R83Law.from_dict(cls.fixture)
        cls.prot=json.loads(R88PROTO.read_bytes())
        cls.v2=V2.build_matrix()
        cls.v2sha=C1.digest(cls.v2)
    def valid(self):return V2.synthetic_request()
    def refuse_req(self,k,v):
        a=self.valid();a[k]=v
        with self.assertRaises(V2.Refusal):V2.validate_request(a,self.v2,self.v2sha)
    def owner(self,dir,mode='all_scores'):
        return V5.open_owner(N.PROFILE_ID,Path(dir)/'journal.sqlite3',create=True,fixture_path=FIXTURE,
            source_protocol_path=R88PROTO,expected_fixture_sha256=NUM.FIXTURE_SHA,
            expected_source_protocol_sha256=N.hash_raw(R88PROTO.read_bytes()),mode=mode)
    def put(self,o,epoch,revision,kind,high=None,low=None):
        e=R88.event_payload(self.prot,epoch,revision,o.mode,kind,high,low)
        return o.apply(e,o.verify()['head'])
    def full(self,o):
        self.put(o,0,1,'UNAVAILABLE')
        if o.mode=='all_scores':
            self.put(o,1,1,'AVAILABLE_EMPTY',0,0)
            self.put(o,2,1,'FULL_MARKS',1,0)
        else:
            self.put(o,1,1,'CENSORED_HIGH_ONLY',0)
            self.put(o,2,1,'CENSORED_HIGH_ONLY',1)
    def test_01_original_five_profile_matrix_unchanged(self):
        self.assertEqual(json.loads(ORIGINAL.read_bytes()),C1.build_matrix())
        self.assertEqual(len(V4.register()),5)
        self.assertEqual(self.v2['registered_profiles'][:-1],C1.build_matrix()['registered_profiles'])
    def test_02_exact_sixth_card_and_frozen_v2_sha(self):
        self.assertEqual(self.v2['registered_profile_count'],6)
        self.assertEqual(self.v2['registered_profiles'][-1]['profile_id'],N.PROFILE_ID)
        self.assertEqual(json.loads(FROZEN.read_bytes()),self.v2)
        self.assertEqual(self.v2['parent_C1_matrix_sha256'],hashlib.sha256(ORIGINAL.read_bytes()).hexdigest())
        self.assertEqual(self.v2['source_pins']['R90_model_contract_sha256'],N.CONTRACT_SHA)
    def test_03_original_v4_card_bytes_preserved(self):
        self.assertEqual({k:V5.register()[k] for k in V4.register()},V4.register())
    def test_04_valid_synthetic_request_only_shape(self):
        a=V2.validate_request(self.valid(),self.v2,self.v2sha)
        self.assertTrue(a['shape_valid']);self.assertFalse(a['execution_authorized'])
        self.assertFalse(a['full_release_authorized']);self.assertFalse(a['real_source_accepted'])
    def test_05_rogue_profile_refused(self):self.refuse_req('profile_id','N29_TWO_EPOCH')
    def test_06_false_source_refused(self):self.refuse_req('source_class','REAL_WORLD')
    def test_07_external_partition_refused(self):self.refuse_req('partition','CONFIRM')
    def test_08_derived_factor_role_refused(self):self.refuse_req('evidence_role','DERIVED_LIKELIHOOD')
    def test_09_hard_claim_refused(self):self.refuse_req('requested_claim','PUBLIC_FULL_RELEASE')
    def test_10_nonfixture_refused(self):self.refuse_req('fixture_mode',False)
    def test_11_wrong_fixture_digest_refused(self):self.refuse_req('model_fixture_sha256','0'*64)
    def test_12_wrong_contract_digest_refused(self):self.refuse_req('model_contract_sha256','0'*64)
    def test_13_unknown_activity_refused(self):self.refuse_req('operation','TRACK_REAL_ACTORS')
    def test_14_unknown_schema_field_refused(self):self.refuse_req('credentials','X')
    def test_15_wrong_matrix_pin_refused(self):
        with self.assertRaises(V2.Refusal):V2.validate_request(self.valid(),self.v2,'0'*64)
    def test_16_modified_matrix_refused(self):
        a=copy.deepcopy(self.v2);a['full_changed_source_regression_accepted']=True
        with self.assertRaises(V2.Refusal):V2.validate_request(self.valid(),a,C1.digest(a))
    def test_17_unsupported_grid_refused(self):
        with self.assertRaises(NUM.Refusal):NUM.certify(self.fixture,(None,None,None),'all_scores',denominator=4096)
    def test_18_no_float_grid_refused(self):
        with self.assertRaises(NUM.Refusal):NUM.certify(self.fixture,(None,None,None),'all_scores',denominator=65536.0)
    def test_19_wrong_mode_refused(self):
        with self.assertRaises(NUM.Refusal):NUM.certify(self.fixture,(None,None,None),'camera',denominator=65536)
    def test_20_missing_epochs_refused(self):
        with self.assertRaises(NUM.Refusal):NUM.certify(self.fixture,(None,None),'all_scores')
    def test_21_full_score_zero_separate_high_zero(self):
        a=NUM.certify_pinned_fixture(FIXTURE,(None,(0,0),None),'all_scores')
        b=NUM.certify_pinned_fixture(FIXTURE,(None,0,None),'high_only')
        self.assertNotEqual(Q(a['approximate_evidence']),Q(b['approximate_evidence']))
        self.assertEqual(b['score_mode'],'high_only')
    def test_22_pinned_fixture_tamper_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'fixture.json';p.write_bytes(FIXTURE.read_bytes()+b' ')
            with self.assertRaises(NUM.Refusal):NUM.certify_pinned_fixture(p,(None,None,None),'all_scores')
    def test_23_independent_R85_prospective_certificate_selected(self):
        for mode,obs in [('all_scores',(None,(0,0),(1,0))),('high_only',(None,0,1))]:
            a=NUM.certify_pinned_fixture(FIXTURE,obs,mode)
            b=R85.certified_path(R83,self.law,obs,mode,65536,Q(1,1024),Q(1,20),Q(1,1024))
            self.assertEqual(a['status'],b.status)
            self.assertEqual(Q(a['approximate_evidence']),b.approx_evidence)
            self.assertEqual(Q(a['likelihood_error_bound']),b.likelihood_error_bound)
            self.assertEqual(Q(a['path_posterior_tv_bound']) if a['path_posterior_tv_bound'] is not None else None,b.path_tv_bound)
    def test_24_live_replayed_owner_correction_retraction_restore(self):
        with tempfile.TemporaryDirectory() as t:
            o=self.owner(t);self.full(o)
            a=NUM.certify_replayed_owner(o)
            self.assertTrue(a['journal_state_verified'])
            self.put(o,1,2,'FULL_MARKS',1,0)
            b=NUM.certify_replayed_owner(o)
            self.assertNotEqual(a['approximate_evidence'],b['approximate_evidence'])
            self.put(o,1,3,'RETRACT')
            with self.assertRaises(NUM.Refusal):NUM.certify_replayed_owner(o)
            self.put(o,1,4,'AVAILABLE_EMPTY',0,0)
            c=NUM.certify_replayed_owner(o)
            self.assertEqual(a['approximate_evidence'],c['approximate_evidence'])
            self.assertNotEqual(a['journal_head'],c['journal_head'])
    def test_25_journal_incomplete_refused(self):
        with tempfile.TemporaryDirectory() as t:
            o=self.owner(t);self.put(o,0,1,'UNAVAILABLE')
            with self.assertRaises(NUM.Refusal):NUM.certify_replayed_owner(o)
    def test_26_journal_reopen_cold_parity(self):
        with tempfile.TemporaryDirectory() as t:
            o=self.owner(t,mode='high_only');self.full(o)
            a=NUM.certify_replayed_owner(o)
            reopened=V5.open_owner(N.PROFILE_ID,Path(t)/'journal.sqlite3',create=False,fixture_path=FIXTURE,
                source_protocol_path=R88PROTO,expected_fixture_sha256=NUM.FIXTURE_SHA,
                expected_source_protocol_sha256=N.hash_raw(R88PROTO.read_bytes()),mode='high_only')
            self.assertEqual(NUM.certify_replayed_owner(reopened),a)
    def test_27_unrecognized_owner_refused(self):
        with self.assertRaises(NUM.Refusal):NUM.certify_replayed_owner(object())
    def test_28_sha_pins_native_source(self):
        self.assertEqual(NUM.FIXTURE_SHA,hashlib.sha256(FIXTURE.read_bytes()).hexdigest())
        self.assertEqual(NUM.R85_CERT_SOURCE_SHA,hashlib.sha256((E85/'code/r85_path_cert.py').read_bytes()).hexdigest())
        self.assertEqual(N.CONTRACT_SHA,hashlib.sha256((SRC/'ffbbp/r90_native_contract.json').read_bytes()).hexdigest())
    def test_29_all_1456_histories_original_R83_and_R85(self):
        counts={};accept={};exact=0
        for mode in ('all_scores','high_only'):
            n=ok=0
            for obs in product(R83.support(self.law,mode),repeat=3):
                a=NUM.certify_pinned_fixture(FIXTURE,obs,mode,denominator=65536)
                b=R85.certified_path(R83,self.law,obs,mode,65536,Q(1,1024),Q(1,20),Q(1,1024))
                self.assertEqual(a['status'],b.status,(mode,obs))
                self.assertEqual(Q(a['approximate_evidence']),b.approx_evidence,(mode,obs))
                self.assertEqual(Q(a['likelihood_error_bound']),b.likelihood_error_bound,(mode,obs))
                self.assertEqual(Q(a['certified_evidence_lower']),b.evidence_lower,(mode,obs))
                self.assertEqual(Q(a['certified_evidence_upper']),b.evidence_upper,(mode,obs))
                self.assertEqual(Q(a['path_posterior_tv_bound']) if a['path_posterior_tv_bound'] is not None else None,b.path_tv_bound,(mode,obs))
                self.assertEqual(Q(a['approximate_evidence'])>=Q(a['certified_evidence_lower']),True)
                n+=1;ok+=a['status']=='PASS_BOTH_TARGETS';exact+=1
            counts[mode]=n;accept[mode]=ok
        self.assertEqual(counts,{'all_scores':1331,'high_only':125})
        self.assertEqual(accept,{'all_scores':101,'high_only':59})
    def test_30_stress_grid_R85_parity_subset(self):
        outcomes={'all_scores':[],'high_only':[]}
        for mode in ('all_scores','high_only'):
            for obs in list(product(R83.support(self.law,mode),repeat=3))[:32]:
                a=NUM.certify_pinned_fixture(FIXTURE,obs,mode,denominator=256)
                b=R85.certified_path(R83,self.law,obs,mode,256,Q(1,1024),Q(1,20),Q(1,1024))
                self.assertEqual(a['status'],b.status)
                self.assertEqual(Q(a['approximate_evidence']),b.approx_evidence)
                outcomes[mode].append(a['status'])
        self.assertEqual(len(outcomes['all_scores'])+len(outcomes['high_only']),64)

if __name__=='__main__':unittest.main(verbosity=2)

# Kept separate from the numbered unit tests to make source-model substitution
# visible even in a minimalist runner; no modification of R90's parent tests.
class R91StrictLawIdentity(unittest.TestCase):
    def test_31_strict_model_identity_rejects_changed_parameters(self):
        fixture=json.loads(FIXTURE.read_bytes())
        fixture['initial_available'][0]='1/17'
        with self.assertRaises(NUM.Refusal):NUM.certify(fixture,(None,None,None),'all_scores')
    def test_32_live_origin_refuses_non_synthetic(self):
        fixture=json.loads(FIXTURE.read_bytes())
        fixture['synthetic_only']=False
        with self.assertRaises(N.Refusal):NUM.certify(fixture,(None,None,None),'all_scores')
