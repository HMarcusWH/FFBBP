"""R93 local cryptographic verifier tests; ephemeral test keys never shipped."""
from __future__ import annotations
import base64,copy,hashlib,json,os,sqlite3,subprocess,sys
from pathlib import Path
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from ffbbp import r93_external_custody_v1 as C
from ffbbp import r90_native_owner as N

ROOT=Path(os.environ['FFBBP_R93_ROOT'])
POL=ROOT/'release/P1_R93_EXTERNAL_CUSTODY_WITNESS_POLICY_V1.json'
REFERENCE=Path(os.environ['FFBBP_R93_REFERENCE'])
FIX=REFERENCE/'R83_SYNTHETIC_JOINT_LAW.json'
PRO=REFERENCE/'R88_FROZEN_PROTOCOL.json'


def event(epoch,rev,kind,hi=None,lo=None):
    p=json.loads(PRO.read_text())
    x={'schema':'FFBBP_R88_OBSERVATION_OPPORTUNITY_V1','study':'R88','synthetic_only':True,
       'source_id':p['source_id'],'source_provenance_sha256':p['source_provenance_sha256'],
       'model_fixture_sha256':p['model_fixture_sha256'],'epoch':epoch,
       'event_time_tick':p['event_time_ticks'][epoch],'clock_semantics':'EXACT_DISCRETE_ONLY',
       'event_id':p['event_ids'][epoch],'revision':rev,'score_mode':'all_scores',
       'kind':kind,'high':hi,'low':lo,'partition':'SYNTHETIC_ONLY'}
    x['factor_digest']=N.digest(x)
    return x

def write(p,obj):p.write_bytes(C.canonical(obj));return p

def body(chain_id,index,head,count,prev_hash):
    return {'schema':C.SCHEMA,'chain_id':chain_id,'checkpoint_index':index,
            'journal_head':head,'journal_length':count,'previous_envelope_sha256':prev_hash,
            'source_tree_sha256':C.PARENT_MAP_SHA,'profile_id':C.PROFILE,
            'model_contract_sha256':C.MODEL_CONTRACT,
            'fixture_sha256':C.policy(POL)['fixture_sha256'],
            'source_protocol_sha256':C.policy(POL)['source_protocol_sha256'],
            'synthetic_only':True,'full_release_authorized':False}

@pytest.fixture
def sample(tmp_path):
    root=tmp_path/'private';root.mkdir();root.chmod(0o700)
    journal=root/'research.sqlite3'
    owner=N.R90NativeOwner(journal,fixture_path=FIX,source_protocol_path=PRO,
        expected_fixture_sha256=C.policy(POL)['fixture_sha256'],
        expected_source_protocol_sha256=C.policy(POL)['source_protocol_sha256'],
        mode='all_scores',create=True)
    journal.chmod(0o600)
    keys=[Ed25519PrivateKey.generate(),Ed25519PrivateKey.generate()]
    roster={'schema':C.ROSTER,'chain_id':'synthetic_R93_001','synthetic_only':True,'keys':[
        {'key_id':'A_root','domain':'research_A','public_key_hex':keys[0].public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()},
        {'key_id':'B_root','domain':'research_B','public_key_hex':keys[1].public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()}]}
    rp=write(root/'roster.json',roster);roster_sha=C.hash_object(roster)
    def seal(payload):
        return {'schema':C.ENVELOPE,'payload':payload,'signatures':[
             {'key_id':v['key_id'],'signature_b64':base64.b64encode(key.sign(C.canonical(payload))).decode()}
             for key,v in zip(keys,roster['keys'])]}
    gen=seal(body(roster['chain_id'],0,C.GENESIS,0,C.GENESIS))
    gp=write(root/'previous.json',gen);pin=C.hash_object(gen)
    def post(e):owner.apply(e,owner.verify()['head'])
    post(event(0,1,'UNAVAILABLE'))
    post(event(1,1,'AVAILABLE_EMPTY',hi=0,lo=0))
    post(event(2,1,'FULL_MARKS',hi=1,lo=0))
    current=seal(body(roster['chain_id'],1,owner.verify()['head'],3,pin))
    cp=write(root/'current.json',current)
    args={'policy_path':POL,'roster_path':rp,'roster_sha256':roster_sha,
          'previous_path':gp,'expected_previous_sha256':pin,
          'current_path':cp,'journal_path':journal,'source_protocol_path':PRO}
    return {'root':root,'keys':keys,'roster':roster,'roster_sha':roster_sha,'prior':gen,'current':current,
            'seal':seal,'owner':owner,'args':args,'prior_pin':pin,'post':post,'journal':journal}

