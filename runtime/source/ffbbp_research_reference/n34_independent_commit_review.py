"""Independent, read-only N34 complete-joint retrospective verifier.

Does not import the N34 producer, N33 broker, N31 commit implementation or
N30 journal. It independently reconstructs every post-activation source-event
prefix and the complete normalized posterior using the separate N29 oracle.
No off-host root, trusted clock, source license, or causal inference is implied.
"""
from __future__ import annotations
import hashlib,json,math,sqlite3,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from ffbbp_research_reference import n29_independent_variable_oracle as oracle
from ffbbp_research_reference import n30_independent_offline as replay
from ffbbp_research_reference import n31_independent_audit as governance

ACTIVATION='FFBBP_N34_SIGNED_ACTIVATION_V1'
SNAPSHOT='FFBBP_N34_CANONICAL_FULL_JOINT_V1'
BINDING='FFBBP_N34_COMPLETE_POSTERIOR_COMMITMENT_V1'

class ReviewFailure(AssertionError):pass

def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def hashraw(v):return hashlib.sha256(v).hexdigest()
def hashobj(v):return hashraw(enc(v).encode('utf8'))
def sig(public,obj,signature):
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(signature),enc(obj).encode('utf8'))

def historical_snapshot(src,gen,target):
    """SQLite backup from read-only source, then truncate to N30 prefix only."""
    with sqlite3.connect('file:'+str(Path(src).resolve())+'?mode=ro',uri=True) as a,sqlite3.connect(target) as b:
        a.backup(b)
        row=b.execute('SELECT gen,baseline_sha,model_sha FROM journal_meta WHERE id=1').fetchone()
        assert row and 0<=gen<=row[0]
        if gen==0:
            head=hashraw(('N30_GENESIS:'+row[1]+':'+row[2]).encode())
        else:
            head=b.execute('SELECT event_sha FROM journal_events WHERE gen=?',(gen,)).fetchone()[0]
        b.execute('DELETE FROM journal_events WHERE gen>?',(gen,))
        b.execute('DELETE FROM verified_receipts WHERE generation>?',(gen,))
        b.execute('UPDATE journal_meta SET gen=?,head=? WHERE id=1',(gen,head))
        b.commit()
    return head

