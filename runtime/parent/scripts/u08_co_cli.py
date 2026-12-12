#!/usr/bin/env python3
"""Explicit U07 profile CLI; never accepts real observations under synthetic authority."""
import argparse,json,os,sys
from pathlib import Path
from ffbbp.common import canonical
from ffbbp.u07_joint_reference import COModel,QuadraturePolicy
from ffbbp.u08_co_journal import COJournal,verify_export
from ffbbp.u08_co_wsgi import COApplication

p=argparse.ArgumentParser();p.add_argument('action',choices=['init','inspect','export','replace','verify','serve'])
p.add_argument('--root');p.add_argument('--input');p.add_argument('--key');p.add_argument('--token-file');p.add_argument('--port',type=int,default=8008)
a=p.parse_args()
if a.action=='init':
 spec=json.loads(Path(a.input).read_text());o=COJournal.initialize(a.root,COModel.from_spec(spec));result=o.inspect()
elif a.action=='verify':
 export=json.loads(Path(a.input).read_text());anchor=json.loads(Path(a.token_file).read_text());result=verify_export(export,anchor)
elif a.action=='serve':
 from ffbbp.u04_service import private_file
 from wsgiref.simple_server import make_server
 token=private_file(Path(a.token_file)).read_text().strip()
 with make_server('127.0.0.1',a.port,COApplication(a.root,token)) as server:server.serve_forever()
 sys.exit(0)
else:
 o=COJournal(a.root)
 if a.action=='replace':
  request=json.loads(Path(a.input).read_text());o.reserve(a.key,request['expected'],request['target_spec']);result=o.commit(o.prepare(a.key))
 elif a.action=='inspect':result={'token':o.token(),'snapshot':o.inspect()}
 else:result=o.export()
print(canonical(result).decode())