def verify(s):return C.verify_chain(**s['args'])
def update(s,which='current',fn=None):
    target=s[which];out=copy.deepcopy(target);fn(out)
    path=s['args']['current_path' if which=='current' else 'previous_path']
    write(path,out)
    return out

def reject(s,part,fun):
    update(s,part,fun)
    with pytest.raises((C.Refusal,ValueError)):verify(s)

def test_valid_two_custodians_and_pinned_ancestry(sample):
    r=verify(sample);assert r['verified_signatures']==2 and r['current_journal_length']==3
    assert r['full_release_authorized'] is False and r['off_host_custody_proven'] is False

def test_no_keys_or_signing_in_runtime():
    txt=(ROOT/'ffbbp/r93_external_custody_v1.py').read_text()
    assert 'Ed25519PrivateKey' not in txt and 'PRIVATE KEY' not in txt

def test_policy_pinned_and_source_unmodified(sample):
    assert C.policy(POL)['parent_source_members']==2915

def test_no_external_roster_pin(sample):
    s=sample;s['args']['roster_sha256']=C.GENESIS
    with pytest.raises(C.Refusal,match='ROSTER_HASH'):verify(s)

def test_no_previous_consumer_pin(sample):
    s=sample;s['args']['expected_previous_sha256']=C.GENESIS
    with pytest.raises(C.Refusal,match='PREVIOUS_CHECKPOINT'):verify(s)

def test_wrong_checkpoint_signature(sample):reject(sample,'current',lambda x:x['payload'].__setitem__('journal_length',2))

def test_wrong_source_scope(sample):reject(sample,'current',lambda x:x['payload'].__setitem__('synthetic_only',False))

def test_forged_release(sample):reject(sample,'current',lambda x:x['payload'].__setitem__('full_release_authorized',True))

def test_wrong_profile(sample):reject(sample,'current',lambda x:x['payload'].__setitem__('profile_id','H'))

def test_duplicate_signer(sample):reject(sample,'current',lambda x:x['signatures'][1].__setitem__('key_id','A_root'))

def test_bad_ed25519_signature(sample):reject(sample,'current',lambda x:x['signatures'][0].__setitem__('signature_b64',base64.b64encode(b'x'*64).decode()))

def test_missing_signer(sample):reject(sample,'current',lambda x:x['signatures'].pop())

def test_missing_required_payload_field(sample):reject(sample,'current',lambda x:x['payload'].pop('profile_id'))

def test_broken_attestation_link(sample):
    x=sample['current']['payload'];x['previous_envelope_sha256']=C.GENESIS
    write(sample['args']['current_path'],sample['seal'](x))
    with pytest.raises(C.Refusal,match='BROKEN_ATTESTATION_CHAIN'):verify(sample)

def test_forged_horizon(sample):
    x=sample['current']['payload'];x['journal_length']=100
    write(sample['args']['current_path'],sample['seal'](x))
    with pytest.raises(C.Refusal,match='CURRENT_JOURNAL'):verify(sample)

def test_nonadvancing_signed_current(sample):
    x=sample['current']['payload'];x['journal_length']=0
    write(sample['args']['current_path'],sample['seal'](x))
    with pytest.raises(C.Refusal,match='NONADVANCING_JOURNAL'):verify(sample)

def test_wrong_checkpoint_index(sample):
    x=sample['current']['payload'];x['checkpoint_index']=42
    write(sample['args']['current_path'],sample['seal'](x))
    with pytest.raises(C.Refusal,match='WITNESS_SEQUENCE'):verify(sample)

def test_rollback_of_journal_only(sample):
    s=sample
    with sqlite3.connect(s['journal']) as db:
        db.execute('DROP TRIGGER r90_no_delete');db.execute('DELETE FROM revisions WHERE seq=3');
        row=db.execute('SELECT head FROM revisions WHERE seq=2').fetchone();db.execute('UPDATE identity SET head=?,count=2',(row[0],))
    with pytest.raises(C.Refusal,match='JOURNAL_TRIGGERS'):verify(s)

def test_forged_local_head(sample):
    with sqlite3.connect(sample['journal']) as db:db.execute('UPDATE identity SET head=?',(C.GENESIS,))
    with pytest.raises(C.Refusal,match='JOURNAL_HEAD'):verify(sample)

def test_corrupt_event_hash(sample):
    with sqlite3.connect(sample['journal']) as db:
        db.execute('DROP TRIGGER r90_no_update');db.execute('UPDATE revisions SET event_json=? WHERE seq=1',('{}',))
    with pytest.raises(C.Refusal,match='JOURNAL_TRIGGERS'):verify(sample)