def audit(db_path,root,external_anchor,external_activation,*,require_guards=True):
    """Verify every new committed generation, or raise on first mismatch."""
    if not __debug__:
        raise ReviewFailure('optimized interpreter disables independent assertions')
    db_path=Path(db_path).resolve()
    with sqlite3.connect('file:'+str(db_path)+'?mode=ro',uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        row=db.execute('SELECT payload_json,signature FROM n34_activation WHERE id=1').fetchone()
        assert row and enc(json.loads(row[0]))==row[0]
        activation=json.loads(row[0]);sig(root['coordinator_pub'],activation,row[1])
        assert activation['schema']==ACTIVATION and activation['claim']=='SOFT_ONLY' and activation['classification']=='PRIVATE'
        assert activation['external_independent_custody'] is False
        assert activation['root_sha256']==hashobj(root) and activation['model_sha256']==root['model_sha256']
        assert activation['coordinator_pub']==root['coordinator_pub']
        assert activation['activation_generation']==activation['source_generation_at_activation']+1
        assert type(external_activation)==dict and external_activation=={
            'body':activation,'signature':row[1],'payload_sha256':hashobj(activation)}
        if require_guards:
            names={a[0] for a in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
            assert {'n34_require_complete_receipt','n34_require_complete_governance',
                'n34_no_update_retained','n34_no_delete_retained'}<=names
        committed={}
        gov_events=db.execute("SELECT seq,body_json,previous_head FROM n31_governance_events WHERE kind='COMMIT' ORDER BY seq").fetchall()
        for seq,body,previous in gov_events:
            event=json.loads(body);assert event['generation'] not in committed
            committed[event['generation']]={'seq':seq,'body':event,'previous':previous}
        n30_receipts={r[0]:r for r in db.execute('SELECT generation,head,case_sha,report_json,oracle_json,joint_sha,receipt_sha FROM verified_receipts')}
        records=db.execute('''SELECT generation,job_id,source_head,case_sha,joint_sha,receipt_sha,
          prepared_sha,report_json,oracle_json,full_snapshot_json,snapshot_sha,binding_json,
          binding_signature FROM n34_retained ORDER BY generation''').fetchall()
        min_gen=activation['activation_generation']
        expected={g for g in committed if g>=min_gen}
        assert expected=={r[0] for r in records}=={g for g in n30_receipts if g>=min_gen}
    # Independently check the complete N31 signed governance and latest N30 law.
    audited=governance.independent_audit(db_path,root,external_anchor,review_all_posteriors=False)
    assert audited['result']=='PASS_SCOPED_ONLY'
    completed=[]
    for row in records:
        (gen,job,head,case_sha,joint_sha,receipt_sha,prepared_sha,
          report_json,oracle_json,snapshot_json,snapshot_sha,binding_json,binding_sig)=row
        assert enc(json.loads(snapshot_json))==snapshot_json and hashraw(snapshot_json.encode())==snapshot_sha
        assert enc(json.loads(binding_json))==binding_json
        binding=json.loads(binding_json);sig(root['coordinator_pub'],binding,binding_sig)
        assert binding['schema']==BINDING and binding['classification']=='PRIVATE' and binding['claim']=='SOFT_ONLY'
        assert binding['independent_off_host_custody'] is False
        assert binding['job_id']==job and binding['generation']==gen and binding['source_head']==head
        assert binding['case_sha256']==case_sha and binding['model_sha256']==root['model_sha256']
        assert binding['root_sha256']==hashobj(root) and binding['full_snapshot_sha256']==snapshot_sha
        assert binding['prepared_sha256']==prepared_sha and binding['joint_sha256']==joint_sha
        assert binding['receipt_sha256']==receipt_sha
        gov=committed[gen]
        assert binding['pre_governance_seq']+1==binding['post_governance_seq']==gov['seq']
        assert binding['pre_governance_head']==gov['previous']
        evt=gov['body'];w=evt['worker_result']
        assert evt['job_id']==job and evt['grant_id']==job and evt['generation']==gen
        assert evt['source_head']==head and evt['receipt_sha256']==receipt_sha
        assert hashobj(w)==binding['signed_worker_result_sha256'] and w['prepared_sha256']==prepared_sha
        r=n30_receipts[gen]
        assert r==(gen,head,case_sha,report_json,oracle_json,joint_sha,receipt_sha)
        snap=json.loads(snapshot_json)
        assert snap['schema']==SNAPSHOT and snap['claim']=='SOFT_ONLY' and snap['classification']=='PRIVATE'
        assert (snap['generation'],snap['source_head'],snap['case_sha256'],snap['model_sha256'])==(gen,head,case_sha,root['model_sha256'])
        prepared=snap['prepared']
        assert type(prepared)==dict and set(prepared)=={'generation','head','case_sha','report','review','joint_sha'}
        assert (prepared['generation'],prepared['head'],prepared['case_sha'],prepared['joint_sha'])==(gen,head,case_sha,joint_sha)
        assert hashobj(prepared)==prepared_sha and enc(prepared['report'])==report_json and enc(prepared['review'])==oracle_json
        assert hashobj({'generation':gen,'head':head,'case_sha':case_sha,
            'report_json':report_json,'oracle_json':oracle_json,'joint_sha':joint_sha})==receipt_sha
        with tempfile.TemporaryDirectory(prefix='n34-independent-') as td:
            stage=Path(td)/'history.sqlite'
            historical_head=historical_snapshot(db_path,gen,stage)
            case,token=replay.replay(stage,expected_head=historical_head)
            assert (token['generation'],token['head'],token['case_sha256'])==(gen,head,case_sha)
            evidence,independent_joint,_=oracle.exhaustive(case)
            entries=snap['joint'];assert type(entries)==list and len(entries)==prepared['report']['joint_size']>0
            coords={};previous_repr=None;d=hashlib.sha256()
            for item in entries:
                assert type(item)==dict and set(item)=={'key','prob_hex'}
                key=item['key'];assert type(key)==list and len(key)==4
                assert type(key[0])==list and type(key[1])==list and len(key[0])==len(key[1])==6
                assert all(type(v)==int for v in key[0]+key[1]);assert type(key[2])==type(key[3])==str
                k=(tuple(key[0]),tuple(key[1]),key[2],key[3])
                pr=repr(k); assert previous_repr is None or previous_repr<pr
                previous_repr=pr
                v=float.fromhex(item['prob_hex'])
                assert v.hex()==item['prob_hex'] and math.isfinite(v) and v>0 and k not in coords
                coords[k]=v
                d.update(pr.encode());d.update(b'\t');d.update(item['prob_hex'].encode());d.update(b'\n')
            assert d.hexdigest()==joint_sha and set(coords)==set(independent_joint)
            assert abs(math.fsum(coords.values())-1)<1e-12
            error=max(abs(coords[k]-independent_joint[k]) for k in coords)
            assert error<1e-12 and abs(evidence-prepared['report']['evidence_density'])<1e-12
            projection=oracle.review(case,prepared['report'],coords)
            assert projection['result']=='PASS_SCOPED_ONLY'
            completed.append({'generation':gen,'posterior_entries':len(coords),
                'max_coordinate_error':error,'signed_binding':'PASS','signed_prepared':'PASS',
                'independent_full_reconstruction':'PASS','projection_oracle':projection['result']})
    return {'schema':'FFBBP_N34_INDEPENDENT_ATOMIC_FULL_JOINT_REVIEW_V1',
        'result':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','classification':'PRIVATE',
        'root_sha256':hashobj(root),'activation_generation':min_gen,
        'verified_governance_events':audited['audit_events'],
        'future_commits_checked':len(completed),
        'full_joint_coordinates_checked':sum(x['posterior_entries'] for x in completed),
        'generations':completed,'externally_administered_authority':False,
        'real_source_calibrated':False,'scientific_mechanism_qualification':False}
