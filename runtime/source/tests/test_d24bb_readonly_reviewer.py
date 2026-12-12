import sqlite3,copy,math
from pathlib import Path
import pytest
from ffbbp.d24bb_clock_journal import ClockPosteriorOwner,issue
from tools.verify_d24bb_journal_readonly import verify,Refusal

@pytest.mark.parametrize('model',('SHARED_CLOCK','INDEPENDENT_CLOCK'))
def test_readonly_independent_math_journal(tmp_path,model):
    o=ClockPosteriorOwner(tmp_path/'audit.db',kind=model)
    for i,f in enumerate(('HG','C','O','CC')):
        o.commit(issue(f,1,kind=model),expected_generation=i)
    o.commit(issue('CC',2,'SCHEDULED_MISSING',kind=model),expected_generation=4)
    o.commit(issue('C',2,'UNAVAILABLE',kind=model),expected_generation=5)
    report=verify(o.path)
    assert report['events_independently_replayed']==6
    assert report['complete_posterior_checkpoint_count']==3
    assert report['kind']==model

@pytest.mark.parametrize('table,column,where,val',[
 ('events','body','generation=4','{}'),
 ('events','body_sha','generation=3','bad'),
 ('events','tip_sha','generation=2','bad'),
 ('active','generation',"family='CC'",999),
 ('checkpoints','snapshot','generation=4','{}'),
 ('checkpoints','snapshot_sha','generation=3','bad'),
 ('meta','value',"key='claim'",'ALLOWED')
])
def test_readonly_rejects_naive_archive_tamper(tmp_path,table,column,where,val):
    o=ClockPosteriorOwner(tmp_path/'audit.db')
    for i,f in enumerate(('HG','C','O','CC')):o.commit(issue(f,1),expected_generation=i)
    with sqlite3.connect(o.path) as db:
        db.execute(f'UPDATE {table} SET {column}=? WHERE {where}',(val,))
    with pytest.raises((Refusal,KeyError,ValueError)):verify(o.path)
