"""Test-only independently launched worker for genuine SQLite crash/revision scenarios.

Never network-facing. No real-source inputs. JSON argument files are test-generated.
"""
from __future__ import annotations
import argparse,json,os,sqlite3,sys,time
from pathlib import Path

ap=argparse.ArgumentParser()
ap.add_argument('--root',required=True)
ap.add_argument('--fixture',required=True)
ap.add_argument('--protocol',required=True)
ap.add_argument('--mode',choices=['all_scores','high_only'],default='all_scores')
ap.add_argument('--action',choices=['apply','crash-precommit','crash-postcommit','state'],required=True)
ap.add_argument('--packet')
ap.add_argument('--ready')
ap.add_argument('--go')
ap.add_argument('--out')
a=ap.parse_args()
from ffbbp.r92_synthetic_service_v1 import SyntheticResearchService
svc=SyntheticResearchService(Path(a.root),fixture_path=a.fixture,source_protocol_path=a.protocol,mode=a.mode,create=False)

if a.action=='crash-precommit':
    db=sqlite3.connect(svc.path,isolation_level=None,timeout=10)
    db.execute('BEGIN IMMEDIATE')
    db.execute('UPDATE identity SET head=? WHERE id=1',('f'*64,))
    os._exit(61)       # kernel rolls back incomplete SQL transaction

packet=json.loads(Path(a.packet).read_text()) if a.packet else None
if a.ready:
    Path(a.ready).write_text('READY\n')
if a.go:
    until=time.monotonic()+15
    while not Path(a.go).exists() and time.monotonic()<until: time.sleep(.005)
    if not Path(a.go).exists():sys.exit(14)

if a.action=='crash-postcommit':
    svc.submit_revision(packet)
    os._exit(63)       # durable commit preceded lost process acknowledgement

try:
    data=svc.submit_revision(packet) if a.action=='apply' else svc.state()
    result={'status':'DONE','data':data}
except Exception as exc:
    result={'status':'REFUSED','reason':str(exc),'exception':type(exc).__name__}
if a.out:Path(a.out).write_text(json.dumps(result,sort_keys=True)+'\n')
else:print(json.dumps(result,sort_keys=True))