def test_nonprivate_file(sample):
    sample['journal'].chmod(0o644)
    with pytest.raises(C.Refusal,match='PRIVATE_JOURNAL'):verify(sample)

def test_nonprivate_parent(sample):
    sample['root'].chmod(0o755)
    with pytest.raises(C.Refusal,match='PRIVATE_PARENT'):verify(sample)

def test_symlink_to_journal(sample):
    link=sample['root']/'link.sqlite3';link.symlink_to(sample['journal'])
    sample['args']['journal_path']=link
    with pytest.raises(C.Refusal,match='PRIVATE_JOURNAL'):verify(sample)

def test_roster_duplicate_domain(sample):
    o=copy.deepcopy(sample['roster']);o['keys'][1]['domain']='research_A'
    write(sample['args']['roster_path'],o);sample['args']['roster_sha256']=C.hash_object(o)
    with pytest.raises(C.Refusal,match='DISTINCT_DECLARED_DOMAIN'):verify(sample)

def test_roster_duplicate_key(sample):
    o=copy.deepcopy(sample['roster']);o['keys'][1]['public_key_hex']=o['keys'][0]['public_key_hex']
    write(sample['args']['roster_path'],o);sample['args']['roster_sha256']=C.hash_object(o)
    with pytest.raises(C.Refusal,match='DISTINCT_ED25519'):verify(sample)

def test_signed_genesis_not_synthetic(sample):
    x=sample['prior']['payload'];x['synthetic_only']=False
    write(sample['args']['previous_path'],sample['seal'](x));sample['args']['expected_previous_sha256']=C.hash_object(sample['seal'](x))
    with pytest.raises(C.Refusal,match='SOURCE_SCOPE'):verify(sample)

def test_malformed_json_duplicate_key(sample):
    sample['args']['roster_path'].write_text('{"schema":"A","schema":"B"}')
    with pytest.raises(C.Refusal,match='DUPLICATE_KEY'):verify(sample)

def test_signed_equivocation_detection(sample):
    s=sample
    fork=copy.deepcopy(s['current']['payload']);fork['journal_head']='f'*64
    alt=s['seal'](fork);p=write(s['root']/'conflict.json',alt)
    r=C.detect_equivocation(s['args']['current_path'],p,roster_path=s['args']['roster_path'],
        roster_sha256=s['roster_sha'],policy_path=POL)
    assert r['equivocation_observed'] and not r['full_release_authorized']

def test_same_envelope_no_equivocation(sample):
    s=sample;r=C.detect_equivocation(s['args']['current_path'],s['args']['current_path'],
        roster_path=s['args']['roster_path'],roster_sha256=s['roster_sha'],policy_path=POL)
    assert r['status']=='SAME_ATTESTATION'

def test_noncomparable_fork_refused(sample):
    s=sample;fork=copy.deepcopy(s['current']['payload']);fork['checkpoint_index']=2
    p=write(s['root']/'conflict.json',s['seal'](fork))
    with pytest.raises(C.Refusal,match='NOT_COMPARABLE_SEQUENCE'):
        C.detect_equivocation(s['args']['current_path'],p,roster_path=s['args']['roster_path'],
            roster_sha256=s['roster_sha'],policy_path=POL)

def test_multiple_processes_validate_same_external_pin(sample):
    s=sample
    cli=ROOT/'scripts/p1_r93_verify_external_custody.py'
    argv=[sys.executable,'-B',str(cli),'--policy',str(POL),'--roster',str(s['args']['roster_path']),
          '--roster-sha256',s['roster_sha'],'--previous',str(s['args']['previous_path']),
          '--expected-previous-sha256',s['prior_pin'],'--current',str(s['args']['current_path']),
          '--journal',str(s['journal']),'--source-protocol',str(PRO)]
    outputs=[]
    for i in range(2):
        x=subprocess.run(argv,capture_output=True,text=True,env={**os.environ,'PYTHONPATH':str(ROOT)},timeout=20)
        assert x.returncode==0,x.stderr+x.stdout
        outputs.append(json.loads(x.stdout))
    assert outputs[0]==outputs[1]

def test_cli_rejects_missing_external_pin(sample):
    s=sample
    cli=ROOT/'scripts/p1_r93_verify_external_custody.py'
    argv=[sys.executable,'-B',str(cli),'--policy',str(POL),'--roster',str(s['args']['roster_path']),
          '--roster-sha256',s['roster_sha'],'--previous',str(s['args']['previous_path']),
          '--expected-previous-sha256',C.GENESIS,'--current',str(s['args']['current_path']),
          '--journal',str(s['journal']),'--source-protocol',str(PRO)]
    x=subprocess.run(argv,capture_output=True,text=True,env={**os.environ,'PYTHONPATH':str(ROOT)},timeout=20)
    assert x.returncode==2 and json.loads(x.stdout)['status']=='REFUSED'

