"""Read-only, independently authored full-state audit of N33 retrospective witnesses.

This module does NOT import N29's native inference, N30's production journal, or
N31's trusted producer. An N31 independent governance audit is required in
addition for complete journal-chain authority. Local public synthetic keys are
not independently administered off-host identities.
"""
from __future__ import annotations
import hashlib,json,math,sqlite3,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from ffbbp_research_reference import n30_independent_offline as independent_n30
from ffbbp_research_reference import n29_independent_variable_oracle as oracle

SCHEMA='FFBBP_P0_RETROSPECTIVE_FULL_POSTERIOR_WITNESS_V1'
COORD_ATOL=1e-12
TOP_FIELDS={'schema','claim','classification','is_new_live_commit','is_external_custody','n33_parent_zip_sha256','n33_journal_sha256','generation','head','case_sha256','prepared','joint','snapshot_sha256'}
ARCHIVE_SHA='82dfc795e1551e53c24b1344ad72857f35bbfd0a312aa9f9d502998c2c3328e5'
DB_SHA='9e126b623a93c6e975ac6b2e3ae838de362801309c18fdd43c401ab8fdf0df80'

def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def sha(v):return hashlib.sha256(v).hexdigest()
def digest(v):return sha(canonical(v).encode())

def journal_at_gen(path,gen,dst):
    """Rebuild exact source-event prefix, not an externally signed state."""
    path=Path(path).resolve()
    with sqlite3.connect(f'file:{path}?mode=ro',uri=True) as src, sqlite3.connect(dst) as target:
        max_gen=src.execute('SELECT gen FROM journal_meta WHERE id=1').fetchone()[0]
        assert type(gen)==int and 0<=gen<=max_gen
        src.backup(target)
        if gen==0:
            base,model=src.execute('SELECT baseline_sha,model_sha FROM journal_meta WHERE id=1').fetchone()
            head=sha(('N30_GENESIS:'+base+':'+model).encode())
        else:
            head=src.execute('SELECT event_sha FROM journal_events WHERE gen=?',(gen,)).fetchone()[0]
        target.execute('DELETE FROM journal_events WHERE gen>?',(gen,))
        target.execute('DELETE FROM verified_receipts WHERE generation>?',(gen,))
        target.execute('UPDATE journal_meta SET gen=?,head=? WHERE id=1',(gen,head))
        target.commit()
    return head

def signed_commit(db_path,gen,prepared_sha,expected_head,expected_receipt_sha):
    """Check historic N31 worker signature and grant binding, not whole N31 chain.

    Full signature-chain and source-registration validity is checked by the
    separate N31/N33 independent auditor in verify_release.py.
    """
    with sqlite3.connect(f'file:{Path(db_path).resolve()}?mode=ro',uri=True) as db:
        rows=[(kind,json.loads(payload)) for kind,payload in db.execute('SELECT kind,body_json FROM n31_governance_events ORDER BY seq')]
    grants={};found=[]
    for kind,data in rows:
        if kind=='GRANT':
            g=data['grant'];grants[g['grant_id']]=g
        elif kind=='COMMIT' and data['generation']==gen:
            found.append(data)
    assert len(found)==1
    c=found[0];r=c['worker_result'];grant=grants[c['job_id']]
    assert c['job_id']==c['grant_id']==grant['grant_id']==r['job_id']
    assert c['source_head']==grant['head']==r['head']==expected_head
    assert grant['generation']==r['generation']==c['generation']==gen
    assert r['schema']=='N31_SIGNED_WORKER_RESULT_V1' and r['claim']=='SOFT_ONLY'
    assert c['receipt_sha256']==expected_receipt_sha and r['prepared_sha256']==prepared_sha
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(grant['worker_pub'])).verify(
        bytes.fromhex(c['worker_signature']), canonical(r).encode())
    return {'generation':gen,'worker_commit_signature':'VALID',
            'prepared_sha256':prepared_sha,'receipt_sha256':expected_receipt_sha}

