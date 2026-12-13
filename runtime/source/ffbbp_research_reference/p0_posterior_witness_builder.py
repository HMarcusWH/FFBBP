"""Retrospective N33 full-coordinate witness materialization (producer-side).

This never modifies N33's journal or its signed producer receipts. It merely
materializes the historical numeric object that an old receipt committed to by
hash. It is NOT independent verification or a new signed N31 commit.
"""
from __future__ import annotations
import hashlib,json,sqlite3,tempfile
from pathlib import Path
from ffbbp import n29_variable_hgco as native
from ffbbp_research_reference import n29_independent_variable_oracle as oracle
from ffbbp_research_reference import n30_independent_offline as replay

ARCHIVE_SHA='82dfc795e1551e53c24b1344ad72857f35bbfd0a312aa9f9d502998c2c3328e5'
DB_SHA='9e126b623a93c6e975ac6b2e3ae838de362801309c18fdd43c401ab8fdf0df80'
SCHEMA='FFBBP_P0_RETROSPECTIVE_FULL_POSTERIOR_WITNESS_V1'

def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def sha(v):return hashlib.sha256(v).hexdigest()
def shao(v):return sha(canon(v).encode())

def history_copy(db_path,gen,target):
    """Copy and truncate N30-only historical events, without editing the source."""
    db_path=Path(db_path).resolve();target=Path(target)
    with sqlite3.connect(f'file:{db_path}?mode=ro',uri=True) as src,sqlite3.connect(target) as dst:
        max_gen=src.execute('SELECT gen FROM journal_meta WHERE id=1').fetchone()[0]
        if gen<0 or gen>max_gen:raise ValueError('generation not in journal')
        src.backup(dst)
        if gen==0:
            baseline,model=src.execute('SELECT baseline_sha,model_sha FROM journal_meta WHERE id=1').fetchone()
            head=sha(('N30_GENESIS:'+baseline+':'+model).encode())
        else:
            head=src.execute('SELECT event_sha FROM journal_events WHERE gen=?',(gen,)).fetchone()[0]
        dst.execute('DELETE FROM journal_events WHERE gen>?',(gen,))
        dst.execute('DELETE FROM verified_receipts WHERE generation>?',(gen,))
        dst.execute('UPDATE journal_meta SET gen=?,head=? WHERE id=1',(gen,head))
        dst.commit()
    return head

def native_digest(joint):
    d=hashlib.sha256()
    for k in sorted(joint,key=repr):
        d.update(repr(k).encode());d.update(b'\t');d.update(joint[k].hex().encode());d.update(b'\n')
    return d.hexdigest()

def build(db_path,gen):
    db_path=Path(db_path).resolve()
    if sha(db_path.read_bytes())!=DB_SHA:raise ValueError('unrecognized immutable N33 database')
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)/'historical.sqlite';head=history_copy(db_path,gen,t)
        case,tok=replay.replay(t,expected_head=head)
        report,joint=native.run(case)
        reviewer=oracle.review(case,report,joint)
        prepared={'generation':gen,'head':tok['head'],'case_sha':tok['case_sha256'],
                  'report':report,'review':reviewer,'joint_sha':native_digest(joint)}
        # Dense exact IEEE-754 encodings, preserving all source-supported keys.
        entries=[{'key':[list(k[0]),list(k[1]),k[2],k[3]],'prob_hex':joint[k].hex()}
                 for k in sorted(joint,key=repr)]
        with sqlite3.connect(t) as c:
            row=c.execute('SELECT joint_sha,report_json,oracle_json FROM verified_receipts WHERE generation=?',(gen,)).fetchone()
        if not row or row!=(prepared['joint_sha'],canon(report),canon(reviewer)):
            raise ValueError('reconstructed producer outputs not identical to archived receipt')
        result={'schema':SCHEMA,'claim':'SOFT_ONLY','classification':'PRIVATE',
                'is_new_live_commit':False,'is_external_custody':False,
                'n33_parent_zip_sha256':ARCHIVE_SHA,'n33_journal_sha256':DB_SHA,
                'generation':gen,'head':tok['head'],'case_sha256':tok['case_sha256'],
                'prepared':prepared,'joint':entries}
        result['snapshot_sha256']=shao(result)
        return result
