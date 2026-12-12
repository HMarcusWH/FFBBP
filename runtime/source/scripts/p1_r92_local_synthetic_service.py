#!/usr/bin/env python3
"""R92 restricted loopback-only synthetic research adapter.

Not internet-facing. No production security claim or external source acceptance.
"""
from __future__ import annotations
import argparse,json,os,secrets,stat,sys
from pathlib import Path
from wsgiref.simple_server import make_server
from ffbbp import r92_synthetic_service_v1 as R92

ap=argparse.ArgumentParser()
ap.add_argument('command',choices=('init-tokens','init-owner','serve'))
ap.add_argument('--root')
ap.add_argument('--fixture')
ap.add_argument('--protocol')
ap.add_argument('--mode',choices=('all_scores','high_only'),default='all_scores')
ap.add_argument('--token-file')
ap.add_argument('--port',type=int,default=8765)
a=ap.parse_args()

def tokens(path,create=False):
    p=Path(path)
    if not p.is_absolute() or p.is_symlink() or not p.parent.is_dir() or p.parent.is_symlink() or p.parent.stat().st_mode&0o077:
        raise R92.Refusal('R92_PRIVATE_TOKEN_DIRECTORY_REQUIRED')
    if create:
        obj={k:secrets.token_urlsafe(48) for k in ('reader','operator','auditor')}
        fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0),0o600)
        with os.fdopen(fd,'w') as f:f.write(json.dumps(obj,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
    if not p.is_file() or p.is_symlink() or p.stat().st_mode&0o077:
        raise R92.Refusal('R92_TOKEN_FILE_NOT_PRIVATE')
    obj=json.loads(p.read_text())
    if type(obj) is not dict or set(obj)!={'reader','operator','auditor'}:raise R92.Refusal('R92_TOKEN_ROSTER_INVALID')
    return obj

if a.command=='init-tokens':
    if not a.token_file:ap.error('--token-file required')
    tokens(a.token_file,create=True)
    print(json.dumps({'status':'LOCAL_SYNTHETIC_TOKENS_INITIALIZED','token_file':a.token_file,'secret_values_printed':False}))
else:
    if not all((a.root,a.fixture,a.protocol)):ap.error('--root, --fixture and --protocol required')
    obj=R92.SyntheticResearchService(a.root,fixture_path=a.fixture,source_protocol_path=a.protocol,mode=a.mode,create=a.command=='init-owner')
    if a.command=='init-owner':
        print(json.dumps({'status':'LOCAL_SYNTHETIC_OWNER_INITIALIZED','head':obj._open_owner().verify()['head'],
                          'real_source_admitted':False,'full_release_authorized':False}))
    else:
        if not a.token_file or not 1024<=a.port<=65535:ap.error('--token-file and port 1024-65535 required')
        app=R92.LocalAuthenticatedApp(obj,tokens(a.token_file))
        # The literal bind is deliberate: no --host, no wildcard listener, no proxy.
        with make_server('127.0.0.1',a.port,app) as server:
            print(json.dumps({'status':'LOCAL_LOOPBACK_SYNTHETIC_RESEARCH_ONLY','host':'127.0.0.1',
               'port':a.port,'full_release_authorized':False}),flush=True)
            server.serve_forever()