def audit(witness,db_path):
    assert type(witness)==dict and set(witness)==TOP_FIELDS and witness.get('schema')==SCHEMA
    assert witness['claim']=='SOFT_ONLY' and witness['classification']=='PRIVATE'
    assert witness['is_new_live_commit'] is False and witness['is_external_custody'] is False
    assert witness['n33_parent_zip_sha256']==ARCHIVE_SHA and witness['n33_journal_sha256']==DB_SHA
    db_path=Path(db_path).resolve()
    assert sha(db_path.read_bytes())==DB_SHA
    gen=witness['generation'];assert type(gen)==int and gen in (1,2)
    snap_sha=witness['snapshot_sha256']
    unsigned={k:v for k,v in witness.items() if k!='snapshot_sha256'}
    assert digest(unsigned)==snap_sha
    prepared=witness['prepared']
    assert type(prepared)==dict and set(prepared)=={'generation','head','case_sha','report','review','joint_sha'}
    assert prepared['generation']==gen==witness['generation']
    assert prepared['head']==witness['head'] and prepared['case_sha']==witness['case_sha256']
    with tempfile.TemporaryDirectory() as td:
        historical=Path(td)/'history.sqlite'
        head=journal_at_gen(db_path,gen,historical)
        case,tok=independent_n30.replay(historical,expected_head=head)
        assert tok['generation']==gen and tok['head']==witness['head'] and tok['case_sha256']==witness['case_sha256']
        with sqlite3.connect(historical) as c:
            row=c.execute('SELECT report_json,oracle_json,joint_sha,receipt_sha FROM verified_receipts WHERE generation=?',(gen,)).fetchone()
        assert row is not None
        report_json,review_json,committed_sha,receipt_sha=row
        assert canonical(prepared['report'])==report_json and canonical(prepared['review'])==review_json
        assert prepared['joint_sha']==committed_sha
        signed=signed_commit(db_path,gen,digest(prepared),head,receipt_sha)
        # Independently encode *all* coordinates in N30's historical byte convention.
        entries=witness['joint'];assert type(entries)==list and len(entries)==prepared['report']['joint_size']
        d=hashlib.sha256();coords={};last=None
        for item in entries:
            assert type(item)==dict and set(item)=={'key','prob_hex'}
            key=item['key'];assert type(key)==list and len(key)==4
            assert type(key[0])==list and type(key[1])==list and len(key[0])==len(key[1])==6
            assert all(type(v)==int for v in key[0]+key[1])
            assert type(key[2])==type(key[3])==str
            k=(tuple(key[0]),tuple(key[1]),key[2],key[3]);s=repr(k)
            assert last is None or last<s;last=s
            p= float.fromhex(item['prob_hex']);assert p>0 and math.isfinite(p) and p.hex()==item['prob_hex']
            assert k not in coords;coords[k]=p
            d.update(s.encode());d.update(b'\t');d.update(item['prob_hex'].encode());d.update(b'\n')
        assert d.hexdigest()==committed_sha
        assert abs(math.fsum(coords.values())-1)<COORD_ATOL
        ev,independent_joint,_=oracle.exhaustive(case)
        assert set(coords)==set(independent_joint)
        max_error=max(abs(coords[k]-independent_joint[k]) for k in coords)
        assert max_error<COORD_ATOL and abs(ev-prepared['report']['evidence_density'])<COORD_ATOL
        reviewed=oracle.review(case,prepared['report'],coords)
        assert reviewed['result']=='PASS_SCOPED_ONLY'
        assert reviewed['max_joint_coordinate_abs_difference']<COORD_ATOL
        return {'schema':'FFBBP_P0_COMPLETE_HISTORICAL_COORDINATE_AUDIT_V1',
                'result':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','classification':'PRIVATE',
                'generation':gen,'historical_coordinates_verified':len(coords),
                'max_abs_coordinate_deviation':max_error,
                'full_coordinate_hash_matches_committed_receipt':True,
                'prepared_payload_sha_matches_signed_worker_commit':True,
                'worker_signature_verified':signed['worker_commit_signature'],
                'source_event_prefix_replayed':gen,
                'independent_off_host_authority':False,
                'independently_authenticated_real_data':False}