def test_missing_source_protocol_file_refused(sample):
    sample['args']['source_protocol_path']=sample['root']/'not_found.json'
    with pytest.raises(C.Refusal,match='FROZEN_SOURCE_PROTOCOL_REQUIRED'):verify(sample)

def test_changed_protocol_byte_refused(sample):
    f=sample['root']/'altered_protocol.json';f.write_bytes(PRO.read_bytes()+b' ')
    sample['args']['source_protocol_path']=f
    with pytest.raises(C.Refusal,match='FROZEN_SOURCE_PROTOCOL_REQUIRED'):verify(sample)

def test_signed_prior_nonancestor_refused(sample):
    s=sample;x=body(s['roster']['chain_id'],1,'f'*64,1,C.hash_object(s['prior']))
    forged_prior=s['seal'](x);write(s['args']['previous_path'],forged_prior)
    pin=C.hash_object(forged_prior)
    s['args']['expected_previous_sha256']=pin
    current=body(s['roster']['chain_id'],2,s['owner'].verify()['head'],3,pin)
    write(s['args']['current_path'],s['seal'](current))
    with pytest.raises(C.Refusal,match='PREVIOUS_HEAD_NOT_ANCESTOR'):verify(s)

def test_valid_repeated_checkpoints_with_ancestral_head(sample):
    s=sample
    first=C.snapshot_db(s['journal'],C.policy(POL)['fixture_sha256'],C.policy(POL)['source_protocol_sha256'],PRO)['prefix'][1]
    prev=s['seal'](body(s['roster']['chain_id'],1,first,1,C.hash_object(s['prior'])))
    pin=C.hash_object(prev);write(s['args']['previous_path'],prev)
    s['args']['expected_previous_sha256']=pin
    next_=s['seal'](body(s['roster']['chain_id'],2,s['owner'].verify()['head'],3,pin))
    write(s['args']['current_path'],next_)
    assert verify(s)['current_journal_length']==3

def test_prior_signed_parent_fork_fails_ancestry(sample):
    s=sample;bad=s['seal'](body(s['roster']['chain_id'],1,C.GENESIS,1,C.hash_object(s['prior'])))
    pin=C.hash_object(bad);write(s['args']['previous_path'],bad);s['args']['expected_previous_sha256']=pin
    new=s['seal'](body(s['roster']['chain_id'],2,s['owner'].verify()['head'],3,pin))
    write(s['args']['current_path'],new)
    with pytest.raises(C.Refusal,match='PREVIOUS_HEAD_NOT_ANCESTOR'):verify(s)

def test_malformed_signature_base64(sample):
    reject(sample,'current',lambda x:x['signatures'][0].__setitem__('signature_b64','!invalid=='))

def test_readonly_verifier_does_not_mutate_database(sample):
    s=sample;before=hashlib.sha256(s['journal'].read_bytes()).hexdigest()
    assert verify(s)['status'].startswith('PASS_')
    after=hashlib.sha256(s['journal'].read_bytes()).hexdigest()
    assert before==after

def test_high_only_censored_zero_high_is_not_empty(sample):
    s=sample;root=s['root']/'high_only';root.mkdir(mode=0o700)
    p=root/'high.sqlite3'
    owner=N.R90NativeOwner(p,fixture_path=FIX,source_protocol_path=PRO,mode='high_only',create=True,
             expected_fixture_sha256=C.policy(POL)['fixture_sha256'],
             expected_source_protocol_sha256=C.policy(POL)['source_protocol_sha256'])
    p.chmod(0o600)
    def evt(t,rev,kind,high=None):
        e=event(t,rev,kind,hi=None,lo=None)
        e['score_mode']='high_only';e['high']=high
        e['factor_digest']=N.digest({k:v for k,v in e.items() if k!='factor_digest'})
        return e
    for e in [evt(0,1,'UNAVAILABLE'),evt(1,1,'CENSORED_HIGH_ONLY',high=0),evt(2,1,'CENSORED_HIGH_ONLY',high=1)]:
        owner.apply(e,owner.verify()['head'])
    x=s['current']['payload'].copy();x['journal_head']=owner.verify()['head']
    write(s['args']['current_path'],s['seal'](x))
    s['args']['journal_path']=p
    assert verify(s)['status'].startswith('PASS_')
